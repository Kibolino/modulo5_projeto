# Compilador μC — ECOI2219

Implementação didática de compilador para a linguagem μC, com lexer manual,
parser ASD-R preditivo, análise semântica simples e geração de código MVP
(Máquina Virtual à Pilha).

## Estrutura

```
src/
  lexer/    — Token, Word, Num, Real, Tag, Lexer, TokenInfo
  parser/   — Parser (sintático/semântico/gerador/AST builder)
    ast/    — ASTNode, ProgramNode, BlockNode, DeclNode, StmtNode,
              IfNode, WhileNode, DoWhileNode, BreakNode, PrintNode,
              ReadNode, AssignNode, ExprNode, BinaryOpNode,
              UnaryOpNode, LiteralNode, IdNode, ArrayAccessNode,
              RecordFieldNode
  symbols/  — Type, Array, Record, Pointer, Env, Id
  gui/      — Editor (Swing), TokenTablePanel, ASTPanel, ASTLayout,
              ASTNodeRenderer, SVGExporter, SyntaxHighlighter, ThemeManager
  Main.java — ponto de entrada
```

## Build

```bash
make
```

Compila todos os `.java` de `src/` para `bin/`. Requer JDK 8+.

## Executar a IDE

```bash
make run
```

A IDE oferece:

- Editor com syntax highlighting, numeração de linhas, indentação
  automática, destaque de linha atual e zoom (Ctrl+/Ctrl-/Ctrl+0).
- Menus **Arquivo** (Novo/Abrir/Salvar/Sair), **Editar** (Desfazer/Refazer),
  **Compilar** e **Ajuda** (Sobre, Gramática μC, Atalhos) — todos em
  português, com mnemônicos (Alt+A/E/C/J) e atalhos de teclado.
- Toolbar com Novo/Abrir/Salvar/Compilar, seletor de tamanho de fonte e
  seletor de largura de tabulação (2/4/8 espaços — a tecla Tab insere
  espaços, e todo `\t` de colagens/arquivos é convertido automaticamente).
- Painel lateral com 6 abas (texto e gráficos sincronizados com o editor):
  - **Código MVP**: instruções da Máquina Virtual à Pilha em texto,
    no formato do interpretador **MEPA 5.0** (`mepa_pt.py`): instruções de
    memória com dois operandos `m,n`, indexação com `INDX k`, leitura
    indireta com `CONT`, escrita indireta via slot temporário de ponteiro
    e `FIM` ao final do programa.
  - **Tokens (Tabela)**: visualização em tabela interativa, colorida por
    categoria, ordenável, com linha e coluna (clique destaca o editor).
  - **Tokens (Texto)**: log sequencial da análise léxica em texto bruto.
  - **Análise Sintática**: produções da gramática aplicadas pelo ASD-R.
  - **Árvore Sintática (AST)**: visualização gráfica top-down com caixas
    coloridas, zoom livre, arrasto (pan), inspeção de detalhes por clique
    e **botão Exportar SVG** (vetorial sem dependências externas).
  - **Erros**: mensagens do compilador em português (clique navega à linha).

## Limpar build

```bash
make clean
```

## Exportar para os alunos

```bash
make dist
```

Gera `dist/` com o JAR executável `uc-compilador.jar` (Java 8+,
multiplataforma, autocontido), a pasta `examples/` e um `README.md` com
instruções. Para distribuir, basta enviar a pasta `dist/` — os alunos
executam com `java -jar uc-compilador.jar`.

## Testes de regressão

```bash
make test
```

Equivalente a:

```bash
make
java -cp bin test.TestCompiler examples/*.uc examples/errors/*.uc
```

A pasta `examples/` contém programas μC válidos; `examples/errors/` contém
programas que o compilador deve rejeitar (variável não declarada,
redeclaração, `break` fora de laço, etc.).

## Documentação JavaDoc

```bash
make docs
```

Gera HTML navegável em `docs/apidocs/`. Abra `docs/apidocs/index.html` no
navegador. A geração usa `-private` para que estudantes possam consultar
métodos e campos internos.

Veja `docs/README.md` para um guia de uso da documentação como material de
estudo.

## Sprints

Ver `sprints_uc.md` para o plano completo e `revisao_codigo.md` para a
revisão técnica. O plano de UX está em `docs/plano_ux_editor.md` e
`docs/sprints_ux_editor.md`.

## Convenção

Código da disciplina: **ECOI2219**.
