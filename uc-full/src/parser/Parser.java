package parser;

import java.io.FileWriter;
import java.io.IOException;
import java.io.PrintWriter;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.List;

import lexer.*;
import lexer.CompilerException;
import parser.ast.*;
import symbols.*;
import symbols.Record;

/**
 * Parser ASD-R (Análise Sintática Descendente Recursiva) do compilador μC.
 * 
 * <p>
 * Além de reconhecer a gramática, o parser realiza análise semântica simples
 * (verificação de tipos, escopos e declarações), constrói a Árvore Sintática
 * Abstrata (AST) e gera código para a Máquina Virtual à Pilha (MVP). A
 * arquitetura é intencionalmente manual, sem geradores de parser, para servir
 * como material didático.
 * </p>
 * 
 * <p>
 * A geração de código segue o formato do interpretador MEPA 5.0 (mepa_pt.py),
 * com instruções de memória em dois operandos {@code m,n} (nível léxico e
 * deslocamento; μC sem procedimentos usa sempre {@code m=0}):
 * </p>
 * <ul>
 * <li>{@code CRVL 0,n} / {@code ARMZ 0,n}: carga/gravação direta de
 * variáveis.</li>
 * <li>{@code CREN 0,n}: carrega endereço (base de arranjos e registros, e o
 * operador {@code &}).</li>
 * <li>{@code INDX k}: aritmética de índice (substitui {@code CRCT k; MULT;
 * SOMA}), preservando a marca de ponteiro.</li>
 * <li>{@code CONT}: desreferencia o endereço no topo da pilha (leitura de
 * {@code a[i]} e {@code r.campo}).</li>
 * <li>{@code CRVI 0,n} / {@code ARMI 0,n}: acesso indireto via célula — a
 * escrita usa o slot temporário de ponteiro alocado por
 * {@link symbols.Env#reserveTemp(int)} ({@code ARMZ 0,tmp} guarda o endereço
 * calculado e {@code ARMI 0,tmp} grava através dele).</li>
 * <li>{@code FIM} é emitido ao final do programa, como exige o
 * interpretador.</li>
 * </ul>
 * 
 * @author Walter Aoiama Nagai
 */
public class Parser {
	/** Scanner que fornece os tokens da entrada. */
	private Lexer lexer;
	/** Token de lookahead (o próximo a ser consumido). */
	private Token lookahead;
	/** Indica se a última análise terminou com sucesso. */
	private boolean parsingOK;
	/** Pilha de offsets usada na declaração de registros aninhados. */
	private Deque<Integer> stackOffset = new ArrayDeque<Integer>();
	/** Contador de rótulos para desvios (DSVF/DSVS). */
	private int label;
	/** Próximo endereço livre na memória (offset atual). */
	private int offset;
	/** Ambiente (tabela de símbolos) do escopo corrente. */
	private Env top;
	/** Habilita a emissão de código MVP. */
	private boolean generateCode;
	/** Escritor do arquivo {@code mvpOutput.txt}. */
	private PrintWriter out;
	/** Profundidade de laços ativa (para validar {@code break}). */
	private int loopDepth;
	/** Indica que as declarações atuais são campos de registro. */
	private boolean inRecordDecl;
	/** Tipo do elemento de arranjo durante uma atribuição a {@code a[i]}. */
	private Type assignmentElementType;
	/** Habilita a construção da Árvore Sintática Abstrata (AST). */
	private boolean buildAST = true;
	/** Raiz da AST construída na última análise. */
	private ProgramNode rootAST;
	/** Offset do slot temporário de ponteiro do bloco corrente. */
	private int tempOffset;

	/**
	 * Registro das produções aplicadas pelo parser, no formato
	 * {@code linha: produção}. Usado pela IDE para visualizar a análise
	 * sintática textual.
	 */
	public java.util.List<String> parseLog = new java.util.ArrayList<String>();

	/**
	 * Resultado da avaliação de uma expressão: tipo semântico e nó da AST.
	 */
	private static class ExprResult {
		/** Tipo inferido da expressão. */
		final Type type;
		/** Nó raiz da subárvore da expressão. */
		final ASTNode node;

		/**
		 * Cria o resultado de uma expressão.
		 *
		 * @param type
		 *            tipo semântico inferido
		 * @param node
		 *            nó da AST correspondente
		 */
		ExprResult(Type type, ASTNode node) {
			this.type = type;
			this.node = node;
		}
	}

	/**
	 * Resultado da análise de um l-value ({@code loc}).
	 */
	private static class LocResult {
		/** Tipo de acesso: 0=escalar, 1=arranjo, 2=campo de registro. */
		final int kind;
		/** Símbolo da variável base do l-value. */
		final Id id;
		/** Nó da AST correspondente ao alvo. */
		final ASTNode targetNode;
		/** Indica escrita/leitura indireta (endereço em célula/temp). */
		final boolean indirect;

		/**
		 * Cria o resultado de um l-value.
		 *
		 * @param kind
		 *            tipo de acesso (0, 1 ou 2)
		 * @param id
		 *            símbolo da variável base
		 * @param targetNode
		 *            nó da AST do alvo
		 * @param indirect
		 *            {@code true} se o acesso é indireto
		 */
		LocResult(int kind, Id id, ASTNode targetNode, boolean indirect) {
			this.kind = kind;
			this.id = id;
			this.targetNode = targetNode;
			this.indirect = indirect;
		}
	}

	/**
	 * Resultado do cálculo de offset de arranjo ({@code a[i]}).
	 */
	private static class OffsetResult {
		/** Tipo do elemento acessado. */
		final Type type;
		/** Nó da AST do índice (ou encadeamento de índices). */
		final ASTNode indexNode;

		/**
		 * Cria o resultado de um offset.
		 *
		 * @param type
		 *            tipo do elemento
		 * @param indexNode
		 *            nó da AST do índice
		 */
		OffsetResult(Type type, ASTNode indexNode) {
			this.type = type;
			this.indexNode = indexNode;
		}
	}

	/**
	 * Resultado do acesso a campo de registro ({@code r.campo}).
	 */
	private static class FieldResult {
		/** Tipo do campo acessado. */
		final Type type;
		/** Nome do campo acessado. */
		final String fieldName;

		/**
		 * Cria o resultado de um acesso a campo.
		 *
		 * @param type
		 *            tipo do campo
		 * @param fieldName
		 *            nome do campo
		 */
		FieldResult(Type type, String fieldName) {
			this.type = type;
			this.fieldName = fieldName;
		}
	}

	/**
	 * Cria o parser vinculado a um lexer.
	 * 
	 * @param lexer
	 *            scanner que fornecerá os tokens
	 */
	public Parser(Lexer lexer) {
		this.lexer = lexer;
		label = 0;
		offset = 0;
		top = null;
		generateCode = false;
		parsingOK = false;
		buildAST = true;
		rootAST = null;

		try {
			out = new PrintWriter(new FileWriter("mvpOutput.txt"));
		} catch (IOException e) {
			System.out.println("Cannot write mvpOutput.txt");
		}
	}

	/**
	 * Indica se a última chamada a {@link #program()} terminou com sucesso.
	 * 
	 * @return {@code true} se o parsing foi bem-sucedido
	 */
	public boolean isParsingSuccessful() {
		return parsingOK;
	}

	/**
	 * Habilita ou desabilita a geração de código MVP.
	 * 
	 * @param genCode
	 *            {@code true} para gerar código
	 */
	public void setGenerateCode(boolean genCode) {
		generateCode = genCode;
	}

	/**
	 * Habilita ou desabilita a construção da Árvore Sintática Abstrata (AST).
	 *
	 * @param build
	 *            {@code true} para construir a AST
	 */
	public void setBuildAST(boolean build) {
		this.buildAST = build;
	}

	/**
	 * Retorna o nó raiz da AST construída na última análise.
	 *
	 * @return {@link ProgramNode} raiz, ou {@code null} se não construída
	 */
	public ProgramNode getRootAST() {
		return rootAST;
	}

	/**
	 * Registra uma produção aplicada no log sintático.
	 *
	 * @param production
	 *            descrição da produção (ex.: "stmt -> if ( bool ) stmt")
	 */
	private void logProduction(String production) {
		parseLog.add("line " + lexer.line + ": " + production);
	}

	/**
	 * Consome o token atual e avança para o próximo.
	 * 
	 * @throws IOException
	 *             em erro de leitura do lexer
	 * @throws CompilerException
	 *             em erro léxico
	 */
	private void match() throws IOException, CompilerException {
		lookahead = lexer.scanner();
	}

	/**
	 * Lança uma exceção de compilação com número de linha.
	 * 
	 * @param errorMessage
	 *            descrição do erro
	 * @throws CompilerException
	 *             sempre
	 */
	private void error(String errorMessage) throws CompilerException {
		throw new CompilerException("linha " + lexer.line + ": " + errorMessage);
	}

	/**
	 * Consome o token atual se ele tiver a tag esperada; caso contrário, lança
	 * erro.
	 * 
	 * @param t
	 *            token esperado
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro sintático
	 */
	private void match(Token t) throws IOException, CompilerException {
		if (lookahead.getTag() == t.getTag())
			match();
		else
			error("erro de sintaxe: esperava " + t.toString());
	}

	/**
	 * Gera um novo rótulo numérico para desvios.
	 * 
	 * @return o próximo rótulo
	 */
	private int newLabel() {
		return ++label;
	}

	/**
	 * Imprime uma instrução MVP, se a geração estiver habilitada.
	 * 
	 * @param s
	 *            instrução a imprimir
	 */
	private void print(String s) {
		if (generateCode)
			out.println("    " + s);
	}

	/**
	 * Imprime um rótulo MVP, se a geração estiver habilitada.
	 * 
	 * @param label
	 *            número do rótulo
	 */
	private void printLabel(int label) {
		if (generateCode)
			out.println("L" + label + ":");
	}

	/**
	 * Símbolo inicial da gramática: {@code program → block}.
	 * 
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro de compilação
	 */
	public void program() throws IOException, CompilerException {
		try {
			match();
			logProduction("program -> block");
			print("INPP");
			BlockNode blockNode = block();
			print("PARA");
			print("FIM");

			if (lookahead.getTag() != Tag.EOF)
				error("erro de sintaxe: token inesperado após o fim do programa");

			if (buildAST)
				rootAST = new ProgramNode(1, blockNode);

			parsingOK = true;
		} finally {
			if (out != null)
				out.close();
		}
	}

	/**
	 * Reinicia o parser para uma nova compilação.
	 */
	public void reset() {
		label = 0;
		offset = 0;
		top = null;
		loopDepth = 0;
		inRecordDecl = false;
		parsingOK = false;
		rootAST = null;
		tempOffset = 0;
		if (out != null) {
			out.close();
			out = null;
		}
		try {
			out = new PrintWriter(new FileWriter("mvpOutput.txt"));
		} catch (IOException e) {
			System.out.println("Cannot write mvpOutput.txt");
		}
	}

	/**
	 * Bloco: {@code block → { decls stmts }}.
	 * 
	 * @return {@link BlockNode} construído
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro de compilação
	 */
	private BlockNode block() throws IOException, CompilerException {
		int line = lexer.line;
		Env savedEnv = top;
		top = new Env(top);

		logProduction("block -> { decls stmts }");
		match(new Token('{'));
		List<DeclNode> decls = decls();
		// slot temporário de ponteiro exigido pelas instruções indiretas do
		// MEPA (ARMI m,n / CRVI m,n), alocado no fim do frame do bloco
		tempOffset = top.reserveTemp(4);
		print("AMEM 4\t; temp (ponteiro)");
		List<StmtNode> stmts = stmts();

		if (top.getUsageMemory() > 0)
			print("DMEM " + top.getUsageMemory());
		top = savedEnv;

		return new BlockNode(line, decls, stmts);
	}

	/**
	 * Seção de declarações: {@code decls → (type id ;)*}.
	 * 
	 * @return lista de nós {@link DeclNode}
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro semântico
	 */
	private List<DeclNode> decls() throws IOException, CompilerException {
		List<DeclNode> list = new ArrayList<DeclNode>();
		Token tok;
		while (lookahead.getTag() == Tag.BASIC
				|| lookahead.getTag() == Tag.RECORD) {

			int line = lexer.line;
			logProduction("decls -> type id ;");
			Type p = type();
			while (lookahead.getTag() == '[')
				p = dims(p);

			tok = lookahead;
			match(new Token(Tag.ID));
			match(new Token(';'));

			Id id = new Id(tok, p, offset);
			top.put(tok, id);

			if (!inRecordDecl) {
				print("AMEM " + p.getWidth() + "\t; " + id.toString()
						+ " address: " + offset);
			}
			offset += p.getWidth();

			list.add(new DeclNode(line, p, tok.toString()));
		}
		return list;
	}

	/**
	 * Tipo: {@code type → basic (dims | # | λ) | record { decls }}.
	 * 
	 * @return o tipo construído
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro sintático/semântico
	 */
	private Type type() throws IOException, CompilerException {
		Type t = null;
		if (lookahead.getTag() == Tag.BASIC) {
			logProduction("type -> basic (dims | # | λ)");
			t = (Type) lookahead;
			match(new Token(Tag.BASIC));
			while (lookahead.getTag() == '[') {
				t = dims(t);
			}
			if (lookahead.getTag() == '#') {
				match(new Token('#'));
				t = new Pointer(t);
			}
		} else {
			logProduction("type -> record { decls }");
			match(new Token(Tag.RECORD));
			match(new Token('{'));

			Env savedEnv = top;
			top = new Env(top);
			stackOffset.push(offset);
			offset = 0;
			inRecordDecl = true;

			decls();

			inRecordDecl = false;
			offset = stackOffset.pop();
			t = new symbols.Record(top);
			top = savedEnv;

			match(new Token('}'));
		}
		return t;
	}

	/**
	 * Dimensões de arranjo: {@code dims → ([ num ])+}.
	 * 
	 * @param t
	 *            tipo base
	 * @return tipo arranjo construído
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro sintático
	 */
	private Type dims(Type t) throws IOException, CompilerException {
		logProduction("dims -> [ num ]");
		match(new Token('['));
		Token tok = lookahead;
		match(new Token(Tag.NUM));
		match(new Token(']'));
		return new Array(((Num) tok).getValue(), t);
	}

	/**
	 * Lista de comandos: {@code stmts → stmt stmts | λ}.
	 * 
	 * @return lista de nós {@link StmtNode}
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro de compilação
	 */
	private List<StmtNode> stmts() throws IOException, CompilerException {
		List<StmtNode> list = new ArrayList<StmtNode>();
		while (lookahead.getTag() != '}') {
			StmtNode s = stmt();
			if (s != null)
				list.add(s);
		}
		logProduction("stmts -> λ");
		match();
		return list;
	}

	/**
	 * Um comando da linguagem μC.
	 * 
	 * @return {@link StmtNode} construído
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro de compilação
	 */
	private StmtNode stmt() throws IOException, CompilerException {
		int line = lexer.line;
		int l1, l2;
		switch (lookahead.getTag()) {
		case ';':
			logProduction("stmt -> ;");
			match(new Token(';'));
			return null;
		case '{':
			return block();
		case Tag.BREAK:
			logProduction("stmt -> break ;");
			if (loopDepth == 0)
				error("erro semântico: break fora de um laço");
			match(new Word("break", Tag.BREAK));
			match(new Token(';'));
			return new BreakNode(line);
		case Tag.DO:
			logProduction("stmt -> do stmt while ( bool ) ;");
			match(new Word("do", Tag.DO));
			l1 = newLabel();
			l2 = newLabel();
			printLabel(l1);
			loopDepth++;
			StmtNode doBody = stmt();
			loopDepth--;
			match(new Word("while", Tag.WHILE));
			match(new Token('('));
			ExprResult doCond = bool();
			if (doCond.type != Type.Bool)
				error("erro semântico: a expressão não tem valor booleano.");
			print("DSVF L" + l2);
			match(new Token(')'));
			match(new Token(';'));
			print("DSVS L" + l1);
			printLabel(l2);
			return new DoWhileNode(line, doBody, doCond.node);
		case Tag.IF:
			logProduction("stmt -> if ( bool ) stmt (else stmt)?");
			match(new Word("if", Tag.IF));
			match(new Token('('));
			ExprResult ifCond = bool();
			if (ifCond.type != Type.Bool)
				error("erro semântico: a expressão não tem valor booleano.");
			match(new Token(')'));
			l1 = newLabel();
			print("DSVF L" + l1);
			StmtNode thenStmt = stmt();
			StmtNode elseStmt = null;
			if (lookahead.getTag() == Tag.ELSE) {
				l2 = newLabel();
				print("DSVS L" + l2);
				match(new Word("else", Tag.ELSE));
				printLabel(l1);
				elseStmt = stmt();
				printLabel(l2);
			} else
				printLabel(l1);
			return new IfNode(line, ifCond.node, thenStmt, elseStmt);
		case Tag.PRINT:
			logProduction("stmt -> print ( bool ) ;");
			match(new Word("print", Tag.PRINT));
			match(new Token('('));
			ExprResult printExpr = bool();
			if (printExpr.type == Type.Bool)
				error("erro semântico: a expressão deveria ter valor numérico");
			match(new Token(')'));
			match(new Token(';'));
			print("IMPR");
			return new PrintNode(line, printExpr.node);
		case Tag.READ:
			logProduction("stmt -> read ( loc ) ;");
			match(new Word("read", Tag.READ));
			match(new Token('('));
			LocResult locRes = loc();
			Id id = locRes.id;
			if (locRes.indirect) {
				print("ARMZ 0," + tempOffset + "\t; temp <- endereço");
				print("LEIT");
				print("ARMI 0," + tempOffset + "\t; grava via temp");
			} else {
				print("LEIT");
				print("ARMZ 0," + id.getOffset() + "\t; " + id.toString());
			}
			match(new Token(')'));
			match(new Token(';'));
			return new ReadNode(line, locRes.targetNode);
		case Tag.WHILE:
			logProduction("stmt -> while ( bool ) stmt");
			match(new Word("while", Tag.WHILE));
			match(new Token('('));
			l1 = newLabel();
			l2 = newLabel();
			printLabel(l1);
			ExprResult whileCond = bool();
			if (whileCond.type != Type.Bool)
				error("erro semântico: a expressão não tem valor booleano.");
			match(new Token(')'));
			print("DSVF L" + l2);
			loopDepth++;
			StmtNode whileBody = stmt();
			loopDepth--;
			print("DSVS L" + l1);
			printLabel(l2);
			return new WhileNode(line, whileCond.node, whileBody);
		default:
			logProduction("stmt -> loc = bool ;");
			return assign();
		}
	}

	/**
	 * Local (l-value): {@code loc → (# | λ) id (offset | field | λ)}.
	 * 
	 * @return {@link LocResult} com kind, símbolo e nó da AST
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro semântico
	 */
	private LocResult loc() throws IOException, CompilerException {
		int line = lexer.line;
		logProduction("loc -> id (offset | field | λ)");

		boolean isDeref = false;
		if (lookahead.getTag() == '#') {
			isDeref = true;
			match();
		}

		Id id = top.get(lookahead);
		if (id == null)
			error("variável não declarada");

		match(new Token(Tag.ID));
		ASTNode target = new IdNode(line, id.toString(), id, id.getType());
		if (isDeref) {
			Type ofType = (id.getType() instanceof Pointer) ? ((Pointer) id.getType()).getOf() : id.getType();
			target = new UnaryOpNode(line, "#", target, ofType);
		}

		if (lookahead.getTag() == '[') {
			OffsetResult off = offset(id);
			assignmentElementType = off.type;
			target = new ArrayAccessNode(line, target, off.indexNode, off.type);
			return new LocResult(1, id, target, true);
		} else if (lookahead.getTag() == '.') {
			FieldResult f = field(id, isDeref);
			target = new RecordFieldNode(line, target, f.fieldName, f.type);
			return new LocResult(2, id, target, true);
		}

		if (isDeref) {
			print("CRVL 0," + id.getOffset() + "\t; " + id.toString());
			return new LocResult(0, id, target, true);
		}

		return new LocResult(0, id, target, false);
	}

	/**
	 * Campo de registro: {@code field → (. factor)+}.
	 * 
	 * @param id
	 *            identificador base (registro ou ponteiro para registro)
	 * @param baseIsDeref
	 *            {@code true} se o acesso usa {@code #id} (a base é o valor do
	 *            ponteiro, carregado com {@code CRVL}); {@code false} para
	 *            registro direto (a base é o endereço, carregado com
	 *            {@code CREN})
	 * @return {@link FieldResult} com o tipo e nome do campo
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro semântico
	 */
	private FieldResult field(Id id, boolean baseIsDeref) throws IOException, CompilerException {
		logProduction("field -> . factor");
		Type base = id.getType();
		if (base.getTag() == Tag.POINTER)
			base = ((Pointer) base).getOf();
		if (base.getTag() != Tag.RECORD)
			error("erro semântico: a variável " + id.toString() + " não é um registro");
		symbols.Record rec = (symbols.Record) base;
		Env env = rec.getEnv();

		match(new Token('.'));
		Token tok = lookahead;
		match(new Token(Tag.ID));
		Id fieldId = env.get(tok);
		if (fieldId == null)
			error("erro semântico: campo " + tok.toString() + " não encontrado no registro");

		if (baseIsDeref)
			print("CRVL 0," + id.getOffset() + "\t; " + id.toString());
		else
			print("CREN 0," + id.getOffset() + "\t; &" + id.toString());
		print("CRCT " + fieldId.getOffset());
		print("INDX 1");
		return new FieldResult(fieldId.getType(), tok.toString());
	}

	/**
	 * Atribuição: {@code stmt → loc = bool ;}.
	 * 
	 * @return {@link AssignNode} construído
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro semântico
	 */
	private AssignNode assign() throws IOException, CompilerException {
		int line = lexer.line;
		Type p = null;
		LocResult locRes = loc();
		int kind = locRes.kind;
		Id id = locRes.id;
		boolean indirect = locRes.indirect;
		match(new Token('='));
		if (indirect)
			print("ARMZ 0," + tempOffset + "\t; temp <- endereço");
		ExprResult exprRes = bool();
		p = exprRes.type;
		match(new Token(';'));

		if (kind == 1) {
			Type elementType = assignmentElementType != null ? assignmentElementType : ((Array) id.getType()).getOf();
			assignmentElementType = null;
			if (!elementType.matches(p))
				error("erro semântico: tipos " + elementType.toString() + " e "
						+ p.toString() + " são incompatíveis");
			else
				print("ARMI 0," + tempOffset + "\t; grava via temp");
		} else if (kind == 2) {
			print("ARMI 0," + tempOffset + "\t; " + id.toString() + ".campo");
		} else if (indirect) {
			Type pointee = ((Pointer) id.getType()).getOf();
			if (!pointee.matches(p))
				error("erro semântico: tipos " + pointee.toString() + " e "
						+ p.toString() + " são incompatíveis");
			print("ARMI 0," + tempOffset + "\t; grava via temp");
		} else {
			if (Type.isNumeric(id.getType()) && Type.isNumeric(p)) {
				p = Type.max(id.getType(), p);
			} else if (id.getType().matches(p))
				p = id.getType();
			else {
				error("erro semântico: tipos " + id.getType().toString()
						+ " e " + p.toString() + " são incompatíveis");
			}
			print("ARMZ 0," + id.getOffset() + "\t; " + id.toString());
		}
		return new AssignNode(line, locRes.targetNode, exprRes.node);
	}

	/**
	 * Disjunção booleana: {@code bool → join (|| join)*}.
	 * 
	 * @return resultado com tipo e nó
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro de tipo
	 */
	private ExprResult bool() throws IOException, CompilerException {
		int line = lexer.line;
		logProduction("bool -> join (|| join)*");
		ExprResult a = join();
		while (lookahead.getTag() == Tag.OR) {
			match();
			ExprResult b = join();
			if (a.type != Type.Bool || b.type != Type.Bool)
				error("erro semântico: operandos de || devem ser booleanos");
			print("DISJ\t; ||");
			a = new ExprResult(Type.Bool, new BinaryOpNode(line, "||", a.node, b.node, Type.Bool));
		}
		return a;
	}

	/**
	 * Conjunção booleana: {@code join → equality (&& equality)*}.
	 * 
	 * @return resultado com tipo e nó
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro de tipo
	 */
	private ExprResult join() throws IOException, CompilerException {
		int line = lexer.line;
		logProduction("join -> equality (&& equality)*");
		ExprResult a = equality();
		while (lookahead.getTag() == Tag.AND) {
			match();
			ExprResult b = equality();
			if (a.type != Type.Bool || b.type != Type.Bool)
				error("erro semântico: operandos de && devem ser booleanos");
			print("CONJ\t; &&");
			a = new ExprResult(Type.Bool, new BinaryOpNode(line, "&&", a.node, b.node, Type.Bool));
		}
		return a;
	}

	/**
	 * Igualdade: {@code equality → rel (== rel | != rel)*}.
	 * 
	 * @return resultado com tipo e nó
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro de tipo
	 */
	private ExprResult equality() throws IOException, CompilerException {
		int line = lexer.line;
		logProduction("equality -> rel (== rel | != rel)*");
		ExprResult a = rel();
		while (lookahead.getTag() == Tag.EQ || lookahead.getTag() == Tag.NE) {
			Token t = lookahead;

			match();
			ExprResult b = rel();
			Type p = null;

			if (Type.isNumeric(a.type) && Type.isNumeric(b.type)) {
				p = Type.Bool;
				Type max = Type.max(a.type, b.type);
				if (max == Type.Float)
					print("CONV");
			} else if (a.type == b.type)
				p = Type.Bool;
			else
				error("erro semântico: tipos " + a.type.getLexeme() + " e "
						+ b.type.getLexeme() + " são incompatíveis");
			if (t.getTag() == Tag.EQ)
				print("CMIG\t; ==");
			else
				print("CMDG\t; !=");

			a = new ExprResult(p, new BinaryOpNode(line, t.toString(), a.node, b.node, p));
		}
		return a;
	}

	/**
	 * Relacional: {@code rel → expr (< | <= | > | >= expr)?}.
	 * 
	 * @return resultado com tipo e nó
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro de tipo
	 */
	private ExprResult rel() throws IOException, CompilerException {
		int line = lexer.line;
		logProduction("rel -> expr (< | <= | > | >= expr)?");
		ExprResult a = expr();
		Token t = lookahead;
		switch (lookahead.getTag()) {
		case '<':
		case Tag.LE:
		case '>':
		case Tag.GE:
			match();
			ExprResult b = expr();
			Type p = null;
			if (Type.isNumeric(a.type) && Type.isNumeric(b.type)) {
				p = Type.Bool;
				Type max = Type.max(a.type, b.type);
				if (max == Type.Float)
					print("CONV");
			} else if (a.type == b.type)
				p = Type.Bool;
			else
				error("erro semântico: tipos " + a.type.getLexeme() + " e "
						+ b.type.getLexeme() + " são incompatíveis");

			switch (t.getTag()) {
			case '<':
				print("CMME\t; <");
				break;
			case Tag.LE:
				print("CMEG\t; <=");
				break;
			case '>':
				print("CMMA\t; >");
				break;
			case Tag.GE:
				print("CMAG\t; >=");
				break;
			}
			a = new ExprResult(p, new BinaryOpNode(line, t.toString(), a.node, b.node, p));
			break;
		default:
			break;
		}
		return a;
	}

	/**
	 * Expressão aditiva: {@code expr → term (+ term | - term)*}.
	 * 
	 * @return resultado com tipo e nó
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro de tipo
	 */
	private ExprResult expr() throws IOException, CompilerException {
		int line = lexer.line;
		logProduction("expr -> term (+ term | - term)*");
		ExprResult a = term();
		while (lookahead.getTag() == '+' || lookahead.getTag() == '-') {
			Token temp = lookahead;
			match();
			ExprResult b = term();
			Type p = null;

			if (Type.isNumeric(a.type) && Type.isNumeric(b.type))
				p = Type.max(a.type, b.type);
			else
				error("erro semântico: tipos " + a.type.getLexeme() + " e "
						+ b.type.getLexeme() + " são incompatíveis");

			if (temp.getTag() == '+')
				print("SOMA");
			else
				print("SUBT");

			a = new ExprResult(p, new BinaryOpNode(line, temp.toString(), a.node, b.node, p));
		}
		return a;
	}

	/**
	 * Expressão multiplicativa: {@code term → unary (* unary | / unary)*}.
	 * 
	 * @return resultado com tipo e nó
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro de tipo
	 */
	private ExprResult term() throws IOException, CompilerException {
		int line = lexer.line;
		logProduction("term -> unary (* unary | / unary)*");
		ExprResult a = unary();
		while (lookahead.getTag() == '*' || lookahead.getTag() == '/') {
			Token temp = lookahead;
			match();
			ExprResult b = unary();
			Type p = null;

			if (Type.isNumeric(a.type) && Type.isNumeric(b.type))
				p = Type.max(a.type, b.type);
			else
				error("erro semântico: tipos " + a.type.getLexeme() + " e "
						+ b.type.getLexeme() + " são incompatíveis");

			if (temp.getTag() == '*')
				print("MULT");
			else
				print("DIVI");

			a = new ExprResult(p, new BinaryOpNode(line, temp.toString(), a.node, b.node, p));
		}
		return a;
	}

	/**
	 * Expressão unária: {@code unary → - unary | ! unary | factor}.
	 * 
	 * @return resultado com tipo e nó
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro de tipo
	 */
	private ExprResult unary() throws IOException, CompilerException {
		int line = lexer.line;
		logProduction("unary -> (- | !) unary | factor");
		if (lookahead.getTag() == '-') {
			match();
			ExprResult u = unary();
			if (!Type.isNumeric(u.type))
				error("erro semântico: o tipo de dado não é numérico.");
			print("INVR");
			return new ExprResult(u.type, new UnaryOpNode(line, "-", u.node, u.type));
		} else if (lookahead.getTag() == '!') {
			match();
			ExprResult u = unary();
			if (u.type != Type.Bool)
				error("erro semântico: o tipo de dado não é booleano.");
			print("NEGA");
			return new ExprResult(Type.Bool, new UnaryOpNode(line, "!", u.node, Type.Bool));
		} else {
			return factor();
		}
	}

	/**
	 * Fator: {@code factor → ( bool ) | & factor | # id | NUM | REAL | true | false | id (offset | field)?}.
	 * 
	 * @return resultado com tipo e nó
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro de tipo/sintático
	 */
	private ExprResult factor() throws IOException, CompilerException {
		int line = lexer.line;
		logProduction("factor -> ( bool ) | & factor | # id | NUM | REAL | true | false | id");
		Type p = null;
		ASTNode node = null;
		switch (lookahead.getTag()) {
		case '(':
			match();
			ExprResult inner = bool();
			p = inner.type;
			node = inner.node;
			match(new Token(')'));
			break;
		case '&':
			match();
			if (lookahead.getTag() != Tag.ID)
				error("erro de sintaxe: esperava um identificador após &");
			Id refId = top.get(lookahead);
			if (refId == null)
				error("variável não declarada");
			match();
			print("CREN 0," + refId.getOffset() + "\t; &" + refId.toString());
			p = new Pointer(refId.getType());
			node = new UnaryOpNode(line, "&", new IdNode(line, refId.toString(), refId, refId.getType()), p);
			break;
		case '#':
			match();
			if (lookahead.getTag() != Tag.ID)
				error("erro de sintaxe: esperava um identificador após #");
			Id ptrId = top.get(lookahead);
			if (ptrId == null)
				error("variável não declarada");
			match();
			if (ptrId.getType().getTag() != Tag.POINTER)
				error("erro semântico: a variável " + ptrId.toString() + " não é um ponteiro");
			p = ((Pointer) ptrId.getType()).getOf();
			node = new UnaryOpNode(line, "#", new IdNode(line, ptrId.toString(), ptrId, ptrId.getType()), p);
			if (lookahead.getTag() == '.') {
				FieldResult f = field(ptrId, true);
				p = f.type;
				node = new RecordFieldNode(line, node, f.fieldName, p);
				print("CONT");
			} else {
				print("CRVL 0," + ptrId.getOffset() + "\t; " + ptrId.toString());
				print("CONT");
			}
			break;
		case Tag.NUM:
			Num num = (Num) lookahead;
			print("CRCT " + num.toString());
			match();
			p = Type.Int;
			node = new LiteralNode(line, num.getValue(), p);
			break;
		case Tag.REAL:
			Real real = (Real) lookahead;
			print("CRCT " + real.toString());
			match();
			p = Type.Float;
			node = new LiteralNode(line, real.getValue(), p);
			break;
		case Tag.TRUE:
			print("CRCT 1");
			match();
			p = Type.Bool;
			node = new LiteralNode(line, true, p);
			break;
		case Tag.FALSE:
			print("CRCT 0");
			match();
			p = Type.Bool;
			node = new LiteralNode(line, false, p);
			break;
		case Tag.ID:
			Id id = top.get(lookahead);
			if (id == null)
				error("variável não declarada");
			match();
			ASTNode idNode = new IdNode(line, id.toString(), id, id.getType());
			if (lookahead.getTag() == '[') {
				if (id.getType().getTag() != Tag.INDEX)
					error("erro semântico: a variável " + id.toString() + " não é um arranjo");
				OffsetResult off = offset(id);
				p = off.type;
				print("CONT");
				node = new ArrayAccessNode(line, idNode, off.indexNode, p);
			} else if (lookahead.getTag() == '.') {
				FieldResult f = field(id, false);
				p = f.type;
				print("CONT");
				node = new RecordFieldNode(line, idNode, f.fieldName, p);
			} else {
				print("CRVL 0," + id.getOffset() + "\t; " + id.toString());
				p = id.getType();
				node = idNode;
			}
			break;
		default:
			error("erro de sintaxe: token inesperado " + lookahead.toString());
		}
		return new ExprResult(p, node);
	}

	/**
	 * Cálculo de offset de arranjo.
	 * 
	 * @param id
	 *            identificador do arranjo
	 * @return {@link OffsetResult} com tipo do elemento e nó de índice
	 * @throws IOException
	 *             em erro de leitura
	 * @throws CompilerException
	 *             em erro de tipo
	 */
	private OffsetResult offset(Id id) throws IOException, CompilerException {
		logProduction("offset -> [ bool ]*");
		Type p = null;
		Type current = id.getType();
		if (!(current instanceof Array))
			error("erro semântico: a variável " + id.toString() + " não é um arranjo");
		Array a = (Array) current;
		print("CREN 0," + id.getOffset() + "\t; &" + id.toString() + "[0]");
		ASTNode lastIndex = null;
		do {
			int line = lexer.line;
			match(new Token('['));
			ExprResult exp = bool();
			p = exp.type;
			if (p != Type.Int)
				error("erro semântico: o índice do arranjo deve ser inteiro");
			match(new Token(']'));
			print("INDX " + a.getWidth() / a.getSize());
			current = a.getOf();
			a = (current instanceof Array) ? (Array) current : null;
			if (lastIndex == null)
				lastIndex = exp.node;
			else
				lastIndex = new ArrayAccessNode(line, lastIndex, exp.node, current);
		} while (lookahead.getTag() == '[');
		p = current;
		return new OffsetResult(p, lastIndex);
	}
}
