# Desafio 5.2: o `while` com e sem chaves

```c
{ int s; int n; read(s); read(n);
  while (s <= n) s = s + 3 * s; print(s); }
```

Os arquivos estão em `exemplos/desafio_5_2.uc` (sem chaves) e `exemplos/desafio_5_2_chaves.uc` (com chaves no corpo). Os dois fazem parte dos testes de integração (Parte 2).

## 1. Previsão para `s = 1` e `n = 100`

O corpo faz `s = s + 3 * s`, ou seja, `s = 4 * s`. O laço repete enquanto `s <= 100`:

| volta | `s` antes | teste `s <= 100` | `s` depois |
|---|---|---|---|
| 1 | 1 | sim | 4 |
| 2 | 4 | sim | 16 |
| 3 | 16 | sim | 64 |
| 4 | 64 | sim | 256 |
| — | 256 | **não** | — |

**Previsão: `256`.** Confirmado no MEPA (`echo "1 100" | mepa_pt.py ...` imprime `256`), nas duas versões e nos dois compiladores.

## 2. Por que não aparece `AMEM 4 ; temp (ponteiro)` dentro do laço

Na referência, a linha `AMEM 4 ; temp (ponteiro)` é emitida por `Parser.block()`, uma vez para **cada bloco** `{ ... }`, logo depois das declarações dele. O `DMEM` correspondente sai no fim do bloco.

O corpo de `while (s <= n) s = s + 3 * s;` é **um comando só**, não um bloco. Não há `{`, então não há slot temporário dentro do laço. O único `temp` do programa é o do bloco externo, antes do laço.

## 3. Com chaves, ele aparece

```c
while (s <= n) { s = s + 3 * s; }
```

Agora o corpo é um bloco, e a referência emite o par `AMEM`/`DMEM` **dentro** do laço:

```
L1: CRVL 0,0 ; s                 L1: CRVL 0,0 ; s
    CRVL 0,4 ; n                     CRVL 0,4 ; n
    CMEG                             CMEG
    DSVF L2                          DSVF L2
    CRVL 0,0 ; s                     AMEM 4 ; temp (ponteiro)   <- a cada volta
    CRCT 3                           CRVL 0,0 ; s
    ...                              ...
    ARMZ 0,0 ; s                     ARMZ 0,0 ; s
    DSVS L1                          DMEM 4                     <- a cada volta
L2: ...                              DSVS L1
                                 L2:
    referência, sem chaves           referência, com chaves
```

O par está balanceado: a pilha não cresce, mas cada volta executa **2 instruções a mais**. Para `s = 1, n = 100`, a referência executa 60 instruções sem chaves e **68** com chaves (4 voltas × 2).

## E no nosso compilador

`lab3_gerador.py` gera **o mesmo código com e sem chaves**: 59 instruções executadas nas duas versões. Há dois motivos:

1. **Não há slot temporário em lugar nenhum.** Desde o Lab 2, a escrita indireta (`a[i] = e`, `r.c = e`, `#p = e`) usa `ARVM 1`, que grava no endereço que já está na pilha. O `temp` não é necessário, e por isso não desloca os endereços das variáveis (Seção 3.2 do Lab 2).
2. **Um bloco só emite `AMEM`/`DMEM` se reservar memória.** `{ s = s + 3 * s; }` não declara nada, então `env.usage = 0` e o `block_close` não emite `DMEM` (Seção 2.3 do roteiro: `if ctx['env'].usage > 0`).

Quando o bloco do laço **declara** uma variável, o par aparece também no nosso compilador, a cada volta. É o caso de `exemplos/bloco_no_laco.uc`: 300 voltas com `{ int t; ... }`, e a pilha não cresce.
