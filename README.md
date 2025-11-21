[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/0_gqoDb-)
[![Open in Visual Studio Code](https://classroom.github.com/assets/open-in-vscode-2e0aaae1b6195c2367325f4f02e2d04e9abb55f0b24a779b69b11b9e10269abc.svg)](https://classroom.github.com/online_ide?assignment_repo_id=21071217&assignment_repo_type=AssignmentRepo)
# shell.ia

202301434 - Emmanuel Fernandes Castro <br>
202301444 - Gabriel Soares Vieira <br>
202301467 - Luiz Guilherme Dias Catulio <br>
202301473 - Matheus Guilherme de Oliveira Moreno <br>
202301476 - Monik Alves da Costa <br>

## Presentations
1. [Introdução](https://www.canva.com/design/DAG2jAl5vCY/4cS_l3-x-40Vt-YlIEJh9g/edit) <br>
2. [Implementação](https://www.canva.com/design/DAG4iYxzBd4/Ii-Q-bStM-yq6PnrWy48og/view?utm_content=DAG4iYxzBd4&utm_campaign=designshare&utm_medium=link2&utm_source=uniquelinks&utlId=hea6cff1a8b) <br>
3. Link to your presentation (google slides, canva, etc.) <br>

## Abstract
O **shell.ia** é um shell com IA integrada que oferece um ambiente sandbox para manipular a API do sistema operacional de forma fácil e segura. Seu diferencial é permitir que o usuário descreva operações de um shell em linguagem natural, sem a necessidade de dominar a sintaxe de um shell tradicional.

O sistema usa modelos de processamento de linguagem natural para interpretar prompts e mapear ações para chamadas à API do SO, com validações semânticas e conversão para comandos executáveis. A execução ocorre em um sandbox isolado com políticas de segurança, controle de permissões e logs para auditoria.

Esperamos que os usuários possam realizar tarefas comuns (listar arquivos, buscar conteúdo, mover ou copiar itens, executar scripts, etc) de modo mais intuitivo, reduzindo erros de sintaxe, acelerando fluxos de trabalho e diminuindo as barreiras de uso do shell. Esperamos também que o shell tenha operações previsíveis, seguras e auditáveis, impedindo a execução de código perigoso e inseguro (como "rm -rf /")), fornecendo respostas contextualizadas da IA.

O **shell.ia** torna a interação com terminais mais acessível e natural, expandindo possibilidades de automação sem comprometer a segurança, democratizando o uso do shell e permitindo que pessoas leigas possam aprender mais sobre o funcionamento do sistema operacional.

## Introduction
- **Motivation:** A motivação do projeto Shell-IA é tornar a interação com o terminal mais acessível, intuitiva e eficiente. Muitos usuários encontram dificuldades em lembrar e utilizar corretamente os comandos e suas sintaxes no shell tradicional. Com a integração de inteligência artificial, o Shell-IA busca eliminar essa barreira, permitindo que o usuário se comunique em linguagem natural, sem precisar conhecer comandos específicos. Dessa forma, o terminal se torna uma ferramenta mais amigável e inclusiva, capaz de interpretar intenções e executar ações de forma inteligente, unindo a praticidade da linguagem humana ao poder dos sistemas de linha de comando.
- **Literature review:** Abaixo, temos algumas referências encontradas na literatura:
  - https://github.com/BuilderIO/ai-shell
  - https://github.com/microsoft/Codex-CLI
  - https://github.com/ricklamers/shell-ai
  - https://github.com/TheR1D/shell_gpt
  - https://medium.com/thesecmaster/bring-ai-on-your-terminal-learn-how-to-integrate-your-terminal-with-ai-using-shell-gpt-daf5194a914a#d3c3
- **Project goal(s):** Ao realizar este projeto, queremos consolidar nosso entendimento sobre os fundamentos de sistemas operacionais — como processos, threads, gerenciamento de memória, sistemas de arquivos e chamadas de sistema — enquanto aplicamos tais conceitos ao ambiente shell, explorando como o sistema operacional interpreta, agenda, executa e gerencia comandos; além disso, queremos aprimorar nossas habilidades práticas em interagir com o kernel e o usuário (por meio de chamadas ao sistema, abstracções de shell, permissões de acesso) e desenvolver a capacidade de diagnosticar e otimizar execuções, garantindo que o shell-IA se integre de modo seguro e eficiente ao ambiente de sistema.

## Methods
- **Dataset:** Describe your data or experiments to run. Were those collected or taken from literature? Running an EDA (Exploratory Data Analysis) also helps to describe data.
- **Models:** Algorithms, software stack, infrastructure (real/simulated), ...
- Measures: How will you check if the project goal(s) was/were achieved? (qualitative, quantitative)
- Flowchart: A diagram of the project phases (a picture!)

## Results
- Plots
- Tables
- Multimedia (video, images, audio)

## Discussion
Against the literature used in the Introduction Section!

## Conclusion
To what extent was/were the goal(s) achieved?

## References
Accepted standards: ABNT, IEEE
