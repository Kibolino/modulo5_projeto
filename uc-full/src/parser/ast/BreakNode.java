package parser.ast;

import java.util.Collections;
import java.util.List;

/**
 * Nó representando o comando de interrupção {@code break;}.
 *
 * @author Walter Aoiama Nagai
 */
public class BreakNode extends StmtNode {

	/**
	 * Constrói um nó de comando {@code break}.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 */
	public BreakNode(int line) {
		super(line);
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Este nó exibe o rótulo fixo {@code "break"}.
	 * </p>
	 */
	@Override
	public String getLabel() {
		return "break";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Categoria fixa {@code STMT_CONTROL}.
	 * </p>
	 */
	@Override
	public String getNodeCategory() {
		return "STMT_CONTROL";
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