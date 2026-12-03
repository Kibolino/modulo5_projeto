package gui;

import java.awt.Color;
import java.awt.Dimension;
import java.awt.Rectangle;
import java.io.File;
import java.io.FileWriter;
import java.io.IOException;
import java.io.PrintWriter;
import java.util.List;
import java.util.Map;

import parser.ast.ASTNode;
import symbols.Type;

/**
 * Exportador vetorial da Árvore Sintática Abstrata (AST) em formato SVG.
 *
 * <p>
 * Gera arquivos SVG autocontidos, compatíveis com todos os navegadores e editores
 * vetoriais (Inkscape, Figma, Illustrator), sem depender de nenhuma biblioteca
 * externa (Java padrão puro).
 * </p>
 *
 * @author Walter Aoiama Nagai
 */
public class SVGExporter {

	/**
	 * Classe utilitária estática — não deve ser instanciada.
	 */
	private SVGExporter() {
	}

	/**
	 * Exporta a AST para um arquivo SVG.
	 *
	 * @param root
	 *            raiz da AST
	 * @param layout
	 *            layout calculado da árvore
	 * @param file
	 *            arquivo de destino
	 * @throws IOException
	 *             em caso de erro na escrita
	 */
	public static void exportToFile(ASTNode root, ASTLayout layout, File file) throws IOException {
		String svg = generateSVG(root, layout);
		PrintWriter out = null;
		try {
			out = new PrintWriter(new FileWriter(file));
			out.print(svg);
		} finally {
			if (out != null)
				out.close();
		}
	}

	/**
	 * Gera o código XML completo do SVG para a AST fornecida.
	 *
	 * @param root
	 *            raiz da AST
	 * @param layout
	 *            layout calculado
	 * @return string contendo o documento SVG
	 */
	public static String generateSVG(ASTNode root, ASTLayout layout) {
		if (root == null || layout == null)
			return "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"400\" height=\"200\"></svg>";

		Dimension size = layout.getTotalSize();
		Map<ASTNode, Rectangle> bounds = layout.getAllBounds();

		StringBuilder sb = new StringBuilder(10000);
		sb.append("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n");
		sb.append(String.format("<svg xmlns=\"http://www.w3.org/2000/svg\" version=\"1.1\" "
				+ "width=\"%d\" height=\"%d\" viewBox=\"0 0 %d %d\">\n",
				size.width, size.height, size.width, size.height));

		// Definições de filtros e estilos
		sb.append("  <defs>\n");
		sb.append("    <filter id=\"node-shadow\" x=\"-10%\" y=\"-10%\" width=\"130%\" height=\"130%\">\n");
		sb.append("      <feDropShadow dx=\"2\" dy=\"2\" stdDeviation=\"2\" flood-opacity=\"0.15\"/>\n");
		sb.append("    </filter>\n");
		sb.append("    <style>\n");
		sb.append("      .edge { stroke: #8C96A0; stroke-width: 1.5; fill: none; }\n");
		sb.append("      .node-text { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; font-size: 12px; font-weight: bold; text-anchor: middle; dominant-baseline: middle; }\n");
		sb.append("      .type-text { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; font-size: 9px; fill: #5A5A5A; text-anchor: middle; dominant-baseline: middle; }\n");
		sb.append("    </style>\n");
		sb.append("  </defs>\n\n");

		// Fundo branco
		sb.append(String.format("  <rect width=\"%d\" height=\"%d\" fill=\"#FFFFFF\"/>\n\n", size.width, size.height));

		// Camada 1: Arestas
		sb.append("  <!-- Arestas -->\n");
		sb.append("  <g id=\"edges\">\n");
		renderEdgesSVG(sb, root, bounds);
		sb.append("  </g>\n\n");

		// Camada 2: Nós
		sb.append("  <!-- Nós -->\n");
		sb.append("  <g id=\"nodes\">\n");
		renderNodesSVG(sb, root, bounds);
		sb.append("  </g>\n");

		sb.append("</svg>\n");
		return sb.toString();
	}

	/**
	 * Gera recursivamente os elementos de aresta (pai → filho).
	 *
	 * @param sb
	 *            acumulador do documento SVG
	 * @param node
	 *            nó visitado
	 * @param bounds
	 *            caixas delimitadoras calculadas pelo layout
	 */
	private static void renderEdgesSVG(StringBuilder sb, ASTNode node, Map<ASTNode, Rectangle> bounds) {
		if (node == null)
			return;
		Rectangle pBounds = bounds.get(node);
		List<ASTNode> children = node.getChildren();
		if (pBounds != null && children != null) {
			int x1 = pBounds.x + pBounds.width / 2;
			int y1 = pBounds.y + pBounds.height;

			for (ASTNode child : children) {
				Rectangle cBounds = bounds.get(child);
				if (cBounds != null) {
					int x2 = cBounds.x + cBounds.width / 2;
					int y2 = cBounds.y;
					int midY = (y1 + y2) / 2;

					sb.append(String.format("    <path class=\"edge\" d=\"M %d %d L %d %d L %d %d L %d %d\"/>\n",
							x1, y1, x1, midY, x2, midY, x2, y2));
				}
				renderEdgesSVG(sb, child, bounds);
			}
		}
	}

	/**
	 * Gera recursivamente os elementos de nó (caixa, rótulo e tipo).
	 *
	 * @param sb
	 *            acumulador do documento SVG
	 * @param node
	 *            nó visitado
	 * @param bounds
	 *            caixas delimitadoras calculadas pelo layout
	 */
	private static void renderNodesSVG(StringBuilder sb, ASTNode node, Map<ASTNode, Rectangle> bounds) {
		if (node == null)
			return;
		Rectangle b = bounds.get(node);
		if (b != null) {
			ASTNodeRenderer.NodeStyle style = ASTNodeRenderer.getStyle(node.getNodeCategory());
			String bgColor = toHexColor(style.background);
			String borderColor = toHexColor(style.border);
			String textColor = toHexColor(style.text);
			String label = escapeXML(node.getLabel());
			Type evalType = node.getEvalType();

			int cx = b.x + b.width / 2;

			sb.append("    <g filter=\"url(#node-shadow)\">\n");
			sb.append(String.format("      <rect x=\"%d\" y=\"%d\" width=\"%d\" height=\"%d\" rx=\"8\" ry=\"8\" "
					+ "fill=\"%s\" stroke=\"%s\" stroke-width=\"1.2\"/>\n",
					b.x, b.y, b.width, b.height, bgColor, borderColor));

			if (evalType != null) {
				int textY = b.y + (b.height / 2) - 4;
				int typeY = b.y + b.height - 7;
				sb.append(String.format("      <text class=\"node-text\" x=\"%d\" y=\"%d\" fill=\"%s\">%s</text>\n",
						cx, textY, textColor, label));
				sb.append(String.format("      <text class=\"type-text\" x=\"%d\" y=\"%d\">:%s</text>\n",
						cx, typeY, escapeXML(evalType.toString())));
			} else {
				int textY = b.y + (b.height / 2) + 1;
				sb.append(String.format("      <text class=\"node-text\" x=\"%d\" y=\"%d\" fill=\"%s\">%s</text>\n",
						cx, textY, textColor, label));
			}

			sb.append("    </g>\n");
		}

		List<ASTNode> children = node.getChildren();
		if (children != null) {
			for (ASTNode child : children) {
				renderNodesSVG(sb, child, bounds);
			}
		}
	}

	/**
	 * Converte uma cor AWT para o formato hexadecimal CSS/SVG.
	 *
	 * @param c
	 *            cor a converter
	 * @return string {@code #RRGGBB}
	 */
	private static String toHexColor(Color c) {
		return String.format("#%02X%02X%02X", c.getRed(), c.getGreen(), c.getBlue());
	}

	/**
	 * Escapa caracteres reservados do XML para uso em atributos/texto.
	 *
	 * @param text
	 *            texto a escapar
	 * @return texto seguro para o documento SVG
	 */
	private static String escapeXML(String text) {
		if (text == null)
			return "";
		return text.replace("&", "&amp;")
				.replace("<", "&lt;")
				.replace(">", "&gt;")
				.replace("\"", "&quot;")
				.replace("'", "&apos;");
	}
}
