package symbols;

import java.util.HashMap;
import java.util.Map;

import lexer.Token;
import lexer.CompilerException;

/**
 * Ambiente (tabela de símbolos) de um escopo da linguagem μC.
 * 
 * <p>
 * Cada bloco {@code { ... }} cria um novo escopo. Os ambientes são encadeados
 * em uma lista ligada pelo campo {@link #previous}: quando um identificador não
 * é encontrado no escopo atual, a busca continua no escopo externo. Esse
 * mecanismo implementa as regras de escopo aninhado da linguagem.
 * </p>
 * 
 * <p>
 * Além dos identificadores, o ambiente acumula a memória usada pelas variáveis
 * declaradas em {@link #usageMemory}, usada pelo gerador MVP para emitir
 * {@code AMEM} e {@code DMEM}.
 * </p>
 * 
 * @author Walter Aoiama Nagai
 */
public class Env {
	/** Tabela de símbolos do escopo (token → descrição do identificador). */
	private Map<Token, Id> table;
	/** Memória acumulada pelas variáveis deste escopo, em bytes. */
	private int usageMemory;
	/**
	 * Ambiente imediatamente externo.
	 */
	protected Env previous;

	/**
	 * Cria um novo ambiente.
	 * 
	 * @param env
	 *            ambiente externo, ou {@code null} para o escopo global
	 */
	public Env(Env env) {
		table = new HashMap<Token, Id>();
		previous = env;
		usageMemory = 0;
	}

	/**
	 * Insere um identificador no ambiente, verificando redeclaração no mesmo
	 * escopo.
	 * 
	 * @param w
	 *            token-chave (normalmente o próprio objeto {@link lexer.Word}
	 *            do identificador)
	 * @param i
	 *            descrição do identificador
	 * @throws CompilerException
	 *             se o identificador já existir no escopo atual
	 */
	public void put(Token w, Id i) throws CompilerException {
		if (table.containsKey(w))
			throw new CompilerException("erro semântico: variável redeclarada "
					+ w.toString());
		table.put(w, i);
		usageMemory += i.getType().getWidth();
	}

	/**
	 * Busca um identificador no ambiente atual e nos ambientes externos.
	 * 
	 * @param w
	 *            token-chave
	 * @return o {@link Id} encontrado, ou {@code null} se não declarado
	 */
	public Id get(Token w) {
		for (Env e = this; e != null; e = e.previous) {
			Id found = e.table.get(w);
			if (found != null)
				return found;
		}
		return null;
	}

	/**
	 * Retorna a memória total consumida pelas variáveis deste escopo.
	 * 
	 * @return bytes usados
	 */
	public int getUsageMemory() {
		return usageMemory;
	}

	/**
	 * Reserva espaço para uma variável temporária no fim deste escopo.
	 *
	 * <p>
	 * Usado pelo gerador de código para alocar o slot de ponteiro exigido pelas
	 * instruções indiretas do MEPA ({@code ARMI m,n} / {@code CRVI m,n}). O
	 * espaço reservado é contabilizado em {@link #usageMemory} e, portanto,
	 * incluído no {@code DMEM} do bloco.
	 * </p>
	 *
	 * @param width
	 *            largura do temporário em células
	 * @return deslocamento (offset) do temporário dentro do bloco
	 */
	public int reserveTemp(int width) {
		int off = usageMemory;
		usageMemory += width;
		return off;
	}
}
