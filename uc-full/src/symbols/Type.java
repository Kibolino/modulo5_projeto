package symbols;

import lexer.*;

/**
 * Tipo básico da linguagem μC (e classe-base para tipos compostos).
 * 
 * <p>
 * Os quatro tipos primitivos — {@link #Char}, {@link #Bool}, {@link #Int} e
 * {@link #Float} — são singletons criados com larguras típicas de 1, 1, 4 e 8
 * bytes. Tipos compostos ({@link Array}, {@link Pointer}, {@link Record})
 * estendem {@code Type}.
 * </p>
 * 
 * <p>
 * O método {@link #matches(Type)} introduz comparação estrutural, necessária
 * para que dois ponteiros ou arranjos criados em momentos diferentes sejam
 * reconhecidos como compatíveis, mesmo quando a igualdade por referência
 * ({@code ==}) falha.
 * </p>
 * 
 * @author Walter Aoiama Nagai
 */
public class Type extends Word {
	/** Largura do tipo em bytes (usada para alocação e offsets). */
	private int width;
	/**
	 * Tipo caractere, 1 byte.
	 */
	public static final Type Char = new Type("char", Tag.BASIC, 1);
	/**
	 * Tipo booleano, 1 byte.
	 */
	public static final Type Bool = new Type("bool", Tag.BASIC, 1);
	/**
	 * Tipo inteiro, 4 bytes.
	 */
	public static final Type Int = new Type("int", Tag.BASIC, 4);
	/**
	 * Tipo real, 8 bytes.
	 */
	public static final Type Float = new Type("float", Tag.BASIC, 8);

	/**
	 * Cria um tipo.
	 * 
	 * @param id
	 *            nome do tipo
	 * @param tag
	 *            tag léxica ({@link Tag#BASIC} para tipos primitivos)
	 * @param width
	 *            tamanho em bytes
	 */
	public Type(String id, int tag, int width) {
		super(id, tag);
		this.width = width;
	}

	/**
	 * Retorna o tamanho do tipo.
	 * 
	 * @return largura em bytes
	 */
	public int getWidth() {
		return width;
	}

	/**
	 * Verifica se o tipo é numérico (char, int ou float).
	 * 
	 * @param type
	 *            tipo a testar
	 * @return {@code true} se for numérico
	 */
	public static boolean isNumeric(Type type) {
		return (type == Type.Char || type == Type.Int || type == Type.Float);
	}

	/**
	 * Retorna o tipo numérico mais abrangente entre dois.
	 * 
	 * <p>
	 * Usado para coerção implícita em expressões aritméticas.
	 * </p>
	 * 
	 * @param type1
	 *            primeiro operando
	 * @param type2
	 *            segundo operando
	 * @return o tipo resultante, ou {@code null} se incompatível
	 */
	public static Type max(Type type1, Type type2) {
		if (!isNumeric(type1) || !isNumeric(type2))
			return null;
		else if (type1 == Type.Float || type2 == Type.Float)
			return Type.Float;
		else if (type1 == Type.Int || type2 == Type.Int)
			return Type.Int;
		return Type.Char;
	}

	/**
	 * Comparação estrutural de tipos.
	 * 
	 * <p>
	 * Tipos básicos comparam por referência (são singletons). Ponteiros e
	 * arranjos comparam recursivamente o tipo interno. Registros não são
	 * comparados por este método; comparam-se por referência.
	 * </p>
	 * 
	 * @param other
	 *            outro tipo
	 * @return {@code true} se forem compatíveis
	 */
	public boolean matches(Type other) {
		if (this == other)
			return true;
		if (other == null)
			return false;
		if (getTag() != other.getTag())
			return false;
		if (this instanceof Pointer)
			return ((Pointer) this).getOf().matches(((Pointer) other).getOf());
		if (this instanceof Array) {
			Array a = (Array) this;
			Array b = (Array) other;
			return a.getSize() == b.getSize() && a.getOf().matches(b.getOf());
		}
		return false;
	}
}
