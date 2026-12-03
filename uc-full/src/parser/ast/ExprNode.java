package parser.ast;

import symbols.Type;

/**
 * Nó base abstrato para todas as expressões e termos da linguagem μC.
 *
 * @author Walter Aoiama Nagai
 */
public abstract class ExprNode extends ASTNode {

	/**
	 * Constrói um nó de expressão sem tipo semântico decorado.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 */
	public ExprNode(int line) {
		super(line);
	}

	/**
	 * Constrói um nó de expressão com tipo semântico já conhecido.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param evalType
	 *            tipo inferido da expressão
	 */
	public ExprNode(int line, Type evalType) {
		super(line);
		setEvalType(evalType);
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Categoria fixa {@code EXPR} para expressões não especializadas.
	 * </p>
	 */
	@Override
	public String getNodeCategory() {
		return "EXPR";
	}
}