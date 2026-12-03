package lexer;

/**
 * Exceção lançada pelo compilador μC para erros léxicos, sintáticos e
 * semânticos.
 * 
 * <p>
 * Ser uma exceção checada força o {@link parser.Parser} e a IDE
 * {@link gui.Editor} a tratarem explicitamente. A mensagem deve conter o
 * número da linha (obtido de {@link Lexer#line}) e uma descrição clara do
 * problema.
 * </p>
 * 
 * @author Walter Aoiama Nagai
 */
public class CompilerException extends Exception {
	/** Identificador de serialização (compatibilidade binária). */
	private static final long serialVersionUID = 1L;

	/**
	 * Cria uma exceção de compilação.
	 * 
	 * @param message
	 *            descrição do erro, preferencialmente incluindo o número da
	 *            linha
	 */
	public CompilerException(String message) {
		super(message);
	}
}
