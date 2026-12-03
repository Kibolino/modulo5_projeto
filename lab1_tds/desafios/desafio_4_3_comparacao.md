# Desafio 4.3: comparação estruturada com a referência

Programa escolhido: `uc-full/examples/bool_expr.uc`.

```c
{
  int a;
  int b;
  a = 1;
  b = 2;
  if (a < b) {
    print(a);
  }
}
```

Para reproduzir (a partir de `lab1_tds/`):

```bash
python3 lab1_tds.py ../uc-full/examples/bool_expr.uc     # nosso
python3 ref_uc.py   ../uc-full/examples/bool_expr.uc     # referência
python3 comparar.py ../uc-full/examples/bool_expr.uc     # comparação + MEPA
```

## Tabela de correspondência

As linhas citadas do `Parser.java` são as de `uc-full/src/parser/Parser.java`. As linhas aparecem na ordem em que o programa as usa.

| Produção | Regra no `Parser.java` | Regra `p_*` e instruções |
|---|---|---|
| `program : block` | `program()` (l. 345): `INPP`, `block()`, `PARA`, `FIM` | `p_program`; o driver `compile_source` emite `INPP` antes do parse e `PARA`, `FIM` depois |
| `block : '{' decls stmts '}'` | `block()` (l. 399): `new Env(top)`, `decls()`, `AMEM 4 ; temp (ponteiro)`, `stmts()`, `DMEM n` | `p_block`: ao reduzir, remove de `SYMBOLS` os nomes do bloco; nenhuma instrução |
| `decls : decls decl`, `decl : type ID ';'`, `type : INT` | laço `while` em `decls()` (l. 429) + `type()` (l. 468) | `p_type` e `p_decl` sintetizam (tipo, nome); `p_decls_list` registra e emite `AMEM 4 ; a address: 0`, depois `AMEM 4 ; b address: 4` |
| `simple_stmt : ID ASSIGN bool ';'` | `stmt()`, `default:` (l. 659) → `assign()` (l. 765) | `p_stmt_assign`: `ARMZ 0,0 ; a`, `ARMZ 0,4 ; b` |
| `factor : NUM` | `factor()`, `case Tag.NUM` (l. 1109) | `p_factor_num`: `CRCT 1`, `CRCT 2` |
| `open_stmt : if_head stmt`, `if_head : IF '(' bool ')'` | `stmt()`, `case Tag.IF` (l. 591): `bool()`, `DSVF L1` (l. 600), `stmt()`, `L1:` (l. 611) | `p_if_head`: `DSVF L1` (empilha em `IF_PENDING`); `p_stmt_if`: `L1:` (desempilha) |
| `rel : expr LT expr` | `rel()`, `case '<'` (l. 906, 912) | `p_rel_op`: `CMME ; <` |
| `factor : ID` | `factor()`, `case Tag.ID` (l. 1135) | `p_factor_id`: `CRVL 0,0 ; a`, `CRVL 0,4 ; b` |
| `simple_stmt : block` | `stmt()`, `case '{'` (l. 562) → `block()`: `AMEM 4 ; temp`, `DMEM 4` | `p_stmt_block`; nenhuma instrução |
| `simple_stmt : PRINT '(' bool ')' ';'` | `stmt()`, `case Tag.PRINT` (l. 613) | `p_stmt_print`: `IMPR` |
| `bool : join`, `join : equality`, `equality : rel`, `rel : expr`, `expr : term`, `term : unary`, `unary : factor` | cadeia de chamadas `bool()` → `join()` → … → `factor()` (l. 818–1062), com cada laço `while` rodando zero vezes | `p_bool_join` … `p_unary_factor`: só repassam o tipo (`p[0] = p[1]`); nenhuma instrução |
| `stmt : matched_stmt \| open_stmt`, `matched_stmt : simple_stmt` | sem equivalente: `stmt()` decide pelo `lookahead`, e o `if` mais interno consome o `else` | `p_stmt`, `p_matched_simple`; nenhuma instrução (existem só para resolver o *else* pendente sem conflito) |

## Código gerado

Nosso compilador:

```
    INPP
    AMEM 4	; a address: 0
    AMEM 4	; b address: 4
    CRCT 1
    ARMZ 0,0	; a
    CRCT 2
    ARMZ 0,4	; b
    CRVL 0,0	; a
    CRVL 0,4	; b
    CMME	; <
    DSVF L1
    CRVL 0,0	; a
    IMPR
L1: PARA
FIM
```

Referência:

```
    INPP
    AMEM 4	; a address: 0
    AMEM 4	; b address: 4
    AMEM 4	; temp (ponteiro)
    CRCT 1
    ARMZ 0,0	; a
    CRCT 2
    ARMZ 0,4	; b
    CRVL 0,0	; a
    CRVL 0,4	; b
    CMME	; <
    DSVF L1
    AMEM 4	; temp (ponteiro)
    CRVL 0,0	; a
    IMPR
    DMEM 4
L1:
    DMEM 12
    PARA
    FIM
```

Ignorando os comentários e as linhas `temp (ponteiro)`, como manda a Seção 11.2, sobram três diferenças:

- os dois `DMEM` da referência;
- o rótulo `L1`, que na referência fica numa linha própria e marca o `DMEM 12`;
- o `L1` do nosso, que vai para o `PARA`.

No MEPA oficial, os dois imprimem `1`. O nosso executa 14 instruções e a referência 18.

## O que a tabela mostra

1. **Mesma sequência, ordem de trabalho oposta.**
   - A referência é descida recursiva (de cima para baixo): `stmt()` chama `bool()`, imprime o `DSVF` e só então chama `stmt()` para o corpo. A instrução sai na ordem em que o método é executado.
   - O nosso é LR (de baixo para cima): cada instrução sai quando a produção reduz.
   - Mesmo assim, as duas sequências são iguais. Nas expressões, as duas emitem os operandos antes do operador: `rel()` chama `expr()` duas vezes antes de imprimir `CMME`, e `p_rel_op` só roda depois das duas reduções de `expr`. As duas usam pós-ordem.
2. **O `DSVF` é o ponto em que as duas abordagens diferem.**
   - Na referência, ele é só mais uma linha no meio do `case Tag.IF`.
   - No PLY, é preciso a regra auxiliar `if_head` e a pilha `IF_PENDING`, porque não existe ação no meio de uma produção.
   - As variáveis locais `l1` e `l2` do método `stmt()` correspondem às entradas de `IF_PENDING`. Na referência, a pilha de chamadas do Java guarda esses valores. No nosso, quem os guarda é a pilha explícita.
3. **Recursão à esquerda versus laço.** `expr : expr PLUS term` (recursiva à esquerda) corresponde ao `while` dentro de `expr()`. A descida recursiva não aceita recursão à esquerda, mas o LR aceita, e com ela a associatividade à esquerda sai direto da gramática.
4. **Atributos.**
   - O tipo de cada expressão é sintetizado. Na referência ele é devolvido em `ExprResult.type`; no nosso, em `p[0]`.
   - A tabela de símbolos por bloco é `Env` com `previous` na referência. No nosso, é `SYMBOLS` com uma pilha por nome, e os nomes do bloco são sintetizados por `decls`.
