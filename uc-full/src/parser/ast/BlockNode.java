package parser.ast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Nó representando um bloco de comandos e declarações: {@code { decls stmts }}.
 *
 * @author Walter Aoiama Nagai
 */
public class BlockNode extends StmtNode {
	private final List<DeclNode> decls;
	private final List<StmtNode> stmts;

	/**
	 * Constrói um nó de bloco.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param decls
	 *            declarações do bloco (ou {@code null} para lista vazia)
	 * @param stmts
	 *            comandos do bloco (ou {@code null} para lista vazia)
	 */
	public BlockNode(int line, List<DeclNode> decls, List<StmtNode> stmts) {
		super(line);
		this.decls = decls != null ? decls : Collections.<DeclNode>emptyList();
		this.stmts = stmts != null ? stmts : Collections.<StmtNode>emptyList();
	}

	/**
	 * Retorna as declarações do bloco.
	 *
	 * @return lista de declarações (nunca {@code null})
	 */
	public List<DeclNode> getDecls() {
		return decls;
	}

	/**
	 * Retorna os comandos do bloco.
	 *
	 * @return lista de comandos (nunca {@code null})
	 */
	public List<StmtNode> getStmts() {
		return stmts;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Este nó exibe o rótulo fixo {@code "block"}.
	 * </p>
	 */
	@Override
	public String getLabel() {
		return "block";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Categoria fixa {@code BLOCK}.
	 * </p>
	 */
	@Override
	public String getNodeCategory() {
		return "BLOCK";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Filhos na ordem: todas as declarações e, em seguida, todos os comandos.
	 * </p>
	 */
	@Override
	public List<ASTNode> getChildren() {
		List<ASTNode> children = new ArrayList<ASTNode>(decls.size() + stmts.size());
		children.addAll(decls);
		children.addAll(stmts);
		return children;
	}
}