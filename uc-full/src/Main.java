import java.io.File;

import gui.Editor;

/**
 * Ponto de entrada do compilador μC.
 * 
 * <p>
 * Sem argumentos, abre a IDE Swing {@link Editor}. Com um caminho de arquivo
 * pela linha de comando, a IDE abre já com esse arquivo carregado no editor:
 * </p>
 * 
 * <pre>
 * java -jar uc-compilador.jar examples/assign_int.uc
 * </pre>
 * 
 * @author Walter Aoiama Nagai
 */
public class Main {
	/**
	 * Inicia a IDE do compilador μC.
	 * 
	 * @param args
	 *            caminho opcional do arquivo {@code .uc} a abrir no editor
	 */
	public static void main(String[] args) {
		Editor editor = new Editor();
		if (args.length > 0) {
			File arquivo = new File(args[0]);
			if (!arquivo.isFile()) {
				System.err.println("Arquivo não encontrado: " + args[0]);
			} else {
				editor.openFile(arquivo);
			}
		}
		editor.setVisible(true);
	}
}
