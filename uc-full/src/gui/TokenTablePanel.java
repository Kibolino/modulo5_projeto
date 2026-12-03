package gui;

import java.awt.BorderLayout;
import java.awt.Color;
import java.awt.Component;
import java.awt.Dimension;
import java.awt.Font;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;
import java.util.ArrayList;
import java.util.List;

import javax.swing.BorderFactory;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.JScrollPane;
import javax.swing.JTable;
import javax.swing.ListSelectionModel;
import javax.swing.table.AbstractTableModel;
import javax.swing.table.DefaultTableCellRenderer;
import javax.swing.table.JTableHeader;
import javax.swing.table.TableColumnModel;

import lexer.TokenInfo;

/**
 * Painel visual de exibição da análise léxica em formato de tabela interativa.
 *
 * <p>
 * Apresenta cada token escaneado com índice, posição (linha:coluna), categoria
 * colorida, lexema, valor e tag. Suporta ordenação por colunas e seleção de
 * linha para navegação direta ao código-fonte no editor.
 * </p>
 *
 * @author Walter Aoiama Nagai
 */
public class TokenTablePanel extends JPanel {
	/** Identificador de serialização (compatibilidade binária). */
	private static final long serialVersionUID = 1L;

	/**
	 * Listener acionado quando um token é selecionado na tabela.
	 */
	public interface TokenSelectionListener {
		/**
		 * Notifica a seleção de um token.
		 *
		 * @param token
		 *            token selecionado
		 */
		void onTokenSelected(TokenInfo token);
	}

	/** Tabela Swing com a lista de tokens. */
	private final JTable table;
	/** Modelo de dados da tabela. */
	private final TokenTableModel tableModel;
	/** Rótulo inferior com a contagem de tokens. */
	private final JLabel countLabel;
	/** Renderizador de células com cores por categoria. */
	private final CategoryCellRenderer renderer;
	/** Callback de seleção de token. */
	private TokenSelectionListener selectionListener;
	/** Tamanho de fonte corrente, sincronizado com o editor. */
	private int fontSize = 14;

	/**
	 * Cria o painel com o tamanho de fonte padrão.
	 */
	public TokenTablePanel() {
		this(14);
	}

	/**
	 * Cria o painel com um tamanho de fonte inicial.
	 *
	 * @param initialFontSize
	 *            tamanho em pontos
	 */
	public TokenTablePanel(int initialFontSize) {
		this.fontSize = initialFontSize;
		setLayout(new BorderLayout());

		tableModel = new TokenTableModel();
		table = new JTable(tableModel);
		table.setAutoCreateRowSorter(true);
		table.setSelectionMode(ListSelectionModel.SINGLE_SELECTION);
		table.setShowGrid(true);
		table.setGridColor(new Color(230, 230, 230));
		table.setFillsViewportHeight(true);

		// renderizador personalizado
		renderer = new CategoryCellRenderer(fontSize);
		for (int i = 0; i < table.getColumnCount(); i++) {
			table.getColumnModel().getColumn(i).setCellRenderer(renderer);
		}

		// barra de status inferior (criada antes do applyFontSize para que o
		// rótulo de contagem receba a fonte calculada logo de início)
		JPanel statusPanel = new JPanel(new BorderLayout());
		statusPanel.setBorder(BorderFactory.createEmptyBorder(4, 8, 4, 8));
		statusPanel.setBackground(new Color(245, 245, 245));
		countLabel = new JLabel("0 tokens");
		countLabel.setForeground(new Color(100, 100, 100));
		statusPanel.add(countLabel, BorderLayout.WEST);

		applyFontSize(fontSize);

		// listener de clique: notifica a seleção de um token ao editor
		table.addMouseListener(new MouseAdapter() {
			/**
			 * {@inheritDoc}
			 *
			 * <p>
			 * Notifica o {@link TokenSelectionListener} com o token da linha
			 * clicada (convertendo a linha da visão para o modelo).
			 * </p>
			 */
			@Override
			public void mouseClicked(MouseEvent e) {
				int viewRow = table.getSelectedRow();
				if (viewRow >= 0 && selectionListener != null) {
					int modelRow = table.convertRowIndexToModel(viewRow);
					TokenInfo token = tableModel.getTokenAt(modelRow);
					if (token != null) {
						selectionListener.onTokenSelected(token);
					}
				}
			}
		});

		JScrollPane scrollPane = new JScrollPane(table);
		scrollPane.setBorder(BorderFactory.createEmptyBorder());
		add(scrollPane, BorderLayout.CENTER);
		add(statusPanel, BorderLayout.SOUTH);
	}

	/**
	 * Ajusta o tamanho da fonte da tabela e de todas as suas células,
	 * mantendo paridade visual com as demais abas do editor.
	 *
	 * @param size
	 *            tamanho em pontos
	 */
	public void setFontSize(int size) {
		this.fontSize = size;
		applyFontSize(size);
		table.revalidate();
		table.repaint();
	}

	/**
	 * Aplica o tamanho de fonte à tabela (altura de linha, cabeçalho e
	 * renderizador).
	 *
	 * @param size
	 *            tamanho em pontos
	 */
	private void applyFontSize(int size) {
		table.setRowHeight(Math.max(22, (int) (size * 1.7)));
		JTableHeader header = table.getTableHeader();
		if (header != null) {
			header.setFont(new Font("SansSerif", Font.BOLD, Math.max(11, size - 1)));
		}
		// rótulo de contagem acompanha a tabela (um ponto menor que o corpo)
		countLabel.setFont(new Font("SansSerif", Font.PLAIN, Math.max(11, size - 1)));
		renderer.updateFontSize(size);
		configureColumnWidths();
	}

	/**
	 * Ajusta a largura preferida das colunas conforme o tamanho da fonte.
	 */
	private void configureColumnWidths() {
		TableColumnModel cm = table.getColumnModel();
		if (cm.getColumnCount() >= 7) {
			cm.getColumn(0).setPreferredWidth(Math.max(45, (int) (fontSize * 3.2)));  // #
			cm.getColumn(1).setPreferredWidth(Math.max(55, (int) (fontSize * 4.0)));  // Linha
			cm.getColumn(2).setPreferredWidth(Math.max(55, (int) (fontSize * 4.2)));  // Coluna
			cm.getColumn(3).setPreferredWidth(Math.max(125, (int) (fontSize * 8.5))); // Categoria
			cm.getColumn(4).setPreferredWidth(Math.max(100, (int) (fontSize * 7.5))); // Lexema
			cm.getColumn(5).setPreferredWidth(Math.max(75, (int) (fontSize * 5.5)));  // Valor
			cm.getColumn(6).setPreferredWidth(Math.max(85, (int) (fontSize * 6.0)));  // Tag
		}
	}

	/**
	 * Atualiza a lista de tokens exibida na tabela.
	 *
	 * @param tokens
	 *            lista de tokens escaneados
	 */
	public void setTokens(List<TokenInfo> tokens) {
		tableModel.setTokens(tokens);
		int count = tokens != null ? tokens.size() : 0;
		countLabel.setText(count + (count == 1 ? " token escaneado" : " tokens escaneados"));
	}

	/**
	 * Limpa todos os tokens da tabela.
	 */
	public void clear() {
		tableModel.clear();
		countLabel.setText("0 tokens");
	}

	/**
	 * Define o ouvinte para seleção de token na tabela.
	 *
	 * @param listener
	 *            callback chamado ao clicar em uma linha
	 */
	public void setTokenSelectionListener(TokenSelectionListener listener) {
		this.selectionListener = listener;
	}

	/**
	 * Modelo de tabela para lista de {@link TokenInfo}.
	 */
	private static class TokenTableModel extends AbstractTableModel {
		/** Identificador de serialização (compatibilidade binária). */
		private static final long serialVersionUID = 1L;
		/** Nomes das colunas exibidas. */
		private final String[] columns = { "#", "Linha", "Coluna", "Categoria", "Lexema", "Valor", "Tag" };
		/** Lista de tokens exibidos. */
		private List<TokenInfo> tokens = new ArrayList<TokenInfo>();

		/**
		 * Cria o modelo vazio.
		 */
		public TokenTableModel() {
		}

		/**
		 * Substitui a lista de tokens exibida.
		 *
		 * @param newTokens
		 *            nova lista de tokens
		 */
		public void setTokens(List<TokenInfo> newTokens) {
			this.tokens = newTokens != null ? new ArrayList<TokenInfo>(newTokens) : new ArrayList<TokenInfo>();
			fireTableDataChanged();
		}

		/**
		 * Remove todos os tokens da tabela.
		 */
		public void clear() {
			this.tokens.clear();
			fireTableDataChanged();
		}

		/**
		 * Retorna o token da linha do modelo.
		 *
		 * @param row
		 *            índice da linha
		 * @return token na linha, ou {@code null} se inválido
		 */
		public TokenInfo getTokenAt(int row) {
			if (row >= 0 && row < tokens.size()) {
				return tokens.get(row);
			}
			return null;
		}

		/**
		 * {@inheritDoc}
		 *
		 * <p>
		 * Número de tokens na lista corrente.
		 * </p>
		 */
		@Override
		public int getRowCount() {
			return tokens.size();
		}

		/**
		 * {@inheritDoc}
		 *
		 * <p>
		 * Sete colunas: índice, linha, coluna, categoria, lexema, valor e tag.
		 * </p>
		 */
		@Override
		public int getColumnCount() {
			return columns.length;
		}

		/**
		 * {@inheritDoc}
		 *
		 * @return nome da coluna (ver {@link #columns})
		 */
		@Override
		public String getColumnName(int column) {
			return columns[column];
		}

		/**
		 * {@inheritDoc}
		 *
		 * <p>
		 * Colunas numéricas (índice, linha, coluna) retornam
		 * {@link Integer}; as demais, {@link String}.
		 * </p>
		 */
		@Override
		public Class<?> getColumnClass(int columnIndex) {
			switch (columnIndex) {
			case 0:
			case 1:
			case 2:
				return Integer.class;
			default:
				return String.class;
			}
		}

		/**
		 * {@inheritDoc}
		 *
		 * <p>
		 * Projeta cada {@link TokenInfo} nas sete colunas da tabela.
		 * </p>
		 */
		@Override
		public Object getValueAt(int rowIndex, int columnIndex) {
			if (rowIndex < 0 || rowIndex >= tokens.size())
				return null;
			TokenInfo t = tokens.get(rowIndex);
			switch (columnIndex) {
			case 0:
				return t.getIndex();
			case 1:
				return t.getLine();
			case 2:
				return t.getColumn();
			case 3:
				return t.getCategory();
			case 4:
				return t.getLexeme();
			case 5:
				return t.getValue();
			case 6:
				return t.getTagName();
			default:
				return "";
			}
		}
	}

	/**
	 * Renderizador com cores temáticas por categoria de token.
	 */
	private static class CategoryCellRenderer extends DefaultTableCellRenderer {
		/** Identificador de serialização (compatibilidade binária). */
		private static final long serialVersionUID = 1L;
		/** Fonte monoespaçada para lexema/valor/tag. */
		private Font monoFont;
		/** Fonte em negrito para a categoria. */
		private Font boldFont;
		/** Fonte padrão das demais células. */
		private Font plainFont;

		/**
		 * Cria o renderizador com um tamanho de fonte inicial.
		 *
		 * @param fontSize
		 *            tamanho em pontos
		 */
		public CategoryCellRenderer(int fontSize) {
			updateFontSize(fontSize);
		}

		/**
		 * Atualiza o tamanho das fontes (sincroniza com o editor).
		 *
		 * @param fontSize
		 *            tamanho em pontos
		 */
		public void updateFontSize(int fontSize) {
			this.monoFont = new Font("Monospaced", Font.PLAIN, fontSize);
			this.boldFont = new Font("SansSerif", Font.BOLD, Math.max(11, fontSize - 1));
			this.plainFont = new Font("SansSerif", Font.PLAIN, fontSize);
		}

		/**
		 * {@inheritDoc}
		 *
		 * <p>
		 * Aplica fontes por coluna (monoespaçada para lexema/valor/tag,
		 * negrito para a categoria), alinhamento central nas colunas
		 * numéricas, linhas alternadas e cor temática por categoria.
		 * </p>
		 */
		@Override
		public Component getTableCellRendererComponent(JTable table, Object value,
				boolean isSelected, boolean hasFocus, int row, int column) {
			Component c = super.getTableCellRendererComponent(table, value, isSelected, hasFocus, row, column);

			if (column == 4 || column == 5 || column == 6) {
				c.setFont(monoFont);
			} else if (column == 3) {
				c.setFont(boldFont);
			} else {
				c.setFont(plainFont);
			}

			if (column == 0 || column == 1 || column == 2) {
				setHorizontalAlignment(JLabel.CENTER);
			} else {
				setHorizontalAlignment(JLabel.LEFT);
			}

			if (!isSelected) {
				// linha alternada
				if (row % 2 == 0) {
					c.setBackground(Color.WHITE);
				} else {
					c.setBackground(new Color(250, 250, 252));
				}

				// cor do texto por categoria
				if (column == 3) {
					String cat = String.valueOf(value);
					if ("Palavra-chave".equals(cat)) {
						c.setForeground(new Color(0, 50, 180));
					} else if ("Tipo".equals(cat)) {
						c.setForeground(new Color(0, 130, 0));
					} else if ("Identificador".equals(cat)) {
						c.setForeground(new Color(30, 30, 30));
					} else if ("Número Inteiro".equals(cat)) {
						c.setForeground(new Color(150, 60, 0));
					} else if ("Número Real".equals(cat)) {
						c.setForeground(new Color(200, 80, 0));
					} else if ("Constante Booleana".equals(cat)) {
						c.setForeground(new Color(0, 100, 120));
					} else if ("Operador".equals(cat)) {
						c.setForeground(new Color(120, 0, 140));
					} else if ("Delimitador".equals(cat)) {
						c.setForeground(new Color(100, 100, 100));
					} else {
						c.setForeground(Color.BLACK);
					}
				} else if (column == 4) { // lexema
					c.setForeground(new Color(20, 20, 20));
				} else {
					c.setForeground(Color.BLACK);
				}
			}

			return c;
		}
	}
}
