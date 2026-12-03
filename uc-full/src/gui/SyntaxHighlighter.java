package gui;

import java.awt.Color;
import java.awt.Font;
import java.util.HashSet;
import java.util.Set;

import javax.swing.JTextPane;
import javax.swing.SwingUtilities;
import javax.swing.event.DocumentEvent;
import javax.swing.event.DocumentListener;
import javax.swing.text.BadLocationException;
import javax.swing.text.Element;
import javax.swing.text.SimpleAttributeSet;
import javax.swing.text.StyleConstants;
import javax.swing.text.StyledDocument;

/**
 * Realça a sintaxe da linguagem μC em um {@link JTextPane}.
 *
 * <p>
 * As cores refletem as categorias léxicas do compilador — palavras-chave,
 * tipos, números, operadores e comentários — transformando o editor em uma
 * aula visual de análise léxica. A reestilização é feita por linha alterada,
 * em {@code invokeLater}, para não travar a digitação.
 * </p>
 *
 * @author Walter Aoiama Nagai
 */
public class SyntaxHighlighter {

	/** Palavras-chave de controle da linguagem μC. */
	private static final Set<String> KEYWORDS = new HashSet<String>();
	/** Tipos básicos da linguagem μC. */
	private static final Set<String> TYPES = new HashSet<String>();
	/** Literais booleanos. */
	private static final Set<String> BOOLEANS = new HashSet<String>();

	static {
		KEYWORDS.add("if");
		KEYWORDS.add("else");
		KEYWORDS.add("while");
		KEYWORDS.add("do");
		KEYWORDS.add("break");
		KEYWORDS.add("print");
		KEYWORDS.add("read");
		KEYWORDS.add("record");
		TYPES.add("int");
		TYPES.add("float");
		TYPES.add("char");
		TYPES.add("bool");
		BOOLEANS.add("true");
		BOOLEANS.add("false");
	}

	/** Painel de texto cujo conteúdo é realçado. */
	private final JTextPane pane;
	/** Documento estilizado do painel de texto. */
	private final StyledDocument doc;

	/** Cor de palavras-chave. */
	private Color keywordColor = new Color(0x00, 0x00, 0xCC);
	/** Cor de tipos. */
	private Color typeColor = new Color(0x00, 0x80, 0x00);
	/** Cor de números. */
	private Color numberColor = new Color(0x99, 0x33, 0x00);
	/** Cor de operadores. */
	private Color operatorColor = new Color(0x80, 0x00, 0x80);
	/** Cor de comentários. */
	private Color commentColor = new Color(0x80, 0x80, 0x80);
	/** Cor de fundo da linha atual. */
	private Color currentLineColor = new Color(0xE8, 0xF0, 0xFE);
	/** Cor de fundo da linha com erro. */
	private Color errorLineColor = new Color(0xFD, 0xE0, 0xE0);
	/**
	 * Indica se a linha corrente está dentro de um comentário de bloco
	 * ({@code /* ... *&#47;}) iniciado em uma linha anterior. O estado é
	 * recalculado pela reestilização em ordem das linhas ({@link #highlightLine}).
	 */
	private boolean inBlockComment = false;
	/** Offset da linha atualmente destacada, ou -1 se nenhuma. */
	private int highlightedLineStart = -1;
	/** Índice da linha atualmente destacada, ou -1 se nenhuma. */
	private int highlightedLineIndex = -1;
	/** Número da linha com erro destacada, ou -1 se nenhuma. */
	private int errorLine = -1;
	/** Lista de famílias de fonte disponíveis, consultada uma única vez. */
	private static String[] availableFonts = null;
	/** Família monoespaçada escolhida para o editor. */
	private String monoFontFamily = "Monospaced";
	/** Offset pendente de reestilização (coalescing), ou -1 se nenhum. */
	private int pendingOffset = -1;
	/** Indica se já há um runnable de reestilização agendado. */
	private boolean highlightScheduled = false;
	/** Offset pendente do destaque de linha atual, ou -1 se nenhum. */
	private int pendingCaret = -1;
	/** Indica se já há um runnable de destaque de linha agendado. */
	private boolean caretScheduled = false;

	/**
	 * Cria o realçador e o vincula ao painel de texto.
	 *
	 * @param pane
	 *            o {@link JTextPane} a ser realçado
	 */
	public SyntaxHighlighter(JTextPane pane) {
		this.pane = pane;
		this.doc = pane.getStyledDocument();
		pane.getDocument().addDocumentListener(new DocumentListener() {
			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Agenda a reestilização da região inserida.
			 * </p>
			 */
			@Override
			public void insertUpdate(DocumentEvent e) {
				rehighlight(e);
			}

			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Agenda a reestilização da região removida.
			 * </p>
			 */
			@Override
			public void removeUpdate(DocumentEvent e) {
				rehighlight(e);
			}

			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Intencionalmente vazio: {@code changedUpdate} é disparado pelas
			 * próprias chamadas a {@code setCharacterAttributes} do realçador,
			 * o que criaria um ciclo infinito de reestilização.
			 * </p>
			 */
			@Override
			public void changedUpdate(DocumentEvent e) {
				// NÃO reestilizar aqui: changedUpdate é disparado pelas
				// próprias chamadas a setCharacterAttributes do realçador,
				// o que criaria um ciclo infinito de reestilização.
			}
		});
	}

	/**
	 * Agenda a reestilização da linha afetada, coalescendo múltiplas
	 * mudanças rápidas (digitação) em uma única passada.
	 *
	 * @param e
	 *            evento de documento
	 */
	private void rehighlight(DocumentEvent e) {
		pendingOffset = e.getOffset();
		if (highlightScheduled)
			return;
		highlightScheduled = true;
		SwingUtilities.invokeLater(new Runnable() {
			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Executa a passada de reestilização da linha pendente.
			 * </p>
			 */
			@Override
			public void run() {
				highlightScheduled = false;
				int offset = pendingOffset;
				pendingOffset = -1;
				if (offset < 0)
					return;
				int lineStart = 0;
				try {
					lineStart = doc.getDefaultRootElement()
							.getElementIndex(offset);
					lineStart = doc.getDefaultRootElement()
							.getElement(lineStart).getStartOffset();
				} catch (Exception ex) {
					lineStart = 0;
				}
				highlightLine(lineStart);
			}
		});
	}

	/**
	 * Realça uma linha inteira do documento.
	 *
	 * @param start
	 *            offset inicial da linha
	 */
	private void highlightLine(int start) {
		if (start == 0)
			inBlockComment = false; // nenhum bloco pode estar aberto antes do início
		int end = doc.getDefaultRootElement().getElement(
				doc.getDefaultRootElement().getElementIndex(start))
				.getEndOffset();
		try {
			String text = doc.getText(start, end - start);
			doc.setCharacterAttributes(start, end - start,
					new SimpleAttributeSet(), true);
			applyStyles(start, text);
		} catch (BadLocationException e) {
			// ignora: documento mudou durante a reestilização
		}
	}

	/**
	 * Destaca a linha que contém o cursor, removendo o destaque anterior.
	 *
	 * <p>
	 * Se o cursor permanecer na mesma linha, nada é refeito — evita
	 * reestilização desnecessária a cada movimento de caret. A execução é
	 * coalescida: múltiplos movimentos rápidos geram uma única passada.
	 * </p>
	 *
	 * @param caretOffset
	 *            posição do cursor no documento
	 */
	public void highlightCurrentLine(int caretOffset) {
		pendingCaret = caretOffset;
		if (caretScheduled)
			return;
		caretScheduled = true;
		SwingUtilities.invokeLater(new Runnable() {
			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Move o realce da linha anterior para a linha do caret corrente
			 * (se houver mudança de linha).
			 * </p>
			 */
			@Override
			public void run() {
				caretScheduled = false;
				int dot = pendingCaret;
				pendingCaret = -1;
				if (dot < 0)
					return;
				int index = doc.getDefaultRootElement().getElementIndex(dot);
				if (index == highlightedLineIndex)
					return;
				if (highlightedLineStart >= 0) {
					highlightLine(highlightedLineStart);
				}
				int start = doc.getDefaultRootElement().getElement(index)
						.getStartOffset();
				int end = doc.getDefaultRootElement().getElement(index)
						.getEndOffset();
				SimpleAttributeSet attrs = new SimpleAttributeSet();
				StyleConstants.setBackground(attrs, currentLineColor);
				doc.setCharacterAttributes(start, end - start, attrs, false);
				highlightedLineStart = start;
				highlightedLineIndex = index;
			}
		});
	}

	/**
	 * Destaca a linha do erro (fundo vermelho suave) até a próxima
	 * compilação.
	 *
	 * @param lineNumber
	 *            número da linha com erro (1-based), ou -1 para limpar
	 */
	public void highlightErrorLine(int lineNumber) {
		if (errorLine >= 0) {
			highlightLine(lineStartOf(errorLine));
		}
		errorLine = lineNumber;
		if (lineNumber < 0)
			return;
		int start = lineStartOf(lineNumber);
		int end = doc.getDefaultRootElement().getElement(
				doc.getDefaultRootElement().getElementIndex(start))
				.getEndOffset();
		SimpleAttributeSet attrs = new SimpleAttributeSet();
		StyleConstants.setBackground(attrs, errorLineColor);
		doc.setCharacterAttributes(start, end - start, attrs, false);
	}

	/**
	 * Retorna o offset inicial de uma linha (1-based).
	 *
	 * @param lineNumber
	 *            número da linha
	 * @return offset inicial
	 */
	private int lineStartOf(int lineNumber) {
		int index = Math.max(0, lineNumber - 1);
		if (index >= doc.getDefaultRootElement().getElementCount())
			index = doc.getDefaultRootElement().getElementCount() - 1;
		return doc.getDefaultRootElement().getElement(index).getStartOffset();
	}

	/**
	 * Aplica os estilos por token na linha.
	 *
	 * @param start
	 *            offset inicial da linha
	 * @param text
	 *            texto da linha
	 */
	private void applyStyles(int start, String text) {
		int i = 0;
		while (i < text.length()) {
			char c = text.charAt(i);
			if (inBlockComment) {
				// dentro de comentário de bloco: procura o fechamento */
				int close = text.indexOf("*/", i);
				if (close == -1) {
					// bloco continua na próxima linha
					paintComment(start + i, text.length() - i);
					i = text.length();
				} else {
					paintComment(start + i, close + 2 - i);
					inBlockComment = false;
					i = close + 2;
				}
			} else if (c == '/' && i + 1 < text.length()
					&& text.charAt(i + 1) == '/') {
				// comentário de linha: pinta até o fim da linha
				paintComment(start + i, text.length() - i);
				i = text.length();
			} else if (c == '/' && i + 1 < text.length()
					&& text.charAt(i + 1) == '*') {
				// comentário de bloco: fecha na própria linha ou continua
				int close = text.indexOf("*/", i + 2);
				if (close == -1) {
					inBlockComment = true;
					paintComment(start + i, text.length() - i);
					i = text.length();
				} else {
					paintComment(start + i, close + 2 - i);
					i = close + 2;
				}
			} else if (Character.isLetter(c) || c == '_') {
				int j = i;
				while (j < text.length()
						&& (Character.isLetterOrDigit(text.charAt(j)) || text
								.charAt(j) == '_'))
					j++;
				String word = text.substring(i, j);
				SimpleAttributeSet attrs = new SimpleAttributeSet();
				if (KEYWORDS.contains(word))
					StyleConstants.setForeground(attrs, keywordColor);
				else if (TYPES.contains(word))
					StyleConstants.setForeground(attrs, typeColor);
				else if (BOOLEANS.contains(word))
					StyleConstants.setForeground(attrs, keywordColor);
				doc.setCharacterAttributes(start + i, j - i, attrs, false);
				i = j;
			} else if (Character.isDigit(c)) {
				int j = i;
				while (j < text.length()
						&& (Character.isDigit(text.charAt(j))
								|| text.charAt(j) == '.'
								|| text.charAt(j) == 'e'
								|| text.charAt(j) == 'E'))
					j++;
				SimpleAttributeSet attrs = new SimpleAttributeSet();
				StyleConstants.setForeground(attrs, numberColor);
				doc.setCharacterAttributes(start + i, j - i, attrs, false);
				i = j;
			} else if (isOperator(c)) {
				SimpleAttributeSet attrs = new SimpleAttributeSet();
				StyleConstants.setForeground(attrs, operatorColor);
				doc.setCharacterAttributes(start + i, 1, attrs, false);
				i++;
			} else {
				i++;
			}
		}
	}

	/**
	 * Pinta um trecho da linha como comentário ({@link #commentColor}).
	 *
	 * @param offset
	 *            offset inicial no documento
	 * @param length
	 *            tamanho do trecho a pintar
	 */
	private void paintComment(int offset, int length) {
		SimpleAttributeSet attrs = new SimpleAttributeSet();
		StyleConstants.setForeground(attrs, commentColor);
		doc.setCharacterAttributes(offset, length, attrs, false);
	}

	/**
	 * Reestiliza o documento inteiro, em ordem de linha, recalculando o
	 * estado de comentário de bloco desde o início. Usado ao abrir um
	 * arquivo — o {@link DocumentListener} só reestiliza a linha alterada.
	 */
	public void rehighlightAll() {
		inBlockComment = false;
		Element root = doc.getDefaultRootElement();
		int count = root.getElementCount();
		for (int i = 0; i < count; i++) {
			highlightLine(root.getElement(i).getStartOffset());
		}
	}

	/**
	 * Verifica se o caractere é um operador da linguagem μC.
	 *
	 * @param c
	 *            caractere
	 * @return {@code true} se for operador
	 */
	private boolean isOperator(char c) {
		return c == '+' || c == '-' || c == '*' || c == '/' || c == '='
				|| c == '<' || c == '>' || c == '!' || c == '&' || c == '|'
				|| c == '#' || c == '.' || c == ';' || c == ',' || c == '('
				|| c == ')' || c == '{' || c == '}' || c == '[' || c == ']';
	}

	/**
	 * Define a fonte do painel, com fallback para fontes monoespaçadas
	 * disponíveis no sistema.
	 *
	 * <p>
	 * A lista de fontes disponíveis é consultada apenas uma vez (cache
	 * estático) para não custar caro a cada abertura do editor.
	 * </p>
	 *
	 * @param size
	 *            tamanho da fonte em pontos
	 */
	public void applyMonoFont(int size) {
		String[] candidates = { "JetBrains Mono", "Fira Code", "Consolas",
				"Menlo", "Courier New", "Monospaced" };
		String chosen = "Monospaced";
		if (availableFonts == null) {
			availableFonts = java.awt.GraphicsEnvironment
					.getLocalGraphicsEnvironment()
					.getAvailableFontFamilyNames();
		}
		for (String name : candidates) {
			for (String fam : availableFonts) {
				if (fam.equalsIgnoreCase(name)) {
					chosen = name;
					break;
				}
			}
			if (!chosen.equals("Monospaced"))
				break;
		}
		pane.setFont(new Font(chosen, Font.PLAIN, size));
		monoFontFamily = chosen;
	}

	/**
	 * Retorna a família monoespaçada escolhida para o editor.
	 *
	 * @return nome da família de fonte
	 */
	public String getMonoFontFamily() {
		return monoFontFamily;
	}
}
