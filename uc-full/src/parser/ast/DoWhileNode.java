package parser.ast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Nó representando o laço pós-testado {@code do body while (cond);}.
 *
 * @author Walter Aoiama Nagai
 */
public class DoWhileNode extends StmtNode {
	private final StmtNode body;
	private final ASTNode condition;

	/**
	 * Constrói um nó de laço {@code do-while}.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param body
	 *            corpo do laço (executado ao menos uma vez)
	 * @param condition
	 *            condição de continuação
	 */
	public DoWhileNode(int line, StmtNode body, ASTNode condition) {
		super(line);
		this.body = body;
		this.condition = condition;
	}

	/**
	 * Retorna o corpo do laço.
	 *
	 * @return nó do corpo
	 */
	public StmtNode getBody() {
		return body;
	}

	/**
	 * Retorna a condição de continuação.
	 *
	 * @return nó da condição
	 */
	public ASTNode getCondition() {
		return condition;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Este nó exibe o rótulo fixo {@code "do-while"}.
	 * </p>
	 */
	@Override
	public String getLabel() {
		return "do-while";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Categoria fixa {@code STMT_LOOP}.
	 * </p>
	 */
	@Override
	public String getNodeCategory() {
		return "STMT_LOOP";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Filhos na ordem: corpo, condição (nulos são omitidos).
	 * </p>
	 */
	@Override
	public List<ASTNode> getChildren() {
		List<ASTNode> children = new ArrayList<ASTNode>(2);
		if (body != null)
			children.add(body);
		if (condition != null)
			children.add(condition);
		return children;
	}
}