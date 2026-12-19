# Shell-IA

Shell interativo escrito em Python que combina execução direta de comandos de terminal com tradução de linguagem natural via **Google Gemini Function Calling**, operando sob uma arquitetura de **sandbox** ancorada em `$HOME` e confirmação explícita do usuário para operações críticas.

---

## Visão Geral

O **Shell-IA** permite executar tarefas rotineiras de sistema de arquivos, busca e monitoramento tanto por meio de comandos diretos (`ls`, `cd`, `grep`, `ps`, `ping`, entre outros) quanto descrevendo a intenção em texto livre (por exemplo: *"crie uma pasta chamada relatorios e salve um resumo dentro dela"*).

Em vez de gerar e executar strings arbitrárias em um subshell do sistema operacional, o agente traduz a solicitação em chamadas estruturadas a uma **allow-list** fechada de wrappers Python, preservando previsibilidade, validação de parâmetros e isolamento.

---

## Funcionalidades

- **Modo híbrido (direto + linguagem natural):** comandos com sintaxe reconhecida executam imediatamente sem latência de rede; entradas em texto livre são encaminhadas ao modelo Gemini para tradução em sequência de chamadas de ferramentas.
- **Execução controlada em sandbox:** operações de escrita, movimentação e exclusão são restritas ao diretório `$HOME` do usuário, bloqueando modificações externas e a remoção da própria raiz `$HOME`.
- **Confirmação *human-in-the-loop*:** todo comando crítico (`NotSafeCommand`) exibe os caminhos resolvidos ou prévia do conteúdo com destaque de sintaxe antes de solicitar confirmação explícita.
- **Interface de terminal rica:** histórico persistente e auto-sugestão via `prompt_toolkit`, com tabelas, painéis e syntax highlighting renderizados com `rich`.
- **Configuração tipada de ambiente:** validação antecipada na inicialização com `pydantic-settings` e `python-dotenv`, protegendo credenciais com `SecretStr`.
- **Multiplataforma:** suporte a Linux, macOS e Windows.

---

## Arquitetura e Segurança

O projeto separa interface interativa, estado/sandbox, camada de interpretação (parser e LLM) e wrappers de sistema operacional:

```mermaid
flowchart LR
    A(["Loop REPL"]) --> B["Entrada do Usuário"]
    B --> C{"Comando Direto Válido?"}
    C -- "Sim" --> E["CommandExecutor"]
    C -- "Não" --> D["LLMClient (Gemini)"]
    D -- "Function Calls" --> E
    D -- "Texto Livre" --> I["Exibição no Console"]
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
3. **Desabilitação de Automatic Function Calling (AFC):** o SDK `google-genai` é configurado com `AutomaticFunctionCallingConfig(disable=True)`, garantindo que o modelo nunca invoque código localmente sem passar pelo executor e pela confirmação humana.
4. **Restrição de escopo (`$HOME`):** comandos mutáveis verificam se origem e destino pertencem ao diretório `$HOME` e bloqueiam a exclusão ou movimentação da própria raiz `$HOME`. Links simbólicos são removidos com `unlink()` sem destruir o destino apontado.
5. **Prevenção de injeção de comandos:** não há execução via `shell=True`. O comando `ping` invoca `subprocess.run` exclusivamente com lista de argumentos e valida previamente o hostname e a contagem de pacotes.

---

## Pré-requisitos

- **Python 3.12+**
- **[uv](https://docs.astral.sh/uv/)** para gerenciamento de dependências e ambientes virtuais
- **Chave de API do Google Gemini**, obtida no [Google AI Studio](https://aistudio.google.com/)
- *(Opcional)* **GNU Make** para utilizar os atalhos definidos no `Makefile`

---

## Instalação

```bash
git clone <url-do-repositorio>
cd shell-ia

# Instala todas as dependências de produção e desenvolvimento
make install
# ou diretamente com uv:
# uv sync
```

Crie o arquivo `.env` a partir do template versionado e informe sua `GEMINI_API_KEY`:

```bash
cp .env.example .env
```

---

## Configuração de Ambiente

As configurações são carregadas em `shell_ia/config.py` com `pydantic-settings` e `python-dotenv`. Variáveis já exportadas no ambiente do sistema têm precedência sobre o arquivo `.env`.

| Variável | Obrigatória | Padrão | Descrição |
| :--- | :---: | :--- | :--- |
| `GEMINI_API_KEY` | Sim | — | Chave de autenticação da API Google Gemini |
| `GEMINI_MODEL` | Não | `gemini-2.5-flash` | Modelo Gemini utilizado na tradução de intenções |
| `SHELL_IA_HISTORY_FILE` | Não | `~/.shell_ia_history` | Caminho do arquivo de histórico do REPL |
| `SHELL_IA_PING_TIMEOUT` | Não | `30` | Tempo limite em segundos para o comando `ping` |
| `SHELL_IA_MAX_FILE_SIZE_MB` | Não | `5` | Tamanho máximo (em MB) de arquivos lidos por `read` e `grep` |
| `SHELL_IA_CACHE_TTL` | Não | `300` | Tempo de expiração (em segundos) do cache de tamanho de diretórios no `ls -l` |
| `SHELL_IA_MAX_SCAN_ITEMS` | Não | `50000` | Limite máximo de itens percorridos por diretório no `ls -l` |
| `SHELL_IA_MAX_SCAN_DEPTH` | Não | `16` | Profundidade máxima de subdiretórios analisados no `ls -l` |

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
| `make test` | Executa a suíte de testes automatizados com pytest |
| `make check` | Executa o pipeline completo (`lint` + `format-check` + `test`) |
| `make clean` | Remove caches locais (`.ruff_cache`, `.pytest_cache`, `__pycache__`, `build`, `dist`) |

---

## Estrutura do Projeto

```text
shell-ia/
├── .env.example
├── .gitignore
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
│   │   ├── parser.py
│   │   └── validator.py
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
    ├── test_config.py
    ├── test_state.py
    ├── test_tools.py
    └── test_wrappers.py
```

---

## Licença

Este projeto é distribuído sob a **Licença MIT**. Consulte o arquivo [LICENSE](LICENSE) para mais detalhes.
