package parser.ast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import symbols.Type;

/**
 * Nó representando o acesso a campos de um registro: {@code record.field}.
 *
 * @author Walter Aoiama Nagai
 */
public class RecordFieldNode extends ExprNode {
	private final ASTNode record;
	private final String fieldName;

	/**
	 * Constrói um nó de acesso a campo com tipo semântico já conhecido.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param record
	 *            expressão do registro (geralmente {@link IdNode})
	 * @param fieldName
	 *            nome do campo acessado
	 * @param evalType
	 *            tipo do campo, ou {@code null} se ainda não decorado
	 */
	public RecordFieldNode(int line, ASTNode record, String fieldName, Type evalType) {
		super(line, evalType);
		this.record = record;
		this.fieldName = fieldName;
	}

	/**
	 * Constrói um nó de acesso a campo sem tipo semântico decorado.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param record
	 *            expressão do registro (geralmente {@link IdNode})
	 * @param fieldName
	 *            nome do campo acessado
	 */
	public RecordFieldNode(int line, ASTNode record, String fieldName) {
		this(line, record, fieldName, null);
	}

	/**
	 * Retorna a expressão do registro.
	 *
	 * @return nó do registro
	 */
	public ASTNode getRecord() {
		return record;
	}

	/**
	 * Retorna o nome do campo acessado.
	 *
	 * @return nome do campo
	 */
	public String getFieldName() {
		return fieldName;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Rótulo no formato {@code ".campo"}.
	 * </p>
	 */
	@Override
	public String getLabel() {
		return "." + fieldName;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Categoria fixa {@code EXPR_RECORD}.
	 * </p>
	 */
	@Override
	public String getNodeCategory() {
		return "EXPR_RECORD";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Filho único: a expressão do registro (omitido se {@code null}).
	 * </p>
	 */
	@Override
	public List<ASTNode> getChildren() {
		if (record == null)
			return Collections.emptyList();
		List<ASTNode> list = new ArrayList<ASTNode>(1);
		list.add(record);
		return list;
	}
}