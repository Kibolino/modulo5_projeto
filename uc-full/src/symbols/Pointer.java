package symbols;

import lexer.Tag;

/**
 * Tipo ponteiro da linguagem μC.
 * 
 * <p>
 * Sintaxe: {@code T#} (ex.: {@code int# p}). O ponteiro armazena o tipo
 * apontado e tem largura fixa de 4 bytes, independentemente do tipo base.
 * </p>
 * 
 * @author Walter Aoiama Nagai
 */
public class Pointer extends Type {
	/** Tipo para o qual o ponteiro aponta. */
	private Type of;

	/**
	 * Cria um tipo ponteiro.
	 * 
	 * @param type
	 *            tipo apontado
	 */
	public Pointer(Type type) {
		super("#", Tag.POINTER, 4);
		of = type;
	}

	/**
	 * Retorna o tipo apontado.
	 * 
	 * @return tipo interno
	 */
	public Type getOf() {
		return of;
	}

	/**
	 * Retorna a representação textual.
	 * 
	 * @return string descritiva
	 */
	@Override
	public String toString() {
		return "# of " + of.toString();
	}
}
