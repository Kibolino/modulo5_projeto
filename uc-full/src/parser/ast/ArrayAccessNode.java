package parser.ast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import symbols.Type;

/**
 * Nó representando o acesso indexado a elementos de arranjo: {@code id[expr]}.
 *
 * @author Walter Aoiama Nagai
 */
public class ArrayAccessNode extends ExprNode {
	private final ASTNode array;
	private final ASTNode index;

	/**
	 * Constrói um nó de acesso indexado com tipo semântico já conhecido.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param array
	 *            expressão do arranjo (geralmente {@link IdNode})
	 * @param index
	 *            expressão do índice
	 * @param evalType
	 *            tipo do elemento acessado, ou {@code null} se ainda não
	 *            decorado
	 */
	public ArrayAccessNode(int line, ASTNode array, ASTNode index, Type evalType) {
		super(line, evalType);
		this.array = array;
		this.index = index;
	}

	/**
	 * Constrói um nó de acesso indexado sem tipo semântico decorado.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param array
	 *            expressão do arranjo (geralmente {@link IdNode})
	 * @param index
	 *            expressão do índice
	 */
	public ArrayAccessNode(int line, ASTNode array, ASTNode index) {
		this(line, array, index, null);
	}

	/**
	 * Retorna a expressão do arranjo acessado.
	 *
	 * @return nó da expressão do arranjo
	 */
	public ASTNode getArray() {
		return array;
	}

	/**
	 * Retorna a expressão do índice.
	 *
	 * @return nó da expressão do índice
	 */
	public ASTNode getIndex() {
		return index;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Este nó exibe o rótulo fixo {@code "[]"}.
	 * </p>
	 */
	@Override
	public String getLabel() {
		return "[]";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Categoria fixa {@code EXPR_ARRAY}.
	 * </p>
	 */
	@Override
	public String getNodeCategory() {
		return "EXPR_ARRAY";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Filhos na ordem: arranjo, índice (nulos são omitidos).
	 * </p>
	 */
	@Override
	public List<ASTNode> getChildren() {
		List<ASTNode> children = new ArrayList<ASTNode>(2);
		if (array != null)
			children.add(array);
		if (index != null)
			children.add(index);
		return children;
	}
}