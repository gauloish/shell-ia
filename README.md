# Shell-IA

Shell interativo escrito em Python que combina execução direta de comandos de terminal com tradução de linguagem natural via **Function Calling** (com suporte explícito a **Google Gemini**, **OpenAI** e **Anthropic**), operando sob uma arquitetura de **sandbox** ancorada em `$HOME` e confirmação explícita do usuário para operações críticas.

---

## Visão Geral

O **Shell-IA** permite executar tarefas rotineiras de sistema de arquivos, busca e monitoramento tanto por meio de comandos diretos (`ls`, `cd`, `grep`, `ps`, `ping`, entre outros) quanto descrevendo a intenção em texto livre (por exemplo: *"crie uma pasta chamada relatorios e salve um resumo dentro dela"*).

Em vez de gerar e executar strings arbitrárias em um subshell do sistema operacional, o agente traduz a solicitação em chamadas estruturadas a uma **allow-list** fechada de wrappers Python, preservando previsibilidade, validação de parâmetros e isolamento.

---

## Funcionalidades

- **Suporte multi-provedor via adaptadores nativos:** escolha explícita entre **Google Gemini** (`google-genai`), **OpenAI** (`openai`, incluindo endpoints compatíveis como Ollama e OpenRouter via `LLM_BASE_URL`) e **Anthropic** (`anthropic`), com *lazy import* para manter o startup da CLI rápido.
- **Memória por sessão com compactação assíncrona:** registra de forma transparente tanto comandos diretos quanto execuções do agente em uma janela deslizante dos últimos $K$ turnos (com captura limpa sem ANSI e truncamento por orçamento de saída), compactando lotes antigos progressiva e cumulativamente em background sem bloquear o REPL.
- **Modo híbrido (direto + linguagem natural):** comandos com sintaxe reconhecida executam imediatamente sem latência de rede; entradas em texto livre são encaminhadas ao provedor de LLM configurado para tradução em sequência de chamadas de ferramentas.
- **Execução controlada em sandbox:** operações de escrita, movimentação e exclusão são restritas ao diretório `$HOME` do usuário, bloqueando modificações externas e a remoção da própria raiz `$HOME`.
- **Confirmação *human-in-the-loop* inteligente:** todo comando crítico (`NotSafeCommand`) exibe os caminhos resolvidos ou prévia do conteúdo com destaque de sintaxe antes de solicitar confirmação explícita — com *fast-path* local para `"Sim"`/`"Não"` e interpretação semântica *fail-closed* via LLM para respostas em linguagem natural (reperguntando em caso de ambiguidade).
- **Interface de terminal rica:** histórico persistente e auto-sugestão via `prompt_toolkit`, com tabelas, painéis e syntax highlighting renderizados com `rich`.
- **Configuração tipada de ambiente:** validação antecipada na inicialização com `pydantic-settings` e `python-dotenv`, exigindo apenas a chave do provedor ativo e protegendo credenciais com `SecretStr`.
- **Multiplataforma:** suporte a Linux, macOS e Windows.

---

## Arquitetura e Segurança

O projeto separa interface interativa, estado/sandbox, camada de interpretação (parser, fachada `LLMClient` e adaptadores em `shell_ia/tools/providers/`) e wrappers de sistema operacional:

```mermaid
flowchart LR
    A(["Loop REPL"]) --> B["Entrada do Usuário"]
    B --> C{"Comando Direto Válido?"}
    C -- "Sim" --> E["CommandExecutor"]
    C -- "Não" --> D["LLMClient"]
    D --> P["LLMProvider Adapter (Gemini / OpenAI / Anthropic)"]
    P -- "CommandCalls" --> E
    P -- "Texto Livre" --> I["Exibição no Console"]
    E --> F{"Comando Seguro?"}
    F -- "Sim" --> H["Execução do Wrapper"]
    F -- "Não" --> G{"Usuário Confirma?"}
    G -- "Sim" --> H
    G -- "Não" --> A
    H --> I
    I --> A
```

### Camadas de Proteção

1. **Bloqueio de superusuário:** o shell recusa iniciar sob `root` (Linux/macOS) ou Administrador (Windows).
2. **Allow-list de ferramentas:** apenas comandos registrados em `shell_ia/core/registry.py` podem ser invocados; os argumentos gerados pelo LLM são validados contra a assinatura real de cada comando antes da execução.
3. **Execução exclusivamente mediada pelo Executor:** nenhum provedor executa ferramentas localmente de forma autônoma (no Gemini, `AutomaticFunctionCallingConfig(disable=True)` é imposto explicitamente); toda chamada passa pelo executor e pela confirmação humana.
4. **Restrição de escopo (`$HOME`):** comandos mutáveis verificam se origem e destino pertencem ao diretório `$HOME` e bloqueiam a exclusão ou movimentação da própria raiz `$HOME`. Links simbólicos são removidos com `unlink()` sem destruir o destino apontado.
5. **Prevenção de injeção de comandos:** não há execução via `shell=True`. O comando `ping` invoca `subprocess.run` exclusivamente com lista de argumentos e valida previamente o hostname e a contagem de pacotes.

---

## Pré-requisitos

- **Python 3.12+**
- **[uv](https://docs.astral.sh/uv/)** para gerenciamento de dependências e ambientes virtuais
- **Chave de API** de um dos provedores suportados:
  - [Google AI Studio](https://aistudio.google.com/) (`gemini`)
  - [OpenAI Platform](https://platform.openai.com/api-keys) (`openai`) — ou servidor local OpenAI-compatible como Ollama
  - [Anthropic Console](https://console.anthropic.com/) (`anthropic`)
- *(Opcional)* **GNU Make** para utilizar os atalhos definidos no `Makefile`

---

## Instalação

### Uso rápido via `uv tool` / `uvx` (Releases do GitHub)

```bash
# Instalação global isolada a partir de uma release
uv tool install git+https://github.com/<usuario>/shell-ia.git@v0.4.0

# Ou execução pontual sem instalação permanente
uvx --from git+https://github.com/<usuario>/shell-ia.git@v0.4.0 shell-ia
```

### Instalação local para desenvolvimento

```bash
git clone <url-do-repositorio>
cd shell-ia

# Instala todas as dependências de produção e desenvolvimento
make install
# ou diretamente com uv:
# uv sync
```

Crie o arquivo `.env` a partir do template versionado e configure o provedor desejado:

```bash
cp .env.example .env
```

---

## Configuração de Ambiente

As configurações são carregadas em `shell_ia/config.py` com `pydantic-settings` e `python-dotenv`. Variáveis já exportadas no ambiente do sistema têm precedência sobre o arquivo `.env`.

### Provedores e Modelos Padrão

| `LLM_PROVIDER` | SDK Oficial | Chave Obrigatória | Modelo Padrão (`LLM_MODEL` vazio) |
| :--- | :--- | :--- | :--- |
| `gemini` *(padrão)* | `google-genai` | `GEMINI_API_KEY` | `gemini-2.5-flash` |
| `openai` | `openai` | `OPENAI_API_KEY` *(opcional se `LLM_BASE_URL` estiver definida)* | `gpt-4o-mini` |
| `anthropic` | `anthropic` | `ANTHROPIC_API_KEY` | `claude-sonnet-4-5` |

### Exemplos de `.env`

```dotenv
# Exemplo 1: Google Gemini (padrão)
LLM_PROVIDER=gemini
GEMINI_API_KEY=sua-chave-gemini

# Exemplo 2: OpenAI
LLM_PROVIDER=openai
LLM_MODEL=gpt-4o-mini
OPENAI_API_KEY=sua-chave-openai

# Exemplo 3: Anthropic Claude
LLM_PROVIDER=anthropic
LLM_MODEL=claude-sonnet-4-5
ANTHROPIC_API_KEY=sua-chave-anthropic

# Exemplo 4: Ollama local (via adaptador OpenAI-compatible)
LLM_PROVIDER=openai
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.2
```

### Tabela Completa de Variáveis

| Variável | Obrigatória | Padrão | Descrição |
| :--- | :---: | :--- | :--- |
| `LLM_PROVIDER` | Não | `gemini` | Provedor ativo: `gemini`, `openai` ou `anthropic` |
| `LLM_MODEL` | Não | Padrão do provedor | Identificador do modelo (mantém retrocompatibilidade com `GEMINI_MODEL` para `gemini`) |
| `GEMINI_API_KEY` | Se `gemini` | — | Chave de autenticação da API Google Gemini |
| `OPENAI_API_KEY` | Se `openai` sem `LLM_BASE_URL` | — | Chave de autenticação da API OpenAI |
| `ANTHROPIC_API_KEY` | Se `anthropic` | — | Chave de autenticação da API Anthropic |
| `LLM_BASE_URL` | Não | — | Endpoint customizado para provedores compatíveis com OpenAI (ex.: Ollama, OpenRouter) |
| `LLM_MAX_TOKENS` | Não | `1024` | Limite máximo de tokens de saída gerados pelo LLM |
| `LLM_TIMEOUT` | Não | `30.0` | Tempo limite HTTP (em segundos) para chamadas ao LLM |
| `SHELL_IA_HISTORY_FILE` | Não | `~/.shell_ia_history` | Caminho do arquivo de histórico do REPL |
| `SHELL_IA_PING_TIMEOUT` | Não | `30` | Tempo limite em segundos para o comando `ping` |
| `SHELL_IA_MAX_FILE_SIZE_MB` | Não | `5` | Tamanho máximo (em MB) de arquivos lidos por `read` e `grep` |
| `SHELL_IA_CACHE_TTL` | Não | `300` | Tempo de expiração (em segundos) do cache de tamanho de diretórios no `ls -l` |
| `SHELL_IA_MAX_SCAN_ITEMS` | Não | `50000` | Limite máximo de itens percorridos por diretório no `ls -l` |
| `SHELL_IA_MAX_SCAN_DEPTH` | Não | `16` | Profundidade máxima de subdiretórios analisados no `ls -l` |
| `SHELL_IA_MEMORY_ENABLED` | Não | `true` | Habilita ou desabilita a memória contextual por sessão |
| `SHELL_IA_MEMORY_MAX_TURNS` | Não | `10` | Quantidade `K` de turnos recentes mantidos na janela deslizante |
| `SHELL_IA_MEMORY_MAX_OUTPUT_CHARS` | Não | `1500` | Limite máximo de caracteres capturados por saída de comando |
| `SHELL_IA_MEMORY_COMPACTION_ENABLED` | Não | `true` | Habilita compactação assíncrona progressiva de turnos antigos |
| `SHELL_IA_MEMORY_COMPACTION_BATCH_SIZE` | Não | `5` | Turnos excedentes acumulados para disparar um lote de compactação |
| `SHELL_IA_MEMORY_MAX_SUMMARY_CHARS` | Não | `2000` | Limite máximo de caracteres do resumo cumulativo da sessão |
| `SHELL_IA_LLM_VALIDATION_ENABLED` | Não | `true` | Habilita interpretação via LLM para respostas livres de confirmação (*fail-closed*) |

---

## Uso

Inicie o shell interativo com:

```bash
make run
# ou:
uv run shell-ia
# ou:
uv run python -m shell_ia
```

### Exemplos de Interação

**Modo comando direto:**

```text
shell-ia:(~)$ ls -la
shell-ia:(~)$ cd projetos
shell-ia:(~/projetos)$ grep "TODO" . -r
shell-ia:(~/projetos)$ info
```

**Modo linguagem natural:**

```text
shell-ia:(~)$ liste os arquivos ocultos e seus tamanhos na pasta atual
shell-ia:(~)$ crie o diretório notas e grave "revisar entrega" em notas/pauta.txt
shell-ia:(~)$ teste a conectividade com google.com enviando 2 pacotes
```

### Comandos Disponíveis

| Comando | Categoria | Tipo | Descrição |
| :--- | :--- | :--- | :--- |
| `cd [path]` | Navegação | Seguro | Altera o diretório de trabalho atual (padrão: `~`) |
| `pwd` | Navegação | Seguro | Exibe o caminho absoluto do diretório atual |
| `ls [path] [-a] [-l]` | Arquivos | Seguro | Lista arquivos e diretórios com opção de ocultos (`-a`) e detalhes (`-l`) |
| `mkdir <path>` | Arquivos | Crítico | Cria um diretório (incluindo diretórios pais) dentro de `$HOME` |
| `touch <path>` | Arquivos | Crítico | Cria um arquivo vazio ou atualiza o timestamp dentro de `$HOME` |
| `cp <source> <target>` | Arquivos | Crítico | Copia arquivo ou diretório para um destino dentro de `$HOME` |
| `mv <source> <target>` | Arquivos | Crítico | Move ou renomeia arquivo ou diretório dentro de `$HOME` |
| `rm <path>` | Arquivos | Crítico | Remove arquivo, link simbólico ou diretório dentro de `$HOME` |
| `read <path>` | Operações | Seguro | Exibe o conteúdo de um arquivo textual com syntax highlighting |
| `write <path> <content> [-a]` | Operações | Crítico | Sobrescreve ou anexa (`-a`) texto em um arquivo dentro de `$HOME` |
| `find <pattern> [path] [-r]` | Busca | Seguro | Busca arquivos e diretórios por padrão glob |
| `grep <pattern> [path] [-r]` | Busca | Seguro | Busca expressões regulares em arquivos de texto |
| `ps [limit]` | Sistema | Seguro | Lista processos ativos ordenados por uso de CPU |
| `kill <pid>` | Sistema | Crítico | Envia `SIGTERM` a um processo (bloqueia PID `<= 1` e o próprio shell) |
| `ping <host> [count]` | Sistema | Seguro | Testa conectividade ICMP com um host |
| `info` | Sistema | Seguro | Exibe informações do sistema operacional, CPU e memória RAM |
| `clear` | Terminal | Seguro | Limpa a tela do terminal |
| `exit` | Terminal | Crítico | Encerra a sessão interativa do Shell-IA |
| `help [command_name]` | Terminal | Seguro | Lista todos os comandos disponíveis ou exibe detalhes e parâmetros de um comando |

---

## Desenvolvimento e Automação

O `Makefile` centraliza as tarefas recorrentes de desenvolvimento executadas via `uv`:

| Comando | Descrição |
| :--- | :--- |
| `make help` | Lista todos os comandos disponíveis no `Makefile` |
| `make install` | Sincroniza o ambiente virtual e dependências (`uv sync`) |
| `make update` | Atualiza o `uv.lock` e reinstala pacotes (`uv lock --upgrade && uv sync`) |
| `make run` | Inicia o Shell-IA |
| `make lint` | Executa análise estática de código com Ruff |
| `make lint-fix` | Aplica correções automáticas seguras com Ruff |
| `make format` | Formata código-fonte e testes com Ruff |
| `make format-check` | Verifica conformidade de formatação sem alterar arquivos |
| `make test` | Executa toda a suíte de testes automatizados com pytest |
| `make test-unit` | Executa apenas os testes unitários (`tests/unit`) |
| `make test-integration` | Executa apenas os testes de integração (`tests/integration`) |
| `make test-cov` | Executa os testes com relatório de cobertura (meta mínima: 85%) |
| `make check` | Executa o pipeline completo (`lint` + `format-check` + `test-cov`) |
| `make clean` | Remove caches locais (`.ruff_cache`, `.pytest_cache`, `.coverage`, `__pycache__`, `build`, `dist`) |

---

## Estrutura do Projeto

```text
shell-ia/
├── .env.example
├── .gitignore
├── .python-version
├── LICENSE
├── Makefile
├── pyproject.toml
├── uv.lock
├── README.md
├── shell_ia/
│   ├── __init__.py
│   ├── __main__.py
│   ├── config.py
│   ├── repl.py
│   ├── state.py
│   ├── core/
│   │   ├── command.py
│   │   ├── exceptions.py
│   │   └── registry.py
│   ├── tools/
│   │   ├── buffer.py
│   │   ├── executor.py
│   │   ├── llm_client.py
│   │   ├── memory.py
│   │   ├── parser.py
│   │   ├── validator.py
│   │   └── providers/
│   │       ├── __init__.py
│   │       ├── anthropic.py
│   │       ├── base.py
│   │       ├── gemini.py
│   │       └── openai.py
│   ├── utils/
│   │   └── format.py
│   └── wrappers/
│       ├── filesystem/
│       ├── navigation/
│       ├── operations/
│       ├── search/
│       ├── system/
│       └── terminal/
└── tests/
    ├── conftest.py
    ├── integration/
    │   └── test_command_pipeline.py
    └── unit/
        ├── test_config.py
        ├── test_exceptions.py
        ├── test_format.py
        ├── test_main_and_repl.py
        ├── test_state.py
        ├── core/
        ├── tools/
        │   └── providers/
        └── wrappers/
```

---

## Licença

Este projeto é distribuído sob a **Licença MIT**. Consulte o arquivo [LICENSE](LICENSE) para mais detalhes.
