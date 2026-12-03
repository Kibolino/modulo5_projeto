package test;

import java.nio.file.Files;
import java.nio.file.Paths;

import lexer.Lexer;
import parser.Parser;

/**
 * Harness de testes de regressão para o compilador μC.
 * 
 * <p>
 * Compila cada arquivo {@code .uc} passado como argumento e reporta
 * {@code PASS}/{@code FAIL}. Arquivos dentro de {@code examples/errors/} são
 * tratados como casos de falha esperada: se o compilador rejeitá-los, o teste
 * passa.
 * </p>
 * 
 * <p>
 * Uso:
 * </p>
 * 
 * <pre>
 * java -cp bin test.TestCompiler examples/*.uc examples/errors/*.uc
 * </pre>
 * 
 * @author Walter Aoiama Nagai
 */
public class TestCompiler {
	/**
	 * Cria o harness (executado apenas pelo método {@link #main}).
	 */
	private TestCompiler() {
	}

	/**
	 * Indica se o teste deve ser rejeitado pelo compilador.
	 * 
	 * @param path
	 *            caminho do arquivo-fonte
	 * @return {@code true} para arquivos em {@code examples/errors/}
	 */
	private static boolean expectsFailure(String path) {
		return path.contains("/errors/") || path.contains("\\errors\\");
	}

	/**
	 * Valida o formato MEPA 5.0 do código gerado: deve terminar com
	 * {@code FIM} e toda instrução de acesso à memória ({@code CRVL},
	 * {@code ARMZ}, {@code CREN}, {@code CRVI}, {@code ARMI}) deve usar os
	 * dois operandos {@code m,n} separados por vírgula.
	 *
	 * @param path
	 *            caminho do fonte (para mensagem de erro)
	 * @return mensagem de falha, ou {@code null} se o formato for válido
	 */
	private static String checkMepaFormat(String path) {
		String code;
		try {
			code = new String(Files.readAllBytes(Paths.get("mvpOutput.txt")));
		} catch (Exception e) {
			return "cannot read mvpOutput.txt";
		}
		if (!code.contains("FIM"))
			return "missing FIM (fim do programa MEPA)";
		for (String line : code.split("\n")) {
			String t = line.trim();
			if (t.startsWith("CRVL") || t.startsWith("ARMZ")
					|| t.startsWith("CREN") || t.startsWith("CRVI")
					|| t.startsWith("ARMI")) {
				if (!t.contains(","))
					return "memory instruction with wrong arity: " + t;
			}
		}
		return null;
	}

	/**
	 * Executa a suite de testes.
	 * 
	 * @param args
	 *            caminhos dos arquivos {@code .uc}
	 * @throws Exception
	 *             se houver erro de leitura
	 */
	public static void main(String[] args) throws Exception {
		if (args.length == 0) {
			System.err.println("Usage: TestCompiler <file.uc> ...");
			System.exit(1);
		}
		int passed = 0, failed = 0;
		for (String path : args) {
			String source = new String(Files.readAllBytes(Paths.get(path)));
			Lexer lexer = new Lexer();
			lexer.setInputText(source);
			Parser parser = new Parser(lexer);
			parser.setGenerateCode(true);
			boolean rejected = false;
			String message = null;
			try {
				parser.program();
				if (!parser.isParsingSuccessful()) {
					rejected = true;
					message = "parsing not successful";
				}
			} catch (Throwable t) {
				rejected = true;
				message = t.getMessage();
			}

			boolean shouldFail = expectsFailure(path);
			if (shouldFail && rejected) {
				System.out.println("PASS  " + path + " (rejected: " + message + ")");
				passed++;
			} else if (!shouldFail && !rejected) {
				if (parser.getRootAST() == null) {
					System.out.println("FAIL  " + path + " (AST root is null)");
					failed++;
				} else if (lexer.tokenInfoList.isEmpty()) {
					System.out.println("FAIL  " + path + " (tokenInfoList is empty)");
					failed++;
				} else {
					gui.ASTLayout layout = new gui.ASTLayout();
					layout.computeLayout(parser.getRootAST());
					String svg = gui.SVGExporter.generateSVG(parser.getRootAST(), layout);
					if (svg == null || !svg.contains("<svg") || !svg.contains("</svg>")) {
						System.out.println("FAIL  " + path + " (SVG generation invalid)");
						failed++;
					} else if (checkMepaFormat(path) != null) {
						System.out.println("FAIL  " + path + " (" + checkMepaFormat(path) + ")");
						failed++;
					} else {
						System.out.println("PASS  " + path);
						passed++;
					}
				}
			} else if (shouldFail && !rejected) {
				System.out.println("FAIL  " + path + " (should have been rejected)");
				failed++;
			} else {
				System.out.println("FAIL  " + path + " : " + message);
				failed++;
			}
		}
		System.out.println("---");
		System.out.println("passed=" + passed + " failed=" + failed);
		System.exit(failed == 0 ? 0 : 1);
	}
}
