# Desafio 6.4: auditoria de código gerado por IA

A regra auditada é a que um modelo de linguagem propôs na Seção 7.4 do roteiro:

```python
def p_expr_plus(p):
    """expr : expr PLUS term"""
    a, b = p[1], p[3]
    if a == b: p[0] = a                              # (A)
    elif a is Float or b is Float: p[0] = Float      # (B)
    else: p[0] = Int                                 # (C)
    emit("SOMA")
```

Evidência executável (a partir de `lab2_semantica/`):

```bash
python3 desafios/auditoria_expr_plus.py   # tabela dos 16 pares + programas no MEPA
python3 bateria_erros.py                  # Parte 4: as 64 verificações e a auditoria
```

O script executa a regra **sem alterações** de duas formas:

1. chamada direto em cada par de tipos básicos;
2. plugada dentro do nosso compilador, onde só a regra do `+` é trocada.

Os programas compilados com ela rodam no MEPA 5.0 oficial.

## A tabela: o que cada regra sintetiza para `a + b`

| `a + b` | `max_type` (referência) | regra da IA | nosso compilador |
|---|---|---|---|
| char + char | char | char | char |
| char + int / int + char | int | int | int |
| char + float / float + char | float | float | float |
| int + int | int | int | int |
| int + float / float + int | float | float | float |
| float + float | float | float | float |
| **bool + bool** | erro | **bool** | erro |
| **int + bool / bool + int** | erro | **int** | erro |
| **char + bool / bool + char** | erro | **int** | erro |
| **float + bool / bool + float** | erro | **float** | erro |

Nos 9 pares numéricos, a regra da IA dá o mesmo resultado que `max_type`. Nos 7 pares com `bool`, ela **aceita** e inventa um tipo. Ela **nunca recusa nada**, porque não tem nenhum caminho que chame `error`.

## 1. O que a checagem (A) faz de diferente de `max`? Que tipo ela trata errado?

`max` (`Type.max`) pergunta **primeiro** se os dois tipos são numéricos e devolve `null` se não forem. (A) pula essa pergunta: basta os dois lados serem o **mesmo tipo**, qualquer que seja.

O tipo tratado errado é o **`bool`**. `bool + bool` passa por (A) e sintetiza `bool`, quando deveria ser erro. O mesmo vale para tipos compostos: com `p` ponteiro, `p + p` compara o objeto consigo mesmo, passa por (A) e sintetiza um ponteiro (programa 5 da auditoria).

Para os numéricos iguais (`char + char`, `int + int`, `float + float`), (A) dá o mesmo que `max` **por coincidência**. Para `char + char`, por exemplo, `max` também devolve `Char`.

## 2. O que está faltando?

Falta a verificação `is_numeric(a) and is_numeric(b)` e o `error` correspondente. Sem ela, dois tipos de programa que deveriam ser rejeitados passam a ser aceitos:

1. **soma de dois booleanos**, que cai em (A): `bool + bool → bool`, e com isso `if (a + b)` passa;
2. **soma de booleano com número**, que cai em (B) ou (C): `1 + true → int`, `2.5 + true → float`, `c + true → int`.

(C) também é um "senão" otimista: tudo o que não é igual nem tem `float` vira `int`. Isso inclui `bool` e, na prática, qualquer tipo que ainda não tenha sido pensado.

## 3. Versão correta

É a nossa `arith_check`, usada por `+`, `-`, `*` e `/` em `lab2_semantica.py`:

```python
def arith_check(p, instr):
    a, b = p[1], p[3]
    if not (is_numeric(a) and is_numeric(b)):          # 1º: os dois são números?
        error(p.lineno(2), f"erro semântico: tipos {a} e {b} são incompatíveis")
    emit(instr)
    return max_type(a, b)                              # 2º: qual é o mais abrangente?

def p_expr_op(p):
    """expr : expr PLUS term
            | expr MINUS term"""
    p[0] = arith_check(p, "SOMA" if p[2] == '+' else "SUBT")
```

O que muda em relação à regra da IA:

1. **A ordem das perguntas é a de `Type.max`.** Primeiro "os dois são números?", e só então "qual é o mais abrangente?". A igualdade de tipos deixa de ser critério de aceitação.
2. **Não existe "senão é Int".** `max_type` só devolve um tipo para pares numéricos.
3. **Há um caminho de erro**, com linha e a mensagem da referência.

A Parte 4 da bateria confere os **4 operadores nos 16 pares**, 64 verificações ao todo: o resultado é `max_type`, ou erro quando um lado não é numérico. Resultado: **64/64**.

## 4. A prova com programas

Saída de `python3 desafios/auditoria_expr_plus.py`. "Regra da IA" é o nosso compilador com só a regra do `+` trocada.

### Aceito indevidamente

```c
{ int x;
  x = 1 + true;
  print(x); }
```

- **Regra da IA:** aceita, e o MEPA imprime `2`.
- **Nosso:** `linha 2: erro semântico: tipos int e bool são incompatíveis`.

O mesmo acontece com `if (a + b) print(1);` sendo `a` e `b` do tipo `bool`. A regra da IA aceita, porque `a + b` vira `bool`, e o MEPA imprime `1`, pois `true + true = 2` é "verdadeiro". Também passam `f = 2.5 + true` (por (B)) e `p = p + p` (por (A)).

### Rejeitado indevidamente

A tabela acima mostra que, com tipos básicos *singletons*, a regra da IA concorda com `max_type` em todos os pares numéricos e não tem caminho de erro. Assim, **nenhum programa válido é recusado por causa dela**: um programa válido só soma números, e para números o tipo sintetizado é o certo.

O que aparece no lugar é a **rejeição pelo motivo errado**. O erro de tipo passa pela soma e estoura mais adiante, num ponto que estava certo:

```c
{ int x; bool a;
  a = true;
  x = a
      + a; }
```

- **Regra da IA:** `linha 3: erro semântico: tipos int e bool são incompatíveis`. A culpa cai na atribuição (linha 3), como se `a + a` fosse um `bool` legítimo.
- **Nosso:** `linha 4: erro semântico: tipos bool e bool são incompatíveis`. O erro é apontado na soma (linha 4), que é onde ele está.

Para o programador, a mensagem da IA manda corrigir a declaração de `x`, mas o problema é somar booleanos. Para o relato: um programa *válido* recusado só aconteceria numa implementação em que os tipos básicos não fossem *singletons*. Nesse caso `a is Float` falharia para um `Float` recriado, e `1.5 + 2.5` cairia em (C) como `int`. Isso mostra que (B) depende de um detalhe de implementação que o trecho da IA não declara.

### Caso-limite com `char`

```c
{ char c; int x;
  c = 'a';
  x = c + true;
  print(x); }
```

- **Regra da IA:** aceita, e o MEPA imprime `98`. `char + bool` não é igual nem tem `float`, então cai em (C) e vira `int`.
- **Nosso:** `linha 3: erro semântico: tipos char e bool são incompatíveis`.

O contraponto: `c + c` vira `char` nas duas regras. Na da IA, isso acontece porque (A) acerta por coincidência; os dois compiladores aceitam e imprimem `194`. E `c + 1` vira `int` nas duas. O `char` é justamente o tipo em que a regra da IA "parece" funcionar, porque os testes óbvios (`c + 1`, `c + c`) passam. A falha só aparece na mistura com `bool`.

## Por que o código parece plausível

- **Ele acerta os casos que um teste rápido verificaria:** `1 + 2` dá `int`, `1 + 2.5` dá `float`, `c + c` dá `char`. Os 9 pares numéricos estão todos certos.
- **A estrutura lembra uma definição de coerção:** "se iguais, mantém; se tem `float`, `float`; senão, `int`". A leitura é natural, mas é a resposta para "qual o tipo do resultado?" sem antes perguntar "a operação é permitida?".
- **Nada falha ao compilar o compilador.** Os programas válidos continuam válidos, e o defeito só aparece com um programa **errado** que deveria ter sido recusado. É o tipo de teste que, segundo a Seção 6 ("o que ele recusa"), mais se esquece de escrever.

## Achado colateral

Para plugar a regra da IA no nosso compilador, foi preciso criar o parser a partir de um módulo montado com as nossas regras mais a dela. Isso revelou que `lab2_semantica.py` não declarava `start = 'program'`. O PLY estava usando a regra de menor número de linha, e `p_program` era a primeira só por acaso. Com uma regra vinda de outro arquivo, `expr` virava o símbolo inicial e todo programa dava erro de sintaxe no `{`. A declaração foi adicionada.
