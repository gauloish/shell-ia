[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/0_gqoDb-)
[![Open in Visual Studio Code](https://classroom.github.com/assets/open-in-vscode-2e0aaae1b6195c2367325f4f02e2d04e9abb55f0b24a779b69b11b9e10269abc.svg)](https://classroom.github.com/online_ide?assignment_repo_id=21071217&assignment_repo_type=AssignmentRepo)
# shell.ia

202301434 - Emmanuel Fernandes Castro <br>
202301444 - Gabriel Soares Vieira <br>
202301467 - Luiz Guilherme Dias Catulio <br>
202301473 - Matheus Guilherme de Oliveira Moreno <br>
202301476 - Monik Alves da Costa <br>

## Apresentações
1. [Introdução](https://www.canva.com/design/DAG2jAl5vCY/4cS_l3-x-40Vt-YlIEJh9g/edit) <br>
2. [Implementação](https://www.canva.com/design/DAG5rjoxN20/jBrdojM-09R-68oZs4OvYQ/view?utm_content=DAG5rjoxN20&utm_campaign=designshare&utm_medium=link2&utm_source=uniquelinks&utlId=h75553d533b) <br>
3. [Resultado Final](https://www.canva.com/design/DAG4iYxzBd4/ZABarRcIGSXaJ2JdaxAUbg/edit?utm_content=DAG4iYxzBd4&utm_campaign=designshare&utm_medium=link2&utm_source=sharebutton) <br>

## Resumo
O **shell.ia** é um shell com IA integrada que oferece um ambiente sandbox para manipular a API do sistema operacional de forma fácil e segura. Seu diferencial é permitir que o usuário descreva operações de um shell em linguagem natural, sem a necessidade de dominar a sintaxe de um shell tradicional.

O sistema usa modelos de processamento de linguagem natural para interpretar prompts e mapear ações para chamadas à API do SO, com validações semânticas e conversão para comandos executáveis. A execução ocorre em um sandbox isolado com políticas de segurança, controle de permissões e logs para auditoria.

Esperamos que os usuários possam realizar tarefas comuns (listar arquivos, buscar conteúdo, mover ou copiar itens, executar scripts, etc) de modo mais intuitivo, reduzindo erros de sintaxe, acelerando fluxos de trabalho e diminuindo as barreiras de uso do shell. Esperamos também que o shell tenha operações previsíveis, seguras e auditáveis, impedindo a execução de código perigoso e inseguro (como "rm -rf /")), fornecendo respostas contextualizadas da IA.

O **shell.ia** torna a interação com terminais mais acessível e natural, expandindo possibilidades de automação sem comprometer a segurança, democratizando o uso do shell e permitindo que pessoas leigas possam aprender mais sobre o funcionamento do sistema operacional.

## Introdução
- **Motivação:** A motivação do projeto Shell-IA é tornar a interação com o terminal mais acessível, intuitiva e eficiente. Muitos usuários encontram dificuldades em lembrar e utilizar corretamente os comandos e suas sintaxes no shell tradicional. Com a integração de inteligência artificial, o Shell-IA busca eliminar essa barreira, permitindo que o usuário se comunique em linguagem natural, sem precisar conhecer comandos específicos. Dessa forma, o terminal se torna uma ferramenta mais amigável e inclusiva, capaz de interpretar intenções e executar ações de forma inteligente, unindo a praticidade da linguagem humana ao poder dos sistemas de linha de comando.
- **Referências na literatura:** Abaixo, temos algumas referências encontradas na literatura:
  - https://github.com/BuilderIO/ai-shell
  - https://github.com/microsoft/Codex-CLI
  - https://github.com/ricklamers/shell-ai
  - https://github.com/TheR1D/shell_gpt
  - https://medium.com/thesecmaster/bring-ai-on-your-terminal-learn-how-to-integrate-your-terminal-with-ai-using-shell-gpt-daf5194a914a#d3c3
- **Objetivos do projeto:** Ao realizar este projeto, queremos consolidar nosso entendimento sobre os fundamentos de sistemas operacionais — como processos, threads, gerenciamento de memória, sistemas de arquivos e chamadas de sistema — enquanto aplicamos tais conceitos ao ambiente shell, explorando como o sistema operacional interpreta, agenda, executa e gerencia comandos; além disso, queremos aprimorar nossas habilidades práticas em interagir com o kernel e o usuário (por meio de chamadas ao sistema, abstracções de shell, permissões de acesso) e desenvolver a capacidade de diagnosticar e otimizar execuções, garantindo que o shell-IA se integre de modo seguro e eficiente ao ambiente de sistema.

## Métodos

[...] Algum texto pra encher linguiça

### Comandos
Abaixo temos uma tabela resumindo os comandos implementados que estão disponíveis para uso do usuários, seja com o uso direto dos comandos ou com o uso indireto a partir da IA.


| Comando (Nome do Wrapper) | Alias Comum | Categoria | Tipo de Operação |
| :---: | :---: | :--- | :--- |
| **`change_directory`** | `cd` | **Navegação** | Leitura/Estado (Altera o CWD). |
| **`get_current_directory`** | `pwd` | **Navegação** | Leitura (Exibe o CWD). |
| **`read_file`** | `read` | **Leitura** | Leitura (Exibe conteúdo do arquivo com *highlighting*). |
| **`write_file`** | `write` | **Escrita** | Escrita Crítica (Sobrescreve/Anexa conteúdo no arquivo). |
| **`list_items`** | `ls` | **Arquivos** | Leitura (Lista arquivos/diretórios e metadados). |
| **`create_directory`** | `mkdir` | **Arquivos** | Escrita Crítica (Cria diretórios). |
| **`create_file`** | `touch` | **Arquivos** | Escrita Crítica (Cria/Atualiza arquivos). |
| **`copy_item`** | `cp` | **Arquivos** | Escrita Crítica (Cria cópias de arquivos/diretórios). |
| **`move_item`** | `mv` | **Arquivos** | Escrita Crítica (Move/Renomeia arquivos/diretórios). |
| **`remove_item`** | `rm` | **Arquivos** | Deleção Crítica (Exclui arquivos/diretórios). |
| **`find_text`** | `grep` | **Busca** | Leitura (Busca padrão de texto em arquivos). |
| **`find_files`** | `find` | **Busca** | Leitura (Busca arquivos/diretórios). |
| **`list_processes`** | `ps` | **Sistema** | Leitura/Ação (Lista processos ativos). |
| **`stop_process`** | `kill` | **Sistema** | Ação Crítica (Encerra um processo pelo PID). |
| **`test_connectivity`** | `ping` | **Sistema** | Leitura (Testa conexão de rede). |
| **`system_info`** | `info` | **Sistema** | Leitura (Exibe informações de hardware/SO). |
| **`clear_terminal`** | `clear` | **Terminal** | Ação (Limpa a tela do terminal). |
| **`exit_terminal`** | `exit` | **Terminal** | Ação (Encerra o aplicativo). |

### Políticas de Segurança

[...] Descrever as políticas de segurança.

### Fluxograma

Abaixo temos o fluxograma do Shell-IA, detalhando sua implementação e o fluxo de execução.


```mermaid
---
config:
  theme: redux
  layout: dagre
  look: neo
---
flowchart LR
    n1(["INÍCIO: Loop REPL"]) --> n2["INPUT"]
    n2 --> n3["PARSER: É um Comando Puro?"]
    n3 -- Não --> n4["LLM: Traduzir Intenção"]
    n4 --> n5["EXECUTOR"]
    n3 -- Sim --> n5
    n6["VALIDAÇÂO: O Usuário Confirma a Execução?"] -- Não --> n5
    n5 -- Comando Não Seguro --> n6
    n6 -- SIm --> n7["WRAPPER"]
    n5 -- Comando Seguro --> n7
    n5 -- Sem Comandos a Processar --> n1
    n7 --> n8["SEGURANÇA: Execução Dentro do Escopo Permitido?"]
    n8 -- Sim --> n10["EXECUÇÃO"]
    n10 -- Falha --> n9["ERRO"]
    n8 -- Não --> n9
    n9 --> n11["OUTPUT"]
    n11 -- Processa o Próximo COmando --> n5
    n10 -- Sucesso --> n11

    n2@{ shape: rect}
    n3@{ shape: diam}
    n4@{ shape: rect}
    n5@{ shape: rect}
    n6@{ shape: diam}
    n7@{ shape: rect}
    n8@{ shape: diam}
    n10@{ shape: rect}
    n9@{ shape: rect}
    n11@{ shape: rect}
```

## Resultados
Os resultados obtidos demonstram a viabilidade do **shell.ia** como uma interface intermediária eficaz entre o usuário e o kernel. Realizamos baterias de testes focadas em três cenários principais: navegação e manipulação de arquivos, gerenciamento de processos e a eficácia das políticas de segurança.

### Tradução de Intenção e Manipulação de Arquivos
Nos testes de usabilidade, o modelo foi capaz de identificar corretamente a intenção do usuário e mapeá-la para as funções da API interna. Comandos vagos foram interpretados com sucesso utilizando o contexto do diretório atual.

- **Cenário de Teste:** O usuário solicitou: *"Crie uma pasta chamada 'Projetos' e coloque um arquivo de texto dentro dela avisando que hoje é o prazo final."*
- **Ação do Sistema:** O *parser* identificou duas ações sequenciais:
  1.  Executou `create_directory("Projetos")`.
  2.  Executou `create_file("Projetos/aviso.txt", "Hoje é o prazo final")`.
- **Resultado:** A estrutura de arquivos foi criada sem erros de sintaxe, demonstrando a capacidade de encadeamento lógico de operações de escrita.

### Atuação do Sandbox e Segurança
Um dos requisitos críticos era impedir a execução automática de comandos destrutivos. Os testes confirmaram que operações classificadas como "Críticas" na tabela de métodos dispararam corretamente o gatilho de confirmação (*Human-in-the-Loop*).

## Discussão
A análise do desenvolvimento e operação do **shell.ia** levanta pontos importantes sobre a interseção entre Sistemas Operacionais e Inteligência Artificial, conectando a teoria de processos e *syscalls* com a prática de design de software seguro.

- **Abstração e Interpretação de Comandos:** Diferente de shells tradicionais (como Bash ou Zsh), que exigem sintaxe rígida, o **shell.ia** demonstrou que a camada de interpretação semântica (LLM) atua como um tradutor eficaz de *intenção* para *instrução*. A abordagem de mapear linguagem natural para funções "wrapper" específicas (ex: `list_items` em vez de chamar o binário `ls` diretamente) provou ser vantajosa para garantir a consistência dos dados e eliminar erros de sintaxe, embora exija tratamento robusto para ambiguidades na linguagem natural.

- **Arquitetura de Segurança e Sandbox:** A principal distinção deste projeto em relação a ferramentas de mercado que rodam nativamente é a sua arquitetura de **Sandbox**. Ao restringir a IA a uma lista de permissões (*allowlist*) de funções pré-definidas (ver Tabela de Comandos), mitigamos riscos de alucinação da IA que poderiam levar à perda de dados. O fluxo de validação para comandos críticos (escrita ou deleção), conforme ilustrado no fluxograma, cria um sistema *human-in-the-loop* essencial, onde a automação não se sobrepõe à segurança do sistema de arquivos.

- **Desempenho e Latência:** Uma limitação observada na discussão técnica é a latência. Enquanto uma chamada de sistema (*syscall*) tradicional ocorre na ordem de microssegundos, a interpretação da intenção via IA introduz um atraso perceptível de processamento. Isso torna o **shell.ia** ideal para acessibilidade e tarefas complexas de manipulação, mas menos eficiente para *power users* que necessitam de execução em tempo real ou scripts de alta performance.

- **Perspectiva Educacional e de SO:** A implementação dos comandos permitiu visualizar na prática a diferença entre operações que alteram o estado do processo (como `change_directory`, que altera o CWD do processo pai/sandbox) e operações que criam processos filhos ou threads. A necessidade de gerenciar o contexto da sessão reforçou a importância do gerenciamento de estado e memória em interfaces de linha de comando, validando os objetivos de aprendizado sobre a interação entre usuário e Kernel.

## Conclusão
  O projeto alcançou seu propósito principal ao oferecer um shell com IA que torna a interação com o terminal mais acessível e compreensível. A implementação mostrou que é possível interpretar comandos em linguagem natural, mapear ações para operações do sistema e executar essas operações dentro de um ambiente controlado, mantendo previsibilidade e segurança.

  Além do aspecto funcional, o trabalho serviu para integrar conceitos de sistemas operacionais com prática aplicada, explicitando como comandos, permissões e logs se articulam em um ambiente real. Embora o sistema ainda não substitua a complexidade de um terminal tradicional, ele cumpre bem a proposta de aproximar o usuário do ambiente de linha de comando de forma mais intuitiva. A organização clara entre interface, módulos internos e wrappers ajuda a entender como cada parte contribui para uma execução segura e controlada. 
  
  Em suma, o **Shell.IA** demonstrou ser uma solução viável para reduzir barreiras de uso do shell, ao mesmo tempo em que fornece uma base clara para quem deseja entender melhor o funcionamento do sistema operacional.

## Referências
IBIGIO. shell-ai. [S.l.], [s.d.]. Disponível em: https://github.com/ibigio/shell-ai. Acesso em: 23 nov. 2025.

LAMERS, Rick. shell-ai. [S.l.], [s.d.]. Disponível em: https://github.com/ricklamers/shell-ai. Acesso em: 23 nov. 2025.

MICROSOFT. Codex-CLI. [S.l.], [s.d.]. Disponível em: https://github.com/microsoft/Codex-CLI. Acesso em: 23 nov. 2025.

THER1D. shell_gpt. [S.l.], [s.d.]. Disponível em: https://github.com/TheR1D/shell_gpt. Acesso em: 23 nov. 2025.

THESECMASTER. Bring AI on Your Terminal: Learn How to Integrate Your Terminal with AI Using Shell-GPT. Medium, 2023. Disponível em: https://medium.com/thesecmaster/bring-ai-on-your-terminal-learn-how-to-integrate-your-terminal-with-ai-using-shell-gpt-daf5194a914a. Acesso em: 23 nov. 2025.
