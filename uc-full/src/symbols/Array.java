package symbols;

import lexer.Tag;

/**
 * Tipo arranjo (vetor/matriz) da linguagem μC.
 * 
 * <p>
 * Um arranjo é formado por um tamanho e um tipo de elemento. A largura total é
 * {@code size * of.getWidth()}. Arranjos multidimensionais são representados
 * como arranjos cujos elementos também são arranjos (ex.:
 * {@code Array(3, Array(4, Int))}).
 * </p>
 * 
 * @author Walter Aoiama Nagai
 */
public class Array extends Type {
	/** Número de elementos do arranjo. */
	private int size;
	/** Tipo de cada elemento. */
	private Type of;

	/**
	 * Cria um tipo arranjo.
	 * 
	 * @param size
	 *            número de elementos
	 * @param of
	 *            tipo do elemento
	 */
	public Array(int size, Type of) {
		super("[]", Tag.INDEX, size * of.getWidth());
		this.size = size;
		this.of = of;
	}

	/**
	 * Retorna o tipo do elemento.
	 * 
	 * @return tipo interno
	 */
	public Type getOf() {
		return of;
	}

	/**
	 * Retorna o número de elementos.
	 * 
	 * @return tamanho do arranjo
	 */
	public int getSize() {
		return size;
	}

	/**
	 * Retorna a notação {@code [size]of}.
	 * 
	 * @return string descritiva
	 */
	@Override
	public String toString() {
		return "[" + size + "]" + of.toString();
	}
}
