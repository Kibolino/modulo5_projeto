# Desafio 6.1: `char` completo

O tipo `char` já existia no sistema de tipos (`Char`, 1 byte, numérico), mas não havia como escrever um caractere no programa. Agora `'a'` é um literal do tipo `char`.

As evidências vêm de `python3 bateria_erros.py` (Parte 3) e de `saidas/tipos.txt`.

## 1. O token `CHARLIT`

Fica em `lab2_semantica.py`, seção 1:

```python
CHAR_ESCAPES = {'n': '\n', 't': '\t', 'r': '\r', '0': '\0', "'": "'", '\\': '\\'}

def t_CHARLIT(t):
    r"'(\\.|[^'\\\n])'"
    ...
    t.value = ord(text)        # o valor do token é o CÓDIGO do caractere
    return t

def t_CHARLIT_ERROR(t):
    r"'"                       # só casa se t_CHARLIT falhou
    lex_error(t.lexer.lineno, "literal de caractere mal formado")
```

A expressão regular aceita:

- um caractere qualquer entre apóstrofos, exceto o próprio apóstrofo, a barra invertida e a quebra de linha;
- ou uma sequência de escape: `'\n'` `'\t'` `'\r'` `'\0'` `'\''` `'\\'`.

O erro léxico vem de uma regra separada, que só entra em ação quando o apóstrofo não forma um literal válido:

| Programa | Mensagem |
|---|---|
| `''` (vazio) | `literal de caractere mal formado` |
| `'ab'` (dois caracteres) | `literal de caractere mal formado` |
| `'a` (sem fechamento) | `literal de caractere mal formado` |
| `'\q'` (escape inexistente) | `sequência de escape inválida '\q'` |

## 2. `factor : CHARLIT` devolve `Char`

```python
def p_factor_char(p):
    """factor : CHARLIT"""
    emit(f"CRCT {p[1]}\t; {chr(p[1])!r}")    # 'a' -> CRCT 97
    p[0] = Char
```

O MEPA só guarda inteiros, então o caractere vira o seu código.

- `exemplos/char_literal.uc` (`c = 'a'; print(c);`) gera `CRCT 97` e imprime `97`.
- `exemplos/char_escape.uc` imprime `10 39 92 9 0`, que são os códigos de `'\n'`, `'\''`, `'\\'`, `'\t'` e `'\0'`.

## 3. `c + 1` resulta em `int`

`char` é numérico, então a soma passa por `max_type`. Rastro de `exemplos/char_aritmetica.uc`, obtido com `--tipos`:

```
[tipo] linha 8: literal 'a'    -> char
[tipo] linha 9: literal 1      -> int
[tipo] linha 9: +              (char, int) -> int      max_type(Char, Int) = Int
[tipo] linha 10: literal 'b'   -> char
[tipo] linha 10: +             (char, char) -> char    max_type(Char, Char) = Char
```

Com `c = 'a'`:

- `c + 1` imprime `98`;
- `c + 'b'` imprime `195`.

Em `exemplos/char_float.uc`, `c + 1.5` resulta em `float`. As comparações também são numéricas: `'m' >= 'a' && 'm' <= 'z'` é verdadeiro (`exemplos/char_comparacao.uc` imprime `1 2`).

## 4. `char c; int x; c = x;` × `int x; bool b; x = b;` na referência

| Programa | Nosso | Referência |
|---|---|---|
| `char c; int x; c = x;` (`char_recebe_int.uc`) | aceito | aceito |
| `int x; bool b; x = b;` (`erro_int_recebe_bool.uc`) | `tipos int e bool são incompatíveis` | `tipos int e bool são incompatíveis` |

**Por que a diferença?** A atribuição é aceita em dois casos (`Parser.assign` / `assign_compatible`):

1. os dois lados são **numéricos**, e então há coerção implícita;
2. ou os tipos são **compatíveis** (`matches`).

`char` é numérico (`Type.isNumeric` inclui `Char`), então `c = x` cai no caso 1 e é aceito, mesmo que um `int` não caiba em 1 byte. O MEPA não trunca; a "perda" só existiria numa máquina real. `bool` não é numérico, e `Int.matches(Bool)` é falso porque são objetos diferentes, então `x = b` não cai em nenhum dos dois casos.

Esta é a Armadilha da Seção 2.2: no µC, `char` é um número pequeno, não uma categoria à parte. O que é recusado é a mistura com `bool`.

## Diferença com a referência

`Lexer.java` não reconhece o literal. Para ela, `'` é um símbolo solto, e todo programa com `'a'` dá `erro de sintaxe: token inesperado '`. Os 5 programas válidos com literal de caractere da Parte 3 da bateria compilam só no nosso compilador.
