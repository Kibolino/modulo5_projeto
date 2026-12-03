package parser.ast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Nó representando o comando de leitura {@code read(loc);}.
 *
 * @author Walter Aoiama Nagai
 */
public class ReadNode extends StmtNode {
	private final ASTNode target;

	/**
	 * Constrói um nó de comando {@code read}.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param target
	 *            local de armazenamento do valor lido ({@code loc})
	 */
	public ReadNode(int line, ASTNode target) {
		super(line);
		this.target = target;
	}

	/**
	 * Retorna o local de armazenamento do valor lido.
	 *
	 * @return nó do destino ({@code loc})
	 */
	public ASTNode getTarget() {
		return target;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Este nó exibe o rótulo fixo {@code "read"}.
	 * </p>
	 */
	@Override
	public String getLabel() {
		return "read";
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
	 * Filho único: o destino da leitura (omitido se {@code null}).
	 * </p>
	 */
	@Override
	public List<ASTNode> getChildren() {
		if (target == null)
			return Collections.emptyList();
		List<ASTNode> list = new ArrayList<ASTNode>(1);
		list.add(target);
		return list;
	}
}