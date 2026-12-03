package lexer;

/**
 * Token composto: armazena um lexema junto com a tag.
 * 
 * <p>
 * {@code Word} é usado para tokens cuja representação textual importa:
 * palavras-chave, identificadores e operadores de dois caracteres
 * ({@code &&}, {@code ||}, {@code ==}, etc.). Para economizar memória, o
 * {@link Lexer} mantém uma tabela hash de {@code Word}s: toda ocorrência do
 * mesmo identificador compartilha a mesma instância.
 * </p>
 * 
 * @author Walter Aoiama Nagai
 */
public class Word extends Token {
	/** Texto do token (lexema). */
	private String lexeme = "";

	/**
	 * Operador lógico {@code &&}.
	 */
	public static final Word and = new Word("&&", Tag.AND);
	/**
	 * Operador lógico {@code ||}.
	 */
	public static final Word or = new Word("||", Tag.OR);
	/**
	 * Operador relacional {@code ==}.
	 */
	public static final Word eq = new Word("==", Tag.EQ);
	/**
	 * Operador relacional {@code !=}.
	 */
	public static final Word ne = new Word("!=", Tag.NE);
	/**
	 * Operador relacional {@code <=}.
	 */
	public static final Word le = new Word("<=", Tag.LE);
	/**
	 * Operador relacional {@code >=}.
	 */
	public static final Word ge = new Word(">=", Tag.GE);
	/**
	 * Literal booleano {@code true}.
	 */
	public static final Word True = new Word("true", Tag.TRUE);
	/**
	 * Literal booleano {@code false}.
	 */
	public static final Word False = new Word("false", Tag.FALSE);

	/**
	 * Cria uma palavra com lexema e tag.
	 * 
	 * @param lexeme
	 *            o texto do token
	 * @param tag
	 *            a categoria léxica (constante de {@link Tag})
	 */
	public Word(String lexeme, int tag) {
		super(tag);
		this.lexeme = lexeme;
	}

	/**
	 * Retorna o lexema.
	 * 
	 * @return o texto da palavra
	 */
	public String getLexeme() {
		return lexeme;
	}

	/**
	 * Retorna o lexema como representação textual.
	 * 
	 * @return o texto do token
	 */
	@Override
	public String toString() {
		return lexeme;
	}
}
