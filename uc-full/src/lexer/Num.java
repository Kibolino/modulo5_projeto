package lexer;

/**
 * Token para literais inteiros.
 * 
 * <p>
 * Produzido pelo {@link Lexer} quando a entrada contém uma sequência de
 * dígitos decimais. O valor é armazenado como {@code int} e a tag é
 * {@link Tag#NUM}.
 * </p>
 * 
 * @author Walter Aoiama Nagai
 */
public class Num extends Token {
	/** Valor inteiro representado por este token. */
	private final int value;

	/**
	 * Cria um token numérico inteiro.
	 * 
	 * @param value
	 *            o valor inteiro lido
	 */
	public Num(int value) {
		super(Tag.NUM);
		this.value = value;
	}

	/**
	 * Retorna o valor inteiro.
	 * 
	 * @return o valor numérico
	 */
	public int getValue() {
		return value;
	}

	/**
	 * Retorna o valor como string.
	 * 
	 * @return representação decimal do número
	 */
	@Override
	public String toString() {
		return "" + value;
	}

}
