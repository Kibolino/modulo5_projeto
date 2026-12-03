package gui;

import java.awt.Color;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;

import javax.swing.Icon;
import javax.swing.ImageIcon;

/**
 * Utilitário de ícones simples da IDE μC.
 *
 * <p>
 * Os ícones são desenhados com {@link Graphics2D} — sem dependências externas.
 * </p>
 *
 * @author Walter Aoiama Nagai
 */
public class ThemeManager {

	/**
	 * Cria o utilitário (classe estática — não deve ser instanciada).
	 */
	private ThemeManager() {
	}

	/**
	 * Desenha um ícone simples de 16x16 para a toolbar.
	 *
	 * @param kind
	 *            tipo de ícone: "new", "open", "save" ou "compile"
	 * @return o ícone gerado
	 */
	public static Icon createIcon(String kind) {
		BufferedImage img = new BufferedImage(16, 16,
				BufferedImage.TYPE_INT_ARGB);
		Graphics2D g = img.createGraphics();
		g.setRenderingHint(RenderingHints.KEY_ANTIALIASING,
				RenderingHints.VALUE_ANTIALIAS_ON);
		Color fg = new Color(0x33, 0x33, 0x33);
		g.setColor(fg);
		if (kind.equals("new")) {
			// folha de papel com cantos dobrados
			g.drawRect(3, 2, 9, 12);
			g.drawLine(3, 2, 7, 2);
			g.drawLine(7, 2, 7, 5);
			g.drawLine(7, 5, 10, 5);
			g.drawLine(10, 5, 10, 2);
		} else if (kind.equals("open")) {
			// pasta aberta
			g.drawLine(2, 6, 6, 6);
			g.drawLine(6, 6, 8, 4);
			g.drawLine(8, 4, 13, 4);
			g.drawLine(13, 4, 14, 6);
			g.drawLine(14, 6, 14, 13);
			g.drawLine(14, 13, 2, 13);
			g.drawLine(2, 13, 2, 6);
		} else if (kind.equals("save")) {
			// disquete
			g.drawRect(2, 2, 12, 12);
			g.drawRect(5, 5, 6, 4);
			g.drawLine(5, 11, 11, 11);
		} else if (kind.equals("compile")) {
			// seta de execução
			g.fillPolygon(new int[] { 4, 4, 13 }, new int[] { 3, 13, 8 }, 3);
		}
		g.dispose();
		return new ImageIcon(img);
	}
}
