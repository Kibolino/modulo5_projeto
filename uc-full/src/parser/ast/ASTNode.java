package parser.ast;

import java.util.Collections;
import java.util.List;
import symbols.Type;

/**
 * Nó base da Árvore Sintática Abstrata (AST) do compilador μC.
 *
 * <p>
 * Todos os nós da árvore herdam desta classe abstrata, que provê:
 * </p>
 * <ul>
 * <li>Número da linha no código-fonte onde a construção foi iniciada;</li>
 * <li>Tipo semântico decorado ({@link #getEvalType()});</li>
 * <li>Rótulo curto textual para renderização gráfica ({@link #getLabel()});</li>
 * <li>Categoria conceitual do nó ({@link #getNodeCategory()});</li>
 * <li>Lista de nós filhos ({@link #getChildren()}).</li>
 * </ul>
 *
 * @author Walter Aoiama Nagai
 */
public abstract class ASTNode {
	private final int line;
	private Type evalType;

	/**
	 * Constrói um nó da AST associado a uma linha do código-fonte.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 */
	public ASTNode(int line) {
		this.line = line;
	}

	/**
	 * Retorna a linha do código-fonte correspondente a este nó.
	 *
	 * @return número da linha
	 */
	public int getLine() {
		return line;
	}

	/**
	 * Retorna o tipo semântico associado a este nó, se avaliado.
	 *
	 * @return {@link Type} inferido ou declarado, ou {@code null}
	 */
	public Type getEvalType() {
		return evalType;
	}

	/**
	 * Define o tipo semântico deste nó.
	 *
	 * @param evalType
	 *            tipo inferido ou decorado
	 */
	public void setEvalType(Type evalType) {
		this.evalType = evalType;
	}

	/**
	 * Retorna o rótulo textual conciso do nó para exibição gráfica.
	 *
	 * @return texto do nó (ex.: "if", "+", "x", "int a")
	 */
	public abstract String getLabel();

	/**
	 * Retorna a categoria conceitual para estilização visual e cores.
	 *
	 * @return nome da categoria (ex.: "PROGRAM", "BLOCK", "STMT", "EXPR", "DECL", "LITERAL", "ID")
	 */
	public abstract String getNodeCategory();

	/**
	 * Retorna a lista de nós filhos deste nó na ordem de derivação sintática.
	 *
	 * @return lista imutável ou mutável de nós filhos
	 */
	public abstract List<ASTNode> getChildren();

	/**
	 * Retorna uma descrição detalhada do nó para inspeção e tooltips.
	 *
	 * @return texto descritivo
	 */
	public String getDetails() {
		StringBuilder sb = new StringBuilder();
		sb.append(getLabel());
		if (evalType != null) {
			sb.append(" [tipo: ").append(evalType.toString()).append("]");
		}
		sb.append(" (linha ").append(line).append(")");
		return sb.toString();
	}

	/**
	 * Retorna o rótulo textual do nó.
	 *
	 * @return o mesmo texto de {@link #getLabel()}
	 */
	@Override
	public String toString() {
		return getLabel();
	}
}
