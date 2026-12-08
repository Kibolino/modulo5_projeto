# Laboratório 3: geração de código (MVP) com backpatch

ECOI2219 Compiladores, UNIFEI Itabira. `lab3_gerador.py` é o compilador µC → MEPA 5.0 dos Labs 1 e 2, agora com a síntese de desvios feita por **backpatch**. Os desvios para frente são emitidos sem destino, anotados em listas de pendências e remendados quando o rótulo de destino passa a existir, numa única passagem sobre o programa.

## Como rodar

Requisitos: Python 3.10+ com PLY. Para comparar com a referência, também JDK 8+. A pasta usa o MEPA oficial e as ferramentas de `../lab1_tds/`.

```bash
python3 lab3_gerador.py fib.uc > mvpOutput.txt                     # já no formato do MEPA
echo 10 | python3 ../lab1_tds/mepa/mepa_pt.py --progfile mvpOutput.txt --silent   # 10 e 55

python3 lab3_gerador.py --remendos fib.uc   # cada pendência, rótulo e remendo (stderr)
python3 lab3_gerador.py --pilha fib.uc      # resultado do verificador de pilha (stderr)
python3 lab3_gerador.py --rotulos prog.uc   # if/if-else com a pilha de rótulos do Lab 1 (Desafio 5.1)
python3 lab3_gerador.py --tipos prog.uc     # síntese de tipos (Lab 2)

python3 testes_integracao.py                # testes automatizados (abaixo)
python3 comparar_referencia.py exemplos/*.uc   # nosso x referência, com execução no MEPA
./gerar_saidas.sh                           # todas as evidências do relato em saidas/
```

O código sai no formato do MEPA 5.0: rótulo e instrução na mesma linha (`L1: CRVL 0,4`) e `FIM` no fim. Não há passo de conversão com `awk` (Seção 5.1).

## O que foi implementado (mapa para o roteiro)

| Roteiro                        | Onde está em `lab3_gerador.py`                                                                                                                                                         |
| ------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **1.3 Forma do programa**      | `INPP`, um `AMEM` por variável, comandos, `DMEM` do bloco, `PARA`, `FIM`. O rótulo é adiado e prefixado à próxima instrução (`emit_here`)                                              |
| **2.1 Regra de ouro**          | Cada expressão deixa um valor na pilha (regras do Lab 2). Além disso, **o verificador estático da seção 7 confere o balanceamento em todo programa gerado**                            |
| **2.3 Blocos e deslocamentos** | `block_open` / `block_close`: `AMEM` na declaração, `DMEM` ao fechar o bloco; `OFFSET` global (só recomeça dentro de `record`)                                                         |
| **3.2 O motor de backpatch**   | `CODE` com instruções estruturadas `{'label','op','arg','comment'}`; `emit_marked` (devolve `len(CODE) - 1`), `make_list`, `merge`, `patch` (protegido), `backpatch`; `render` estrito |
| **3.3 while**                  | `while_start` posiciona o início (`begin`); `while_head` emite o `DSVF` pendente em `exits`; o fim emite `DSVS begin` e faz `backpatch(exits, L2)`                                     |
| **4.1 / 4.2 if, if-else**      | `IFS` com `falses` (os `DSVF`) e `exits` (o `DSVS` do fim do then)                                                                                                                     |
| **4.3 do-while**               | Corpo primeiro; `DSVF L2` e `DSVS begin` com destinos já conhecidos; backpatch só dos `break`                                                                                          |
| **4.4 break**                  | Valida o contexto por `WHILES`; emite um `DSVS` pendente e o acrescenta a `WHILES[-1]['exits']`, então vários `break` vão todos para a saída                                           |
| **6. Fibonacci**               | `fib.uc` (o do roteiro): `1 1`, `10 55` e `20 6765` no MEPA                                                                                                                            |
| **Desafios 5.1, 5.2, 5.3**     | `desafios/` (abaixo)                                                                                                                                                                   |

A gramática tem **0 conflitos LALR**. O `else` pendente é resolvido por `matched_stmt`/`open_stmt`, como nos labs anteriores.

## O `while`: onde cada desvio é emitido e quando é remendado

```
  regra           código emitido                          pendências (WHILES[-1])
  ------------    ------------------------------------    -------------------------------
  while_start     L1: <1ª instrução de B>                  begin = L1        (já existe)
                      <código de B>
  while_head          DSVF ___      <- emit_marked         exits = [i]       (pendente)
                      <código de S>
  break (se houver)   DMEM k        <- se saiu de blocos
                      DSVS ___      <- emit_marked         exits = [i, j]    (pendente)
  fim do while        DSVS L1       <- destino conhecido:  (para trás: sem backpatch)
                  L2: ...           <- L2 criado agora     backpatch(exits, L2): remenda
                                                           o DSVF e todos os break
```

O mesmo, registrado pelo compilador em `fib.uc` (`--remendos`, em `saidas/fib.txt`):

```
[remendo] rótulo L1 posicionado na instrução 14      <- while_start: início do teste
[remendo] instrução 17: DSVF ___   (pendente)        <- while_head: destino desconhecido
[remendo] rótulo L2 posicionado na instrução 31      <- fim do while: saída
[remendo] instrução 17: DSVF L2   (remendada)        <- backpatch(exits, L2)
```

Em `exemplos/dois_breaks.uc`, a lista `exits` recebe **três** pendências: o `DSVF` da condição e os dois `break`. As três são remendadas para `L4` no mesmo `backpatch`:

```
[remendo] instrução 8: DSVF ___   (pendente)
[remendo] instrução 17: DSVS ___   (pendente)       <- 1º break
[remendo] instrução 22: DSVS ___   (pendente)       <- 2º break
[remendo] rótulo L4 posicionado na instrução 26
[remendo] instrução 8: DSVF L4   (remendada)
[remendo] instrução 17: DSVS L4   (remendada)
[remendo] instrução 22: DSVS L4   (remendada)
```

A tabela de depuração do MEPA (`--debug`) para essas execuções está em `saidas/depuracao.txt`. Ela mostra cada instrução com `i` e `s`, e o `s` volta a `-1` no `PARA`.

**Sua vez (3.3): por que o `DSVF` precisa de backpatch, e o `DSVS` para o início do laço não?** Quando o `DSVF` é emitido, o corpo ainda não foi traduzido, então a posição de saída não existe. Quando o `DSVS` de volta é emitido, o rótulo de início já foi posicionado.

## Testes automatizados

`testes_integracao.py` executa tudo no MEPA oficial, duas vezes, para conferir a repetibilidade. A saída completa está em `saidas/testes.txt`.

| Parte | O que verifica                                                                                                                                                                                                           | Resultado                                                                               |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------- |
| 1     | **Fibonacci** (Seção 6): `fib.uc` com as entradas 1, 10 e 20, mais a referência e o código comparado                                                                                                                     | **3/3**: `1 1`, `10 55`, `20 6765`; código idêntico ao da referência a menos dos `DMEM` |
| 2     | **Controle de fluxo** (`exemplos/`): `if`, `if-else`, `else if`, `while`, `do-while`, dois `break`, `break` aninhado, blocos e memória, Desafio 5.2. Cada arquivo declara as execuções (`// execucao: entrada -> saída`) | **18/18** (24 execuções)                                                                |
| 3     | **Regressão:** os 51 casos do Lab 2 (as mesmas diretivas) e os 30 do Lab 1 (a mesma execução do `lab1_tds.py`, salvo uma correção esperada)                                                                              | **81/81**                                                                               |
| 4     | **uc-full:** os 7 erros com a mensagem esperada; os 13 válidos executam igual à referência                                                                                                                               | **20/20**                                                                               |
| 5     | **Desafios:** 5.1 (as duas técnicas geram as mesmas instruções em todos os programas aceitos) e 5.3 (o `emit_marked` com `len(CODE)` é recusado; os dois `break` vão para a saída)                                       | **3/3**                                                                                 |

Todo programa aceito passa pelo verificador de pilha. Um programa desbalanceado não compila.

## Decisões

1. **Backpatch em vez de rótulos alocados antes.** O rótulo só nasce quando a sua posição existe. O estado de cada construção é uma lista de **índices** de instruções pendentes, que pode ser conferida. A comparação completa entre as técnicas está em `desafios/desafio_5_1.md`. Para o MEPA, que resolve nomes de rótulo ao carregar, as duas técnicas geram o mesmo código.
2. **Listas de pendências.**
   - `IFS[-1]` guarda `falses` (os `DSVF` da condição) e `exits` (o `DSVS` que pula o `else`).
   - `WHILES[-1]` guarda `begin` (o rótulo do início, conhecido), `exits` (o `DSVF` e todos os `break`) e `height` (a altura da pilha na entrada, usada pelo `break`).
   - `while` e `do-while` usam a mesma pilha, então o `break` não precisa saber o tipo do laço.
3. **`CODE` estruturado.** Cada instrução é um dicionário, e o texto só é montado no fim, em `render`. Isso permite remendar e também verificar o código antes de entregá-lo.
4. **`patch` protegido** (Desafio 5.3). Só remenda **desvios**, e recusa sobrescrever um destino já preenchido com outro rótulo. Além disso, `render` recusa qualquer desvio que tenha ficado sem destino. Um erro do gerador vira erro de compilação, e não lixo silencioso no MEPA.
5. **Verificador estático da pilha** (seção 7). Calcula a altura da pilha na entrada de cada instrução, seguindo os desvios, e exige três coisas:
   - mesma altura em todo caminho que chega a um rótulo;
   - altura nunca negativa;
   - `PARA` com a pilha vazia.

   Ele pegou três dos quatro bugs de `desafios/armadilhas.py` na compilação. O quarto, a ordem do roteiro no `if-else`, é um erro de semântica: a pilha fica balanceada, mas o desvio vai para o lugar errado.

6. **`DMEM` com `OFFSET` global: o `AMEM` de folga.** Com `AMEM`/`DMEM` sempre em pares, a altura da pilha é conhecida durante a compilação (`HEIGHT`). Mas o `OFFSET` global não volta atrás quando um bloco fecha. Depois de `{ int b; }`, a próxima variável receberia um endereço **acima** do topo da pilha, onde a avaliação de expressões a sobrescreveria; é o que acontece na referência com blocos irmãos. Ao abrir um bloco com `OFFSET > HEIGHT`, um `AMEM` de folga alinha a pilha, e cada variável fica exatamente em `[HEIGHT, HEIGHT + largura)` (`p_decl` confere isso).
7. **`break` devolve a memória dos blocos que abandona.** O `DSVS` do `break` pula os `DMEM` dos blocos abertos dentro do laço. Antes dele, `DMEM (HEIGHT − altura na entrada do laço)` devolve essa memória. Sem isso, `exemplos/break_em_bloco.uc` (300 voltas) estoura a pilha do MEPA.
8. **Sem slot `temp (ponteiro)`** (decisão do Lab 2). A escrita indireta usa `ARVM`, que grava no endereço já empilhado. Por isso nenhum bloco emite `AMEM 4 ; temp` (Desafio 5.2).

## Divergências

### Em relação à referência

A comparação está em `saidas/comparacao.txt`.

| Situação                                  | Nosso                                                      | Referência                                                                                          |
| ----------------------------------------- | ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| maioria dos programas (`fib.uc` incluído) | —                                                          | código idêntico a menos do valor dos `DMEM`: os da referência incluem os 4 do `temp` de cada bloco  |
| `temp (ponteiro)`                         | nunca                                                      | `AMEM 4` + `DMEM 4` em cada bloco, até dentro de laços (Desafio 5.2: 68 × 59 instruções executadas) |
| `break`                                   | `DSVS` remendado para a saída (e `DMEM` se sair de blocos) | não gera desvio; `dois_breaks.uc` roda até o limite de 10000 instruções                             |
| blocos irmãos (`blocos_irmaos.uc`)        | `AMEM` de folga → imprime `6`                              | a variável fica acima do topo → imprime `2`                                                         |
| `a[i] = e`, `r.c = e`, `#p = e`           | `ARVM 1`                                                   | `ARMZ temp` + `ARMI temp`                                                                           |
| rótulos                                   | na mesma linha da instrução                                | em linha própria (precisa da conversão da Seção 5.1)                                                |

### Em relação ao roteiro

- **`p_if_else_head` (Seção 4.2).** O roteiro faz `emit_here(l1)` **antes** de `emit_marked("DSVS")`. Como o rótulo é prefixado à próxima instrução, `L1` cai no próprio `DSVS`: a condição falsa salta para o `DSVS`, que salta para o fim, e **o `else` nunca executa**. Em `desafios/armadilhas.py`, `if (a > 0) print(1); else print(2);` com `a = -5` não imprime nada. Aqui o `DSVS` vem primeiro.
- **`AMEM` de folga e `DMEM` no `break`** (decisões 6 e 7): acréscimos ao desenho do roteiro, necessários para o `DMEM` conviver com o `OFFSET` global.
- **Sem `AMEM 4 ; temp`** na forma do programa (Seção 1.3): decisão 8.

## Dificuldades e bugs encontrados

Todos têm demonstração executável em `desafios/armadilhas.py` (saída em `saidas/armadilhas.txt`):

| Bug                                               | Efeito no MEPA                                                                     | Como foi localizado                                                 |
| ------------------------------------------------- | ---------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| `OFFSET = 0` no `block_open` (Sua vez, Seção 2.3) | imprime **`2 2`** em vez de `2 1`                                                  | a conferência `OFFSET == HEIGHT` em `p_decl` o recusa na compilação |
| `DSVS` no lugar do `DSVF` (Armadilha, Seção 5.3)  | `if (x == 0) x = 1;` imprime **`0`**                                               | o verificador de pilha: o `DSVS` não desempilha a condição          |
| ordem do `if_else_head` do roteiro                | o `else` nunca executa                                                             | teste do `if-else` com as duas entradas (`exemplos/if_else.uc`)     |
| `break` sem `DMEM`                                | 300 voltas estouram a pilha: "Tipo de argumento inválido ou algum limite excedido" | o verificador de pilha: `L1` alcançado com alturas 8 e 12           |
| `emit_marked` com `len(CODE)` (Desafio 5.3)       | três desvios sem destino, três instruções corrompidas, dois `break` redirecionados | o `patch` protegido: "não é desvio"                                 |

## Limitações

- **`float`.** Programas com `float` compilam, mas não executam: o MEPA 5.0 não tem constantes reais nem `CONV`. Isso vale também para a referência.
- **Desperdício da folga.** A folga cresce com o total de variáveis declaradas em blocos irmãos já fechados, porque o `OFFSET` global não reaproveita endereços. A memória é desperdiçada, mas nunca invadida. A pilha do MEPA tem 500 posições por padrão.

## Desafios

| Desafio                              | Arquivos                                                                                                                                                                  |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **5.1** Backpatch × pilha de rótulos | `--rotulos` em `lab3_gerador.py`; `desafios/desafio_5_1.py` (código lado a lado) e `desafio_5_1.md` (tabela e conclusão)                                                  |
| **5.2** `while` com e sem chaves     | `exemplos/desafio_5_2*.uc`; `desafios/desafio_5_2.md` (previsão `256`, explicação do `temp` da referência)                                                                |
| **5.3** Auditoria do gerador de IA   | `desafios/auditoria_backpatch.py` e `desafio_5_3_auditoria.md`: o índice errado, o remendo sobrescrito, a correção provada com dois `break`, e por que o bug é silencioso |

## Declaração de Uso de IA (Política AIAS)

A inteligência artificial foi utilizada apenas nos níveis permitidos pela Seção 9 do roteiro:

- **Infraestrutura e expressões (Nível 2 — Auxiliar):** consulta sobre formato das instruções e mensagens do MEPA.
- **Backpatch e controle (Nível 1 — Sem IA):** núcleo conceitual implementado integralmente pela equipe, sem consulta a IA.
- **Fibonacci e depuração (Nível 1 — Sem IA):** teste integrador resolvido e validado pela equipe, sem uso de IA.
- **Desafio 5.3 (Nível 4 — Auditor):** auditoria realizada pela equipe sobre o trecho de código gerado por IA (`desafios/auditoria_backpatch.py` e `desafios/desafio_5_3_auditoria.md`).
