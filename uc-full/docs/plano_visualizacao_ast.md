# Plano de Melhorias de Visualização: Análise Léxica e Sintática

## Contexto

A IDE do compilador μC atualmente exibe tokens e produções como **texto
puro** em abas separadas (`JTextArea`). Não existe uma Árvore Sintática
Abstrata (AST) — o parser faz geração de código MVP integrada ao parsing
(recursão direta + emissão inline). O plano abaixo adiciona visualização
gráfica da análise léxica (tabela de tokens) e da análise sintática (árvore
abstrata), mantendo o caráter educacional e zero dependências externas.

---

## Situação Atual

| Aspecto | Estado |
|---------|--------|
| AST | **Não existe** — precisa ser criada do zero |
| Token data | `tokenLog` é `List<String>` pré-formatados — não é estruturado |
| Production data | `parseLog` é `List<String>` de strings de produção — não é estruturado |
| Token info por token | Sem número de coluna; linha aproximada via `lexer.line` |
| Visualização | Texto puro em `JTextArea` (tokens, produções, MVP, erros) |
| Dependências | Zero externas — puro `javac` + Swing padrão |
| GUI | `JSplitPane` horizontal (editor esquerdo, abas direito: MVP/Tokens/Sintática/Erros) |

---

## Escopo do Plano

### Fase 1 — Dados Estruturados (Lexer + Parser)

> Extração de informação estruturada para alimentar as visualizações.

#### 1.1 Lista de Tokens Estruturada (`TokenInfo`)

Criar uma classe leve que encapsula os dados de cada token escaneado:

```
src/lexer/TokenInfo.java
```

```java
public class TokenInfo {
    private final int line;        // linha no fonte (1-based)
    private final int column;      // coluna no fonte (1-based)
    private final Token token;     // referência ao Token (tag, lexeme, value)
    private final String category; // "palavra-chave", "identificador",
                                   // "número", "literal real", "operador",
                                   // "delimitador"
}
```

- **Onde gravar**: `Lexer` já chama `counted(Token t)` para cada token.
  Modificar `counted()` para gravar um `TokenInfo` em vez de só logar string.
- **Rastreamento de coluna**: adicionar campo `private int column = 1` ao
  `Lexer`, incrementar a cada caractere lido, resetar a 1 a cada `\n`.
- **Log de compatibilidade**: manter `tokenLog` como `List<String>` para o
  `JTextArea` de tokens (evita quebrar o existing output); adicionar
  `public List<TokenInfo> tokenInfoList` para uso da tabela.

**Arquivos modificados:**
- `src/lexer/Lexer.java` — novo campo `column`, novo campo `tokenInfoList`,
  modificar `counted()` e `readch()`
- `src/lexer/TokenInfo.java` — nova classe

#### 1.2 Nós da AST (`ASTNode`)

Criar uma hierarquia de nós abstratos que espelhe a gramática μC:

```
src/parser/ast/ASTNode.java        — classe base abstrata
src/parser/ast/ProgramNode.java    — program → block
src/parser/ast/BlockNode.java      — block → { decls stmts }
src/parser/ast/DeclNode.java       — decls → type id ;
src/parser/ast/StmtNode.java       — stmt → (atribuição | if | do-while | while | break | print | read | block)
src/parser/ast/IfNode.java         — if (bool) stmt [else stmt]
src/parser/ast/WhileNode.java      — while (bool) stmt
src/parser/ast/DoWhileNode.java    — do stmt while (bool);
src/parser/ast/BreakNode.java      — break ;
src/parser/ast/PrintNode.java      — print (bool);
src/parser/ast/ReadNode.java       — read (loc);
src/parser/ast/AssignNode.java     — loc = bool ;
src/parser/ast/OpNode.java         — operador binário (||, &&, ==, !=, <, >, <=, >=, +, -, *, /)
src/parser/ast/UnaryOpNode.java    — operador unário (-, !, &, #)
src/parser/ast/LiteralNode.java    — NUM, REAL, true, false
src/parser/ast/IdNode.java         — referência a variável
src/parser/ast/ArrayAccessNode.java — id[expr]
src/parser/ast/RecordFieldNode.java — id.campo
```

**Estrutura base:**

```java
public abstract class ASTNode {
    private final int line;  // linha no fonte (para highlighting)
    public abstract String getLabel();  // rótulo para exibição
    public abstract List<ASTNode> getChildren();  // filhos (lista vazia = folha)
}
```

**Princípios de design:**
- Cada nó guarda só o necessário (tipo, lexeme, linha)
- `getLabel()` retorna rótulo curto para visualização (ex: `"if"`, `"+"`, `"x"`)
- `getChildren()` retorna filhos na ordem da gramática
- **Sem código MVP** — a AST é independente da geração de código

**Arquivos criados:** ~15 classes em `src/parser/ast/`

### Fase 2 — Parser Com opção de Construção de AST

> Modificar o parser para construir (opcionalmente) uma AST em vez de (ou
> além de) gerar código MVP.

#### 2.1 Campo de configuração

```java
// Em Parser.java
private boolean buildAST = false;
private ASTNode rootAST;  // raiz da árvore construída

public void setBuildAST(boolean build) { this.buildAST = build; }
public ASTNode getRootAST() { return rootAST; }
```

#### 2.2 Refatoração dos métodos de parsing

Cada método de parsing (ex: `stmt()`, `expr()`, `factor()`) atualmente
retorna `Type` e emite código MVP. A mudança é **aditiva**: quando
`buildAST == true`, cada método também cria o nó correspondente e retorna-o.

**Estratégia para minimizar risco:**
- Usar **sobrecarga** ou **flag interna**: o código existente continua
  funcionando quando `buildAST == false`
- Os métodos de parsing continuam retornando `Type` para análise semântica
- O nó AST é construído **em paralelo** e conectado ao nó pai via variáveis
  auxiliares ou retorno adicional (wrapper leve)

**Exemplo conceitual — `stmt()`:**

```java
// Retorna Type (como hoje) + side-effect: cria ASTNode e grava em campos auxiliares
private ASTNode lastStmtAST;  // nó AST do último stmt parseado

private void stmt() throws ... {
    case Token.IF:
        match(Token.IF); match('(');
        Type condType = bool();
        match(')');
        ASTNode thenAST = null;
        // ... parse then stmt, capturar AST ...
        ASTNode elseAST = null;
        if (lookahead.tag == Tag.ELSE) { /* ... */ }
        if (buildAST) lastStmtAST = new IfNode(line, condAST, thenAST, elseAST);
        break;
    // ... outros cases ...
}
```

**Esforço estimado:** ~40-60% do parser precisa de ajustes aditivos.
Não é uma refatoração destrutiva — é acréscimo de construção de nó ao
lado da geração de código existente.

**Arquivos modificados:**
- `src/parser/Parser.java` — novos campos, ajustes em ~15 métodos

### Fase 3 — Visualização da Análise Léxica (Tabela de Tokens)

> Substituir o `JTextArea` de tokens por uma tabela rica com categorias
> coloridas, ordenável e clicável.

#### 3.1 Tabela de Tokens (`TokenTablePanel`)

```
src/gui/TokenTablePanel.java
```

Usar `JTable` + `AbstractTableModel` customizado:

| Coluna | Conteúdo | Largura |
|--------|----------|---------|
| # | Número sequencial | 40px |
| Linha | Número da linha no fonte | 50px |
| Coluna | Número da coluna | 50px |
| Categoria | Tipo do token (cor de fundo) | 120px |
| Lexema | Texto do token | flex |
| Valor | Valor numérico (para Num/Real) | 60px |

**Categorias e cores** (mesmas do `SyntaxHighlighter`):

| Categoria | Cor |
|-----------|-----|
| palavra-chave | azul (`#0000CC`) |
| tipo | verde (`#008000`) |
| identificador | preto |
| número inteiro | marrom (`#993300`) |
| número real | laranja (`#CC6600`) |
| operador | roxo (`#800080`) |
| delimitador | cinza (`#666666`) |

**Funcionalidades:**
- **Click na linha** → highlight da linha correspondente no editor
  (reusa `SyntaxHighlighter.highlightErrorLine`)
- **Double-click** → move cursor para a posição do token
- **Ordenável** por qualquer coluna (clique no cabeçalho)
- **Cabeçalho fixo** (não rola com o conteúdo)

#### 3.2 Integração no Editor

Substituir a aba "Tokens" atual (`tokenArea` JTextArea) por
`TokenTablePanel`. Manter o `tokenLog` como fallback (modo texto) caso
alguém queira ver a saída bruta — botão "Modo texto" no canto da aba.

**Arquivos modificados:**
- `src/gui/Editor.java` — substituir `tokenArea` por `TokenTablePanel`
- `src/gui/TokenTablePanel.java` — nova classe (~200 linhas)

### Fase 4 — Visualização Gráfica da AST

> Criar uma aba "AST" com visualização gráfica da árvore usando
> `Graphics2D` (abordagem pedagógica: alunos veem o layout recursivo).

#### 4.1 Opção Recomendada: JPanel + Graphics2D

**Por que não JTree?** O JTree mostra a árvore como lista indentada (estilo
file browser). Para um compilador educacional, a visualização **top-down
com caixas e conexões** é mais intuitiva e pedagogicamente rica —.students
veem a estrutura hierárquica de forma visual.

**Arquitetura:**

```
src/gui/ASTPanel.java           — JPanel com paintComponent + layout recursivo
src/gui/ASTLayout.java          — algoritmo de layout (posicionamento dos nós)
src/gui/ASTNodeRenderer.java    — renderiza cada nó (caixa colorida + texto)
```

#### 4.2 Layout Recursivo (Reingold-Tilford simplificado)

```
Algoritmo:
1. Primeira passada (bottom-up): calcular largura de cada subárvore
2. Segunda passada (top-down): atribuir coordenadas (x, y) a cada nó
3. render(): desenhar arestas (linhas cinzas) e nós (retângulos coloridos)
```

**Parâmetros visuais:**

| Parâmetro | Valor | Descrição |
|-----------|-------|-----------|
| `NODE_W` | 80px | largura da caixa do nó |
| `NODE_H` | 30px | altura da caixa do nó |
| `H_GAP` | 20px | espaço horizontal entre irmãos |
| `V_GAP` | 50px | espaço vertical entre níveis |

**Cores dos nós** (por tipo de produção):

| Nó | Cor de fundo | Cor da borda |
|----|-------------|--------------|
| ProgramNode, BlockNode | `#E8F5E9` (verde claro) | `#4CAF50` |
| StmtNode (if, while, do) | `#E3F2FD` (azul claro) | `#2196F3` |
| DeclNode | `#FFF3E0` (laranja claro) | `#FF9800` |
| OpNode, UnaryOpNode | `#F3E5F5` (roxo claro) | `#9C27B0` |
| LiteralNode | `#FFF9C4` (amarelo claro) | `#FBC02D` |
| IdNode | `#F5F5F5` (branco suave) | `#9E9E9E` |
| ArrayAccessNode | `#E0F7FA` (ciano claro) | `#00ACC1` |

#### 4.3 Funcionalidades Interativas

1. **Zoom**: `Ctrl+scroll` ou botões +/- que aplicam `AffineTransform` ao
   `Graphics2D` (escala 0.25x a 4x)
2. **Pan**: `mouse drag` para arrastar a árvore (translação do viewport)
3. **Click no nó**: seleciona o nó, mostra detalhes em um painel lateral
   (linha, tipo, filhos, atributos)
4. **Highlight sincronizado**: ao clicar no nó, a linha correspondente no
   editor é destacada (via `SyntaxHighlighter.highlightErrorLine`)
5. **Expandir/colapsar**: subtrees podem ser ocultadas (nós colapsados
   mostram `+` indicando filhos ocultos)
6. **Exportar SVG**: botão para salvar a árvore como SVG vetorial
   (opcional, future work)

#### 4.4 Integração no Editor

Adicionar uma quinta aba "Árvore Sintática" ao `outputTabs`:

```java
outputTabs.addTab("Árvore Sintática", new JScrollPane(astPanel));
```

A aba fica vazia antes da compilação. Após compilar com sucesso,
`astPanel.setRoot(parser.getRootAST())` popula a árvore.

**Arquivos criados:**
- `src/gui/ASTPanel.java` (~300 linhas)
- `src/gui/ASTLayout.java` (~150 linhas)
- `src/gui/ASTNodeRenderer.java` (~100 linhas)

**Arquivos modificados:**
- `src/gui/Editor.java` — nova aba, conectar `compileItem()` à AST

### Fase 5 — Detalhes de Integração

#### 5.1 Fluxo de Compilação Atualizado

```
compileItem()
  ├─ Lexer.setInputText(text)
  ├─ Parser(lexer)
  ├─ parser.setGenerateCode(true)   // gera MVP como hoje
  ├─ parser.setBuildAST(true)        // NOVO: constrói AST em paralelo
  ├─ parser.program()
  ├─ Preencher tokenArea → TokenTablePanel (nova)
  ├─ Preencher parseArea (mantido como texto)
  ├─ Preencher mvpArea (mantido)
  ├─ astPanel.setRoot(parser.getRootAST())  // NOVO: popula árvore
  └─ Erros → errorModel
```

#### 5.2 Abas do Painel Direito (após implementação)

| # | Nome | Componente | Conteúdo |
|---|------|------------|----------|
| 0 | Código MVP | JTextArea | Código MVP gerado |
| 1 | Tokens | **TokenTablePanel** (JTable) | Tabela estruturada com categorias |
| 2 | Análise Sintática | JTextArea | Produções da gramática (texto) |
| 3 | **Árvore Sintática** | **ASTPanel** (JPanel+G2D) | Árvore gráfica interativa |
| 4 | Erros | JList | Mensagens clicáveis |

#### 5.3 Performance

- **Árvore de μC**: programas típicos têm 20-200 nós. Layout recursivo é
  instantâneo (< 5ms). Não há preocupação de performance.
- **Zoom/pan**: repaint com `AffineTransform` é leve para <500 nós.
- **Memory**: cada nó AST ocupa ~80 bytes. 200 nós = ~16KB — irrelevante.

---

## Estimativa de Esforço

| Fase | Arquivos novos | Arquivos modificados | Linhas estimadas | Complexidade |
|------|----------------|----------------------|------------------|-------------|
| 1.1 TokenInfo | 1 | 1 (Lexer) | ~80 | Baixa |
| 1.2 ASTNode hierarchy | ~15 | 0 | ~500 | Média |
| 2. Parser AST building | 0 | 1 (Parser) | ~300 | Alta |
| 3. Token table | 1 | 1 (Editor) | ~250 | Média |
| 4. AST visualization | 3 | 1 (Editor) | ~550 | Alta |
| 5. Integration + polish | 0 | 2 (Editor, docs) | ~100 | Média |
| **Total** | **~20** | **~6** | **~1780** | — |

**Ordem de implementação recomendada:**
1.1 → 1.2 → 3 → 2 → 4 → 5

Razão: Fases 1.1 e 1.2 são independentes e de baixo risco. Fase 3 (tabela)
pode ser feita sem a AST. Fase 2 (parser) é a mais complexa e deve ser
feita com a基類 da AST já pronta. Fase 4 depende da AST.

---

## Restrições e Princípios

1. **Zero dependências externas** — só `javax.swing` e `java.awt`
2. **JDK 8+** — sem `var`, sem `record`, sem `switch` expression
3. **Build via `javac` puro** — sem Maven/Gradle
4. **Caráter educacional** — código de visualização deve ser legível por
   estudantes de graduação
5. **Manter testes existentes** — os 17 testes de regressão continuam passando
6. **Manter MVP funcional** — geração de código não é afetada
7. **Parser parseLog mantido** — produções em texto continuam disponíveis
8. **Nomes em português** — nomes de classes e métodos descritivos para
   estudantes brasileiros

---

## Riscos

| Risco | Impacto | Mitigação |
|-------|---------|-----------|
| Parser com AST opcional introduz bugs | Alto | Testes antes/depois de cada mudança; flag `buildAST` permite desligar |
| Layout de árvore quebra com árvores profundas | Médio | Limitar profundade visual; implementar colapso de subárvores |
| `column` no Lexer afeta performance | Baixo | Contador simples; zero overhead mensurável |
| ASTNode hierarchy complexa demais | Médio | Começar com nó base + 3-4 tipos essenciais; expandir incrementalmente |
