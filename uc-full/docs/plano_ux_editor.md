# Plano de Melhorias de UX — Editor/Compilador μC

> **Objetivo:** modernizar a experiência de uso do editor e do compilador μC
> para telas ≥ 720p (1280×720 ou maiores), mantendo o caráter educacional e a
> simplicidade que fazem deste projeto um material didático.

---

## 1. Princípios de design (não negociáveis)

| Princípio | Descrição |
|-----------|-----------|
| **Educacional** | Cada elemento da UI deve ensinar algo sobre compiladores (fases, tokens, erros). Nada de features que escondam o funcionamento interno. |
| **Simples** | Uma janela, um fluxo: editar → compilar → ver resultado. Sem abas, sem plugins, sem configuração. |
| **Moderno** | Visual limpo, fonte monoespaçada legível, contraste adequado, atalhos de teclado, feedback imediato. |
| **720p+** | Layout que aproveita a largura de telas modernas sem desperdiçar espaço nem esticar elementos. |

---

## 2. Diagnóstico da UX atual

| Aspecto | Estado atual | Problema |
|---------|--------------|----------|
| Janela | `dim.width/2 × 3*dim.height/4` | Em 720p fica ~640×540 — pequena; em 4K fica enorme e vazia. Não há tamanho mínimo nem máximo. |
| Editor | `JTextArea` puro, fonte Courier 14 | Sem syntax highlighting, sem indentação automática, sem destaque de linha atual. |
| Erros | `JOptionPane` com mensagem | Modal, sem contexto do código, sem posição do erro, some ao fechar. |
| Saída | `mvpOutput.txt` no disco | O aluno não vê o código MVP gerado na tela — perde-se o principal valor didático. |
| Menus | File + Action (AWT→Swing) | Funcional, mas sem ícones, sem atalhos visíveis, sem menu de ajuda. |
| Status bar | Texto fixo da disciplina | Não mostra linha/coluna do cursor nem estado da compilação. |
| Feedback | "Compiling successful!" | Sem tempo de compilação, sem contagem de tokens, sem link para o erro. |

---

## 3. Melhorias propostas (por área)

### 3.1 Janela e layout (720p+)

| ID | Melhoria | Detalhes |
|----|----------|----------|
| UX-01 | Tamanho inicial adaptativo | `max(1024, 80% da tela)` de largura; `max(640, 85% da tela)` de altura. Centralizar. |
| UX-02 | Tamanho mínimo | `setMinimumSize(1024×640)` para garantir usabilidade em 720p. |
| UX-03 | Layout em painéis | `JSplitPane` vertical: editor (esquerda) + painel de saída (direita, colapsável). |
| UX-04 | Painel de saída | Aba inferior ou lateral com o código MVP gerado + mensagens de erro. |

### 3.2 Editor (experiência de escrita)

| ID | Melhoria | Detalhes |
|----|----------|----------|
| UX-05 | Syntax highlighting | `JTextPane` + `StyledDocument` com cores para palavras-chave, tipos, números, strings e comentários. Simples: um `DocumentListener` que reaplica estilos. |
| UX-06 | Indentação automática | Ao pressionar Enter, copiar a indentação da linha anterior. |
| UX-07 | Destaque de linha atual | Fundo levemente diferente na linha do cursor. |
| UX-08 | Fonte monoespaçada moderna | `JetBrains Mono`, `Fira Code` ou fallback `Consolas`/`Menlo`/`Courier New` com fallback automático. |
| UX-09 | Numeração de linhas | Manter a régua atual, mas sincronizada com scroll (já existe via `RowHeaderView`). |
| UX-10 | Zoom de fonte | `Ctrl+` / `Ctrl-` / `Ctrl+0` para ajustar tamanho da fonte (útil em projetores). |

### 3.3 Compilação e feedback

| ID | Melhoria | Detalhes |
|----|----------|----------|
| UX-11 | Painel de erros não-modal | Lista de erros com linha, coluna e mensagem; clique leva o cursor à linha do erro. |
| UX-12 | Destaque da linha do erro | Marcar a linha com erro (fundo vermelho suave) até a próxima compilação. |
| UX-13 | Exibir código MVP na tela | Após compilar com sucesso, mostrar `mvpOutput.txt` no painel de saída — o aluno vê o resultado da tradução. |
| UX-14 | Estatísticas de compilação | Na status bar: tempo de compilação, nº de tokens, nº de linhas. |
| UX-15 | Botão Compilar na toolbar | Barra de ferramentas com botão "Compilar" (F9) + ícone, além do menu. |
| UX-16 | Mensagens de erro em português | Manter o padrão `line N: mensagem` mas com texto mais didático (ex.: "esperava ';' mas encontrou '}'"). |

### 3.4 Menus e ajuda

| ID | Melhoria | Detalhes |
|----|----------|----------|
| UX-17 | Menu Ajuda | "Sobre", "Gramática μC" (abre `docs/` ou texto embutido), "Atalhos de teclado". |
| UX-18 | Atalhos visíveis | Mostrar aceleradores nos itens de menu (Ctrl+N, Ctrl+O, Ctrl+S, F9). |
| UX-19 | Confirmação de saída com arquivo não salvo | Perguntar "Salvar antes de sair?" se houver alterações não salvas. |

### 3.5 Acessibilidade e polish

| ID | Melhoria | Detalhes |
|----|----------|----------|
| UX-20 | Tema claro/escuro | Alternância simples (menu ou atalho) entre dois temas. |
| UX-21 | Contraste | Verificar contraste das cores de syntax highlighting (WCAG AA). |
| UX-22 | Tooltips | Tooltips nos botões e itens de menu explicando a função. |
| UX-23 | Ícones simples | Ícones SVG/PNG pequenos para New/Open/Save/Compile (mantendo estilo minimalista). |

---

## 4. Priorização e roadmap

### Fase 1 — Fundação visual (essencial, baixo risco)

| ID | Esforço | Valor didático |
|----|---------|----------------|
| UX-01, UX-02 | Baixo | Alto (janela adequada em qualquer tela) |
| UX-03, UX-04 | Médio | Alto (ver o MVP gerado é o coração do aprendizado) |
| UX-13 | Baixo | **Muito alto** (mostrar o código gerado) |
| UX-15 | Baixo | Médio |

### Fase 2 — Editor moderno

| ID | Esforço | Valor didático |
|----|---------|----------------|
| UX-05 (highlight) | Médio | **Muito alto** (tokens visíveis = aula de léxico) |
| UX-06, UX-07, UX-08 | Baixo | Médio |
| UX-10 | Baixo | Médio (projetores) |

### Fase 3 — Feedback de erros

| ID | Esforço | Valor didático |
|----|---------|----------------|
| UX-11, UX-12 | Médio | **Muito alto** (erro com contexto = aula de diagnóstico) |
| UX-14, UX-16 | Baixo | Alto |
| UX-19 | Baixo | Médio |

### Fase 4 — Polish

| ID | Esforço | Valor didático |
|----|---------|----------------|
| UX-17, UX-18 | Baixo | Alto (gramática acessível) |
| UX-20, UX-21, UX-22, UX-23 | Médio | Médio |

---

## 5. O que NÃO fazer (para preservar o caráter educacional)

- ❌ **Não** adicionar autocomplete/sugestões de código — o aluno deve digitar a sintaxe.
- ❌ **Não** adicionar debugger ou execução passo-a-passo na IDE — o foco é a compilação.
- ❌ **Não** adicionar abas múltiplas de arquivos — um arquivo por vez mantém o foco.
- ❌ **Não** esconder o código MVP atrás de um botão "avançado" — ele é o produto didático.
- ❌ **Não** usar frameworks de UI (JavaFX, IntelliJ Platform) — Swing puro é suficiente e didático.
- ❌ **Não** adicionar configuração de usuário (temas customizados, fontes customizáveis) — dois temas fixos bastam.

---

## 6. Métricas de sucesso

| Métrica | Alvo |
|---------|------|
| Tempo para compilar um exemplo | < 1s (já é instantâneo) |
| Tempo para localizar um erro | < 5s (clique no erro → linha destacada) |
| % de alunos que veem o MVP gerado | 100% (painel visível por padrão) |
| Janela utilizável em 720p | Sem scroll horizontal, sem elementos cortados |
| Nº de cliques para compilar | 1 (botão toolbar ou F9) |

---

## 7. Notas de implementação (Swing)

- **Syntax highlighting**: usar `JTextPane` com `StyledDocument`; reaplicar estilos em `DocumentListener` com `SwingUtilities.invokeLater` para evitar travamento.
- **Painel de saída**: `JTabbedPane` ou `JSplitPane` com `JTextArea` não editável para o MVP; `JList` para erros.
- **Navegação para erro**: `textArea.setCaretPosition(offsetDaLinha)` + `textArea.requestFocus()`.
- **Tema**: `UIManager.put("Panel.background", ...)` etc. — troca global simples.
- **720p**: testar em `1280×720` e `1920×1080`; usar `setMinimumSize` e proporções relativas.

---

## 8. Relação com os sprints existentes

Este plano pode ser executado como **Sprint 6** do roadmap de `sprints_uc.md`,
ou como sprints independentes (UX-1 a UX-4). Recomenda-se:

- **Sprint UX-A (Fase 1):** janela adaptativa + painel de saída com MVP.
- **Sprint UX-B (Fase 2):** syntax highlighting + indentação + zoom.
- **Sprint UX-C (Fase 3):** painel de erros clicável + estatísticas.
- **Sprint UX-D (Fase 4):** menu Ajuda, temas, ícones, tooltips.
