package parser.ast;

import java.util.Collections;
import java.util.List;
import symbols.Type;

/**
 * Nó representando valores literais constantes: inteiros, reais e booleanos.
 *
 * @author Walter Aoiama Nagai
 */
public class LiteralNode extends ExprNode {
	private final Object value;

	/**
	 * Constrói um nó de literal.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param value
	 *            valor constante (tipicamente {@link Integer}, {@link Double}
	 *            ou {@link Boolean})
	 * @param evalType
	 *            tipo do literal ({@link Type#Int}, {@link Type#Float} ou
	 *            {@link Type#Bool})
	 */
	public LiteralNode(int line, Object value, Type evalType) {
		super(line, evalType);
		this.value = value;
	}

	/**
	 * Retorna o valor constante do literal.
	 *
	 * @return valor (tipicamente {@link Integer}, {@link Double} ou
	 *         {@link Boolean})
	 */
	public Object getValue() {
		return value;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Rótulo é a representação textual do valor.
	 * </p>
	 */
	@Override
	public String getLabel() {
		return String.valueOf(value);
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Categoria fixa {@code LITERAL}.
	 * </p>
	 */
	@Override
	public String getNodeCategory() {
		return "LITERAL";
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