# Compilador μC — ECOI2219 (versão para alunos)

IDE didática do compilador μC: editor com syntax highlighting, análise
léxica/sintática/semântica, geração de código MVP (MEPA 5.0) e visualização
da árvore sintática (AST).

## Requisitos

- **Java 8 ou superior** (JRE basta para executar; JDK não é necessário).

Verifique com:

```bash
java -version
```

## Executar

```bash
java -jar uc-compilador.jar
```

A IDE abre com um programa de exemplo. Use **F9** para compilar e veja o
resultado nas abas do painel lateral (Código MVP, Tokens, Análise
Sintática, AST, Erros).

Também é possível abrir um arquivo diretamente pela linha de comando:

```bash
java -jar uc-compilador.jar examples/assign_int.uc
```

## Exemplos

A pasta `examples/` contém programas μC válidos (`*.uc`) e programas com
erros (`examples/errors/`) para testar as mensagens do compilador. Abra-os
com **Arquivo → Abrir** (Ctrl+O) ou pela linha de comando, como acima.

## Atalhos

| Atalho   | Ação                    |
|----------|-------------------------|
| Ctrl+N   | Novo arquivo            |
| Ctrl+O   | Abrir arquivo           |
| Ctrl+S   | Salvar arquivo          |
| Ctrl+Q   | Sair                    |
| Ctrl+Z/Y | Desfazer/Refazer        |
| F9       | Compilar                |
| Ctrl++/- | Aumentar/diminuir fonte |
| Ctrl+0   | Restaurar fonte         |
| Tab      | Insere espaços (2/4/8)  |

## Observações

- O JAR é autocontido (sem dependências externas) e multiplataforma
  (Windows, Linux, macOS).
- A documentação JavaDoc completa do projeto está disponível no
  repositório da disciplina em `docs/apidocs/`.
