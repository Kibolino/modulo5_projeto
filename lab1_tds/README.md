# Laboratório 1: tradução dirigida por sintaxe com PLY

ECOI2219 Compiladores, UNIFEI Itabira. `lab1_tds.py` é um compilador µC → MEPA 5.0 escrito com PLY. Ele gera o código em passagem única: cada instrução é emitida pela ação semântica da produção que a gera, no momento em que essa produção reduz.

Usamos o material fornecido pela disciplina:

- a linguagem, a checagem de tipos e as mensagens de erro seguem o **compilador de referência** `../uc-full`;
- todo programa é executado no **interpretador MEPA 5.0 oficial**, em `mepa/mepa_pt.py`.

## Estrutura

```
uc-full/                 compilador µC de referência (Java), fornecido pela disciplina
lab1_tds/
  lab1_tds.py            nosso compilador (Passos 1 a 5 e Desafios 4.1 e 4.2)
  desafios/              Desafios 4.3 (tabela de correspondência) e 4.4 (auditoria)
  mepa/                  interpretador MEPA 5.0 oficial, fornecido pela disciplina
  exemplos/              programas de teste, um grupo por passo
  ref_uc.py              roda a referência pela linha de comando (sem abrir a IDE)
  comparar.py            compara nosso x referência e executa os dois no MEPA
  ferramentas/RefCompile.java   driver usado pelo ref_uc.py
  gerar_saidas.sh        gera todas as evidências em saidas/
  saidas/                terminal.txt, comparacao.txt, nosso/, referencia/
```

## Como rodar

Requisitos: Python 3.10+, PLY (`pip install ply`) e JDK 8+ (para a referência). Testado com Python 3.13, PLY 3.11 e OpenJDK 21.

```bash
python3 lab1_tds.py exemplos/passo5_while.uc > mvpOutput.txt     # compila
python3 mepa/mepa_pt.py --progfile mvpOutput.txt --silent         # executa no MEPA
python3 lab1_tds.py --tokens exemplos/passo1_tokens.uc           # só o léxico (Passo 1)
python3 lab1_tds.py --debug exemplos/passo5_while.uc             # grava parser.out (estados LALR)

python3 ref_uc.py exemplos/passo5_while.uc         # saída da referência, como a IDE mostra
python3 ref_uc.py --mepa exemplos/passo5_while.uc  # idem, já no formato do MEPA
python3 comparar.py exemplos/passo5_break.uc       # nosso x referência + execução

./gerar_saidas.sh                                  # gera tudo em saidas/
```

O código vai para o stdout. Erros vão para o stderr. Quando há erro, nada é impresso no stdout e o código de saída é 1.

Na primeira execução, o `ref_uc.py` compila o uc-full (`make`) e o driver. Para abrir a IDE da referência, use `cd ../uc-full && make run`.

### O que o MEPA 5.0 oficial exige

Lido em `mepa/mepa_defs.py` e `mepa/mepa_interp.py`:

- **`FIM` na última linha.** Sem ele, o MEPA acusa "Fim inesperado do arquivo de programa".
- **Rótulo na mesma linha da instrução** (`L1: CRVL 0,4`). Um rótulo sozinho na linha é recusado. Nosso compilador já emite nesse formato.
- **Só constantes inteiras.** `CRCT 1.5` dá "Argumento inválido".
- **`DIVI` arredonda para baixo:** `-7 / 2 = -4`.
- **Ler uma variável nunca atribuída dá erro:** "Valor inválido encontrado...".
- **O `mepa_pt.py` sempre sai com código 0, mesmo em erro.** Por isso o `comparar.py` detecta erros pelas mensagens no stderr.

## Estado

| Passo       | Conteúdo                                                                                                                                                                                                  | Situação                                                                                   |
| ----------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| 1           | léxico com as palavras reservadas da referência; operadores com maximal munch; reais `3.14`, `1.`, `3.14e-2`, `2E+3`; comentários `//` e `/* */`; erros "comentário não fechado" e "expoente sem dígitos" | pronto                                                                                     |
| 2           | expressões em níveis, sem `precedence`; o tipo de cada expressão é sintetizado em `p[0]` e checado como em `Parser.java`                                                                                  | pronto                                                                                     |
| 3           | `SYMBOLS` global com escopo por bloco (sombreamento permitido); `OFFSET` global; `AMEM`, `ARMZ`, `CRVL`, `print`, blocos, comando vazio `;`; tipos `int` `float` `char` `bool`                            | pronto                                                                                     |
| 4           | `if` e `if-else`: `if_head` + `else_mark` + pilha `IF_PENDING`; condição precisa ser `bool`                                                                                                               | pronto                                                                                     |
| 5           | `while` e `break`: `while_start` + `while_head` + pilhas `WHILE_PENDING` e `LOOP_EXITS`                                                                                                                   | pronto                                                                                     |
| Desafio 4.1 | `do S while (B);`: `do_head` + pilha `DO_PENDING`; o `break` funciona via `LOOP_EXITS`                                                                                                                    | pronto (seção 6.1 de `lab1_tds.py`)                                                        |
| Desafio 4.2 | `read(x);` com `LEIT` e `ARMZ`; blocos aninhados com escopo próprio                                                                                                                                       | pronto: `exemplos/fib.uc` com entrada 10 imprime `10` e `55`                               |
| Desafio 4.3 | tabela de correspondência produção ↔ `Parser.java` ↔ `p_*` para `uc-full/examples/bool_expr.uc`                                                                                                           | `desafios/desafio_4_3_comparacao.md`                                                       |
| Desafio 4.4 | auditoria do `while` gerado por IA: os dois erros, por que parece plausível e a versão correta                                                                                                            | `desafios/desafio_4_4_auditoria.md`; demonstração executável em `desafios/auditoria_ia.py` |

A gramática tem **0 conflitos LALR** e o PLY não emite nenhum aviso. O `else` pendente é resolvido pela gramática, com a divisão em `matched_stmt`/`open_stmt` (seção 4.4 de `lab1_tds.py`).

Arranjos, registros e ponteiros ficam de fora, porque não fazem parte deste laboratório.

## Comparação com a referência

O resultado completo está em `saidas/comparacao.txt`. Ele foi gerado com `comparar.py` sobre os 30 exemplos da pasta `exemplos/` e os 20 do `uc-full/examples/`. Um programa que usa `read` declara a sua entrada numa linha `// entrada: 10`, e o `comparar.py` a usa nas duas execuções.

A comparação segue a Seção 11.2:

- os comentários são ignorados;
- a linha `AMEM 4 ; temp (ponteiro)` é ignorada;
- os rótulos são renumerados.

O que ela mostrou:

| Situação                                                  | Programas                                                                                                                             |
| --------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| Código idêntico exceto pelo `DMEM`, e mesma saída no MEPA | todos os programas válidos do escopo do laboratório, exceto os 5 abaixo (inclui `fib`, os `do-while` e o `do_while.uc` da referência) |
| Saída diferente: `break`                                  | `passo5_break`, `passo5_break_aninhado`, `desafio41_do_while_break`                                                                   |
| Saída diferente: limitação de memória de um dos dois      | `limitacao_nosso_amem_if`, `limitacao_ref_blocos`                                                                                     |
| Os dois rejeitam, com a mesma mensagem                    | todos os exemplos de erro (`exemplos/*erro*`, `uc-full/examples/errors/`)                                                             |
| Os dois dão erro no MEPA (`CRCT` real)                    | `real_eof`, `real_expr`, `real_expo_comentarios`                                                                                      |
| Só a referência compila (fora do escopo)                  | `array_1d`, `array_2d`, `pointer_basic`, `record_basic`, `record_two_fields`                                                          |

### Divergências e explicação

1. **`DMEM` e `temp (ponteiro)`.** Para cada bloco, `Parser.block()` emite `AMEM 4 ; temp (ponteiro)`, um espaço usado só por ponteiros e arranjos, e `DMEM n` no fim. O roteiro não pede nenhum dos dois, e o `OFFSET` global não volta atrás. Se o nosso emitisse `DMEM` sem o `temp`, já em `{ int a; { int b; } { int c; ... } }` a variável `c` ficaria acima do topo da pilha. Por isso o nosso não emite `DMEM`. Isso explica o "só DMEM" e a contagem menor de instruções executadas.
2. **`break`.** `Parser.java` valida o `break` mas não gera o desvio. Em `passo5_break.uc`, a referência imprime `1 2 3 4 5 6`, e o nosso imprime `1 2 3`, que é o correto. Isso confirma a Armadilha da Seção 10.2. Em `desafio41_do_while_break.uc`, com `do { ... break; } while (true);`, a referência nunca para: imprime 666 números até o MEPA cortar em "Número máximo de instruções executadas excedido (10000)". O nosso imprime `1 2 3 40`.
3. **Duas limitações de memória, uma em cada compilador.** As duas vêm de combinar `OFFSET` global com `AMEM` executado em tempo de execução:
   - **Nosso:** em `limitacao_nosso_amem_if.uc`, um `if (false) { int b; }` pula o `AMEM` de `b`. A variável declarada depois fica acima do topo da pilha e é sobrescrita: o nosso imprime **14**, o certo é 10. A referência acerta porque o `temp` de cada bloco deixa folga.
   - **Referência:** em `limitacao_ref_blocos.uc`, quatro blocos irmãos fazem a variável do último cair acima do topo, porque o `DMEM` devolve a memória mas o offset continua crescendo. A referência imprime **2**, o certo é 6, e o nosso acerta.
   - Corrigir de vez exigiria reservar a memória toda no início (um `AMEM` total, com _backpatch_), mudando o formato que o roteiro pede.
4. **Formato dos rótulos.** A referência escreve `L1:` numa linha própria. O `awk` da Seção 11.1 junta o rótulo à instrução seguinte, mas **descarta um rótulo quando dois aparecem seguidos**, como no fim de ifs aninhados. Em `passo4_if_aninhado.uc`, o MEPA acusa "rótulo indefinido" (veja `saidas/terminal.txt`). O `ref_uc.py --mepa` faz a conversão inserindo um `NADA`. O nosso já emite no formato do MEPA.
5. **Numeração dos rótulos.** O nosso `if_head` cria L1 e L2 mesmo sem `else`, e a referência só cria L2 ao ver o `else`. A semântica é a mesma (Seção 11.2).
6. **Linha das mensagens de erro.**
   - Na atribuição com tipo incompatível, a referência informa a linha do token seguinte ao `;` (linha 4 em `type_mismatch.uc`), e o nosso informa a linha do `=` (linha 3).
   - Na redeclaração, a referência não informa a linha, e o nosso informa.
7. **`float`.** Os dois emitem `CRCT 3.14`, que o MEPA não aceita. A referência também emite `CONV` em comparações com `float`, e `CONV` não é instrução do MEPA. O nosso não emite `CONV`.
8. **`record`** não é palavra reservada no nosso compilador, porque registros estão fora do laboratório.

## Resultados no MEPA oficial

| Exemplo                                                        | Imprime                           | O que comprova                                                             |
| -------------------------------------------------------------- | --------------------------------- | -------------------------------------------------------------------------- |
| `passo2_precedencia`                                           | `7 9`                             | `MULT` antes de `SOMA` em `a + b * 3`; o contrário com parênteses          |
| `passo2_expressoes`                                            | `5 10 -2 -12`                     | `10 - 3 - 2 = 5`: associatividade à esquerda; menos unário                 |
| `passo3_decl`                                                  | nada                              | `AMEM 4` e `AMEM 8`                                                        |
| `passo3_atribuicao`                                            | `3`                               | `a = 1 + 2`                                                                |
| `passo3_blocos`                                                | `3 1`                             | deslocamentos 0, 4 e 8: o offset não reinicia por bloco                    |
| `passo3_escopo`                                                | `2 1`                             | o `a` interno sombreia o externo, que volta a valer depois do bloco        |
| `passo4_if_else_pos` / `_neg`                                  | `1` / `2`                         | os dois ramos do if-else                                                   |
| `passo4_if_aninhado`                                           | `1 3`                             | `if (a) if (b) ...` com rótulos próprios                                   |
| `passo4_dangling_else`                                         | `2 5`                             | o `else` fica com o `if` mais próximo                                      |
| `passo4_bool`                                                  | `1 1 0`                           | `&&`, `\|\|`, `!`, `!=` e variável `bool`                                  |
| `passo5_while`                                                 | `1 2 3 4 5`                       | `while (k <= 5)`                                                           |
| `passo5_break`                                                 | `1 2 3`                           | o `break` interrompe o laço                                                |
| `passo5_break_aninhado`                                        | `11 21 22 31 32 33 0`             | o `break` sai só do laço mais interno                                      |
| `passo5_else_if`                                               | `-1 0 1`                          | cadeia de `else if` dentro de laço                                         |
| `desafio41_do_while`                                           | `10 3`                            | o corpo do `do-while` executa ao menos uma vez, mesmo com a condição falsa |
| `desafio41_do_while_break`                                     | `1 2 3 40`                        | `break` dentro de `do-while`                                               |
| `fib` (entrada `10`)                                           | `10 55`                           | critério do Desafio 4.2: `read` e blocos aninhados                         |
| erros (`passo*_erro_*`, `passo5_break_fora`, `erro_sintatico`) | `linha N: ...`, código de saída 1 | as mesmas mensagens da referência                                          |

## Uso de IA (para as declarações AIAS individuais)

A inteligência artificial foi utilizada apenas nos níveis permitidos pela Seção 14 do roteiro:

- **Passos 1 a 3 (Nível 2 — Auxiliar):** consulta livre para mensagens de erro e recursos do PLY.
- **Passos 4 e 5 (Nível 1 — Sem IA):** núcleo conceitual resolvido integralmente pela equipe, sem uso de IA.
- **Desafio 4.4 (Nível 4 — Auditor):** auditoria realizada pela equipe sobre o trecho de código gerado por IA (`desafios/desafio_4_4_auditoria.md` e `desafios/auditoria_ia.py`).

As pastas `mepa/` e `../uc-full/` são material da disciplina e não foram alteradas. Do uc-full ficaram de fora só arquivos gerados: javadoc, `bin/` e caches.
