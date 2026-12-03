package parser.ast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Nó raiz da AST, representando a produção {@code program -> block}.
 *
 * @author Walter Aoiama Nagai
 */
public class ProgramNode extends ASTNode {
	private final BlockNode block;

	/**
	 * Constrói o nó raiz do programa.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param block
	 *            bloco principal do programa
	 */
	public ProgramNode(int line, BlockNode block) {
		super(line);
		this.block = block;
	}

	/**
	 * Retorna o bloco principal do programa.
	 *
	 * @return nó do bloco
	 */
	public BlockNode getBlock() {
		return block;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Este nó exibe o rótulo fixo {@code "program"}.
	 * </p>
	 */
	@Override
	public String getLabel() {
		return "program";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Categoria fixa {@code PROGRAM}.
	 * </p>
	 */
	@Override
	public String getNodeCategory() {
		return "PROGRAM";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Filho único: o bloco principal (omitido se {@code null}).
	 * </p>
	 */
	@Override
	public List<ASTNode> getChildren() {
		if (block == null)
			return Collections.emptyList();
		List<ASTNode> list = new ArrayList<ASTNode>(1);
		list.add(block);
		return list;
	}
}