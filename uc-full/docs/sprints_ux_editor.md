# Plano de Sprints de UX — Editor/Compilador μC

> **Visão:** modernizar a experiência do editor e do compilador μC para telas
> ≥ 720p, mantendo o caráter educacional e a simplicidade. Este documento
> detalha a execução do plano `docs/plano_ux_editor.md` em sprints.

---

## Contexto

- **Equipe típica:** 3–5 estudantes de ECOI2219 — Compiladores
- **Duração da Sprint:** 1 semana (itens de UI são menores; 8 sprints = 8 semanas)
- **Framework:** Scrum adaptado para projeto educacional de software
- **Definition of Done (DoD) padrão:**
  1. Código implementado, compilando com `javac` sem warnings críticos
  2. IDE abre e funciona em 1280×720 e 1920×1080 (sem elementos cortados)
  3. Compilação continua funcionando (F9) e testes de regressão passam
  4. Caráter educacional preservado (ver seção "O que NÃO fazer" do plano)
  5. Documentação/JavaDoc atualizada
  6. Code review realizado por par

---

## Roadmap de Sprints

| Sprint | Fase | Foco | Entrega principal |
|--------|------|------|-------------------|
| UX-1 | 1 | Janela e toolbar | Janela adaptativa 720p+ e botão Compilar |
| UX-2 | 1 | Painel de saída | MVP gerado visível na tela (JSplitPane) |
| UX-3 | 2 | Highlight e fonte | Syntax highlighting + fonte monoespaçada |
| UX-4 | 2 | Escrita | Indentação automática + linha atual + zoom |
| UX-5 | 3 | Erros | Painel de erros clicável + linha do erro destacada |
| UX-6 | 3 | Feedback | Estatísticas + mensagens em português + saída segura |
| UX-7 | 4 | Ajuda | Menu Ajuda + atalhos visíveis + tooltips |
| UX-8 | 4 | Polish | Temas claro/escuro + contraste + ícones |

---

## Sprint UX-1 — Janela Adaptativa e Toolbar

### Sprint Goal
Garantir que a janela do editor seja utilizável em qualquer tela ≥ 720p e que
compilar seja um clique.

### Backlog

| ID | Item | Story Points | Justificativa |
|----|------|--------------|---------------|
| UX-01 | Tamanho inicial adaptativo: `max(1024, 80% largura)` × `max(640, 85% altura)`, centralizado | 3 | Janela adequada em 720p e 4K |
| UX-02 | `setMinimumSize(1024×640)` | 1 | Evita janela inutilizável |
| UX-15 | Toolbar com botão "Compilar" (F9) + ícone simples | 3 | 1 clique para compilar |

**Total estimado:** 7 story points

### Demonstração (Sprint Review)
- Abrir a IDE em 1280×720 e 1920×1080: janela ocupa área útil sem cortes
- Redimensionar abaixo do mínimo: janela não encolhe além de 1024×640
- Clicar no botão Compilar compila o programa atual

### Riscos
- `Toolkit.getDefaultToolkit().getScreenSize()` pode retornar resolução lógica
  diferente em HiDPI → usar `getScreenSize()` e testar com scaling do SO

---

## Sprint UX-2 — Painel de Saída com MVP

### Sprint Goal
Tornar o código MVP gerado visível na tela — o coração didático do compilador.

### Backlog

| ID | Item | Story Points | Justificativa |
|----|------|--------------|---------------|
| UX-03 | `JSplitPane` vertical: editor (esquerda) + painel de saída (direita, colapsável) | 5 | Layout moderno aproveitando largura 720p+ |
| UX-04 | Painel de saída com `JTabbedPane`: aba "Código MVP" + aba "Erros" | 5 | Organiza saída e erros |
| UX-13 | Após compilar com sucesso, exibir `mvpOutput.txt` na aba MVP | 3 | Aluno vê o resultado da tradução |

**Total estimado:** 13 story points

### Demonstração
- Compilar `examples/print_int.uc` e ver o código MVP na tela:
  `INPP / AMEM 4 / AMEM 4 / CRCT 5 / ARMZ 0,0 / CRVL 0,0 / IMPR / DMEM 8 / PARA / FIM`
- Colapsar/expandir o painel de saída com um clique
- Aba "Erros" vazia quando a compilação é bem-sucedida

### Riscos
- `mvpOutput.txt` é escrito na CWD do processo → ler o arquivo após `program()`
  e exibir; se o arquivo não existir, mostrar mensagem clara

---

## Sprint UX-3 — Syntax Highlighting e Fonte

### Sprint Goal
Tornar os tokens visíveis no editor — uma aula de análise léxica embutida na
IDE.

### Backlog

| ID | Item | Story Points | Justificativa |
|----|------|--------------|---------------|
| UX-05 | Migrar `JTextArea` → `JTextPane` com `StyledDocument`; cores para palavras-chave, tipos, números, operadores | 8 | Tokens coloridos = aula de léxico |
| UX-08 | Fonte monoespaçada moderna com fallback (`JetBrains Mono` → `Consolas` → `Courier New`) | 2 | Legibilidade em telas grandes |

**Total estimado:** 10 story points

### Demonstração
- Digitar `int x; x = 10;` e ver `int` em cor de tipo, `10` em cor de número
- Abrir `examples/array_2d.uc` com todos os tokens coloridos
- Fonte legível em 1080p

### Riscos
- Reaplicar estilos a cada tecla pode travar em arquivos grandes → usar
  `SwingUtilities.invokeLater` e reestilizar apenas a linha alterada
- `JTextPane` muda o comportamento de tabulação → reconfigurar `setTabSize`

---

## Sprint UX-4 — Experiência de Escrita

### Sprint Goal
Tornar a escrita de programas μC confortável e didática.

### Backlog

| ID | Item | Story Points | Justificativa |
|----|------|--------------|---------------|
| UX-06 | Indentação automática: Enter copia a indentação da linha anterior | 3 | Código bem formatado desde o início |
| UX-07 | Destaque da linha atual (fundo suave) | 2 | Orientação visual no código |
| UX-10 | Zoom de fonte: `Ctrl+` / `Ctrl-` / `Ctrl+0` | 3 | Útil em projetores e telas grandes |

**Total estimado:** 8 story points

### Demonstração
- Digitar `{` + Enter: cursor já indentado
- Mover o cursor: a linha atual fica destacada
- `Ctrl+` aumenta a fonte; `Ctrl+0` restaura

### Riscos
- Destaque de linha atual exige listener de caret (`CaretListener`) e
  reestilização da linha anterior/atual
- Zoom deve respeitar limites (ex.: 8 a 32 pt)

---

## Sprint UX-5 — Painel de Erros Clicável

### Sprint Goal
Transformar erros de compilação em ferramenta de aprendizado: contexto,
posição e navegação.

### Backlog

| ID | Item | Story Points | Justificativa |
|----|------|--------------|---------------|
| UX-11 | Painel de erros não-modal: `JList` com linha, coluna e mensagem; clique leva o cursor à linha do erro | 8 | Erro com contexto = aula de diagnóstico |
| UX-12 | Destacar a linha do erro (fundo vermelho suave) até a próxima compilação | 3 | Feedback visual imediato |

**Total estimado:** 11 story points

### Demonstração
- Compilar programa com erro na linha 3: lista mostra `line 3: ...`
- Clicar no erro: cursor vai para a linha 3, linha destacada em vermelho
- Corrigir e recompilar: destaque some

### Riscos
- Extrair linha/coluna da mensagem `line N: msg` exige parsing simples da
  string → manter formato estável no `Parser`
- `JList` com `ListSelectionListener` para navegação

---

## Sprint UX-6 — Feedback e Mensagens

### Sprint Goal
Enriquecer o feedback de compilação com estatísticas e mensagens didáticas em
português.

### Backlog

| ID | Item | Story Points | Justificativa |
|----|------|--------------|---------------|
| UX-14 | Estatísticas na status bar: tempo de compilação, nº de tokens, nº de linhas | 3 | Mostra o trabalho do compilador |
| UX-16 | Mensagens de erro mais didáticas (ex.: "esperava ';' mas encontrou '}'") | 5 | Diagnóstico claro para iniciantes |
| UX-19 | Confirmação de saída com arquivo não salvo ("Salvar antes de sair?") | 3 | Evita perda de trabalho |

**Total estimado:** 11 story points

### Demonstração
- Compilar e ver na status bar: `Compilado em 12ms · 23 tokens · 5 linhas`
- Erro mostra mensagem didática em português
- Fechar com alterações não salvas: diálogo de confirmação

### Riscos
- Contagem de tokens exige expor contador no `Lexer` (campo público ou getter)
- Mensagens didáticas exigem revisão de todas as strings de erro do `Parser`
  (manter `line N:` no início para compatibilidade com UX-11)

---

## Sprint UX-7 — Menu Ajuda

### Sprint Goal
Tornar a gramática e os atalhos acessíveis dentro da própria IDE.

### Backlog

| ID | Item | Story Points | Justificativa |
|----|------|--------------|---------------|
| UX-17 | Menu Ajuda: "Sobre", "Gramática μC" (texto embutido ou abre `docs/`), "Atalhos de teclado" | 5 | Referência sempre à mão |
| UX-18 | Atalhos visíveis nos itens de menu (Ctrl+N, Ctrl+O, Ctrl+S, F9) | 2 | Descobribilidade |
| UX-22 | Tooltips nos botões e itens de menu | 2 | Explica a função de cada elemento |

**Total estimado:** 9 story points

### Demonstração
- Menu Ajuda → "Gramática μC": janela com a gramática v2.0
- Menu Ajuda → "Atalhos": lista de atalhos
- Passar o mouse sobre o botão Compilar: tooltip "Compilar (F9)"

### Riscos
- Gramática embutida como texto constante no código (simples) ou arquivo
  externo (exige path relativo) → preferir texto embutido para portabilidade

---

## Sprint UX-8 — Temas e Polish

### Sprint Goal
Entregar visual polido com tema claro/escuro e contraste adequado.

### Backlog

| ID | Item | Story Points | Justificativa |
|----|------|--------------|---------------|
| UX-20 | Tema claro/escuro com alternância (menu ou atalho) | 5 | Conforto visual em qualquer ambiente |
| UX-21 | Verificar contraste das cores de highlight (WCAG AA) | 2 | Acessibilidade |
| UX-23 | Ícones simples para New/Open/Save/Compile | 3 | Visual moderno |

**Total estimado:** 10 story points

### Demonstração
- Alternar tema claro/escuro e ver editor, painéis e menus mudando
- Cores de highlight legíveis nos dois temas
- Ícones nos botões da toolbar e itens de menu

### Riscos
- `UIManager.put(...)` global afeta todos os componentes → testar todos os
  painéis após a troca
- Ícones: usar PNG pequenos embutidos (resources) ou desenhar com `Graphics2D`
  (sem dependências externas)

---

## Métricas e Ritmo Sugerido

| Sprint | Story Points | Foco |
|--------|--------------|------|
| UX-1 | 7 | Janela e toolbar |
| UX-2 | 13 | Painel de saída com MVP |
| UX-3 | 10 | Highlight e fonte |
| UX-4 | 8 | Experiência de escrita |
| UX-5 | 11 | Erros clicáveis |
| UX-6 | 11 | Feedback e mensagens |
| UX-7 | 9 | Menu Ajuda |
| UX-8 | 10 | Temas e polish |

**Total:** ~79 story points / 8 semanas

### Sugestão de eventos Scrum
- **Sprint Planning:** 1h (30 min "o quê" + 30 min "como")
- **Daily Scrum:** 15 min assíncrono ou presencial
- **Sprint Review:** 45 min com demo da IDE em 720p e 1080p
- **Sprint Retrospective:** 30 min

---

## Dependências entre sprints

```
UX-1 ──► UX-2 ──► UX-3 ──► UX-4
  │        │        │        │
  └────────┴───► UX-5 ──► UX-6
                    │        │
                    └───► UX-7 ──► UX-8
```

- UX-2 depende de UX-1 (painel de saída precisa da janela adaptativa)
- UX-3 e UX-4 são independentes entre si, mas ambos dependem da base de UX-1
- UX-5 depende de UX-2 (aba "Erros" do painel de saída)
- UX-6 depende de UX-5 (estatísticas complementam o painel de erros)
- UX-7 e UX-8 são independentes e podem rodar em paralelo ao final

---

## Notas para Preservar o Caráter Educacional

1. **Highlight é didático**: as cores devem refletir as categorias léxicas
   (palavras-chave, tipos, números, operadores) — não apenas decorar.
2. **MVP sempre visível**: o painel de saída deve abrir por padrão após
   compilar; nunca esconder atrás de configuração.
3. **Erros ensinam**: a mensagem didática deve manter o formato
   `line N: descrição` para que o aluno aprenda a ler erros de compilador.
4. **Sem autocomplete, sem debugger, sem abas** — ver seção 5 do plano de UX.
5. **Swing puro**: nenhuma dependência externa; tudo implementável com JDK.

---

## Product Backlog Resumido

Itens já priorizados e alocados nos sprints UX-1 a UX-8 acima. Se sobrar
capacidade, considerar:

- **Destaque de parênteses/chaves correspondentes** (didático para blocos)
- **Exemplo de programa μC pré-carregado** no primeiro uso (menu Ajuda)
- **Exportar código MVP para arquivo** com botão no painel de saída
- **Contador de linhas/colunas do cursor** na status bar (além das estatísticas
  de compilação)
