package parser.ast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Nó representando a estrutura de decisão {@code if (cond) thenStmt [else elseStmt]}.
 *
 * @author Walter Aoiama Nagai
 */
public class IfNode extends StmtNode {
	private final ASTNode condition;
	private final StmtNode thenStmt;
	private final StmtNode elseStmt;

	/**
	 * Constrói um nó {@code if} com ramo {@code else} opcional.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param condition
	 *            condição do teste
	 * @param thenStmt
	 *            comando executado quando a condição é verdadeira
	 * @param elseStmt
	 *            comando executado quando a condição é falsa (ou {@code null})
	 */
	public IfNode(int line, ASTNode condition, StmtNode thenStmt, StmtNode elseStmt) {
		super(line);
		this.condition = condition;
		this.thenStmt = thenStmt;
		this.elseStmt = elseStmt;
	}

	/**
	 * Constrói um nó {@code if} sem ramo {@code else}.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param condition
	 *            condição do teste
	 * @param thenStmt
	 *            comando executado quando a condição é verdadeira
	 */
	public IfNode(int line, ASTNode condition, StmtNode thenStmt) {
		this(line, condition, thenStmt, null);
	}

	/**
	 * Retorna a condição do teste.
	 *
	 * @return nó da condição
	 */
	public ASTNode getCondition() {
		return condition;
	}

	/**
	 * Retorna o comando do ramo verdadeiro.
	 *
	 * @return nó do {@code then}
	 */
	public StmtNode getThenStmt() {
		return thenStmt;
	}

	/**
	 * Retorna o comando do ramo falso.
	 *
	 * @return nó do {@code else}, ou {@code null} se não houver
	 */
	public StmtNode getElseStmt() {
		return elseStmt;
	}

	/**
	 * Verifica se o {@code if} possui ramo {@code else}.
	 *
	 * @return {@code true} se há {@code else}
	 */
	public boolean hasElse() {
		return elseStmt != null;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Rótulo {@code "if"} ou {@code "if-else"} conforme haja ramo {@code else}.
	 * </p>
	 */
	@Override
	public String getLabel() {
		return hasElse() ? "if-else" : "if";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Categoria fixa {@code STMT_IF}.
	 * </p>
	 */
	@Override
	public String getNodeCategory() {
		return "STMT_IF";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Filhos na ordem: condição, {@code then}, {@code else} (nulos são
	 * omitidos).
	 * </p>
	 */
	@Override
	public List<ASTNode> getChildren() {
		List<ASTNode> children = new ArrayList<ASTNode>(3);
		if (condition != null)
			children.add(condition);
		if (thenStmt != null)
			children.add(thenStmt);
		if (elseStmt != null)
			children.add(elseStmt);
		return children;
	}
}