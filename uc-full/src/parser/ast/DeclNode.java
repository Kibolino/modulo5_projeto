package parser.ast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import symbols.Record;
import symbols.Type;

/**
 * Nó representando uma declaração de variável ou registro: {@code type id;}.
 *
 * @author Walter Aoiama Nagai
 */
public class DeclNode extends ASTNode {
	private final Type type;
	private final String idName;
	private final List<DeclNode> recordFields;

	/**
	 * Constrói um nó de declaração simples (sem campos de registro).
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param type
	 *            tipo declarado
	 * @param idName
	 *            nome da variável declarada
	 */
	public DeclNode(int line, Type type, String idName) {
		this(line, type, idName, null);
	}

	/**
	 * Constrói um nó de declaração, opcionalmente com campos de registro.
	 *
	 * @param line
	 *            linha no código-fonte (1-based)
	 * @param type
	 *            tipo declarado (pode ser {@link Record})
	 * @param idName
	 *            nome da variável declarada
	 * @param recordFields
	 *            declarações dos campos, quando {@code type} é um registro
	 *            (ou {@code null} para declaração simples)
	 */
	public DeclNode(int line, Type type, String idName, List<DeclNode> recordFields) {
		super(line);
		this.type = type;
		this.idName = idName;
		this.recordFields = recordFields != null ? recordFields : Collections.<DeclNode>emptyList();
		setEvalType(type);
	}

	/**
	 * Retorna o tipo declarado.
	 *
	 * @return tipo da variável
	 */
	public Type getType() {
		return type;
	}

	/**
	 * Retorna o nome da variável declarada.
	 *
	 * @return identificador declarado
	 */
	public String getIdName() {
		return idName;
	}

	/**
	 * Retorna os campos da declaração, quando esta é um registro.
	 *
	 * @return lista de campos (vazia para declarações simples)
	 */
	public List<DeclNode> getRecordFields() {
		return recordFields;
	}

	/**
	 * Verifica se a declaração é de um registro.
	 *
	 * @return {@code true} se o tipo é {@link Record} ou há campos
	 */
	public boolean isRecord() {
		return type instanceof Record || !recordFields.isEmpty();
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Rótulo no formato {@code "tipo nome"} (ex.: {@code "int x"}).
	 * </p>
	 */
	@Override
	public String getLabel() {
		if (type != null) {
			return type.toString() + " " + idName;
		}
		return idName;
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Categoria fixa {@code DECL}.
	 * </p>
	 */
	@Override
	public String getNodeCategory() {
		return "DECL";
	}

	/**
	 * {@inheritDoc}
	 *
	 * <p>
	 * Filhos: os campos do registro (vazio para declarações simples).
	 * </p>
	 */
	@Override
	public List<ASTNode> getChildren() {
		if (recordFields.isEmpty())
			return Collections.emptyList();
		return new ArrayList<ASTNode>(recordFields);
	}
}