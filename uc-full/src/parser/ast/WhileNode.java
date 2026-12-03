package parser.ast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Nó representando o laço {@code while (cond) body}.
 *
 * @author Walter Aoiama Nagai
 */
public class WhileNode extends StmtNode {
	private final ASTNode condition;
	private final StmtNode body;

	/**
	 * Constrói um nó de laço {@code while}.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param condition
	 *            condição de continuação
	 * @param body
	 *            corpo do laço
	 */
	public WhileNode(int line, ASTNode condition, StmtNode body) {
		super(line);
		this.condition = condition;
		this.body = body;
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
	 * Retorna o corpo do laço.
	 *
	 * @return nó do corpo
	 */
	public StmtNode getBody() {
		return body;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Este nó exibe o rótulo fixo {@code "while"}.
	 * </p>
	 */
	@Override
	public String getLabel() {
		return "while";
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
	 * Filhos na ordem: condição, corpo (nulos são omitidos).
	 * </p>
	 */
	@Override
	public List<ASTNode> getChildren() {
		List<ASTNode> children = new ArrayList<ASTNode>(2);
		if (condition != null)
			children.add(condition);
		if (body != null)
			children.add(body);
		return children;
	}
}