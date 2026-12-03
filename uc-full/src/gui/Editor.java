package gui;

import javax.swing.*;
import javax.swing.event.CaretEvent;
import javax.swing.event.CaretListener;
import javax.swing.event.DocumentEvent;
import javax.swing.event.DocumentListener;
import javax.swing.text.AbstractDocument;
import javax.swing.text.AttributeSet;
import javax.swing.text.BadLocationException;
import javax.swing.text.DocumentFilter;
import javax.swing.text.Element;
import javax.swing.undo.UndoManager;
import parser.Parser;
import java.awt.*;
import java.awt.event.*;
import java.util.Scanner;
import java.io.*;

import lexer.Lexer;

/**
 * IDE didática do compilador μC.
 *
 * <p>
 * Editor Swing simples que permite abrir, editar, salvar e compilar programas
 * μC. A compilação dispara o {@link Lexer} e o {@link Parser} e exibe o
 * resultado no painel lateral de abas (Código MVP, Tokens, Análise Sintática
 * e Erros).
 * </p>
 *
 * <p>
 * Recursos:
 * </p>
 * <ul>
 * <li>Editor com numeração de linhas, syntax highlighting e zoom.</li>
 * <li>Menus Arquivo, Editar, Compilar e Ajuda (atalhos Ctrl+N/O/S/Z/Y/Q, F9,
 * mnemônicos Alt+A/E/C/J).</li>
 * <li>Desfazer/Refazer (UndoManager).</li>
 * <li>Barra de status com código da disciplina ECOI2219 e estatísticas de
 * compilação.</li>
 * <li>Erros clicáveis no painel lateral, com navegação à linha.</li>
 * </ul>
 *
 * @author Walter Aoiama Nagai
 */
public class Editor extends JFrame implements ActionListener {
	/** Identificador de serialização (compatibilidade binária). */
	private static final long serialVersionUID = 1L;
	/** Painel rolável do editor de código. */
	private JScrollPane jsp;
	/** Régua de números de linha (cabeçalho de linha do editor). */
	private JTextArea lines;
	/** Área de edição do código-fonte μC. */
	private JTextPane textArea;
	/** Motor de syntax highlighting ligado ao {@link #textArea}. */
	private SyntaxHighlighter highlighter;
	/** Histórico de edições para Desfazer/Refazer. */
	private UndoManager undoManager;
	/** Caminho do arquivo atualmente aberto (vazio = sem nome). */
	private String filename;
	/** Barra de menus da janela. */
	private JMenuBar menuBar;
	/** Menu Arquivo. */
	private JMenu file;
	/** Item Sair do menu Arquivo. */
	private JMenuItem exitItem;
	/** Item Novo arquivo. */
	private JMenuItem newFile;
	/** Item Abrir arquivo. */
	private JMenuItem openFile;
	/** Item Salvar arquivo. */
	private JMenuItem saveFile;
	/** Menu Editar. */
	private JMenu edit;
	/** Item Desfazer. */
	private JMenuItem undoItem;
	/** Item Refazer. */
	private JMenuItem redoItem;
	/** Menu Compilar. */
	private JMenu action;
	/** Item Compilar o programa. */
	private JMenuItem compile;
	/** Menu Ajuda. */
	private JMenu help;
	/** Item Sobre. */
	private JMenuItem aboutItem;
	/** Item Gramática μC. */
	private JMenuItem grammarItem;
	/** Item Atalhos de teclado. */
	private JMenuItem shortcutsItem;
	/** Barra de status inferior. */
	private JLabel statusBar;
	/** Barra de ferramentas superior. */
	private JToolBar toolBar;
	/** Botão Compilar. */
	private JButton compileButton;
	/** Botão Novo. */
	private JButton newButton;
	/** Botão Abrir. */
	private JButton openButton;
	/** Botão Salvar. */
	private JButton saveButton;
	/** Seletor de tamanho de fonte. */
	private JComboBox<Integer> fontSizeCombo;
	/** Seletor de largura de tabulação (2, 4 ou 8 espaços). */
	private JComboBox<Integer> tabSizeCombo;
	/** Largura da tabulação em espaços em branco (padrão: 4). */
	private int tabWidth = 4;
	/** Divisor horizontal entre editor e painel de saída. */
	private JSplitPane splitPane;
	/** Abas do painel de saída (MVP, tokens, AST, erros...). */
	private JTabbedPane outputTabs;
	/** Área de texto da aba Código MVP. */
	private JTextArea mvpArea;
	/** Lista de erros clicável da aba Erros. */
	private JList<String> errorList;
	/** Modelo de dados da lista de erros. */
	private DefaultListModel<String> errorModel;
	/** Área de texto da aba Tokens (Texto). */
	private JTextArea tokenArea;
	/** Painel da aba Tokens (Tabela). */
	private TokenTablePanel tokenTablePanel;
	/** Área de texto da aba Análise Sintática. */
	private JTextArea parseArea;
	/** Painel da aba Árvore Sintática (AST). */
	private ASTPanel astPanel;
	/** Indica alterações não salvas no editor. */
	private boolean dirty;
	/** Suprime o marcador de sujo durante o carregamento de arquivo. */
	private boolean loading;
	/** Tamanho base da fonte do editor, proporcional à resolução do desktop. */
	private int baseFontSize = 14;
	/** Tamanho da fonte dos menus, proporcional à resolução do desktop. */
	private int menuFontSize = 13;
	/** Versão do editor. */
	private static final String VERSION = "v1.4";
	/** Título da janela, com a versão. */
	private static final String title = "uC Editor " + VERSION;
	/** Texto padrão da barra de status, com dica de primeiro uso. */
	private static final String STATUS_HINT = " ECOI2219 - Compiladores - UNIFEI - Campus Avançado de Itabira — digite um programa μC ou abra um arquivo (F9 compila)";

	/**
	 * Cria a janela principal e inicializa todos os componentes.
	 */
	public Editor() {
		initComponents();
		createWindow();
		optionsMenu();
		toolbar();
		notepad();
		outputPanel();
		statusBar();
	}

	/**
	 * Instancia todos os componentes Swing e modelos de dados.
	 */
	private void initComponents() {
		jsp = new JScrollPane();
		lines = new JTextArea("1");
		textArea = new JTextPane();
		highlighter = new SyntaxHighlighter(textArea);
		undoManager = new UndoManager();
		menuBar = new JMenuBar();
		file = new JMenu();
		newFile = new JMenuItem();
		openFile = new JMenuItem();
		saveFile = new JMenuItem();
		exitItem = new JMenuItem();
		edit = new JMenu();
		undoItem = new JMenuItem();
		redoItem = new JMenuItem();
		action = new JMenu();
		compile = new JMenuItem();
		help = new JMenu();
		aboutItem = new JMenuItem();
		grammarItem = new JMenuItem();
		shortcutsItem = new JMenuItem();
		statusBar = new JLabel();
		toolBar = new JToolBar();
		compileButton = new JButton("Compilar");
		newButton = new JButton("Novo");
		openButton = new JButton("Abrir");
		saveButton = new JButton("Salvar");
		fontSizeCombo = new JComboBox<Integer>();
		tabSizeCombo = new JComboBox<Integer>();
		splitPane = new JSplitPane(JSplitPane.HORIZONTAL_SPLIT);
		outputTabs = new JTabbedPane();
		mvpArea = new JTextArea();
		errorModel = new DefaultListModel<String>();
		errorList = new JList<String>(errorModel);
		tokenArea = new JTextArea();
		tokenTablePanel = new TokenTablePanel();
		parseArea = new JTextArea();
		astPanel = new ASTPanel();
		dirty = false;
		filename = "";
	}

	/**
	 * Configura a janela: tamanho adaptativo (720p+), centralizado, layout e
	 * operação de fechamento.
	 */
	private void createWindow() {
		Dimension dim = Toolkit.getDefaultToolkit().getScreenSize();
		setTitle(title);
		// tamanho adaptativo: pelo menos 1024x640, até 80%x85% da tela
		int width = Math.max(1024, (int) (dim.width * 0.8));
		int height = Math.max(640, (int) (dim.height * 0.85));
		setSize(width, height);
		// tamanho mínimo para garantir usabilidade em 720p
		setMinimumSize(new Dimension(1024, 640));
		int winX = Math.max(0, (dim.width - width) / 2);
		int winY = Math.max(0, (dim.height - height) / 2);
		setLocation(winX, winY);
		setLayout(new BorderLayout());
		setDefaultCloseOperation(DO_NOTHING_ON_CLOSE);
		// intercepta o fechamento da janela (X) para verificar alterações
		// não salvas
		addWindowListener(new WindowAdapter() {
			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Pergunta sobre alterações não salvas antes de fechar (mesmo
			 * fluxo do item Arquivo → Sair).
			 * </p>
			 */
			@Override
			public void windowClosing(WindowEvent e) {
				closeFileItem();
			}
		});
		// fonte proporcional à área do desktop: 16pt em 1080p, escala linear
		baseFontSize = Math.max(14, Math.min(24, (int) (dim.height / 66.0)));
		// fonte dos menus: 15pt em 1080p, escala linear (um pouco menor que
		// a do editor para hierarquia visual)
		menuFontSize = Math.max(12, Math.min(20, (int) (dim.height / 72.0)));
	}

	/**
	 * Monta os menus Arquivo, Editar, Compilar e Ajuda com itens e atalhos
	 * de teclado.
	 */
	private void optionsMenu() {
		setJMenuBar(menuBar);
		Font menuFont = new Font("Arial", Font.PLAIN, menuFontSize);
		menuBar.setFont(menuFont);
		file.setFont(menuFont);
		edit.setFont(menuFont);
		action.setFont(menuFont);
		help.setFont(menuFont);
		newFile.setFont(menuFont);
		openFile.setFont(menuFont);
		saveFile.setFont(menuFont);
		undoItem.setFont(menuFont);
		redoItem.setFont(menuFont);
		compile.setFont(menuFont);
		aboutItem.setFont(menuFont);
		grammarItem.setFont(menuFont);
		shortcutsItem.setFont(menuFont);
		exitItem.setFont(menuFont);
		menuBar.add(file);
		menuBar.add(edit);
		menuBar.add(action);
		file.setText("Arquivo");
		file.setMnemonic(KeyEvent.VK_A);
		newFile.setText("Novo");
		newFile.addActionListener(this);
		newFile.setAccelerator(KeyStroke.getKeyStroke(KeyEvent.VK_N, InputEvent.CTRL_DOWN_MASK));
		file.add(newFile);
		openFile.setText("Abrir");
		openFile.addActionListener(this);
		openFile.setAccelerator(KeyStroke.getKeyStroke(KeyEvent.VK_O, InputEvent.CTRL_DOWN_MASK));
		file.add(openFile);
		saveFile.setText("Salvar");
		saveFile.addActionListener(this);
		saveFile.setAccelerator(KeyStroke.getKeyStroke(KeyEvent.VK_S, InputEvent.CTRL_DOWN_MASK));
		file.add(saveFile);
		file.addSeparator();
		exitItem.setText("Sair");
		exitItem.addActionListener(this);
		exitItem.setAccelerator(KeyStroke.getKeyStroke(KeyEvent.VK_Q, InputEvent.CTRL_DOWN_MASK));
		file.add(exitItem);
		edit.setText("Editar");
		edit.setMnemonic(KeyEvent.VK_E);
		undoItem.setText("Desfazer");
		undoItem.addActionListener(this);
		undoItem.setAccelerator(KeyStroke.getKeyStroke(KeyEvent.VK_Z, InputEvent.CTRL_DOWN_MASK));
		undoItem.setEnabled(false);
		edit.add(undoItem);
		redoItem.setText("Refazer");
		redoItem.addActionListener(this);
		redoItem.setAccelerator(KeyStroke.getKeyStroke(KeyEvent.VK_Y, InputEvent.CTRL_DOWN_MASK));
		redoItem.setEnabled(false);
		edit.add(redoItem);
		action.setText("Compilar");
		action.setMnemonic(KeyEvent.VK_C);
		compile.setText("Compilar");
		compile.addActionListener(this);
		compile.setAccelerator(KeyStroke.getKeyStroke(KeyEvent.VK_F9, 0));
		action.add(compile);
		help.setText("Ajuda");
		help.setMnemonic(KeyEvent.VK_J);
		aboutItem.setText("Sobre");
		aboutItem.addActionListener(this);
		help.add(aboutItem);
		grammarItem.setText("Gramática μC");
		grammarItem.addActionListener(this);
		help.add(grammarItem);
		shortcutsItem.setText("Atalhos de teclado");
		shortcutsItem.addActionListener(this);
		help.add(shortcutsItem);
		menuBar.add(help);
	}

	/**
	 * Monta a barra de ferramentas com os botões de arquivo, compilar e o
	 * seletor de tamanho de fonte.
	 */
	private void toolbar() {
		Font toolFont = new Font("Arial", Font.PLAIN, menuFontSize);
		toolBar.setFloatable(false);

		// botões de arquivo (ícone + rótulo + tooltip)
		newButton.setIcon(ThemeManager.createIcon("new"));
		newButton.setToolTipText("Novo arquivo (Ctrl+N)");
		newButton.setFont(toolFont);
		newButton.addActionListener(this);
		toolBar.add(newButton);
		openButton.setIcon(ThemeManager.createIcon("open"));
		openButton.setToolTipText("Abrir arquivo (Ctrl+O)");
		openButton.setFont(toolFont);
		openButton.addActionListener(this);
		toolBar.add(openButton);
		saveButton.setIcon(ThemeManager.createIcon("save"));
		saveButton.setToolTipText("Salvar arquivo (Ctrl+S)");
		saveButton.setFont(toolFont);
		saveButton.addActionListener(this);
		toolBar.add(saveButton);
		toolBar.addSeparator();

		// botão compilar
		compileButton.setMnemonic(KeyEvent.VK_F9);
		compileButton.setToolTipText("Compilar o programa (F9)");
		compileButton.setIcon(ThemeManager.createIcon("compile"));
		compileButton.setFont(toolFont);
		compileButton.addActionListener(this);
		toolBar.add(compileButton);
		toolBar.addSeparator();

		// seletor de tamanho de fonte (8 a 32 pt, com o tamanho base marcado)
		for (int size = 8; size <= 32; size += 2)
			fontSizeCombo.addItem(Integer.valueOf(size));
		fontSizeCombo.setSelectedItem(Integer.valueOf(baseFontSize));
		fontSizeCombo.setToolTipText("Tamanho da fonte do editor");
		fontSizeCombo.setFont(toolFont);
		// largura compacta: apenas o valor numérico + seta
		fontSizeCombo.setMaximumSize(new Dimension(70, 30));
		fontSizeCombo.setPreferredSize(new Dimension(70, 30));
		fontSizeCombo.addActionListener(e -> {
			Object sel = fontSizeCombo.getSelectedItem();
			if (sel instanceof Integer)
				setFontSize(((Integer) sel).intValue());
		});
		JLabel fonteLabel = new JLabel(" Fonte: ");
		fonteLabel.setFont(toolFont);
		toolBar.add(fonteLabel);
		toolBar.add(fontSizeCombo);
		toolBar.addSeparator();

		// seletor de largura de tabulação (2, 4 ou 8 espaços)
		tabSizeCombo.addItem(Integer.valueOf(2));
		tabSizeCombo.addItem(Integer.valueOf(4));
		tabSizeCombo.addItem(Integer.valueOf(8));
		tabSizeCombo.setSelectedItem(Integer.valueOf(tabWidth));
		tabSizeCombo.setToolTipText("Largura da tabulação (espaços)");
		tabSizeCombo.setFont(toolFont);
		tabSizeCombo.setMaximumSize(new Dimension(60, 30));
		tabSizeCombo.setPreferredSize(new Dimension(60, 30));
		tabSizeCombo.addActionListener(e -> {
			Object sel = tabSizeCombo.getSelectedItem();
			if (sel instanceof Integer) {
				tabWidth = ((Integer) sel).intValue();
				textArea.getDocument().putProperty("tabSize", tabWidth);
			}
		});
		JLabel tabLabel = new JLabel(" Tab: ");
		tabLabel.setFont(toolFont);
		toolBar.add(tabLabel);
		toolBar.add(tabSizeCombo);
		this.add(toolBar, BorderLayout.NORTH);
	}

	/**
	 * Aplica um tamanho de fonte ao editor e à régua de linhas.
	 *
	 * @param size
	 *            tamanho em pontos
	 */
	private void setFontSize(int size) {
		Font current = textArea.getFont();
		textArea.setFont(new Font(current.getFamily(), current.getStyle(),
				size));
		lines.setFont(new Font(lines.getFont().getFamily(), lines.getFont()
				.getStyle(), size));
		Font outputFont = new Font("Courier", Font.PLAIN, size);
		mvpArea.setFont(outputFont);
		tokenArea.setFont(outputFont);
		parseArea.setFont(outputFont);
		errorList.setFont(outputFont);
		if (tokenTablePanel != null) {
			tokenTablePanel.setFontSize(size);
		}
	}

	/**
	 * Configura o corpo do editor: área de texto, régua de linhas e listener
	 * de mudanças.
	 */
	private void notepad() {
		highlighter.applyMonoFont(baseFontSize);
		// largura de exibição de eventuais tabs restantes (ex.: colagem)
		textArea.getDocument().putProperty("tabSize", tabWidth);
		// converte todo \t inserido (tecla Tab, colagem, abertura de arquivo,
		// indentação automática) em espaços em branco
		((AbstractDocument) textArea.getDocument())
				.setDocumentFilter(new TabFilter());
		// desfazer/refazer: registra o UndoManager no documento
		textArea.getDocument().addUndoableEditListener(undoManager);
		// régua de linhas com a MESMA família e tamanho da fonte do editor
		lines.setFont(new Font(highlighter.getMonoFontFamily(), Font.PLAIN,
				baseFontSize));
		lines.setBackground(Color.LIGHT_GRAY);
		lines.setEditable(false);
		// destaque da linha atual (agendado para fora da notificação do
		// documento, pois mutar o StyledDocument durante um evento de
		// insertUpdate/removeUpdate é proibido pelo Swing)
		textArea.addCaretListener(new CaretListener() {
			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Agenda o destaque da linha do caret para fora da notificação
			 * do documento (mutar o {@link StyledDocument} durante um evento
			 * é proibido pelo Swing).
			 * </p>
			 */
			@Override
			public void caretUpdate(CaretEvent e) {
				final int dot = e.getDot();
				SwingUtilities.invokeLater(new Runnable() {
					/**
					 * {@inheritDoc}
					 *
					 * <p>
					 * Aplica o realce da linha corrente após o caret
					 * estabilizar.
					 * </p>
					 */
					@Override
					public void run() {
						highlighter.highlightCurrentLine(dot);
					}
				});
			}
		});
		// indentação automática: Enter copia a indentação da linha anterior
		textArea.getInputMap().put(
				KeyStroke.getKeyStroke(KeyEvent.VK_ENTER, 0),
				"insert-break");
		textArea.getActionMap().put("insert-break", new AbstractAction() {
			private static final long serialVersionUID = 1L;

			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Insere quebra de linha copiando os espaços/tabs de indentação
			 * da linha anterior (auto-indentação).
			 * </p>
			 */
			@Override
			public void actionPerformed(ActionEvent e) {
				int caret = textArea.getCaretPosition();
				Element root = textArea.getDocument()
						.getDefaultRootElement();
				int lineIndex = root.getElementIndex(caret);
				String indent = "";
				if (lineIndex > 0) {
					try {
						int prevStart = root.getElement(lineIndex - 1)
								.getStartOffset();
						int prevEnd = root.getElement(lineIndex - 1)
								.getEndOffset();
						String prev = textArea.getDocument().getText(prevStart,
								prevEnd - prevStart);
						for (int i = 0; i < prev.length(); i++) {
							char c = prev.charAt(i);
							if (c == ' ' || c == '\t')
								indent += c;
							else
								break;
						}
					} catch (Exception ex) {
						// ignora
					}
				}
				try {
					textArea.getDocument().insertString(caret, "\n" + indent,
							null);
				} catch (Exception ex) {
					// ignora
				}
			}
		});
		// zoom de fonte: Ctrl+ / Ctrl- / Ctrl+0
		textArea.getInputMap().put(
				KeyStroke.getKeyStroke(KeyEvent.VK_PLUS, InputEvent.CTRL_DOWN_MASK),
				"zoom-in");
		textArea.getInputMap().put(
				KeyStroke.getKeyStroke(KeyEvent.VK_EQUALS, InputEvent.CTRL_DOWN_MASK),
				"zoom-in");
		textArea.getInputMap().put(
				KeyStroke.getKeyStroke(KeyEvent.VK_MINUS, InputEvent.CTRL_DOWN_MASK),
				"zoom-out");
		textArea.getInputMap().put(
				KeyStroke.getKeyStroke(KeyEvent.VK_0, InputEvent.CTRL_DOWN_MASK),
				"zoom-reset");
		textArea.getActionMap().put("zoom-in", new AbstractAction() {
			private static final long serialVersionUID = 1L;

			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Aumenta a fonte do editor em um passo.
			 * </p>
			 */
			@Override
			public void actionPerformed(ActionEvent e) {
				zoomFont(1);
			}
		});
		textArea.getActionMap().put("zoom-out", new AbstractAction() {
			private static final long serialVersionUID = 1L;

			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Diminui a fonte do editor em um passo.
			 * </p>
			 */
			@Override
			public void actionPerformed(ActionEvent e) {
				zoomFont(-1);
			}
		});
		textArea.getActionMap().put("zoom-reset", new AbstractAction() {
			private static final long serialVersionUID = 1L;

			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Restaura o tamanho base da fonte do editor.
			 * </p>
			 */
			@Override
			public void actionPerformed(ActionEvent e) {
				zoomFont(0);
			}
		});
		textArea.getDocument().addDocumentListener(new DocumentListener() {
			/**
			 * Reconstrói a régua de linhas até a linha do caret.
			 *
			 * @return texto numerado da régua
			 */
			public String getText() {
				int caretPosition = textArea.getDocument().getLength();
				Element root = textArea.getDocument().getDefaultRootElement();
				StringBuilder sb = new StringBuilder();
				String sep = System.getProperty("line.separator");
				for (int i = 1; i < root.getElementIndex(caretPosition) + 2; i++) {
					sb.append(i).append(sep);
				}
				return sb.toString();
			}

			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Atualiza a régua, agenda a sincronização de Desfazer/Refazer e
			 * marca o documento como não salvo (exceto durante carregamento).
			 * </p>
			 */
			@Override
			public void removeUpdate(DocumentEvent arg0) {
				lines.setText(getText());
				// agendado: o UndoableEdit ainda não foi notificado ao UndoManager
				// (DocumentListeners rodam antes dos UndoableEditListeners)
				SwingUtilities.invokeLater(new Runnable() {
					/**
					 * {@inheritDoc}
					 *
					 * <p>
					 * Reavalia os estados de Desfazer/Refazer após o
					 * UndoManager processar a remoção.
					 * </p>
					 */
					@Override
					public void run() {
						updateUndoRedoState();
					}
				});
				if (loading)
					return;
				dirty = true;
				setTitle(title + " - " + filename + " *");
				if (textArea.getDocument().getLength() == 0)
					statusBar.setText(STATUS_HINT);
			}

			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Atualiza a régua, agenda a sincronização de Desfazer/Refazer e
			 * marca o documento como não salvo (exceto durante carregamento).
			 * </p>
			 */
			@Override
			public void insertUpdate(DocumentEvent arg0) {
				lines.setText(getText());
				SwingUtilities.invokeLater(new Runnable() {
					/**
					 * {@inheritDoc}
					 *
					 * <p>
					 * Reavalia os estados de Desfazer/Refazer após o
					 * UndoManager processar a inserção.
					 * </p>
					 */
					@Override
					public void run() {
						updateUndoRedoState();
					}
				});
				if (loading)
					return;
				dirty = true;
				setTitle(title + " - " + filename + " *");
			}

			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Mudança de atributos (ex.: reestilização do
			 * {@link SyntaxHighlighter} via {@code setCharacterAttributes}),
			 * não de conteúdo: atualiza apenas a régua de linhas, sem marcar
			 * o arquivo como não salvo.
			 * </p>
			 */
			@Override
			public void changedUpdate(DocumentEvent arg0) {
				// mudança de atributos (ex.: reestilização do SyntaxHighlighter
				// via setCharacterAttributes), não de conteúdo: atualiza apenas a
				// régua de linhas, sem marcar o arquivo como não salvo
				lines.setText(getText());
			}
		});
		jsp.getViewport().add(textArea);
		jsp.setRowHeaderView(lines);
		jsp.setVerticalScrollBarPolicy(JScrollPane.VERTICAL_SCROLLBAR_ALWAYS);
	}

	/**
	 * Monta o painel de saída com abas de texto ("Código MVP", "Tokens (Texto)",
	 * "Análise Sintática") e visuais ("Tokens (Tabela)", "Árvore Sintática (AST)",
	 * "Erros"), ao lado do editor em um divisor vertical.
	 */
	private void outputPanel() {
		Font outputFont = new Font("Courier", Font.PLAIN, baseFontSize);
		mvpArea.setEditable(false);
		mvpArea.setFont(outputFont);
		tokenArea.setEditable(false);
		tokenArea.setFont(outputFont);
		parseArea.setEditable(false);
		parseArea.setFont(outputFont);
		errorList.setFont(outputFont);
		tokenTablePanel.setFontSize(baseFontSize);
		// interface do ASTPanel (botões, rótulos) acompanha o tamanho dos
		// menus, não o zoom do editor
		astPanel.setUiFontSize(menuFontSize);
		outputTabs.setFont(new Font("Arial", Font.PLAIN, menuFontSize));
		errorList.setSelectionMode(ListSelectionModel.SINGLE_SELECTION);
		// clique no erro leva o cursor à linha correspondente
		errorList.addListSelectionListener(e -> {
			if (!e.getValueIsAdjusting() && errorList.getSelectedIndex() >= 0) {
				String msg = errorList.getSelectedValue();
				int line = parseErrorLine(msg);
				if (line > 0) {
					gotoLine(line);
					highlighter.highlightErrorLine(line);
				}
			}
		});

		// clique na tabela de tokens destaca a linha no editor
		tokenTablePanel.setTokenSelectionListener(token -> {
			if (token != null) {
				gotoLine(token.getLine());
				highlighter.highlightErrorLine(token.getLine());
			}
		});

		// clique em nó da AST destaca a linha no editor
		astPanel.setNodeSelectionListener(node -> {
			if (node != null) {
				gotoLine(node.getLine());
				highlighter.highlightErrorLine(node.getLine());
			}
		});

		outputTabs.addTab("Código MVP", new JScrollPane(mvpArea));
		outputTabs.addTab("Tokens (Tabela)", tokenTablePanel);
		outputTabs.addTab("Tokens (Texto)", new JScrollPane(tokenArea));
		outputTabs.addTab("Análise Sintática", new JScrollPane(parseArea));
		outputTabs.addTab("Árvore Sintática (AST)", astPanel);
		outputTabs.addTab("Erros", new JScrollPane(errorList));
		splitPane.setLeftComponent(jsp);
		splitPane.setRightComponent(outputTabs);
		splitPane.setResizeWeight(0.60);
		splitPane.setDividerLocation(0.60);
		this.add(splitPane, BorderLayout.CENTER);
	}

	/**
	 * Extrai o número da linha de uma mensagem de erro nos formatos
	 * {@code line N: ...} ou {@code linha N: ...}.
	 *
	 * @param message
	 *            mensagem de erro
	 * @return número da linha, ou -1 se não for possível extrair
	 */
	private int parseErrorLine(String message) {
		if (message == null)
			return -1;
		int prefixLen = -1;
		if (message.startsWith("line "))
			prefixLen = 5;
		else if (message.startsWith("linha "))
			prefixLen = 6;
		if (prefixLen < 0)
			return -1;
		try {
			int end = message.indexOf(':', prefixLen);
			if (end < 0)
				return -1;
			return Integer.parseInt(message.substring(prefixLen, end).trim());
		} catch (NumberFormatException e) {
			return -1;
		}
	}

	/**
	 * Move o cursor para o início de uma linha (1-based).
	 *
	 * @param line
	 *            número da linha
	 */
	private void gotoLine(int line) {
		Element root = textArea.getDocument().getDefaultRootElement();
		if (line < 1 || line > root.getElementCount())
			return;
		int offset = root.getElement(line - 1).getStartOffset();
		textArea.setCaretPosition(offset);
		textArea.requestFocusInWindow();
	}

	/**
	 * Adiciona a barra de status na parte inferior da janela.
	 */
	private void statusBar() {
		statusBar.setFont(new Font("Arial", Font.PLAIN, menuFontSize));
		statusBar.setText(STATUS_HINT);
		this.add(statusBar, BorderLayout.SOUTH);
	}

	/**
	 * Trata os eventos dos menus e da toolbar.
	 *
	 * @param e
	 *            evento de ação
	 */
	public void actionPerformed(ActionEvent e) {
		if (e.getSource() == newFile || e.getSource() == newButton)
			newFileItem();
		else if (e.getSource() == openFile || e.getSource() == openButton)
			openFileItem();
		else if (e.getSource() == saveFile || e.getSource() == saveButton)
			saveFileItem();
		else if (e.getSource() == exitItem)
			closeFileItem();
		else if (e.getSource() == undoItem)
			undo();
		else if (e.getSource() == redoItem)
			redo();
		else if (e.getSource() == compile || e.getSource() == compileButton)
			compileItem();
		else if (e.getSource() == aboutItem)
			showAbout();
		else if (e.getSource() == grammarItem)
			showGrammar();
		else if (e.getSource() == shortcutsItem)
			showShortcuts();
		else if (e.getActionCommand() != null
				&& e.getActionCommand().equals("zoom-in"))
			zoomFont(1);
		else if (e.getActionCommand() != null
				&& e.getActionCommand().equals("zoom-out"))
			zoomFont(-1);
		else if (e.getActionCommand() != null
				&& e.getActionCommand().equals("zoom-reset"))
			zoomFont(0);
	}

	/**
	 * Desfaz a última edição.
	 */
	private void undo() {
		if (undoManager.canUndo())
			undoManager.undo();
		updateUndoRedoState();
	}

	/**
	 * Refaz a última edição desfeita.
	 */
	private void redo() {
		if (undoManager.canRedo())
			undoManager.redo();
		updateUndoRedoState();
	}

	/**
	 * Habilita ou desabilita os itens Desfazer/Refazer conforme o histórico
	 * de edições (convenção desktop: itens sem ação ficam acinzentados).
	 */
	private void updateUndoRedoState() {
		undoItem.setEnabled(undoManager.canUndo());
		redoItem.setEnabled(undoManager.canRedo());
	}

	/**
	 * Ajusta o tamanho da fonte do editor.
	 *
	 * @param delta
	 *            incremento em pontos (1 ou -1), ou 0 para restaurar o
	 *            tamanho base proporcional à resolução
	 */
	private void zoomFont(int delta) {
		Font current = textArea.getFont();
		int size = current.getSize();
		if (delta == 0)
			size = baseFontSize;
		else
			size = Math.max(8, Math.min(32, size + delta));
		setFontSize(size);
		// sincroniza o seletor da toolbar com o novo tamanho
		fontSizeCombo.setSelectedItem(Integer.valueOf(size));
	}

	/**
	 * Exibe uma mensagem em diálogo centralizado sobre a janela do editor.
	 *
	 * @param message
	 *            conteúdo da mensagem (String ou componente, ex. JScrollPane)
	 * @param title
	 *            título do diálogo
	 * @param type
	 *            tipo de mensagem (constante de {@link JOptionPane})
	 */
	private void showMessage(Object message, String title, int type) {
		JOptionPane pane = new JOptionPane(message, type);
		JDialog dialog = pane.createDialog(this, title);
		dialog.setLocationRelativeTo(this);
		dialog.setVisible(true);
	}

	/**
	 * Exibe uma confirmação em diálogo centralizado sobre a janela do editor.
	 *
	 * @param message
	 *            texto da pergunta
	 * @param title
	 *            título do diálogo
	 * @param optionType
	 *            opções (constante de {@link JOptionPane})
	 * @return a opção escolhida (constante de {@link JOptionPane})
	 */
	private int showConfirm(String message, String title, int optionType) {
		JOptionPane pane = new JOptionPane(message,
				JOptionPane.QUESTION_MESSAGE, optionType);
		JDialog dialog = pane.createDialog(this, title);
		dialog.setLocationRelativeTo(this);
		dialog.setVisible(true);
		Object selected = pane.getValue();
		if (selected instanceof Integer)
			return ((Integer) selected).intValue();
		return JOptionPane.CLOSED_OPTION;
	}

	/**
	 * Fecha a aplicação, avisando se houver alterações não salvas.
	 */
	private void closeFileItem() {
		if (dirty) {
			int opt = showConfirm(
					"O arquivo tem alterações não salvas. Salvar antes de sair?",
					"Sair", JOptionPane.YES_NO_CANCEL_OPTION);
			if (opt == JOptionPane.YES_OPTION) {
				saveFileItem();
				if (dirty)
					return; // salvamento cancelado
			} else if (opt != JOptionPane.NO_OPTION)
				return; // cancelou
		}
		dispose();
	}

	/**
	 * Limpa o editor para criar um novo arquivo, oferecendo salvar antes se
	 * houver alterações não salvas.
	 */
	private void newFileItem() {
		if (dirty) {
			int opt = showConfirm(
					"O arquivo tem alterações não salvas. Salvar antes de limpar?",
					"Novo arquivo", JOptionPane.YES_NO_CANCEL_OPTION);
			if (opt == JOptionPane.YES_OPTION) {
				saveFileItem();
				if (dirty)
					return; // salvamento cancelado
			} else if (opt != JOptionPane.NO_OPTION)
				return; // cancelou
		}
		filename = "";
		textArea.setText("");
		mvpArea.setText("");
		tokenArea.setText("");
		tokenTablePanel.clear();
		parseArea.setText("");
		astPanel.clear();
		errorModel.clear();
		dirty = false;
		undoManager.discardAllEdits();
		updateUndoRedoState();
		setTitle(title);
	}

	/**
	 * Abre um arquivo de texto no editor.
	 */
	private void openFileItem() {
		JFileChooser open = new JFileChooser();
		int option = open.showOpenDialog(this);
		if (option == JFileChooser.APPROVE_OPTION)
			openFile(open.getSelectedFile());
	}

	/**
	 * Carrega um arquivo no editor e atualiza o estado da janela.
	 * 
	 * <p>
	 * Usado tanto pelo menu Arquivo → Abrir quanto pela linha de comando
	 * ({@code java -jar uc-compilador.jar arquivo.uc}).
	 * </p>
	 * 
	 * @param file
	 *            arquivo a carregar
	 */
	public void openFile(File file) {
		loading = true;
		textArea.setText("");
		filename = file.getPath();
		try (Scanner scan = new Scanner(new FileReader(filename))) {
			while (scan.hasNext())
				textArea.setText(textArea.getText() + scan.nextLine() + "\n");
		} catch (Exception ex) {
			showMessage(ex.getMessage(), "Erro ao abrir arquivo",
					JOptionPane.ERROR_MESSAGE);
		}
		loading = false;
		// o DocumentListener só reestiliza a linha alterada; ao abrir um
		// arquivo é preciso repintar tudo (inclui estado de comentário
		// de bloco multilinha)
		highlighter.rehighlightAll();
		dirty = false;
		undoManager.discardAllEdits();
		updateUndoRedoState();
		setTitle(title + " - " + filename);
	}

	/**
	 * Salva o conteúdo do editor no arquivo atual.
	 */
	private void saveFileItem() {
		if (filename.equals("")) {
			JFileChooser save = new JFileChooser();
			int option = save.showSaveDialog(this);
			if (option == JFileChooser.APPROVE_OPTION) {
				filename = save.getSelectedFile().getPath();
			}
		} else {
			try (BufferedWriter out = new BufferedWriter(new FileWriter(filename))) {
				out.write(textArea.getText());
				dirty = false;
				setTitle(title + " - " + filename);
			} catch (Exception ex) {
				showMessage(ex.getMessage(), "Erro ao salvar arquivo",
						JOptionPane.ERROR_MESSAGE);
			}
		}
		setTitle(title + " - " + filename);
	}

	/**
	 * Compila o conteúdo do editor e exibe o resultado no painel lateral.
	 *
	 * <p>
	 * Em caso de sucesso, mostra o código MVP na aba "Código MVP". Em caso de
	 * erro, exibe a mensagem na aba "Erros" (clicável, navega à linha). Nenhum
	 * diálogo modal é usado — o feedback fica no painel e na status bar.
	 * </p>
	 */
	private void compileItem() {
		Lexer lexer;
		try {
			lexer = new Lexer();
			if (!textArea.getText().isEmpty()) {
				long start = System.nanoTime();
				lexer.setInputText(textArea.getText());
				Parser parser = new Parser(lexer);
				parser.setGenerateCode(true);
				parser.setBuildAST(true);
				parser.program();
				long elapsedMs = (System.nanoTime() - start) / 1_000_000;

				// 1. Tokens em texto
				StringBuilder tokens = new StringBuilder();
				for (String t : lexer.tokenLog)
					tokens.append(t).append('\n');
				tokenArea.setText(tokens.toString());

				// 2. Tokens em tabela gráfica
				tokenTablePanel.setTokens(lexer.tokenInfoList);

				// 3. Análise sintática em texto
				StringBuilder prods = new StringBuilder();
				for (String p : parser.parseLog)
					prods.append(p).append('\n');
				parseArea.setText(prods.toString());

				// 4. Árvore sintática abstrata (AST)
				astPanel.setRoot(parser.getRootAST());

				if (parser.isParsingSuccessful()) {
					mvpArea.setText(readFile("mvpOutput.txt"));
					errorModel.clear();
					highlighter.highlightErrorLine(-1);
					if (outputTabs.getSelectedIndex() == 5) {
						outputTabs.setSelectedIndex(0);
					}
					int linesCount = textArea.getDocument()
							.getDefaultRootElement().getElementCount();
					statusBar.setText(" Compilado em " + elapsedMs + " ms · "
							+ lexer.tokenCount + " tokens · " + linesCount
							+ " linhas");
				}
			} else {
				statusBar.setText(" Nada para compilar: arquivo vazio");
			}
		} catch (Exception e1) {
			errorModel.clear();
			errorModel.addElement(e1.getMessage());
			outputTabs.setSelectedIndex(5);
			int line = parseErrorLine(e1.getMessage());
			if (line > 0)
				highlighter.highlightErrorLine(line);
			statusBar.setText(" Erro de compilação");
		}
	}

	/**
	 * Lê o conteúdo de um arquivo de texto.
	 *
	 * @param path
	 *            caminho do arquivo
	 * @return conteúdo do arquivo, ou mensagem de erro se não for legível
	 */
	private String readFile(String path) {
		try {
			return new String(java.nio.file.Files.readAllBytes(
					java.nio.file.Paths.get(path)));
		} catch (IOException e) {
			return "Não foi possível ler " + path;
		}
	}

	/**
	 * Exibe a caixa "Sobre" com informações do projeto.
	 */
	private void showAbout() {
		showMessage("Compilador μC — ECOI2219\n"
				+ "Editor " + VERSION + "\n"
				+ "UNIFEI — Campus Avançado de Itabira\n"
				+ "Editor didático para estudo de compiladores:\n"
				+ "análise léxica, sintática, semântica e geração MVP.",
				"Sobre", JOptionPane.INFORMATION_MESSAGE);
	}

	/**
	 * Exibe a gramática da linguagem μC em uma janela de texto.
	 */
	private void showGrammar() {
		String grammar = "Gramática μC v2.0\n"
				+ "==================\n\n"
				+ "program  -> block\n"
				+ "block    -> { decls stmts }\n"
				+ "decls    -> (type id ;)*\n"
				+ "type     -> basic (dims | # | λ) | record { decls }\n"
				+ "dims     -> ([ num ])+\n"
				+ "stmts    -> stmt stmts | λ\n"
				+ "stmt     -> loc = bool ;\n"
				+ "         | if ( bool ) stmt\n"
				+ "         | if ( bool ) stmt else stmt\n"
				+ "         | do stmt while ( bool );\n"
				+ "         | while ( bool ) stmt\n"
				+ "         | break ;\n"
				+ "         | print ( bool );\n"
				+ "         | read ( loc );\n"
				+ "         | block\n\n"
				+ "Expressões:\n"
				+ "loc      -> (# | λ) id (offset | field | λ)\n"
				+ "offset   -> ([ bool ])*\n"
				+ "field    -> (. factor)+\n"
				+ "bool     -> join (|| join)*\n"
				+ "join     -> equality (&& equality)*\n"
				+ "equality -> rel (== rel | != rel)*\n"
				+ "rel      -> expr (< | <= | > | >= expr)\n"
				+ "expr     -> term (+ term | - term)*\n"
				+ "term     -> unary (* unary | / unary)*\n"
				+ "unary    -> - unary | ! unary | factor\n"
				+ "factor   -> ( bool ) | & factor | # id | NUM | REAL\n"
				+ "         | true | false | id (offset | field)?\n\n"
				+ "Notas:\n"
				+ "  - Literais reais aceitam expoente (ex.: 1.5e3, 2.5E-2, 3.14e-2).\n"
				+ "  - Comentários: // até o fim da linha e /* bloco */ (não aninham).";
		JTextArea area = new JTextArea(grammar);
		area.setEditable(false);
		area.setFont(new Font("Monospaced", Font.PLAIN, baseFontSize));
		showMessage(new JScrollPane(area), "Gramática μC",
				JOptionPane.INFORMATION_MESSAGE);
	}

	/**
	 * Exibe a lista de atalhos de teclado.
	 */
	private void showShortcuts() {
		showMessage("Atalhos de teclado\n"
				+ "=================\n\n"
				+ "Ctrl+N   Novo arquivo\n"
				+ "Ctrl+O   Abrir arquivo\n"
				+ "Ctrl+S   Salvar arquivo\n"
				+ "Ctrl+Q   Sair\n"
				+ "Ctrl+Z   Desfazer\n"
				+ "Ctrl+Y   Refazer\n"
				+ "F9       Compilar\n"
				+ "Ctrl++   Aumentar fonte\n"
				+ "Ctrl+-   Diminuir fonte\n"
				+ "Ctrl+0   Restaurar fonte\n"
				+ "Alt+A/E/C/J  Menus (mnemônicos)\n"
				+ "Tab      Insere espaços (2/4/8, seletor na toolbar)",
				"Atalhos", JOptionPane.INFORMATION_MESSAGE);
	}

	/**
	 * Filtro de documento que substitui cada tabulação ({@code \t}) por
	 * espaços em branco em toda inserção: tecla Tab, colagem, abertura de
	 * arquivo e indentação automática. A largura em espaços é definida pelo
	 * seletor "Tab" da barra de ferramentas.
	 */
	private class TabFilter extends DocumentFilter {
		/**
		 * Cria o filtro de conversão de tabulação em espaços.
		 */
		public TabFilter() {
			// construtor explícito para documentação
		}

		/**
		 * Expande as tabulações do texto de entrada.
		 *
		 * @param text
		 *            texto com eventuais {@code \t}
		 * @return texto com as tabulações convertidas em espaços
		 */
		private String expandTabs(String text) {
			if (text == null || text.indexOf('\t') < 0)
				return text;
			StringBuilder sb = new StringBuilder(text.length() + 16);
			for (int i = 0; i < text.length(); i++) {
				char c = text.charAt(i);
				if (c == '\t') {
					for (int k = 0; k < tabWidth; k++)
						sb.append(' ');
				} else {
					sb.append(c);
				}
			}
			return sb.toString();
		}

				/**
		 * {@inheritDoc}
		 *
		 * <p>
		 * Converte as tabulações do texto inserido em espaços antes de
		 * encaminhar ao documento.
		 * </p>
		 */
		@Override
		public void insertString(FilterBypass fb, int offset, String text,
				AttributeSet attr) throws BadLocationException {
			fb.insertString(offset, expandTabs(text), attr);
		}

		/**
		 * {@inheritDoc}
		 *
		 * <p>
		 * Converte as tabulações do texto de substituição em espaços antes
		 * de encaminhar ao documento.
		 * </p>
		 */
		@Override
		public void replace(FilterBypass fb, int offset, int length,
				String text, AttributeSet attrs) throws BadLocationException {
			fb.replace(offset, length, expandTabs(text), attrs);
		}
	}
}
