package parser.ast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import symbols.Type;

/**
 * Nó representando a atribuição de valor: {@code loc = expr;}.
 *
 * @author Walter Aoiama Nagai
 */
public class AssignNode extends StmtNode {
	private final ASTNode target;
	private final ASTNode expr;

	/**
	 * Constrói um nó de atribuição.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param target
	 *            destino da atribuição ({@code loc})
	 * @param expr
	 *            expressão atribuída
	 */
	public AssignNode(int line, ASTNode target, ASTNode expr) {
		super(line);
		this.target = target;
		this.expr = expr;
	}

	/**
	 * Retorna o destino da atribuição.
	 *
	 * @return nó do destino ({@code loc})
	 */
	public ASTNode getTarget() {
		return target;
	}

	/**
	 * Retorna a expressão atribuída.
	 *
	 * @return nó da expressão ({@code expr})
	 */
	public ASTNode getExpr() {
		return expr;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Este nó exibe o rótulo fixo {@code "="}.
	 * </p>
	 */
	@Override
	public String getLabel() {
		return "=";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Categoria fixa {@code STMT_ASSIGN}.
	 * </p>
	 */
	@Override
	public String getNodeCategory() {
		return "STMT_ASSIGN";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Filhos na ordem: destino, expressão (nulos são omitidos).
	 * </p>
	 */
	@Override
	public List<ASTNode> getChildren() {
		List<ASTNode> children = new ArrayList<ASTNode>(2);
		if (target != null)
			children.add(target);
		if (expr != null)
			children.add(expr);
		return children;
	}
}