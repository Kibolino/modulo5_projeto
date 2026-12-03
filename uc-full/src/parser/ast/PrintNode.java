package parser.ast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Nó representando o comando de saída {@code print(expr);}.
 *
 * @author Walter Aoiama Nagai
 */
public class PrintNode extends StmtNode {
	private final ASTNode expr;

	/**
	 * Constrói um nó de comando {@code print}.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param expr
	 *            expressão a ser impressa
	 */
	public PrintNode(int line, ASTNode expr) {
		super(line);
		this.expr = expr;
	}

	/**
	 * Retorna a expressão a ser impressa.
	 *
	 * @return nó da expressão
	 */
	public ASTNode getExpr() {
		return expr;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Este nó exibe o rótulo fixo {@code "print"}.
	 * </p>
	 */
	@Override
	public String getLabel() {
		return "print";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Categoria fixa {@code STMT_IO}.
	 * </p>
	 */
	@Override
	public String getNodeCategory() {
		return "STMT_IO";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Filho único: a expressão impressa (omitida se {@code null}).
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