JC = javac
JFLAGS = -d bin --release 8
SRC = $(shell find src -name '*.java')
JAR = dist/uc-compilador.jar

.PHONY: all run clean docs test jar dist

all:
	@mkdir -p bin
	$(JC) $(JFLAGS) $(SRC)

run: all
	java -cp bin Main

test: all
	java -cp bin test.TestCompiler examples/*.uc examples/errors/*.uc

docs:
	@mkdir -p docs/apidocs
	javadoc -private -d docs/apidocs -sourcepath src -subpackages lexer parser symbols gui test

# JAR executável (Java 8+) para distribuição aos alunos
jar: all
	@mkdir -p dist
	jar cfe $(JAR) Main -C bin .
	@echo "Gerado: $(JAR)"

# Pacote de distribuição: JAR + exemplos + README
# rm -rf dist/examples antes das cópias: execuções repetidas de `make dist`
# aninhavam errors/errors/ e não atualizavam os exemplos (cp -r em diretório
# já existente copia para dentro, sem substituir arquivos antigos).
dist: jar
	@rm -rf dist/examples
	@mkdir -p dist/examples
	cp examples/*.uc dist/examples/
	cp -r examples/errors dist/examples/errors
	cp docs/README-dist.md dist/README.md
	@echo "Pacote pronto em dist/: uc-compilador.jar, examples/, README.md"

clean:
	rm -rf bin dist
