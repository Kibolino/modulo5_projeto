# Referência Educacional do Compilador μC

Esta pasta contém a documentação JavaDoc gerada automaticamente a partir dos
fontes. O HTML pode ser aberto em qualquer navegador:

```bash
# Gerar a documentação
make docs

# Abrir no navegador
xdg-open docs/apidocs/index.html      # Linux
open docs/apidocs/index.html          # macOS
start docs/apidocs/index.html         # Windows
```

## Como usar como material de estudo

1. **Visão geral**: comece por `overview-summary.html` para ver todos os
   pacotes (`lexer`, `parser`, `parser.ast`, `symbols`, `gui`, `test`).
2. **Análise léxica**: pacote `lexer` — veja `Lexer`, `Token`, `Word`, `Tag`,
   `TokenInfo`.
3. **Análise sintática/semântica e geração de código**: pacote `parser` —
   veja `Parser`, principalmente os métodos `program`, `block`, `decls`,
   `stmts`, `expr`, `term`, `unary`, `factor`.
4. **Árvore Sintática Abstrata (AST)**: pacote `parser.ast` — hierarquia
   completa de nós (`ProgramNode`, `BlockNode`, `DeclNode`, `IfNode`,
   `WhileNode`, `DoWhileNode`, `AssignNode`, `BinaryOpNode`, `UnaryOpNode`,
   `LiteralNode`, `IdNode`, etc.).
5. **Tabela de símbolos e tipos**: pacote `symbols` — `Env`, `Type`,
   `Array`, `Pointer`, `Record`, `Id`.
6. **IDE e Visualização Gráfica**: pacote `gui` — `Editor` (janela e abas),
   `TokenTablePanel` (tabela de tokens interativa), `ASTPanel` (canvas
   gráfico com zoom/pan), `ASTLayout` (algoritmo hierárquico top-down),
   `ASTNodeRenderer` (estilização e cores) e `SVGExporter` (gerador vetorial
   SVG padrão).
7. **Testes**: pacote `test` — `TestCompiler` é o harness de regressão com
   validação de AST e SVG.

## Visualização das fases na IDE

Ao compilar (F9), o painel lateral exibe 6 abas sincronizadas com o editor:

- **Código MVP** — o código gerado para a Máquina Virtual à Pilha.
- **Tokens (Tabela)** — tabela gráfica e interativa com índice, linha, coluna,
  categoria colorida, lexema, valor e tag (clique destaca a linha no editor).
- **Tokens (Texto)** — sequência textual bruta dos tokens no formato
  `linha: lexema (TAG)`.
- **Análise Sintática** — as produções da gramática aplicadas pelo parser
  ASD-R, na ordem de derivação.
- **Árvore Sintática (AST)** — visualização gráfica interativa top-down com
  caixas temáticas, zoom livre, arrasto, inspeção de tipos e botão para
  **Exportar SVG** vetorial de alta qualidade.
- **Erros** — mensagens em português, clicáveis, com navegação imediata.

## Organização do código

| Pacote  | Responsabilidade didática |
|---------|----------------------------|
| `lexer`  | Análise léxica: tokens, autômato finito, rastreamento de coluna, `TokenInfo` |
| `parser` | ASD-R preditivo, análise semântica simples, geração MVP, construtor de AST |
| `parser.ast` | Hierarquia de nós da Árvore Sintática Abstrata (AST) |
| `symbols`| Tabela de símbolos em pilha e construtores de tipo |
| `gui`    | IDE com editor, tabela de tokens, renderizador gráfico de AST e exportador SVG |
| `test`   | Verificação automatizada dos exemplos μC com validação de AST e SVG |

## Comandos MVP gerados

O parser gera instruções da Máquina Virtual à Pilha (MVP) no **formato do
interpretador MEPA 5.0** (`mepa_pt.py`):

- Instruções de memória com **dois operandos `m,n`** (nível léxico e
  deslocamento; como o μC não tem procedimentos, `m=0` sempre):
  `CRVL 0,n`, `ARMZ 0,n`, `CREN 0,n`, `CRVI 0,n`, `ARMI 0,n`.
- **`INDX k`** para indexação de arranjos (substitui `CRCT k; MULT; SOMA`).
- **`CONT`** para desreferenciar o endereço no topo da pilha (leitura de
  `a[i]` e `r.campo`).
- Escritas indiretas usam o **slot temporário de ponteiro** alocado no fim do
  frame de cada bloco (`AMEM 4 ; temp (ponteiro)`): `ARMZ 0,tmp` guarda o
  endereço calculado e `ARMI 0,tmp` grava através dele.
- O programa termina com **`FIM`**, como exige o interpretador.

Veja o JavaDoc completo de `Parser` para a descrição de cada instrução.

## Nota sobre a documentação

A geração usa a opção `-private` para que estudantes possam consultar também
métodos e campos internos, facilitando o entendimento do funcionamento real do
compilador.
