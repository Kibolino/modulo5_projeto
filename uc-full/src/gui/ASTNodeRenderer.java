package gui;

import java.awt.BasicStroke;
import java.awt.Color;
import java.awt.Font;
import java.awt.FontMetrics;
import java.awt.Graphics2D;
import java.awt.Rectangle;
import java.awt.RenderingHints;
import java.awt.Stroke;

import parser.ast.ASTNode;
import symbols.Type;

/**
 * Renderizador visual de nós e arestas da AST com estilo profissional e cores pedagógicas.
 *
 * @author Walter Aoiama Nagai
 */
public class ASTNodeRenderer {
	/**
	 * Cria o renderizador com as fontes e traços padrão.
	 */
	public ASTNodeRenderer() {
	}

	/** Fonte do rótulo principal do nó. */
	private static final Font NODE_FONT = new Font("SansSerif", Font.BOLD, 12);
	/** Fonte menor usada para exibir o tipo semântico. */
	private static final Font TYPE_FONT = new Font("SansSerif", Font.PLAIN, 9);
	/** Traço das arestas pai → filho. */
	private static final Stroke EDGE_STROKE = new BasicStroke(1.5f);
	/** Traço da borda de um nó selecionado. */
	private static final Stroke SELECTED_STROKE = new BasicStroke(2.5f);
	/** Traço da borda padrão dos nós. */
	private static final Stroke NORMAL_STROKE = new BasicStroke(1.2f);
	/** Cor das arestas pai → filho. */
	private static final Color EDGE_COLOR = new Color(140, 150, 160);

	/**
	 * Configuração de cores (fundo, borda e texto) para uma categoria de nó.
	 */
	public static class NodeStyle {
		/** Cor de preenchimento da caixa. */
		public final Color background;
		/** Cor do contorno da caixa. */
		public final Color border;
		/** Cor do texto do rótulo. */
		public final Color text;

		/**
		 * Cria uma configuração de cores.
		 *
		 * @param background
		 *            cor de preenchimento
		 * @param border
		 *            cor do contorno
		 * @param text
		 *            cor do texto
		 */
		public NodeStyle(Color background, Color border, Color text) {
			this.background = background;
			this.border = border;
			this.text = text;
		}
	}

	/**
	 * Retorna a paleta de cores da categoria de nó informada.
	 *
	 * @param category
	 *            categoria retornada por {@link ASTNode#getNodeCategory()}
	 * @return estilo com fundo, borda e cor de texto
	 */
	public static NodeStyle getStyle(String category) {
		if (category == null)
			return new NodeStyle(new Color(245, 245, 245), new Color(120, 120, 120), Color.BLACK);

		switch (category) {
		case "PROGRAM":
		case "BLOCK":
			return new NodeStyle(new Color(232, 245, 233), new Color(46, 125, 50), new Color(27, 94, 32));
		case "DECL":
			return new NodeStyle(new Color(255, 248, 225), new Color(245, 127, 23), new Color(191, 54, 12));
		case "STMT_IF":
		case "STMT_LOOP":
		case "STMT_CONTROL":
			return new NodeStyle(new Color(227, 242, 253), new Color(21, 101, 192), new Color(13, 71, 161));
		case "STMT_ASSIGN":
			return new NodeStyle(new Color(237, 231, 246), new Color(81, 45, 168), new Color(49, 27, 146));
		case "STMT_IO":
			return new NodeStyle(new Color(224, 247, 250), new Color(0, 131, 143), new Color(0, 77, 64));
		case "EXPR_BINOP":
		case "EXPR_UNOP":
			return new NodeStyle(new Color(243, 229, 245), new Color(123, 31, 162), new Color(74, 20, 140));
		case "LITERAL":
			return new NodeStyle(new Color(255, 253, 231), new Color(251, 192, 45), new Color(130, 119, 23));
		case "ID":
			return new NodeStyle(new Color(250, 250, 250), new Color(97, 97, 97), new Color(33, 33, 33));
		case "EXPR_ARRAY":
		case "EXPR_RECORD":
			return new NodeStyle(new Color(224, 242, 241), new Color(0, 105, 92), new Color(0, 77, 64));
		default:
			return new NodeStyle(new Color(245, 245, 245), new Color(120, 120, 120), Color.BLACK);
		}
	}

	/**
	 * Desenha a aresta entre um nó pai e um nó filho, com um cotovelo
	 * intermediário para suavizar a conexão.
	 *
	 * @param g
	 *            contexto gráfico
	 * @param parentBounds
	 *            caixa do nó pai
	 * @param childBounds
	 *            caixa do nó filho
	 */
	public void drawEdge(Graphics2D g, Rectangle parentBounds, Rectangle childBounds) {
		g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
		g.setColor(EDGE_COLOR);
		g.setStroke(EDGE_STROKE);

		int x1 = parentBounds.x + parentBounds.width / 2;
		int y1 = parentBounds.y + parentBounds.height;
		int x2 = childBounds.x + childBounds.width / 2;
		int y2 = childBounds.y;

		// Conexão suave vertical/curva
		int midY = (y1 + y2) / 2;
		g.drawLine(x1, y1, x1, midY);
		g.drawLine(x1, midY, x2, midY);
		g.drawLine(x2, midY, x2, y2);
	}

	/**
	 * Desenha um nó individual da AST com sombra suave, borda arredondada e
	 * cores temáticas; exibe o tipo semântico quando disponível.
	 *
	 * @param g
	 *            contexto gráfico
	 * @param node
	 *            nó da AST a desenhar
	 * @param b
	 *            caixa delimitadora do nó
	 * @param isSelected
	 *            {@code true} para realçar a seleção (borda laranja)
	 */
	public void drawNode(Graphics2D g, ASTNode node, Rectangle b, boolean isSelected) {
		g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
		g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);

		NodeStyle style = getStyle(node.getNodeCategory());

		// Sombra
		g.setColor(new Color(0, 0, 0, 25));
		g.fillRoundRect(b.x + 2, b.y + 2, b.width, b.height, 10, 10);

		// Fundo do nó
		g.setColor(style.background);
		g.fillRoundRect(b.x, b.y, b.width, b.height, 10, 10);

		// Borda
		if (isSelected) {
			g.setColor(new Color(255, 140, 0));
			g.setStroke(SELECTED_STROKE);
			g.drawRoundRect(b.x - 1, b.y - 1, b.width + 2, b.height + 2, 12, 12);
		} else {
			g.setColor(style.border);
			g.setStroke(NORMAL_STROKE);
			g.drawRoundRect(b.x, b.y, b.width, b.height, 10, 10);
		}

		// Rótulo principal
		String label = node.getLabel();
		Type evalType = node.getEvalType();

		g.setFont(NODE_FONT);
		FontMetrics fm = g.getFontMetrics();
		int textW = fm.stringWidth(label);
		int textX = b.x + (b.width - textW) / 2;

		if (evalType != null) {
			// Com tipo: rótulo um pouco acima, tipo abaixo
			int textY = b.y + (b.height / 2) + (fm.getAscent() / 2) - 4;
			g.setColor(style.text);
			g.drawString(label, textX, textY);

			// Tipo em fonte menor
			g.setFont(TYPE_FONT);
			FontMetrics tfm = g.getFontMetrics();
			String typeStr = ":" + evalType.toString();
			int typeW = tfm.stringWidth(typeStr);
			int typeX = b.x + (b.width - typeW) / 2;
			int typeY = b.y + b.height - 4;
			g.setColor(new Color(90, 90, 90));
			g.drawString(typeStr, typeX, typeY);
		} else {
			// Apenas rótulo centralizado verticalmente
			int textY = b.y + (b.height / 2) + (fm.getAscent() / 2) - 2;
			g.setColor(style.text);
			g.drawString(label, textX, textY);
		}
	}
}
