# Laboratório 2: análise semântica com PLY

ECOI2219 Compiladores, UNIFEI Itabira. `lab2_semantica.py` evolui o compilador do Lab 1 (`../lab1_tds/lab1_tds.py`). Antes de gerar código MEPA 5.0, ele agora **verifica** o programa e recusa, com linha e mensagem, o que não faz sentido. São recusados, por exemplo:

- `a + true`;
- `if (a)` com `a` do tipo `int`;
- `print(true)`;
- `break` fora de um laço.

## Como rodar

Requisitos: Python 3.10+ com PLY. Para comparar com a referência, também JDK 8+. A pasta usa o MEPA oficial e o `ref_uc.py` que estão em `../lab1_tds/`.

```bash
python3 lab2_semantica.py exemplos/arranjo_soma.uc > mvpOutput.txt     # compila
python3 ../lab1_tds/mepa/mepa_pt.py --progfile mvpOutput.txt --silent  # executa
python3 lab2_semantica.py --tipos exemplos/coercao_int_float.uc       # mostra a síntese de tipos

python3 bateria_erros.py                   # banco de testes (Seção 6.1)
python3 bateria_erros.py --sem-referencia  # sem Java
./gerar_saidas.sh                          # evidências do relato em saidas/
```

A opção `--tipos` imprime no stderr cada tipo sintetizado em `p[0]`. Exemplo:

```
[tipo] linha 6: + (int, float) -> float
```

## O que foi implementado (mapa para o roteiro)

| Roteiro                          | Onde está no código                                                                                                                                                                                                                                     |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **2. Sistema de tipos**          | Seção 2 do arquivo. `Type` (básicos são singletons `Char`, `Bool`, `Int`, `Float`); `Array`, `Pointer` e `Record` com `matches` estrutural; `is_numeric`; `max_type`, em que `float` absorve `int` e `char`                                             |
| **3. Tabela de símbolos**        | Seção 3. `Id(nome, tipo, deslocamento)` e `Env`, a lista ligada (`put` recusa redeclaração no mesmo escopo; `get` sobe pelos escopos). `block_open` cria o ambiente logo depois do `{`. `OFFSET` é global e só recomeça dentro de `record { ... }`      |
| **4. Síntese de tipos**          | Seção 4. `p[0]` carrega o tipo de `factor` até `bool`. `arith_check` cuida da coerção numérica; `cmp_check` cuida de `==`, `!=`, `<`, … e emite `CONV`; `&&`/`\|\|` exigem `Bool`; `!` exige `Bool`; `-` exige número; `factor : loc` consulta a tabela |
| **5. Comandos**                  | Seção 5. `if`/`while`/`do-while` exigem `Bool`; `print` exige número; `read(loc)` exige um l-value, e a exigência está na gramática; quatro formas de atribuição; `break` validado pela pilha `LOOP_EXITS`                                              |
| **6. Bateria de erros**          | `bateria_erros.py`                                                                                                                                                                                                                                      |
| **Desafio 6.1: `char` completo** | `t_CHARLIT` (com escapes `'\n'` `'\''` `'\\'`…) e `p_factor_char`: `'a'` é do tipo `Char` e vira `CRCT 97`; `c + 1` é `int` (`max_type(Char, Int)`). Explicação em `desafios/desafio_6_1_char.md`                                                       |
| **Desafio 6.4: auditoria da IA** | `arith_check` (número primeiro, depois `max_type`), `desafios/desafio_6_4_auditoria.md` e a demonstração `desafios/auditoria_expr_plus.py`                                                                                                              |

A gramática tem **0 conflitos LALR** e nenhuma declaração `precedence`.

## Banco de testes

`bateria_erros.py` vai além do script da Seção 6.1. A saída completa fica em `saidas/bateria.txt`, e as saídas dos 7 casos, uma por compilador, em `saidas/erros/`.

| Parte | O que verifica                                                                                                                                                                      | Resultado            |
| ----- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------- |
| 1     | os 7 programas de `uc-full/examples/errors` são rejeitados com a mensagem esperada; mostra a saída do nosso compilador e da referência, caso a caso                                 | **7/7**              |
| 2     | os 13 programas válidos de `uc-full/examples` continuam compilando, e o MEPA dá o mesmo resultado que o código da referência                                                        | **13/13**            |
| 3     | 51 casos próprios em `exemplos/`, entre eles os dos Desafios 6.1 e 6.4: cada um declara o que espera (`// espera:`, `// saida:`, `// contem:`, `// rastro:`)                        | **51/51**            |
| 4     | Desafio 6.4: `+ - * /` nos 16 pares de tipos básicos (64 verificações: o resultado é `max_type`, ou erro), com a coluna da regra da IA para o `+`, mais os 7 programas da auditoria | **71/71**            |
| —     | repetibilidade: a bateria roda duas vezes                                                                                                                                           | resultados idênticos |

As mensagens são comparadas sem acento: "nao declarada" casa com "não declarada".

Os casos próprios cobrem os "Sua vez" e os "Você conseguiu?" do roteiro, entre eles:

- o `a` interno no endereço 4 (`escopo_offsets`);
- `a + 1.5` resultando em `float` (`coercao_int_float`);
- `char c; int x; c = x;` aceito (`char_recebe_int`);
- `&&` com `int` (`erro_and_int`) e `if (a)` com `int` (`erro_if_int`);
- `{ int a; a = true; }` rejeitado e `{ float x; int y; x = y; }` aceito;
- `'a'` gerando `CRCT 97` e `c + 1` resultando em `int` (`char_literal`, `char_aritmetica`);
- os literais mal formados `''`, `'ab'` e `'\q'`;
- as somas que a regra da IA aceitava: `bool + bool`, `c + true`, `2.5 + true` e `p + p`.

Eles cobrem também cada erro de arranjo, registro e ponteiro.

## Decisões

1. **Tabela: lista ligada de `Env`, como na referência.**
   - _Alternativa:_ uma tabela única com uma pilha de declarações por nome, que é a que o Lab 1 usava.
   - _Por que o `Env`:_ deixa explícito o encadeamento da Seção 3.2 e dá ao registro um ambiente próprio para os campos de graça.
   - _Busca de campo:_ olha só a tabela do registro (`Record.field`). Na referência, `env.get` sobe pelos escopos e acha variáveis comuns como se fossem campos (veja Divergências).
2. **`matches` para tipos compostos, identidade para básicos.** Os básicos são objetos únicos, então `is` basta. Cada declaração `int[3]` cria um objeto `Array` novo, então dois `int[3]` só são reconhecidos como o mesmo tipo por estrutura. Registros são comparados por identidade, como em `Record.java`: cada `record { ... }` é um tipo novo.
3. **Escrita indireta com `ARVM`, sem o slot temporário da referência.** A referência guarda o endereço num `temp` e grava com `ARMI`, mas esse `temp` precisa de um endereço próprio:
   - se ele entrasse na sequência global de `OFFSET`, o `a` interno da Seção 3.2 iria para o endereço 8;
   - na referência ele não entra, e por isso cai no mesmo endereço de uma variável de bloco interno.

   `ARVM k`, a instrução de armazenamento múltiplo que o MEPA 5.0 tem para arranjos, grava os valores do topo no endereço logo abaixo deles. Com ela, os deslocamentos ficam exatamente os do roteiro. Com `CRVM`/`ARVM` de largura total, `a = b` entre arranjos compatíveis copia o arranjo inteiro (`copia_arranjo`, que imprime `7 9`); a referência copia só a primeira posição.

4. **Comparar arranjos ou registros é recusado.** `CMIG` compara uma posição de memória só. A referência também recusa, mas por identidade e com a mensagem "tipos [] e [] são incompatíveis".
5. **Atribuição nas quatro formas com a mesma regra.** Número com número (com coerção) ou `matches`. A referência não confere o tipo na atribuição a campo de registro e, para arranjos, exige o mesmo tipo exato.
6. **`print` e `read` exigem número.** O MEPA só escreve e lê inteiros. A referência só recusa `bool` no `print` e não confere nada no `read`.
7. **`CONV` é emitido como no roteiro (Seção 4.4), mas não existe no MEPA 5.0.** Um programa que compara um `float` compila, e o MEPA o recusa (`comparacao_float_conv`). Isso é uma limitação do alvo, documentada.
8. **Símbolo inicial explícito (`start = 'program'`).** Sem ele, o PLY usa a regra de menor número de linha. Isso veio à tona no Desafio 6.4, ao plugar a regra da IA, vinda de outro arquivo, no nosso parser.

## Divergências em relação à referência

Todas vêm de `saidas/bateria.txt`.

| Caso                                                    | Nosso                                            | Referência                                                           |
| ------------------------------------------------------- | ------------------------------------------------ | -------------------------------------------------------------------- |
| `type_mismatch.uc`                                      | linha 3 (a do `=`)                               | linha 4 (a do token depois do `;`)                                   |
| `redeclared_var.uc` e afins                             | com número de linha                              | sem número de linha                                                  |
| `erro_campo_inexistente` (`r.z` com `z` variável comum) | "campo z não encontrado no registro"             | **aceita**: `env.get` acha a variável `z`                            |
| `erro_nao_ponteiro` (`#x` com `x` int)                  | "a variável x não é um ponteiro"                 | **quebra**: `ClassCastException` do Java, sem linha                  |
| `erro_read_expressao` (`read(1 + 2)`)                   | erro de sintaxe, como prevê a Seção 5.2          | "variável não declarada", que confunde                               |
| `erro_print_ponteiro`, `erro_read_bool`                 | recusa                                           | aceita                                                               |
| `erro_compara_arranjo`                                  | "tipos [3]int e [3]int não podem ser comparados" | "tipos [] e [] são incompatíveis"                                    |
| escrita indireta (`a[i] = e`, `r.c = e`, `#p = e`)      | `ARVM 1`                                         | `ARMZ temp` + `ARMI temp`                                            |
| memória de bloco                                        | sem `temp` e sem `DMEM` (desenho do Lab 1)       | `AMEM 4 ; temp` e `DMEM` em cada bloco                               |
| literal `'a'` (Desafio 6.1)                             | `char`, `CRCT 97`                                | `erro de sintaxe: token inesperado '` (`Lexer.java` não tem o token) |

No MEPA, os 13 programas válidos produzem a mesma saída nos dois compiladores.

## Limitações conhecidas

- **`float`:** compila, mas o MEPA 5.0 não executa `CRCT 3.14` nem `CONV`, porque só trabalha com inteiros.
- **`AMEM` pulado:** continua valendo a limitação documentada no Lab 1. Uma declaração dentro de um bloco que um `if` pula não executa o seu `AMEM`.
- **Fora do escopo do laboratório:**
  - acesso a campo dentro de elemento de arranjo (`v[i].x`) e registros aninhados (`r.a.b`), que a referência também não aceita;
  - listas de declaração `int a, b, c;` (Desafio 6.3).

## Declaração de Uso de IA (Política AIAS)

A inteligência artificial foi utilizada apenas nos níveis permitidos pela Seção 9 do roteiro:

- **Tipos, tabela e síntese (Nível 2 — Auxiliar):** consulta livre para `max`, coerção e escopo.
- **Booleanos e comandos (Nível 1 — Sem IA):** implementação realizada integralmente pela equipe, sem consulta a IA.
- **Bateria de erros (Nível 1 — Sem IA):** diagnóstico realizado integralmente pela equipe, sem uso de IA.
- **Desafio 6.4 (Nível 4 — Auditor):** auditoria realizada pela equipe sobre o trecho de código gerado por IA (`desafios/desafio_6_4_auditoria.md` e `desafios/auditoria_expr_plus.py`).
