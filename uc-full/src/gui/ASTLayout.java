package gui;

import java.awt.Dimension;
import java.awt.Point;
import java.awt.Rectangle;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import parser.ast.ASTNode;

/**
 * Algoritmo de posicionamento hierárquico (layout) para árvores sintáticas (AST).
 *
 * <p>
 * Calcula coordenadas (x, y) e dimensões de cada nó em duas passadas:
 * </p>
 * <ol>
 * <li><b>Bottom-up</b>: calcula a largura total requerida por cada subárvore;</li>
 * <li><b>Top-down</b>: atribui coordenadas absolutas, centralizando nós pais sobre seus filhos.</li>
 * </ol>
 *
 * @author Walter Aoiama Nagai
 */
public class ASTLayout {
	/**
	 * Cria o posicionador de árvores com os parâmetros visuais padrão.
	 */
	public ASTLayout() {
	}

	/** Largura mínima da caixa de um nó, em pixels. */
	public static final int NODE_WIDTH = 90;
	/** Altura da caixa de um nó, em pixels. */
	public static final int NODE_HEIGHT = 36;
	/** Espaçamento horizontal mínimo entre irmãos, em pixels. */
	public static final int HORIZONTAL_GAP = 24;
	/** Espaçamento vertical entre níveis da árvore, em pixels. */
	public static final int VERTICAL_GAP = 52;
	/** Margem externa ao redor da árvore, em pixels. */
	public static final int MARGIN = 30;

	/** Caixas delimitadoras de cada nó, preenchidas durante o layout. */
	private final Map<ASTNode, Rectangle> boundsMap = new HashMap<ASTNode, Rectangle>();
	/** Largura acumulada da subárvore de cada nó (passada bottom-up). */
	private final Map<ASTNode, Integer> subtreeWidthMap = new HashMap<ASTNode, Integer>();
	/** Dimensão total do desenho após o último {@link #computeLayout}. */
	private Dimension totalSize = new Dimension(400, 300);

	/**
	 * Executa o cálculo de layout para a árvore com raiz informada.
	 *
	 * @param root
	 *            nó raiz da AST
	 * @return dimensões totais necessárias para renderizar a árvore
	 */
	public Dimension computeLayout(ASTNode root) {
		boundsMap.clear();
		subtreeWidthMap.clear();

		if (root == null) {
			totalSize = new Dimension(400, 300);
			return totalSize;
		}

		// Passada 1: calcular larguras das subárvores
		computeSubtreeWidths(root);

		// Passada 2: atribuir coordenadas (x, y)
		int startX = MARGIN;
		int startY = MARGIN;
		assignPositions(root, startX, startY);

		// Calcular dimensões totais
		int maxX = 0;
		int maxY = 0;
		for (Rectangle r : boundsMap.values()) {
			maxX = Math.max(maxX, r.x + r.width);
			maxY = Math.max(maxY, r.y + r.height);
		}
		totalSize = new Dimension(maxX + MARGIN, maxY + MARGIN);
		return totalSize;
	}

	/**
	 * Passada bottom-up: calcula a largura requerida pela subárvore de cada nó.
	 *
	 * @param node
	 *            nó visitado
	 * @return largura da subárvore enraizada em {@code node}
	 */
	private int computeSubtreeWidths(ASTNode node) {
		List<ASTNode> children = node.getChildren();
		if (children == null || children.isEmpty()) {
			int w = computeNodeWidth(node);
			subtreeWidthMap.put(node, w);
			return w;
		}

		int totalChildrenWidth = 0;
		for (int i = 0; i < children.size(); i++) {
			ASTNode child = children.get(i);
			int childW = computeSubtreeWidths(child);
			totalChildrenWidth += childW;
			if (i > 0) {
				totalChildrenWidth += HORIZONTAL_GAP;
			}
		}

		int nodeW = computeNodeWidth(node);
		int subtreeW = Math.max(nodeW, totalChildrenWidth);
		subtreeWidthMap.put(node, subtreeW);
		return subtreeW;
	}

	/**
	 * Passada top-down: atribui coordenadas absolutas, centralizando o nó pai
	 * sobre os filhos.
	 *
	 * @param node
	 *            nó a posicionar
	 * @param leftX
	 *            coordenada x da borda esquerda da área do nó
	 * @param topY
	 *            coordenada y do topo da caixa do nó
	 */
	private void assignPositions(ASTNode node, int leftX, int topY) {
		int nodeW = computeNodeWidth(node);
		int subtreeW = subtreeWidthMap.containsKey(node) ? subtreeWidthMap.get(node) : nodeW;
		List<ASTNode> children = node.getChildren();

		if (children == null || children.isEmpty()) {
			int posX = leftX + (subtreeW - nodeW) / 2;
			boundsMap.put(node, new Rectangle(posX, topY, nodeW, NODE_HEIGHT));
			return;
		}

		// Posicionar filhos
		int currentChildX = leftX;
		int totalChildrenW = 0;
		for (int i = 0; i < children.size(); i++) {
			ASTNode child = children.get(i);
			int cWidth = subtreeWidthMap.get(child);
			totalChildrenW += cWidth;
			if (i > 0) {
				totalChildrenW += HORIZONTAL_GAP;
			}
		}

		// Se a largura da subárvore for maior que os filhos, centraliza o bloco de filhos
		if (subtreeW > totalChildrenW) {
			currentChildX += (subtreeW - totalChildrenW) / 2;
		}

		for (ASTNode child : children) {
			int cWidth = subtreeWidthMap.get(child);
			assignPositions(child, currentChildX, topY + NODE_HEIGHT + VERTICAL_GAP);
			currentChildX += cWidth + HORIZONTAL_GAP;
		}

		// O nó pai fica centralizado sobre o ponto médio do primeiro e último filho
		Rectangle firstChildBounds = boundsMap.get(children.get(0));
		Rectangle lastChildBounds = boundsMap.get(children.get(children.size() - 1));
		int firstCenter = firstChildBounds.x + firstChildBounds.width / 2;
		int lastCenter = lastChildBounds.x + lastChildBounds.width / 2;
		int parentCenter = (firstCenter + lastCenter) / 2;
		int parentX = parentCenter - nodeW / 2;

		boundsMap.put(node, new Rectangle(parentX, topY, nodeW, NODE_HEIGHT));
	}

	/**
	 * Estima a largura da caixa de um nó a partir do tamanho do rótulo.
	 *
	 * @param node
	 *            nó da AST
	 * @return largura mínima suficiente para exibir o rótulo
	 */
	private int computeNodeWidth(ASTNode node) {
		String text = node.getLabel();
		int len = text != null ? text.length() : 0;
		int dynamicWidth = Math.max(NODE_WIDTH, len * 9 + 24);
		return dynamicWidth;
	}

	/**
	 * Retorna a caixa delimitadora de um nó calculada no último layout.
	 *
	 * @param node
	 *            nó da AST
	 * @return retângulo com posição e dimensões, ou {@code null} se não calculado
	 */
	public Rectangle getBounds(ASTNode node) {
		return boundsMap.get(node);
	}

	/**
	 * Retorna o mapa completo nó → caixa delimitadora.
	 *
	 * @return mapa preenchido pelo último {@link #computeLayout}
	 */
	public Map<ASTNode, Rectangle> getAllBounds() {
		return boundsMap;
	}

	/**
	 * Retorna a dimensão total do desenho calculada no último layout.
	 *
	 * @return tamanho em pixels
	 */
	public Dimension getTotalSize() {
		return totalSize;
	}

	/**
	 * Localiza o nó sob o ponto (x, y).
	 *
	 * @param p
	 *            ponto clicado
	 * @return nó clicado, ou {@code null} se nenhum
	 */
	public ASTNode getNodeAt(Point p) {
		if (p == null)
			return null;
		for (Map.Entry<ASTNode, Rectangle> entry : boundsMap.entrySet()) {
			if (entry.getValue().contains(p)) {
				return entry.getKey();
			}
		}
		return null;
	}
}
