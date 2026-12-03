package parser.ast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import symbols.Type;

/**
 * Nó representando operações unárias: {@code - expr}, {@code ! expr},
 * {@code & id} (endereço) e {@code # id} (indireção/desreferência).
 *
 * @author Walter Aoiama Nagai
 */
public class UnaryOpNode extends ExprNode {
	private final String op;
	private final ASTNode expr;

	/**
	 * Constrói um nó de operação unária com tipo semântico já conhecido.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param op
	 *            texto do operador (ex.: {@code "-"}, {@code "!"},
	 *            {@code "&"}, {@code "#"})
	 * @param expr
	 *            operando
	 * @param evalType
	 *            tipo resultante da operação, ou {@code null} se ainda não
	 *            decorado
	 */
	public UnaryOpNode(int line, String op, ASTNode expr, Type evalType) {
		super(line, evalType);
		this.op = op;
		this.expr = expr;
	}

	/**
	 * Constrói um nó de operação unária sem tipo semântico decorado.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param op
	 *            texto do operador (ex.: {@code "-"}, {@code "!"},
	 *            {@code "&"}, {@code "#"})
	 * @param expr
	 *            operando
	 */
	public UnaryOpNode(int line, String op, ASTNode expr) {
		this(line, op, expr, null);
	}

	/**
	 * Retorna o texto do operador.
	 *
	 * @return operador (ex.: {@code "-"}, {@code "!"}, {@code "&"},
	 *         {@code "#"})
	 */
	public String getOp() {
		return op;
	}

	/**
	 * Retorna o operando da operação unária.
	 *
	 * @return nó do operando
	 */
	public ASTNode getExpr() {
		return expr;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Este nó exibe o próprio texto do operador como rótulo.
	 * </p>
	 */
	@Override
	public String getLabel() {
		return op;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Categoria fixa {@code EXPR_UNOP}.
	 * </p>
	 */
	@Override
	public String getNodeCategory() {
		return "EXPR_UNOP";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Filho único: o operando (omitido se {@code null}).
	 * </p>
	 */
	@Override
	public List<ASTNode> getChildren() {
		if (expr == null)
			return Collections.emptyList();
		List<ASTNode> list = new ArrayList<ASTNode>(1);
		list.add(expr);
		return list;
	}
}