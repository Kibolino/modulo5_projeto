package parser.ast;

import java.util.Collections;
import java.util.List;
import symbols.Id;
import symbols.Type;

/**
 * Nó representando o uso de um identificador (variável) em expressões.
 *
 * @author Walter Aoiama Nagai
 */
public class IdNode extends ExprNode {
	private final String name;
	private final Id idSymbol;

	/**
	 * Constrói um nó de identificador com tipo semântico conhecido ou
	 * inferido da tabela de símbolos.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param name
	 *            nome do identificador
	 * @param idSymbol
	 *            símbolo correspondente na tabela (ou {@code null})
	 * @param evalType
	 *            tipo do identificador, ou {@code null} para usar o tipo do
	 *            símbolo
	 */
	public IdNode(int line, String name, Id idSymbol, Type evalType) {
		super(line, evalType != null ? evalType : (idSymbol != null ? idSymbol.getType() : null));
		this.name = name;
		this.idSymbol = idSymbol;
	}

	/**
	 * Constrói um nó de identificador com tipo inferido do símbolo.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param name
	 *            nome do identificador
	 * @param idSymbol
	 *            símbolo correspondente na tabela (ou {@code null})
	 */
	public IdNode(int line, String name, Id idSymbol) {
		this(line, name, idSymbol, null);
	}

	/**
	 * Retorna o nome do identificador.
	 *
	 * @return texto do identificador
	 */
	public String getName() {
		return name;
	}

	/**
	 * Retorna o símbolo associado na tabela de símbolos.
	 *
	 * @return {@link Id} do identificador, ou {@code null} se não resolvido
	 */
	public Id getIdSymbol() {
		return idSymbol;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Rótulo é o próprio nome do identificador.
	 * </p>
	 */
	@Override
	public String getLabel() {
		return name;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Categoria fixa {@code ID}.
	 * </p>
	 */
	@Override
	public String getNodeCategory() {
		return "ID";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Nó folha: sempre retorna lista vazia.
	 * </p>
	 */
	@Override
	public List<ASTNode> getChildren() {
		return Collections.emptyList();
	}
}