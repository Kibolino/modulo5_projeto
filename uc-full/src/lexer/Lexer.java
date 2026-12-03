package lexer;

import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import symbols.Type;

/**
 * Analisador léxico (scanner) do compilador μC.
 * 
 * <p>
 * O {@code Lexer} lê o programa-fonte caractere a caractere e o segmenta em
 * tokens. Ele é implementado como um autômato finito determinístico manual, sem
 * uso de geradores de scanner — ideal para fins didáticos.
 * </p>
 * 
 * <p>
 * Funcionalidades principais:
 * </p>
 * <ul>
 * <li>Reconhece palavras-chave, identificadores, números inteiros/reais
 * (incluindo notação científica, ex.: {@code 1.5e3}) e operadores
 * simples/compostos.</li>
 * <li>Desconsidera comentários de linha ({@code // ...}) e de bloco
 * ({@code /* ... *&#47;}).</li>
 * <li>Mantém uma tabela de palavras reservadas e identificadores já vistos
 * ({@link #words}).</li>
 * <li>Controla linha e coluna atuais ({@link #line}, {@link #column}).</li>
 * <li>Registra histórico textual ({@link #tokenLog}) e estruturado
 * ({@link #tokenInfoList}).</li>
 * </ul>
 * 
 * @author Walter Aoiama Nagai
 */
public class Lexer {
	/** Tabela de palavras reservadas e identificadores já vistos. */
	private Map<String, Word> words;
	/** Caractere de lookahead lido pelo autômato. */
	private char peek = ' ';
	/** Texto-fonte a ser analisado. */
	private String buffer;
	/** Posição corrente no buffer (índice do caractere em {@code peek}). */
	private int posBuffer = -1;
	/**
	 * Linha atual do arquivo-fonte. Incrementada a cada caractere
	 * {@code '\n'} encontrado.
	 */
	public int line = 1;
	/**
	 * Coluna atual do arquivo-fonte (1-based).
	 */
	public int column = 1;
	/** Linha onde o token atual começou (para o {@link TokenInfo}). */
	private int tokenStartLine = 1;
	/** Coluna onde o token atual começou (para o {@link TokenInfo}). */
	private int tokenStartCol = 1;

	/**
	 * Número de tokens produzidos desde o último {@link #setInputText}.
	 * Usado pela IDE para estatísticas de compilação.
	 */
	public int tokenCount = 0;
	/**
	 * Registro da sequência de tokens produzidos, no formato
	 * {@code linha: lexema (TAG)}. Usado pela IDE para visualização textual.
	 */
	public List<String> tokenLog = new ArrayList<String>();
	/**
	 * Lista de tokens estruturados com linha, coluna, tipo e categoria.
	 */
	public List<TokenInfo> tokenInfoList = new ArrayList<TokenInfo>();

	/**
	 * Cria o lexer e popula a tabela de palavras reservadas.
	 * 
	 * @throws Exception
	 *             se houver erro na inicialização da tabela
	 */
	public Lexer() throws Exception {
		words = new HashMap<String, Word>();
		/* keywords */
		keyWords(new Word("if", Tag.IF));
		keyWords(new Word("else", Tag.ELSE));
		keyWords(new Word("while", Tag.WHILE));
		keyWords(new Word("do", Tag.DO));
		keyWords(new Word("break", Tag.BREAK));
		keyWords(new Word("print", Tag.PRINT));
		keyWords(new Word("read", Tag.READ));
		/* boolean constants */
		keyWords(Word.True);
		keyWords(Word.False);
		/* basic data types */
		keyWords(Type.Bool);
		keyWords(Type.Char);
		keyWords(Type.Int);
		keyWords(Type.Float);
		// record type keyword
		keyWords(new Word("record", Tag.RECORD));
	}

	/**
	 * Define o texto-fonte a ser analisado e reinicia o estado do lexer.
	 * 
	 * @param buff
	 *            programa μC como string
	 */
	public void setInputText(String buff) {
		buffer = buff;
		posBuffer = -1;
		line = 1;
		column = 1;
		peek = ' ';
		tokenCount = 0;
		tokenLog.clear();
		tokenInfoList.clear();
	}

	/**
	 * Lê o próximo caractere do buffer e o armazena em {@link #peek}.
	 */
	public void readChar() {
		if (posBuffer < buffer.length() - 1) {
			++posBuffer;
			peek = buffer.charAt(posBuffer);
			if (peek == '\n') {
				line++;
				column = 1;
			} else {
				column++;
			}
		} else {
			peek = '\0';
		}
	}

	/**
	 * Retrocede uma posição no buffer.
	 */
	public void retract() {
		if (posBuffer >= 0) {
			char ch = buffer.charAt(posBuffer);
			if (ch == '\n') {
				line--;
				int prevNl = buffer.lastIndexOf('\n', posBuffer - 1);
				column = (prevNl == -1) ? (posBuffer + 1) : (posBuffer - prevNl);
			} else {
				column--;
			}
			--posBuffer;
		}
	}

	/**
	 * Lê o próximo caractere e verifica se é o esperado.
	 * 
	 * @param ch
	 *            caractere esperado
	 * @return {@code true} se o caractere lido for igual a {@code ch}
	 */
	private boolean readChar(final char ch) {
		readChar();
		if (peek != ch)
			return false;
		peek = ' ';
		return true;
	}

	/**
	 * Insere uma palavra na tabela de palavras reservadas/identificadores.
	 * 
	 * @param word
	 *            palavra a inserir
	 */
	private void keyWords(Word word) {
		words.put(word.getLexeme(), word);
	}

	/**
	 * Retorna a tabela de palavras (reservadas + identificadores).
	 * 
	 * @return mapa lexema → {@link Word}
	 */
	public Map<String, Word> getWords() {
		return words;
	}

	/**
	 * Determina a categoria conceitual de um token para coloração e tabela.
	 *
	 * @param t
	 *            token analisado
	 * @return descrição da categoria
	 */
	public String getCategory(Token t) {
		if (t == null)
			return "Indefinido";
		int tag = t.getTag();
		if (t instanceof Type || tag == Tag.BASIC || tag == Tag.INDEX || tag == Tag.POINTER) {
			return "Tipo";
		}
		switch (tag) {
		case Tag.IF:
		case Tag.ELSE:
		case Tag.WHILE:
		case Tag.DO:
		case Tag.BREAK:
		case Tag.PRINT:
		case Tag.READ:
		case Tag.RECORD:
			return "Palavra-chave";
		case Tag.TRUE:
		case Tag.FALSE:
			return "Constante Booleana";
		case Tag.ID:
			return "Identificador";
		case Tag.NUM:
			return "Número Inteiro";
		case Tag.REAL:
			return "Número Real";
		case Tag.AND:
		case Tag.OR:
		case Tag.EQ:
		case Tag.NE:
		case Tag.LE:
		case Tag.GE:
		case '+':
		case '-':
		case '*':
		case '/':
		case '!':
		case '<':
		case '>':
		case '=':
		case '&':
		case '#':
			return "Operador";
		case ';':
		case ',':
		case '(':
		case ')':
		case '{':
		case '}':
		case '[':
		case ']':
		case '.':
			return "Delimitador";
		default:
			return "Símbolo";
		}
	}

	/**
	 * Incrementa o contador de tokens e registra o token no log léxico e na lista estruturada.
	 *
	 * @param t
	 *            token produzido
	 * @return o próprio token
	 */
	private Token counted(Token t) {
		tokenCount++;
		String tName = tagName(t.getTag());
		tokenLog.add(tokenStartLine + ": " + t.toString() + " (" + tName + ")");
		String cat = getCategory(t);
		tokenInfoList.add(new TokenInfo(tokenCount, tokenStartLine, tokenStartCol, t, cat, tName));
		return t;
	}

	/**
	 * Retorna o nome legível de uma tag para o log léxico.
	 *
	 * @param tag
	 *            valor da tag
	 * @return nome da categoria léxica
	 */
	public String tagName(int tag) {
		switch (tag) {
		case Tag.AND: return "AND";
		case Tag.BASIC: return "BASIC";
		case Tag.BREAK: return "BREAK";
		case Tag.DO: return "DO";
		case Tag.ELSE: return "ELSE";
		case Tag.EQ: return "EQ";
		case Tag.FALSE: return "FALSE";
		case Tag.GE: return "GE";
		case Tag.ID: return "ID";
		case Tag.IF: return "IF";
		case Tag.INDEX: return "INDEX";
		case Tag.LE: return "LE";
		case Tag.NE: return "NE";
		case Tag.NUM: return "NUM";
		case Tag.OR: return "OR";
		case Tag.PRINT: return "PRINT";
		case Tag.READ: return "READ";
		case Tag.REAL: return "REAL";
		case Tag.TRUE: return "TRUE";
		case Tag.WHILE: return "WHILE";
		case Tag.POINTER: return "POINTER";
		case Tag.RECORD: return "RECORD";
		case Tag.EOF: return "EOF";
		default: return "'" + (char) tag + "'";
		}
	}

	/**
	 * Retorna o próximo token do fluxo de entrada.
	 * 
	 * @return o próximo {@link Token}
	 * @throws IOException
	 *             em caso de erro de leitura
	 * @throws CompilerException
	 *             em caso de erro léxico (ex.: comentário não fechado ou
	 *             expoente sem dígitos)
	 */
	public Token scanner() throws IOException, CompilerException {
		int state = 0;
		boolean finished = false;
		int intValue = 0;
		StringBuffer lexeme = new StringBuffer();
		while (!finished) {
			readChar();
			switch (state) {
			case 0:
				switch (peek) {
				case '\0':
					finished = true;
					break;
				case ' ':
				case '\t':
				case '\r':
				case '\n':
					break;
				case '&':
					tokenStartLine = line;
					tokenStartCol = Math.max(1, column - 1);
					if (readChar('&'))
						return counted(Word.and);
					else {
						retract();
						return counted(new Token('&'));
					}
				case '|':
					tokenStartLine = line;
					tokenStartCol = Math.max(1, column - 1);
					if (readChar('|'))
						return counted(Word.or);
					else {
						retract();
						return counted(new Token('|'));
					}
				case '=':
					tokenStartLine = line;
					tokenStartCol = Math.max(1, column - 1);
					if (readChar('='))
						return counted(Word.eq);
					else {
						retract();
						return counted(new Token('='));
					}
				case '!':
					tokenStartLine = line;
					tokenStartCol = Math.max(1, column - 1);
					if (readChar('='))
						return counted(Word.ne);
					else {
						retract();
						return counted(new Token('!'));
					}
				case '<':
					tokenStartLine = line;
					tokenStartCol = Math.max(1, column - 1);
					if (readChar('='))
						return counted(Word.le);
					else {
						retract();
						return counted(new Token('<'));
					}
				case '>':
					tokenStartLine = line;
					tokenStartCol = Math.max(1, column - 1);
					if (readChar('='))
						return counted(Word.ge);
					else {
						retract();
						return counted(new Token('>'));
					}
				case '/':
					tokenStartLine = line;
					tokenStartCol = Math.max(1, column - 1);
					readChar();
					if (peek == '/') {
						// comentário de linha: descarta até o fim da linha
						while (peek != '\n' && peek != '\0') {
							readChar();
						}
					} else if (peek == '*') {
						// comentário de bloco: descarta até o fechamento */
						int commentStartLine = line;
						boolean closed = false;
						readChar();
						while (peek != '\0') {
							if (peek == '*') {
								readChar();
								if (peek == '/') {
									closed = true;
									break;
								}
							} else {
								readChar();
							}
						}
						if (!closed) {
							throw new CompilerException("linha " + commentStartLine
									+ ": comentário não fechado");
						}
					} else {
						retract();
						return counted(new Token('/'));
					}
					break;
				default:
					tokenStartLine = line;
					tokenStartCol = Math.max(1, column - 1);
					if (Character.isDigit(peek)) {
						intValue = Character.digit(peek, 10);
						state = 1;
					} else if (Character.isLetter(peek) || peek == '_') {
						lexeme.append(peek);
						state = 2;
					} else {
						finished = true;
					}
				}
				break;
			case 1:
				if (Character.isDigit(peek)) {
					intValue = intValue * 10 + Character.digit(peek, 10);
				} else if (peek == '.' || peek == 'e' || peek == 'E') {
					double realValue = intValue;
					if (peek == '.') {
						double decimals = 10;
						readChar();
						while (Character.isDigit(peek)) {
							realValue += (Character.digit(peek, 10) / decimals);
							decimals = decimals * 10;
							readChar();
						}
					}
					if (peek == 'e' || peek == 'E') {
						// notação científica: expoente opcionalmente sinalizado
						readChar();
						int exponent = 0;
						boolean negative = false;
						if (peek == '+' || peek == '-') {
							negative = (peek == '-');
							readChar();
						}
						if (!Character.isDigit(peek)) {
							throw new CompilerException("linha " + line
									+ ": expoente sem dígitos");
						}
						while (Character.isDigit(peek)) {
							exponent = exponent * 10
									+ Character.digit(peek, 10);
							readChar();
						}
						if (peek != '\0')
							retract();
						// desloca a vírgula decimal: *10 para expoente
						// positivo, /10 para negativo
						for (int i = 0; i < exponent; i++) {
							realValue = negative ? realValue / 10
									: realValue * 10;
						}
					} else if (peek != '\0') {
						retract();
					}
					return counted(new Real(realValue));
				} else {
					retract();
					return counted(new Num(intValue));
				}
				break;
			case 2:
				if (Character.isLetterOrDigit(peek) || peek == '_') {
					lexeme.append(peek);
				} else {
					retract();
					String s = lexeme.toString();
					Word w = words.get(s);
					if (w == null) {
						w = new Word(s, Tag.ID);
						words.put(s, w);
					}
					return counted(w);
				}
				break;
			}
		}
		if (peek == '\0')
			return new Token(Tag.EOF);
		return counted(new Token(peek));
	}
}
