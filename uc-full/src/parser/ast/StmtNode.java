package parser.ast;

/**
 * Nó base abstrato para todos os comandos da linguagem μC.
 *
 * @author Walter Aoiama Nagai
 */
public abstract class StmtNode extends ASTNode {

	/**
	 * Constrói um nó de comando.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 */
	public StmtNode(int line) {
		super(line);
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Categoria fixa {@code STMT} para comandos não especializados.
	 * </p>
	 */
	@Override
	public String getNodeCategory() {
		return "STMT";
	}
}