package lexer;

/**
 * Representa a unidade mínima da análise léxica: um token.
 * 
 * <p>
 * Na cadeia de processamento do compilador μC, o {@link Lexer} transforma o
 * programa-fonte em uma sequência de {@code Token}s. Cada token carrega uma
 * {@link #tag} (um inteiro que o classifica) e, em subclasses como
 * {@link Word}, {@link Num} e {@link Real}, transporta também o lexema ou
 * valor literal.
 * </p>
 * 
 * <p>
 * Valores até 255 são reservados para caracteres simples (ex.: '{', '+', ';').
 * Valores acima de 255 são constantes da classe {@link Tag} e representam
 * palavras-chave, identificadores, operadores compostos e tipos.
 * </p>
 * 
 * @author Walter Aoiama Nagai
 */
public class Token {
	/** Código da categoria léxica (ver {@link Tag}). */
	private final int tag;

	/**
	 * Cria um token a partir da sua tag.
	 * 
	 * @param id
	 *            o código inteiro da tag (use as constantes de {@link Tag}
	 *            ou o valor ASCII de um caractere)
	 */
	public Token(int id) {
		this.tag = id;
	}

	/**
	 * Retorna a tag do token.
	 * 
	 * @return o inteiro que identifica a categoria léxica
	 */
	public int getTag() {
		return tag;
	}

	/**
	 * Representação textual do token.
	 * 
	 * <p>
	 * Para tags menores que 256, o método supõe que o valor representa um
	 * caractere e o converte para string. Para tags maiores (como {@code ID},
	 * {@code NUM}), subclasses sobrescrevem este método.
	 * </p>
	 * 
	 * @return a string associada ao token
	 */
	@Override
	public String toString() {
		return "" + (char) tag;
	}
}
