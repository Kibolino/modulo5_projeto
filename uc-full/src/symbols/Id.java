package symbols;

import lexer.Token;

/**
 * Entrada da tabela de símbolos para um identificador da linguagem μC.
 * 
 * <p>
 * Cada {@code Id} guarda três informações essenciais para a geração de código:
 * </p>
 * <ul>
 * <li>{@link #token}: o token que representa o nome do identificador.</li>
 * <li>{@link #type}: o tipo declarado (básico, arranjo, ponteiro,
 * registro).</li>
 * <li>{@link #offset}: endereço relativo dentro do bloco de ativação ou do
 * registro.</li>
 * </ul>
 * 
 * @author Walter Aoiama Nagai
 */
public class Id {
	/** Deslocamento relativo dentro do bloco de ativação ou do registro. */
	private int offset;
	/** Tipo declarado do identificador. */
	private Type type;
	/** Token que contém o nome do identificador. */
	private Token token;

	/**
	 * Cria um identificador.
	 * 
	 * @param token
	 *            token que contém o nome do identificador
	 * @param type
	 *            tipo do identificador
	 * @param offset
	 *            deslocamento relativo na memória
	 */
	public Id(Token token, Type type, int offset) {
		this.token = token;
		this.type = type;
		this.offset = offset;
	}

	/**
	 * Retorna o tipo do identificador.
	 * 
	 * @return o tipo
	 */
	public Type getType() {
		return this.type;
	}

	/**
	 * Retorna o deslocamento relativo na memória.
	 * 
	 * @return o offset
	 */
	public int getOffset() {
		return offset;
	}

	/**
	 * Retorna o nome do identificador.
	 * 
	 * @return o lexema do token
	 */
	@Override
	public String toString() {
		return token.toString();
	}
}
