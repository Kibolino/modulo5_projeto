# Módulo 5: interface do compilador µC (trilha D)

ECOI2219 Compiladores, UNIFEI Itabira ·

Uma interface web local para o compilador µC → MEPA dos Labs 1 a 3. Você digita um programa µC qualquer e vê, **na mesma tela**:

- os **tokens**;
- a **árvore sintática**;
- o **código MVP**;
- os **erros**, com linha e fase;
- a **tabela de símbolos** e os **tipos sintetizados**.

Duas telas a mais mostram a **tradução redução a redução**, com os desvios pendentes e os remendos do **backpatch**, e a **execução no MEPA 5.0 oficial**, instrução a instrução, com a pilha rotulada pelos nomes das variáveis.

Tudo o que aparece vem do compilador real: a interface **observa** o `lab3_gerador/lab3_gerador.py` sem alterá-lo. Os testes conferem, byte a byte, que a interface produz exatamente o que a linha de comando produz. Veja [`ARQUITETURA.md`](ARQUITETURA.md).

![Tela 1: um programa compilado, com tokens, árvore, código, erros, símbolos e tipos na mesma tela](docs/tela1_compilacao.png)

## Instalação e execução

**Requisitos:**

- Python **3.8 ou mais novo**: testado com 3.8, 3.10, 3.11, 3.12 e 3.13.
- Git.
- Um navegador.

**Não é preciso** `pip install`: o PLY 3.11 vai junto, em `vendor/`. O Java só é usado pela prova de conformidade, para comparar com o compilador de referência, e é opcional.

```bash
git clone https://github.com/Kibolino/modulo5_projeto.git
cd modulo5_projeto
git checkout lab5-projeto          # a versão entregue
```

Depois, um comando:

| Sistema                     | Comando                             |
| --------------------------- | ----------------------------------- |
| Linux, macOS                | `python3 lab5_projeto/interface.py` |
| Windows (PowerShell ou cmd) | `py lab5_projeto\interface.py`      |

O terminal mostra o commit em execução e o endereço. O navegador abre sozinho em **http://127.0.0.1:8000/**. Se não abrir, copie o endereço do terminal. `Ctrl+C` encerra.

```
Interface do compilador µC (Módulo 5, trilha D)
  commit:  abc1234 <assunto do commit>
  Python 3.12.3, PLY 3.11 (embutido)
  Abra no navegador: http://127.0.0.1:8000/
  Ctrl+C encerra.
```

**Conferir a instalação sem abrir o navegador:**

```bash
python3 lab5_projeto/interface.py --verificar
```

O comando compila e executa o `fib.uc` com a entrada 10, abre o servidor e termina com `INSTALAÇÃO OK`.

Outras opções: `--porta 8080`, `--sem-navegador` (só o servidor) e `--silencioso` (sem uma linha por compilação).

> O repositório é privado. Para instalar em outra máquina, a pessoa precisa de acesso de leitura (Settings → Collaborators). Outra saída é usar o ZIP da tag (GitHub → Code → Download ZIP), que funciona igual: só o rótulo do commit no topo da página aparece como "sem git".

## Como usar

### Tela 1: compilação (todas as fases)

O programa é compilado enquanto você digita (ou com `Ctrl+Enter`). Os painéis são:

| Painel                   | Fase      | O que mostra                                                                                                                                                                                                                                                                                   |
| ------------------------ | --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Programa µC**          | fonte     | Editor com cores vindas dos tokens do PLY (não de expressões regulares próprias). Um ✖ na margem marca a linha do erro                                                                                                                                                                         |
| **Tokens**               | léxica    | Tipo, lexema, valor, linha e coluna de cada token. Mostra os erros léxicos no ponto exato e onde o parser parou                                                                                                                                                                                |
| **Árvore sintática**     | sintática | Árvore das reduções LALR reais, com o tipo sintetizado em cada nó. Por padrão, as cadeias unitárias (`bool ⋯ factor`) ficam numa linha só e as listas recursivas (`decls`, `stmts`) aparecem achatadas; os dois controles desligam isso. Em erro, mostra a floresta parcial da pilha do parser |
| **Código MVP**           | geração   | As instruções exatamente como o CLI imprime, com a linha do fonte e a altura estática da pilha. Desvios remendados por backpatch têm o selo ⟲                                                                                                                                                  |
| **Erros e diagnósticos** | todas     | Mensagem idêntica à do CLI, fase, regra em que o erro foi detectado, trecho culpado, tokens que o parser aceitaria                                                                                                                                                                             |
| **Tabela de símbolos**   | semântica | Escopos aninhados, deslocamentos, larguras, usos, sombreamento e campos de registro                                                                                                                                                                                                            |
| **Tipos sintetizados**   | semântica | Cada síntese, em ordem: `(int, int) → bool`...                                                                                                                                                                                                                                                 |

**Clique em qualquer coisa:** num token, nó, instrução, símbolo ou tipo. O mesmo trecho é destacado em todos os painéis, por exemplo:

- o nó de um `while` acende as instruções que ele gerou;
- uma instrução acende a regra que a emitiu;
- um símbolo acende a declaração e todos os usos.

### Tela 2: tradução passo a passo e backpatch

![Tela 2: desvios pendentes e remendos](docs/tela2_traducao.png)

Percorra as reduções do parser com `←` e `→`. Por padrão, as reduções que não emitem código nem fazem remendo são puladas. Para cada passo, a tela mostra:

- o código em construção, com cada `DSVF ___` pendente;
- o rótulo que nasce;
- o `backpatch` que preenche a lista de pendências.

### Tela 3: execução no MEPA oficial

![Tela 3: execução passo a passo](docs/tela3_execucao.png)

Digite a entrada (valores para `read`) e clique em **Executar**. A execução usa as funções do `lab1_tds/mepa` oficial, instrução a instrução. Avance, recue ou anime:

- `→` avança um passo; `↓` vai até a próxima linha do fonte;
- `Home` e `End` vão ao início e ao fim; `Espaço` anima.

A pilha mostra os nomes das variáveis (`v[2]`, `data.dia`, `temporário`). A cada passo, a tela confere que a **altura real** da pilha é a **prevista pelo verificador estático** do compilador.

## Testes

```bash
python3 lab5_projeto/testes_interface.py            # ~15 s; termina com "TUDO OK"
python3 lab5_projeto/testes_interface.py --rapido   # ~8 s
python3 lab5_projeto/conformidade.py                # prova de conformidade (Sprint 1)
./lab5_projeto/gerar_saidas.sh                      # regera saidas/ e CONFORMIDADE.md
```

`testes_interface.py` abre o servidor numa porta livre e envia os programas à API, como a página faz. Nada é chamado por dentro. O que ele confere:

| Parte | O que prova                                                                                                                                                                        |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0     | `lab3_gerador.py` e o MEPA são os mesmos da entrega do Lab 3 (commit `ca01ddc`). A interface devolve ao módulo todas as funções que embrulha                                       |
| 1     | **Paridade da compilação:** 127 programas dos labs e das demonstrações, mais 150 aleatórios e 75 com erros injetados. Código e mensagens são **idênticos** aos da linha de comando |
| 2     | **Paridade da execução:** saída, mensagem de erro e nº de instruções idênticos aos do `mepa_pt.py`. A altura real da pilha é a prevista pelo verificador em todos os passos        |
| 3     | Invariantes: as folhas da árvore são os tokens; toda instrução tem um nó de origem; os deslocamentos batem com os `AMEM`; todo desvio pendente é remendado uma vez                 |
| 4     | Erros na **linha exata** e na fase certa: os 7 do corpus e 8 tipos de erro injetados                                                                                               |
| 5     | Programas aleatórios contra um **oráculo** em Python, independente do compilador                                                                                                   |
| 6     | Robustez: JSON inválido, corpo enorme, rota ou host errados, 300 blocos aninhados, Unicode, laço infinito, programa grande demais para o MEPA                                      |
| 7     | Repetibilidade e 72 requisições simultâneas                                                                                                                                        |

As saídas mais recentes estão em [`saidas/`](saidas/) e na [prova de conformidade](CONFORMIDADE.md).

## Problemas comuns

| Sintoma                                          | O que fazer                                                                                                               |
| ------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------- |
| `python3` não existe (Windows)                   | Use `py`. Se também não existir, instale o Python em python.org e marque "Add to PATH"                                    |
| `A interface precisa do Python 3.8 ou mais novo` | Atualize o Python, ou chame uma versão nova explicitamente, por exemplo `py -3.12 ...`                                    |
| O navegador não abriu                            | Abra à mão o endereço que o terminal mostra. Num servidor sem tela, a interface não tenta abrir                           |
| A porta 8000 está ocupada                        | Nada a fazer: a interface usa a próxima livre (8001, 8002...) e mostra o endereço. Para escolher, use `--porta 8080`      |
| `host não permitido` (HTTP 403)                  | Use `127.0.0.1` ou `localhost` no endereço. A interface só atende a este computador                                       |
| `conformidade.py` diz `JDK não encontrado`       | O lado da referência é pulado; para ele, instale um JDK 8+. Ou rode com `--sem-referencia`                                |
| O MEPA recusa programas com `float`              | O MEPA 5.0 só tem inteiros, e a interface mostra a mesma recusa do `mepa_pt.py`. A referência se comporta igual           |
| `Programa muito grande` ao executar              | É o limite padrão do MEPA oficial (500 instruções). A interface usa os mesmos limites para executar igual ao `mepa_pt.py` |

## Limitações conhecidas

- **Um usuário, local:** o servidor escuta só em `127.0.0.1`. O compilador guarda estado em variáveis de módulo, então um lock serializa as compilações.
- **Limites do MEPA:** iguais aos do `mepa_pt.py` padrão, de propósito. São 500 instruções de programa, 10000 passos e 500 posições de pilha.
- **Acoplamento:** o observador depende de nomes internos do `lab3_gerador.py` (`p_decl`, `emit_marked`, `CODE`...). Se algum mudar, a Parte 1 dos testes falha na hora.
- **Tela pequena:** abaixo de 1150 px de largura, os painéis ficam um embaixo do outro. A tela 1 foi pensada para 1920×1080.

## Arquivos

| Arquivo                                       | Papel                                                           |
| --------------------------------------------- | --------------------------------------------------------------- |
| `interface.py`                                | servidor HTTP (biblioteca padrão) e ponto de entrada            |
| `observador.py`                               | compila pelo compilador real e coleta os artefatos de cada fase |
| `mepa_passos.py`                              | execução instrução a instrução com o MEPA oficial               |
| `web/index.html`                              | a página inteira (HTML, CSS e JS), sem nada de fora             |
| `caminhos.py`                                 | `sys.path`: PLY embutido, Lab 3, MEPA                           |
| `testes_interface.py`, `gerador_programas.py` | testes automatizados e gerador de programas aleatórios          |
| `conformidade.py`, `CONFORMIDADE.md`          | prova de conformidade do Sprint 1                               |
| `exemplos/`                                   | programas de demonstração (`demo_*.uc`)                         |
| `vendor/ply/`                                 | PLY 3.11, licença BSD (`vendor/ply/LICENSE.txt`)                |

## Créditos

- **PLY 3.11**, de David M. Beazley (licença BSD), embutido sem modificações.
- **MEPA 5.0**, de Tomasz Kowaltowski (Unicamp), material da disciplina, usado sem modificações.
- **Compilador de referência `uc-full`**, material da disciplina; usado só para comparação.

## Uso de inteligência artificial

O projeto segue o **Nível 3 (Colaboração com IA)** da escala AIAS, conforme a Seção 7 do roteiro do Módulo 5 e a Seção 10 do adendo de vídeo. Um assistente de programação com IA, o **Claude Code (Anthropic)**, foi usado para:

- auxiliar na escrita e estruturação do código da interface (`observador.py`, `mepa_passos.py`, `interface.py`, `web/index.html`);
- apoiar a escrita dos testes automatizados e do gerador de programas;
- redigir documentação e rascunhos/apoio ao roteiro e legendas do vídeo.

**Como o resultado é verificado:**

- os testes automatizados comparam cada artefato com o compilador e o MEPA oficiais, byte a byte;
- os programas aleatórios são conferidos contra um oráculo independente;
- cada integrante da equipe revisou manualmente os trechos de código, testes e documentação gerados com apoio da IA — conferindo a integração com lab3_gerador.py e o MEPA, testando cenários de borda, ajustando mensagens, tabelas e explicações técnicas conforme a revisão interna e o feedback da revisão por pares, e garantindo que todos saibam explicar cada decisão de projeto.
