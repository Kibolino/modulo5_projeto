import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;

import lexer.Lexer;
import parser.Parser;

/**
 * Executa o compilador µC de referência (uc-full) pela linha de comando,
 * sem abrir a IDE, para comparar com o lab1_tds.py.
 *
 * O Parser de referência grava o código em "mvpOutput.txt" no diretório
 * atual. Este driver compila o programa, imprime esse arquivo no stdout e
 * o apaga. Em caso de erro, imprime a mensagem do compilador no stderr e
 * termina com código 1 (o arquivo parcial é descartado).
 *
 * Uso (feito por ref_uc.py): java -cp uc-full/bin:build RefCompile prog.uc
 */
public class RefCompile {
	public static void main(String[] args) throws Exception {
		if (args.length != 1) {
			System.err.println("uso: RefCompile programa.uc");
			System.exit(2);
		}
		String source = new String(Files.readAllBytes(Paths.get(args[0])),
				StandardCharsets.UTF_8);
		Path out = Paths.get("mvpOutput.txt");
		int status = 0;
		try {
			Lexer lexer = new Lexer();
			lexer.setInputText(source);
			Parser parser = new Parser(lexer);
			parser.setGenerateCode(true);
			parser.program();
			if (!parser.isParsingSuccessful())
				throw new Exception("analise sintatica nao concluida");
			System.out.print(new String(Files.readAllBytes(out),
					StandardCharsets.UTF_8));
		} catch (Exception e) {
			System.err.println(e.getMessage());
			status = 1;
		} finally {
			Files.deleteIfExists(out);
		}
		System.exit(status);
	}
}
