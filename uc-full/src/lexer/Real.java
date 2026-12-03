package lexer;

/**
 * Token para literais de ponto flutuante.
 * 
 * <p>
 * Produzido pelo {@link Lexer} quando a entrada contém dígitos seguidos de
 * ponto decimal e, opcionalmente, mais dígitos (ex.: {@code 1.5}), e/ou
 * expoente na notação científica (ex.: {@code 1.5e3}, {@code 3.14E-2},
 * {@code 2e3}). O valor é armazenado como {@code double} e a tag é
 * {@link Tag#REAL}.
 * </p>
 * 
 * @author Walter Aoiama Nagai
 */
public class Real extends Token {
	/** Valor real representado por este token. */
	private final double value;

	/**
	 * Cria um token numérico real.
	 * 
	 * @param value
	 *            o valor real lido
	 */
	public Real(double value) {
		super(Tag.REAL);
		this.value = value;
	}

	/**
	 * Retorna o valor real.
	 * 
	 * @return o valor de ponto flutuante
	 */
	public double getValue() {
		return value;
	}

	/**
	 * Retorna o valor como string.
	 * 
	 * @return representação textual do número
	 */
	@Override
	public String toString() {
		return "" + value;
	}
}
