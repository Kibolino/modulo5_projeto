package parser.ast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import symbols.Type;

/**
 * Nó representando operações binárias (aritméticas, relacionais ou lógicas):
 * {@code expr op expr}.
 *
 * <p>
 * Suporta operadores como {@code +}, {@code -}, {@code *}, {@code /},
 * {@code &&}, {@code ||}, {@code ==}, {@code !=}, {@code <}, {@code <=},
 * {@code >} e {@code >=}.
 * </p>
 *
 * @author Walter Aoiama Nagai
 */
public class BinaryOpNode extends ExprNode {
	private final String op;
	private final ASTNode left;
	private final ASTNode right;

	/**
	 * Constrói um nó de operação binária com tipo semântico já conhecido.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param op
	 *            texto do operador (ex.: {@code "+"}, {@code "&&"})
	 * @param left
	 *            operando esquerdo
	 * @param right
	 *            operando direito
	 * @param evalType
	 *            tipo resultante da operação, ou {@code null} se ainda não
	 *            decorado
	 */
	public BinaryOpNode(int line, String op, ASTNode left, ASTNode right, Type evalType) {
		super(line, evalType);
		this.op = op;
		this.left = left;
		this.right = right;
	}

	/**
	 * Constrói um nó de operação binária sem tipo semântico decorado.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param op
	 *            texto do operador (ex.: {@code "+"}, {@code "&&"})
	 * @param left
	 *            operando esquerdo
	 * @param right
	 *            operando direito
	 */
	public BinaryOpNode(int line, String op, ASTNode left, ASTNode right) {
		this(line, op, left, right, null);
	}

	/**
	 * Retorna o texto do operador.
	 *
	 * @return operador (ex.: {@code "+"}, {@code "&&"})
	 */
	public String getOp() {
		return op;
	}

	/**
	 * Retorna o operando esquerdo.
	 *
	 * @return nó do operando esquerdo
	 */
	public ASTNode getLeft() {
		return left;
	}

	/**
	 * Retorna o operando direito.
	 *
	 * @return nó do operando direito
	 */
	public ASTNode getRight() {
		return right;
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
	 * Categoria fixa {@code EXPR_BINOP}.
	 * </p>
	 */
	@Override
	public String getNodeCategory() {
		return "EXPR_BINOP";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Filhos na ordem: operando esquerdo, operando direito (nulos são
	 * omitidos).
	 * </p>
	 */
	@Override
	public List<ASTNode> getChildren() {
		List<ASTNode> children = new ArrayList<ASTNode>(2);
		if (left != null)
			children.add(left);
		if (right != null)
			children.add(right);
		return children;
	}
}