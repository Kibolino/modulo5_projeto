package lexer;

/**
 * Informações estruturadas de um token escaneado pelo {@link Lexer}.
 *
 * <p>
 * Armazena a posição exata (linha e coluna 1-based), a referência ao
 * {@link Token}, sua categoria conceitual (para realce e filtragem), o lexema e
 * o valor (se numérico/booleano).
 * </p>
 *
 * @author Walter Aoiama Nagai
 */
public class TokenInfo {
	/** Índice sequencial do token (1-based). */
	private final int index;
	/** Linha no código-fonte (1-based). */
	private final int line;
	/** Coluna no código-fonte (1-based). */
	private final int column;
	/** Token original produzido pelo {@link Lexer}. */
	private final Token token;
	/** Categoria textual para coloração e filtragem. */
	private final String category;
	/** Texto literal do token. */
	private final String lexeme;
	/** Valor numérico/booleano formatado, ou "-" se não aplicável. */
	private final String value;
	/** Nome da tag (ex.: "IF", "ID", "NUM"). */
	private final String tagName;

	/**
	 * Constrói um registro de token estruturado.
	 *
	 * @param index
	 *            índice sequencial (1-based)
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param column
	 *            coluna no código-fonte (1-based)
	 * @param token
	 *            instância do {@link Token}
	 * @param category
	 *            categoria textual (ex.: "Palavra-chave", "Identificador")
	 * @param tagName
	 *            nome da tag (ex.: "IF", "ID", "NUM")
	 */
	public TokenInfo(int index, int line, int column, Token token,
			String category, String tagName) {
		this.index = index;
		this.line = line;
		this.column = column;
		this.token = token;
		this.category = category;
		this.tagName = tagName;
		this.lexeme = token != null ? token.toString() : "";
		if (token instanceof Num) {
			this.value = String.valueOf(((Num) token).getValue());
		} else if (token instanceof Real) {
			this.value = String.valueOf(((Real) token).getValue());
		} else if (token != null && (token.getTag() == Tag.TRUE || token.getTag() == Tag.FALSE)) {
			this.value = token.toString();
		} else {
			this.value = "-";
		}
	}

	/**
	 * Retorna o índice sequencial do token.
	 *
	 * @return posição na lista de tokens (1-based)
	 */
	public int getIndex() {
		return index;
	}

	/**
	 * Retorna a linha do token no código-fonte.
	 *
	 * @return número da linha (1-based)
	 */
	public int getLine() {
		return line;
	}

	/**
	 * Retorna a coluna do token no código-fonte.
	 *
	 * @return número da coluna (1-based)
	 */
	public int getColumn() {
		return column;
	}

	/**
	 * Retorna o token original.
	 *
	 * @return instância de {@link Token}
	 */
	public Token getToken() {
		return token;
	}

	/**
	 * Retorna a tag do token.
	 *
	 * @return código da categoria léxica, ou -1 se não houver token
	 */
	public int getTag() {
		return token != null ? token.getTag() : -1;
	}

	/**
	 * Retorna a categoria textual do token.
	 *
	 * @return categoria (ex.: "Palavra-chave", "Operador")
	 */
	public String getCategory() {
		return category;
	}

	/**
	 * Retorna o lexema do token.
	 *
	 * @return texto do token no fonte
	 */
	public String getLexeme() {
		return lexeme;
	}

	/**
	 * Retorna o valor formatado do token.
	 *
	 * @return valor numérico/booleano em texto, ou "-" se não aplicável
	 */
	public String getValue() {
		return value;
	}

	/**
	 * Retorna o nome da tag do token.
	 *
	 * @return nome da categoria (ex.: "IF", "ID", "NUM")
	 */
	public String getTagName() {
		return tagName;
	}

	/**
	 * Representação textual completa do registro.
	 *
	 * <p>
	 * Formato: {@code #índice [linha:coluna] categoria 'lexema' (tagName)}.
	 * </p>
	 *
	 * @return string descritiva do token
	 */
	@Override
	public String toString() {
		return String.format("#%d [%d:%d] %s '%s' (%s)", index, line, column,
				category, lexeme, tagName);
	}
}
