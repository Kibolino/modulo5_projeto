package symbols;

import lexer.Tag;

/**
 * Tipo registro (estrutura) da linguagem μC.
 * 
 * <p>
 * Um registro agrupa campos sob um único nome. Os campos são declarados em um
 * ambiente temporário ({@link #env}) e seus offsets são relativos ao início do
 * registro. A largura do tipo registro é a soma das larguras dos campos.
 * </p>
 * 
 * @author Walter Aoiama Nagai
 */
public class Record extends Type {
	/** Ambiente temporário com os campos e seus offsets relativos. */
	private Env env;
	/** Tamanho total do registro em bytes. */
	private int size;

	/**
	 * Cria um tipo registro a partir do ambiente de seus campos.
	 * 
	 * @param env
	 *            ambiente contendo os campos e seus offsets
	 */
	public Record(Env env) {
		super("record", Tag.RECORD, env.getUsageMemory());
		this.env = env;
		size = env.getUsageMemory();
	}

	/**
	 * Retorna o ambiente dos campos.
	 * 
	 * @return ambiente interno
	 */
	public Env getEnv() {
		return env;
	}

	/**
	 * Retorna o tamanho total do registro.
	 * 
	 * @return bytes alocados
	 */
	public int getSize() {
		return size;
	}

	/**
	 * Retorna uma descrição textual.
	 * 
	 * @return string descritiva
	 */
	@Override
	public String toString() {
		return "record with " + env.getUsageMemory() + " bytes.";
	}
}
