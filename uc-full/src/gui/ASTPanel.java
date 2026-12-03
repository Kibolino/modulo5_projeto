package gui;

import java.awt.BorderLayout;
import java.awt.Color;
import java.awt.Cursor;
import java.awt.Dimension;
import java.awt.FlowLayout;
import java.awt.Font;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.Point;
import java.awt.Rectangle;
import java.awt.RenderingHints;
import java.awt.event.ActionEvent;
import java.awt.event.ActionListener;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;
import java.awt.event.MouseWheelEvent;
import java.awt.geom.AffineTransform;
import java.awt.geom.NoninvertibleTransformException;
import java.awt.geom.Point2D;
import java.io.File;
import java.util.List;
import java.util.Map;

import javax.swing.BorderFactory;
import javax.swing.JButton;
import javax.swing.JFileChooser;
import javax.swing.JLabel;
import javax.swing.JOptionPane;
import javax.swing.JPanel;
import javax.swing.JToolBar;
import javax.swing.filechooser.FileNameExtensionFilter;

import parser.ast.ASTNode;

/**
 * Painel interativo de visualização gráfica da Árvore Sintática Abstrata (AST).
 *
 * <p>
 * Oferece renderização vetorial com zoom livre (0.2x a 4.0x), arrasto da tela
 * (pan), seleção de nós com inspeção de detalhes, destaque sincronizado no
 * editor de código e exportação vetorial para SVG.
 * </p>
 *
 * @author Walter Aoiama Nagai
 */
public class ASTPanel extends JPanel {
	/** Identificador de serialização (compatibilidade binária). */
	private static final long serialVersionUID = 1L;

	/**
	 * Listener acionado quando um nó da AST é selecionado no canvas.
	 */
	public interface NodeSelectionListener {
		/**
		 * Notifica a seleção de um nó.
		 *
		 * @param node
		 *            nó selecionado, ou {@code null} se a seleção foi limpa
		 */
		void onNodeSelected(ASTNode node);
	}

	/** Raiz da árvore em exibição, ou {@code null} se vazia. */
	private ASTNode root;
	/** Algoritmo de posicionamento da árvore. */
	private final ASTLayout layout;
	/** Renderizador de nós e arestas. */
	private final ASTNodeRenderer renderer;
	/** Nó atualmente selecionado, ou {@code null}. */
	private ASTNode selectedNode;
	/** Callback para propagar a seleção de nós ao editor. */
	private NodeSelectionListener selectionListener;

	/** Fator de zoom atual (0.15 a 4.0). */
	private double zoom = 1.0;
	/** Translação horizontal da cena, em pixels. */
	private double panX = 0;
	/** Translação vertical da cena, em pixels. */
	private double panY = 0;
	/** Ponto do último arrasto de mouse (pan). */
	private Point lastDragPoint;

	/** Canvas interno responsável pela renderização da árvore. */
	private final TreeCanvas canvas;
	/** Rótulo de status (contagem de nós e profundidade). */
	private final JLabel statusLabel;
	/** Rótulo com o zoom atual em porcentagem. */
	private final JLabel zoomLabel;
	/** Botões da barra de ferramentas (zoom, ajuste, exportação). */
	private final JButton[] toolbarButtons = new JButton[5];
	/** Tamanho da fonte da mensagem de placeholder do canvas. */
	private int placeholderFontSize = 14;

	/**
	 * Cria o painel com barra de ferramentas, canvas central e barra de status.
	 */
	public ASTPanel() {
		setLayout(new BorderLayout());

		layout = new ASTLayout();
		renderer = new ASTNodeRenderer();

		// Barra de ferramentas superior
		JToolBar toolbar = createToolbar();
		add(toolbar, BorderLayout.NORTH);

		// Canvas central
		canvas = new TreeCanvas();
		add(canvas, BorderLayout.CENTER);

		// Barra de status inferior
		JPanel statusPanel = new JPanel(new BorderLayout());
		statusPanel.setBorder(BorderFactory.createEmptyBorder(4, 8, 4, 8));
		statusPanel.setBackground(new Color(245, 245, 245));

		statusLabel = new JLabel("Nenhuma árvore carregada");
		statusLabel.setFont(new Font("SansSerif", Font.PLAIN, 11));
		statusLabel.setForeground(new Color(90, 90, 90));
		statusPanel.add(statusLabel, BorderLayout.WEST);

		zoomLabel = new JLabel("100%");
		zoomLabel.setFont(new Font("SansSerif", Font.PLAIN, 11));
		zoomLabel.setForeground(new Color(120, 120, 120));
		statusPanel.add(zoomLabel, BorderLayout.EAST);

		add(statusPanel, BorderLayout.SOUTH);
	}

	/**
	 * Monta a barra de ferramentas com controles de zoom, ajuste à tela e
	 * exportação SVG.
	 *
	 * @return a barra de ferramentas configurada
	 */
	private JToolBar createToolbar() {
		JToolBar tb = new JToolBar();
		tb.setFloatable(false);
		tb.setBorder(BorderFactory.createMatteBorder(0, 0, 1, 0, new Color(220, 220, 220)));
		tb.setBackground(new Color(248, 248, 250));

		JButton btnZoomIn = new JButton("+ Zoom");
		btnZoomIn.setToolTipText("Aumentar zoom (ou Ctrl + roda do mouse)");
		btnZoomIn.addActionListener(new ActionListener() {
			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Aumenta o zoom em 20% em torno do centro do canvas.
			 * </p>
			 */
			@Override
			public void actionPerformed(ActionEvent e) {
				setZoom(zoom * 1.2, canvas.getWidth() / 2, canvas.getHeight() / 2);
			}
		});

		JButton btnZoomOut = new JButton("- Zoom");
		btnZoomOut.setToolTipText("Diminuir zoom (ou Ctrl + roda do mouse)");
		btnZoomOut.addActionListener(new ActionListener() {
			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Diminui o zoom em 20% em torno do centro do canvas.
			 * </p>
			 */
			@Override
			public void actionPerformed(ActionEvent e) {
				setZoom(zoom / 1.2, canvas.getWidth() / 2, canvas.getHeight() / 2);
			}
		});

		JButton btnZoomReset = new JButton("100%");
		btnZoomReset.setToolTipText("Restaurar escala padrão");
		btnZoomReset.addActionListener(new ActionListener() {
			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Restaura escala 100% e centraliza a árvore.
			 * </p>
			 */
			@Override
			public void actionPerformed(ActionEvent e) {
				zoom = 1.0;
				panX = 0;
				panY = 0;
				updateZoomLabel();
				canvas.repaint();
			}
		});

		JButton btnFit = new JButton("Ajustar");
		btnFit.setToolTipText("Ajustar a árvore inteira à janela");
		btnFit.addActionListener(new ActionListener() {
			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Ajusta a árvore inteira à área visível do canvas.
			 * </p>
			 */
			@Override
			public void actionPerformed(ActionEvent e) {
				fitToScreen();
			}
		});

		JButton btnExport = new JButton("Exportar SVG");
		btnExport.setToolTipText("Salvar a árvore como imagem vetorial SVG");
		btnExport.addActionListener(new ActionListener() {
			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Abre o seletor de arquivo e exporta a árvore em SVG.
			 * </p>
			 */
			@Override
			public void actionPerformed(ActionEvent e) {
				exportSVG();
			}
		});

		toolbarButtons[0] = btnZoomIn;
		toolbarButtons[1] = btnZoomOut;
		toolbarButtons[2] = btnZoomReset;
		toolbarButtons[3] = btnFit;
		toolbarButtons[4] = btnExport;
		// fonte padrão razoável; o Editor ajusta via setUiFontSize
		Font defaultUiFont = new Font("SansSerif", Font.PLAIN, 12);
		for (JButton b : toolbarButtons)
			b.setFont(defaultUiFont);

		tb.add(btnZoomIn);
		tb.add(btnZoomOut);
		tb.add(btnZoomReset);
		tb.add(btnFit);
		tb.addSeparator();
		tb.add(btnExport);

		return tb;
	}

	/**
	 * Ajusta o tamanho da fonte dos elementos de interface (botões da
	 * barra de ferramentas, rótulos de status e mensagem de placeholder do
	 * canvas), mantendo paridade visual com as demais abas do editor.
	 *
	 * @param size
	 *            tamanho em pontos (geralmente o tamanho dos menus)
	 */
	public void setUiFontSize(int size) {
		Font uiFont = new Font("SansSerif", Font.PLAIN, size);
		for (JButton b : toolbarButtons)
			b.setFont(uiFont);
		statusLabel.setFont(uiFont);
		zoomLabel.setFont(uiFont);
		// placeholder um pouco menor para hierarquia visual
		placeholderFontSize = Math.max(12, size - 2);
		canvas.repaint();
	}

	/**
	 * Atualiza o nó raiz e recalcula a árvore.
	 *
	 * @param rootNode
	 *            raiz da AST gerada pelo compilador
	 */
	public void setRoot(ASTNode rootNode) {
		this.root = rootNode;
		this.selectedNode = null;
		if (root != null) {
			layout.computeLayout(root);
			int count = countNodes(root);
			int depth = computeDepth(root);
			statusLabel.setText(String.format("AST: %d nós · profundidade: %d", count, depth));
			fitToScreen();
		} else {
			statusLabel.setText("Nenhuma árvore disponível");
			canvas.repaint();
		}
	}

	/**
	 * Limpa a árvore exibida.
	 */
	public void clear() {
		this.root = null;
		this.selectedNode = null;
		statusLabel.setText("Nenhuma árvore disponível");
		canvas.repaint();
	}

	/**
	 * Define o ouvinte de seleção de nós.
	 *
	 * @param listener
	 *            callback chamado ao clicar em um nó
	 */
	public void setNodeSelectionListener(NodeSelectionListener listener) {
		this.selectionListener = listener;
	}

	/**
	 * Seleciona programaticamente um nó e atualiza o status.
	 *
	 * @param node
	 *            nó a selecionar, ou {@code null} para limpar
	 */
	public void setSelectedNode(ASTNode node) {
		this.selectedNode = node;
		if (node != null) {
			statusLabel.setText("Selecionado: " + node.getDetails());
		}
		canvas.repaint();
	}

	/**
	 * Aplica um novo fator de zoom mantendo o ponto indicado estável na tela.
	 *
	 * @param newZoom
	 *            fator desejado (limitado a 0.15–4.0)
	 * @param centerX
	 *            coordenada x do ponto de ancoragem na tela
	 * @param centerY
	 *            coordenada y do ponto de ancoragem na tela
	 */
	private void setZoom(double newZoom, double centerX, double centerY) {
		newZoom = Math.max(0.15, Math.min(4.0, newZoom));
		double factor = newZoom / zoom;
		panX = centerX - factor * (centerX - panX);
		panY = centerY - factor * (centerY - panY);
		zoom = newZoom;
		updateZoomLabel();
		canvas.repaint();
	}

	/**
	 * Atualiza o rótulo de zoom com a porcentagem atual.
	 */
	private void updateZoomLabel() {
		zoomLabel.setText(String.format("%d%%", (int) Math.round(zoom * 100)));
	}

	/**
	 * Ajusta zoom e translação para que a árvore inteira caiba na janela.
	 */
	private void fitToScreen() {
		if (root == null)
			return;
		Dimension totalSize = layout.getTotalSize();
		int panelW = canvas.getWidth();
		int panelH = canvas.getHeight();

		if (panelW <= 0 || panelH <= 0) {
			panelW = 500;
			panelH = 400;
		}

		double scaleX = (double) (panelW - 40) / totalSize.width;
		double scaleY = (double) (panelH - 40) / totalSize.height;
		zoom = Math.min(1.0, Math.min(scaleX, scaleY));
		zoom = Math.max(0.2, zoom);

		panX = (panelW - totalSize.width * zoom) / 2;
		panY = 20;

		updateZoomLabel();
		canvas.repaint();
	}

	/**
	 * Abre o diálogo de salvamento e exporta a árvore em SVG.
	 */
	private void exportSVG() {
		if (root == null) {
			JOptionPane.showMessageDialog(this, "Não há árvore compilada para exportar.", "Exportar SVG",
					JOptionPane.INFORMATION_MESSAGE);
			return;
		}

		JFileChooser fc = new JFileChooser();
		fc.setDialogTitle("Salvar Árvore Sintática em SVG");
		fc.setSelectedFile(new File("ast_arvore.svg"));
		fc.setFileFilter(new FileNameExtensionFilter("Arquivo SVG (*.svg)", "svg"));

		int res = fc.showSaveDialog(this);
		if (res == JFileChooser.APPROVE_OPTION) {
			File file = fc.getSelectedFile();
			if (!file.getName().toLowerCase().endsWith(".svg")) {
				file = new File(file.getParentFile(), file.getName() + ".svg");
			}
			try {
				SVGExporter.exportToFile(root, layout, file);
				JOptionPane.showMessageDialog(this, "Árvore exportada com sucesso em:\n" + file.getAbsolutePath(),
						"Exportar SVG", JOptionPane.INFORMATION_MESSAGE);
			} catch (Exception ex) {
				JOptionPane.showMessageDialog(this, "Erro ao salvar arquivo:\n" + ex.getMessage(), "Erro",
						JOptionPane.ERROR_MESSAGE);
			}
		}
	}

	/**
	 * Conta recursivamente os nós da árvore.
	 *
	 * @param node
	 *            nó visitado
	 * @return número de nós na subárvore enraizada em {@code node}
	 */
	private int countNodes(ASTNode node) {
		if (node == null)
			return 0;
		int count = 1;
		List<ASTNode> children = node.getChildren();
		if (children != null) {
			for (ASTNode child : children) {
				count += countNodes(child);
			}
		}
		return count;
	}

	/**
	 * Calcula recursivamente a profundidade máxima da árvore.
	 *
	 * @param node
	 *            nó visitado
	 * @return profundidade da subárvore enraizada em {@code node}
	 */
	private int computeDepth(ASTNode node) {
		if (node == null)
			return 0;
		int maxChildDepth = 0;
		List<ASTNode> children = node.getChildren();
		if (children != null) {
			for (ASTNode child : children) {
				maxChildDepth = Math.max(maxChildDepth, computeDepth(child));
			}
		}
		return 1 + maxChildDepth;
	}

	/**
	 * Canvas interno que executa a renderização com transformações de zoom e pan.
	 */
	private class TreeCanvas extends JPanel {
		/** Identificador de serialização (compatibilidade binária). */
		private static final long serialVersionUID = 1L;

		/**
		 * Cria o canvas e registra os manipuladores de mouse (pan, clique e
		 * zoom por roda).
		 */
		public TreeCanvas() {
			setBackground(Color.WHITE);
			setCursor(Cursor.getPredefinedCursor(Cursor.HAND_CURSOR));

			MouseAdapter mouseHandler = new MouseAdapter() {
				/**
				 * {@inheritDoc}
				 *
				 * <p>
				 * Registra o ponto de início do arrasto (pan).
				 * </p>
				 */
				@Override
				public void mousePressed(MouseEvent e) {
					lastDragPoint = e.getPoint();
				}

				/**
				 * {@inheritDoc}
				 *
				 * <p>
				 * Desloca a cena (pan) conforme o arrasto do mouse.
				 * </p>
				 */
				@Override
				public void mouseDragged(MouseEvent e) {
					if (lastDragPoint != null) {
						int dx = e.getX() - lastDragPoint.x;
						int dy = e.getY() - lastDragPoint.y;
						panX += dx;
						panY += dy;
						lastDragPoint = e.getPoint();
						repaint();
					}
				}

				/**
				 * {@inheritDoc}
				 *
				 * <p>
				 * Converte o clique para coordenadas da cena e seleciona o nó
				 * sob o cursor, notificando o
				 * {@link NodeSelectionListener} registrado.
				 * </p>
				 */
				@Override
				public void mouseClicked(MouseEvent e) {
					if (root == null)
						return;
					try {
						Point2D worldPoint = screenToWorld(e.getPoint());
						Point p = new Point((int) worldPoint.getX(), (int) worldPoint.getY());
						ASTNode clickedNode = layout.getNodeAt(p);
						setSelectedNode(clickedNode);
						if (clickedNode != null && selectionListener != null) {
							selectionListener.onNodeSelected(clickedNode);
						}
					} catch (Exception ex) {
						// ignora erro de transformação
					}
				}

				/**
				 * {@inheritDoc}
				 *
				 * <p>
				 * Aplica zoom ao redor do cursor: roda para cima amplia,
				 * roda para baixo reduz.
				 * </p>
				 */
				@Override
				public void mouseWheelMoved(MouseWheelEvent e) {
					double rot = e.getPreciseWheelRotation();
					double factor = rot < 0 ? 1.15 : (1.0 / 1.15);
					setZoom(zoom * factor, e.getX(), e.getY());
				}
			};

			addMouseListener(mouseHandler);
			addMouseMotionListener(mouseHandler);
			addMouseWheelListener(mouseHandler);
		}

		/**
		 * Converte um ponto da tela para coordenadas da cena (aplicando o
		 * inverso de pan e zoom).
		 *
		 * @param screenPoint
		 *            ponto em coordenadas de tela
		 * @return ponto em coordenadas da cena
		 * @throws NoninvertibleTransformException
		 *             se a transformação não for invertível
		 */
		private Point2D screenToWorld(Point screenPoint) throws NoninvertibleTransformException {
			AffineTransform at = new AffineTransform();
			at.translate(panX, panY);
			at.scale(zoom, zoom);
			return at.inverseTransform(screenPoint, null);
		}

				/**
		 * {@inheritDoc}
		 *
		 * <p>
		 * Desenha o placeholder (quando não há árvore) ou a árvore completa
		 * com a transformação pan/zoom aplicada.
		 * </p>
		 */
		@Override
		protected void paintComponent(Graphics g) {
			super.paintComponent(g);
			Graphics2D g2 = (Graphics2D) g;

			if (root == null) {
				g2.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
				g2.setFont(new Font("SansSerif", Font.PLAIN, placeholderFontSize));
				g2.setColor(new Color(150, 150, 150));
				String msg = "Compile um programa (F9) para visualizar a Árvore Sintática Abstrata";
				int textW = g2.getFontMetrics().stringWidth(msg);
				g2.drawString(msg, (getWidth() - textW) / 2, getHeight() / 2);
				return;
			}

			AffineTransform oldTx = g2.getTransform();
			g2.translate(panX, panY);
			g2.scale(zoom, zoom);

			Map<ASTNode, Rectangle> bounds = layout.getAllBounds();

			// 1. Desenhar arestas
			drawEdgesRecursive(g2, root, bounds);

			// 2. Desenhar nós
			drawNodesRecursive(g2, root, bounds);

			g2.setTransform(oldTx);
		}

		/**
		 * Desenha recursivamente as arestas de pai para filhos.
		 *
		 * @param g2
		 *            contexto gráfico
		 * @param node
		 *            nó visitado
		 * @param bounds
		 *            caixas delimitadoras calculadas pelo layout
		 */
		private void drawEdgesRecursive(Graphics2D g2, ASTNode node, Map<ASTNode, Rectangle> bounds) {
			if (node == null)
				return;
			Rectangle pBounds = bounds.get(node);
			List<ASTNode> children = node.getChildren();
			if (pBounds != null && children != null) {
				for (ASTNode child : children) {
					Rectangle cBounds = bounds.get(child);
					if (cBounds != null) {
						renderer.drawEdge(g2, pBounds, cBounds);
					}
					drawEdgesRecursive(g2, child, bounds);
				}
			}
		}

		/**
		 * Desenha recursivamente os nós da árvore.
		 *
		 * @param g2
		 *            contexto gráfico
		 * @param node
		 *            nó visitado
		 * @param bounds
		 *            caixas delimitadoras calculadas pelo layout
		 */
		private void drawNodesRecursive(Graphics2D g2, ASTNode node, Map<ASTNode, Rectangle> bounds) {
			if (node == null)
				return;
			Rectangle b = bounds.get(node);
			if (b != null) {
				boolean isSel = (node == selectedNode);
				renderer.drawNode(g2, node, b, isSel);
			}
			List<ASTNode> children = node.getChildren();
			if (children != null) {
				for (ASTNode child : children) {
					drawNodesRecursive(g2, child, bounds);
				}
			}
		}
	}
}
