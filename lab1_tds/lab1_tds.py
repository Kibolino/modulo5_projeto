#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lab1_tds.py -- Laboratório 1 de Compiladores (ECOI2219 - UNIFEI Itabira)

Tradução dirigida por sintaxe do compilador µC escrita com PLY. O programa lê
um arquivo .uc e emite, em passagem única, código para a máquina virtual
MEPA 5.0 (mepa/mepa_pt.py). Cada instrução nasce dentro da ação semântica da
produção que a gera, no momento em que essa produção REDUZ.

A linguagem e as mensagens de erro seguem o compilador de referência
(../uc-full, Lexer.java e Parser.java). Ficam de fora arranjos, registros e
ponteiros, que não fazem parte deste laboratório.

Uso:
    python3 lab1_tds.py programa.uc                  # imprime o código MEPA
    python3 lab1_tds.py programa.uc > mvpOutput.txt  # grava para o MEPA
    python3 lab1_tds.py --tokens programa.uc         # só o léxico (Passo 1)
    python3 lab1_tds.py --debug programa.uc          # grava parser.out (LALR)

    python3 mepa/mepa_pt.py --progfile mvpOutput.txt --silent   # executa

Saída: o código vai para stdout; erros e avisos vão para stderr. Se houver
qualquer erro, nada é impresso em stdout e o código de saída é 1 -- assim um
mvpOutput.txt nunca fica com um programa pela metade.

Organização (um arquivo só, como recomenda a Seção 4 do roteiro):
    0. Infraestrutura de emissão e de erros
    1. Passo 1 -- analisador léxico
    2. Passo 2 -- expressões (código + tipos)
    3. Passo 3 -- declarações, atribuição, escrita e blocos
    4. Passo 4 -- if / if-else (if_head, else_mark, pilha IF_PENDING)
    5. Passo 5 -- while / break (while_head, pilhas WHILE_PENDING e LOOP_EXITS)
    6. Desafios 4.1 (do-while) e 4.2 (read)
    7. Driver (linha de comando)
"""

import os
import sys

import ply.lex as lex
import ply.yacc as yacc


# =============================================================================
# 0. INFRAESTRUTURA DE EMISSÃO E DE ERROS
# =============================================================================
#
# O código gerado é acumulado em CODE e só é impresso no fim. Se a compilação
# falhar no meio, nada chega ao stdout.
#
# Formato de saída, no padrão do MEPA 5.0 (mepa/mepa_defs.py, inputProgram):
#   - instrução sem rótulo:  "    CRCT 1"         (4 espaços, como a referência)
#   - instrução com rótulo:  "L1: CRVL 0,4"       (rótulo e instrução na MESMA
#                                                  linha: o MEPA recusa um
#                                                  rótulo sozinho na linha)
#   - comentário depois da instrução: "AMEM 4\t; a address: 0" (o MEPA ignora)
#   - última linha: FIM (sem ela o MEPA acusa "Fim inesperado do arquivo")
# Por isso o passo de conversão com awk da Seção 11.1 não é necessário.

CODE = []               # linhas de código MEPA, na ordem de emissão
_pending_label = None   # rótulo à espera da próxima instrução (ver emit_label)
_label_count = 0        # contador usado por new_label()


class CompileError(Exception):
    """Erro de compilação já formatado ("linha N: mensagem")."""


def emit(instr):
    """Acrescenta uma instrução ao código gerado.

    Se houver um rótulo pendente (emit_label), ele é colocado na frente desta
    instrução, na mesma linha, como o MEPA 5.0 exige.
    """
    global _pending_label
    if _pending_label is not None:
        CODE.append(f"{_pending_label}: {instr}")
        _pending_label = None
    else:
        CODE.append(f"    {instr}")


def new_label():
    """Devolve um rótulo novo e único: 'L1', 'L2', 'L3', ...

    Só cria o NOME do rótulo; quem decide onde ele aparece no código é
    emit_label(). Um mesmo rótulo pode ser usado como destino (ex.: num
    desvio "DSVS L1") antes de ser posicionado com emit_label('L1').
    """
    global _label_count
    _label_count += 1
    return f"L{_label_count}"


def emit_label(label):
    """Posiciona `label` no ponto atual do código.

    O MEPA quer o rótulo na mesma linha da instrução, mas a instrução que vem
    depois do rótulo ainda não foi emitida. Então o rótulo fica pendente e é
    "grudado" na próxima chamada de emit(). Se dois rótulos caírem no mesmo
    ponto (ex.: fim de dois ifs aninhados), o primeiro recebe um NADA, a
    instrução vazia do MEPA, porque cada linha aceita um rótulo só. No fim do
    programa, o PARA absorve o que estiver pendente.
    """
    global _pending_label
    if _pending_label is not None:
        emit("NADA")
    _pending_label = label


def warn(msg):
    """Mensagem de erro/aviso em stderr, sem embaralhar com o stdout."""
    sys.stdout.flush()
    print(msg, file=sys.stderr)


def error(lineno, msg):
    """Interrompe a compilação com uma mensagem clara (sem traceback).

    As mensagens repetem as do compilador de referência (Parser.java).
    """
    raise CompileError(f"linha {lineno}: {msg}")


# =============================================================================
# 1. PASSO 1 -- ANALISADOR LÉXICO (ply.lex)
# =============================================================================
#
# Palavras reservadas: as mesmas do construtor de Lexer.java (keyWords),
# menos 'record', que só serve para registros (fora deste laboratório).
#
# Elas NÃO têm regra própria: são reconhecidas pela regra genérica de
# identificador (t_ID) e depois reclassificadas por este dicionário. Se cada
# palavra tivesse sua própria regra, 'ifx' (usado em
# uc-full/examples/real_expo_comentarios.uc) poderia virar IF seguido de
# ID 'x'. Com o dicionário, o lexema inteiro é lido primeiro (maximal munch)
# e só então se decide se é reservado. É o mesmo papel da tabela 'words' de
# Lexer.java.
reserved = {
    'if': 'IF',
    'else': 'ELSE',
    'while': 'WHILE',
    'do': 'DO',
    'break': 'BREAK',
    'print': 'PRINT',
    'read': 'READ',
    'true': 'TRUE',
    'false': 'FALSE',
    'int': 'INT',
    'float': 'FLOAT',
    'char': 'CHAR',
    'bool': 'BOOL',
}

tokens = [
    'ID', 'NUM', 'REAL',
    # aritméticos
    'PLUS', 'MINUS', 'TIMES', 'DIVIDE',
    # relacionais
    'EQ', 'NE', 'LT', 'LE', 'GT', 'GE',
    # lógicos
    'AND', 'OR', 'NOT',
    # atribuição
    'ASSIGN',
] + list(reserved.values())

# Tokens de um caractere sem nome próprio: na gramática aparecem entre aspas,
# por exemplo '{' ou ';'. O tipo do token é o próprio caractere.
literals = '{}();'

# Caracteres descartados entre tokens (o \n tem regra própria para contar
# linhas).
t_ignore = ' \t\r'

# Operadores. Ficam como regras-STRING de propósito: o PLY ordena as regras
# string pelo tamanho da expressão regular, da maior para a menor, antes de
# montar a regex mestre. Assim '==' é testado antes de '=', '<=' antes de '<',
# '>=' antes de '>' e '!=' antes de '!' -- é o maximal munch: "a<=b" vira
# ID LE ID, e não ID LT ASSIGN ID. Se estas regras fossem funções, valeria a
# ordem em que aparecem no arquivo, e seria preciso ordená-las à mão.
# (Lexer.java faz o mesmo à mão: lê '<' e espia o próximo caractere.)
t_EQ = r'=='
t_NE = r'!='
t_LE = r'<='
t_GE = r'>='
t_AND = r'&&'
t_OR = r'\|\|'
t_LT = r'<'
t_GT = r'>'
t_NOT = r'!'
t_ASSIGN = r'='
t_PLUS = r'\+'
t_MINUS = r'-'
t_TIMES = r'\*'
t_DIVIDE = r'/'

LEX_ERRORS = []      # mensagens de erro léxico (modo --tokens)
LEX_FATAL = False    # True durante a compilação: o 1º erro léxico interrompe


def lex_error(lineno, msg):
    """Erro léxico.

    Compilando, interrompe na hora, como Lexer.java (CompilerException):
    continuar geraria erros de sintaxe "em cascata" sem sentido. No modo
    --tokens, avisa e segue listando, para mostrar todos os erros.
    """
    text = f"linha {lineno}: {msg}"
    if LEX_FATAL:
        raise CompileError(text)
    LEX_ERRORS.append(text)
    warn(text)


# Regras-FUNÇÃO: entram na regex mestre ANTES das regras-string e na ordem
# em que aparecem aqui. Isso garante que '//' seja comentário, e não duas
# divisões, e que '3.5' seja REAL, e não NUM '.' NUM.

def t_COMMENT_LINE(t):
    r'//[^\n]*'
    # Comentário de linha: sem 'return', o token é descartado.


def t_COMMENT_BLOCK(t):
    r'/\*(.|\n)*?\*/'
    # Comentário de bloco: descartado, mas as quebras de linha que ele contém
    # ainda contam para o número de linha das mensagens de erro.
    t.lexer.lineno += t.value.count('\n')


def t_COMMENT_UNCLOSED(t):
    r'/\*(.|\n)*'
    # Só casa quando a regra anterior falhou, isto é, quando não existe '*/'
    # até o fim do arquivo. Mesma mensagem de Lexer.java, com a linha onde o
    # comentário começou.
    lex_error(t.lexer.lineno, "comentário não fechado")
    t.lexer.lineno += t.value.count('\n')


def t_EXPONENT_ERROR(t):
    r'\d+(\.\d*)?[eE](?![+-]?\d)[+-]?'
    # Um 'e' depois de um número abre um expoente, que precisa de dígitos:
    # "1.5e;" é erro léxico em Lexer.java. O lookahead (?![+-]?\d) faz esta
    # regra casar SÓ quando faltam os dígitos; "1.5e3" segue para t_REAL.
    lex_error(t.lexer.lineno, "expoente sem dígitos")


def t_REAL(t):
    r'\d+(\.\d*([eE][+-]?\d+)?|[eE][+-]?\d+)'
    # Formatos aceitos por Lexer.java: 3.14   1.   3.14e-2   2E+3   1e5
    t.value = float(t.value)
    return t


def t_NUM(t):
    r'\d+'
    t.value = int(t.value)
    return t


def t_ID(t):
    r'[a-zA-Z_][a-zA-Z0-9_]*'
    # Lê o lexema inteiro e só então consulta a tabela de reservadas.
    t.type = reserved.get(t.value, 'ID')
    return t


def t_newline(t):
    r'\n+'
    t.lexer.lineno += len(t.value)


def t_error(t):
    # Caractere que não começa nenhum token: avisa, pula e continua.
    # A compilação falha no final se houver qualquer erro léxico.
    lex_error(t.lexer.lineno, f"caractere ilegal {t.value[0]!r}")
    t.lexer.skip(1)


# =============================================================================
# 2. PASSO 2 -- EXPRESSÕES (ply.yacc): código e tipos
# =============================================================================
#
# Precedência e associatividade vêm da ESTRUTURA da gramática, em níveis, e
# não de uma tabela 'precedence' do PLY (que não é declarada neste arquivo).
# São os mesmos níveis dos métodos bool(), join(), equality(), rel(), expr(),
# term(), unary() e factor() de Parser.java:
#
#     bool     -> bool || join      | join            (menor precedência)
#     join     -> join && equality  | equality
#     equality -> equality == rel   | equality != rel  | rel
#     rel      -> expr < expr | expr <= expr | expr >= expr | expr > expr | expr
#     expr     -> expr + term       | expr - term      | term
#     term     -> term * unary      | term / unary     | unary
#     unary    -> ! unary           | - unary          | factor
#     factor   -> ( bool ) | ID | NUM | REAL | true | false   (maior)
#
# Por que não 'expr : expr PLUS expr'? Essa produção é ambígua: depois de ler
# "a + b" com '+' à frente, o parser não sabe se reduz ou desloca, e o PLY
# avisa um conflito shift/reduce. O padrão (deslocar) agruparia "a - b - c"
# como "a - (b - c)", que está errado. Em 'expr : expr MINUS term' o operando
# da direita é um term, que não pode conter '-' solto; logo a única leitura
# possível é "(a - b) - c": associatividade à esquerda pela própria
# gramática, e zero conflitos. (Parser.java chega ao mesmo resultado com um
# laço while em expr(); recursão à esquerda é natural em LR, mas impossível
# na descida recursiva.)
#
# Ordem de emissão: a ação de uma produção roda quando ela REDUZ, e ela só
# reduz depois que todos os símbolos do corpo já foram reduzidos. Portanto
# os operandos são emitidos antes do operador: é a pós-ordem da árvore de
# derivação, exatamente o que uma máquina de pilha precisa (empilha os
# operandos, depois o operador consome os dois do topo).
#
#     a + b * 3   ->  CRVL a, CRVL b, CRCT 3, MULT, SOMA
#     (a + b) * 3 ->  CRVL a, CRVL b, SOMA, CRCT 3, MULT
#
# Tipos: cada não-terminal de expressão devolve o seu TIPO em p[0]. É um
# atributo SINTETIZADO: o tipo sobe da folha (NUM é int, true é bool, um ID
# tem o tipo declarado) até a raiz da expressão, e cada operador confere os
# tipos dos filhos. As regras e as mensagens são as de Parser.java:
#   - aritméticos e relacionais exigem operandos numéricos (char, int,
#     float); o resultado aritmético é o "maior" dos dois (Type.max);
#   - ==, != e os relacionais também aceitam dois operandos do mesmo tipo;
#   - &&, || e ! exigem bool; - unário exige número.

start = 'program'

NUMERIC = ('char', 'int', 'float')

REL_OPS = {                    # comparação -> instrução MEPA (e comentário)
    '<': 'CMME\t; <',
    '<=': 'CMEG\t; <=',
    '>=': 'CMAG\t; >=',
    '>': 'CMMA\t; >',
}


def max_type(a, b):
    """Tipo do resultado de uma operação aritmética (Type.max da referência)."""
    for t in ('float', 'int'):
        if t in (a, b):
            return t
    return 'char'


def check_comparable(a, b, lineno):
    """Operandos de ==, !=, <, <=, >, >=: dois números ou dois do mesmo tipo."""
    if not ((a in NUMERIC and b in NUMERIC) or a == b):
        error(lineno, f"erro semântico: tipos {a} e {b} são incompatíveis")


def p_bool_or(p):
    """bool : bool OR join"""
    if p[1] != 'bool' or p[3] != 'bool':
        error(p.lineno(2), "erro semântico: operandos de || devem ser booleanos")
    emit("DISJ\t; ||")
    p[0] = 'bool'


def p_bool_join(p):
    """bool : join"""
    p[0] = p[1]


def p_join_and(p):
    """join : join AND equality"""
    if p[1] != 'bool' or p[3] != 'bool':
        error(p.lineno(2), "erro semântico: operandos de && devem ser booleanos")
    emit("CONJ\t; &&")
    p[0] = 'bool'


def p_join_equality(p):
    """join : equality"""
    p[0] = p[1]


def p_equality_op(p):
    """equality : equality EQ rel
                | equality NE rel"""
    check_comparable(p[1], p[3], p.lineno(2))
    emit("CMIG\t; ==" if p[2] == '==' else "CMDG\t; !=")
    p[0] = 'bool'


def p_equality_rel(p):
    """equality : rel"""
    p[0] = p[1]


def p_rel_op(p):
    """rel : expr LT expr
           | expr LE expr
           | expr GE expr
           | expr GT expr"""
    check_comparable(p[1], p[3], p.lineno(2))
    emit(REL_OPS[p[2]])
    p[0] = 'bool'


def p_rel_expr(p):
    """rel : expr"""
    p[0] = p[1]


def p_expr_op(p):
    """expr : expr PLUS term
            | expr MINUS term"""
    if p[1] not in NUMERIC or p[3] not in NUMERIC:
        error(p.lineno(2), f"erro semântico: tipos {p[1]} e {p[3]} são incompatíveis")
    # Os dois operandos já estão na pilha do MEPA; agora vem o operador.
    emit("SOMA" if p[2] == '+' else "SUBT")
    p[0] = max_type(p[1], p[3])


def p_expr_term(p):
    """expr : term"""
    p[0] = p[1]


def p_term_op(p):
    """term : term TIMES unary
            | term DIVIDE unary"""
    if p[1] not in NUMERIC or p[3] not in NUMERIC:
        error(p.lineno(2), f"erro semântico: tipos {p[1]} e {p[3]} são incompatíveis")
    emit("MULT" if p[2] == '*' else "DIVI")
    p[0] = max_type(p[1], p[3])


def p_term_unary(p):
    """term : unary"""
    p[0] = p[1]


def p_unary_not(p):
    """unary : NOT unary"""
    if p[2] != 'bool':
        error(p.lineno(1), "erro semântico: o tipo de dado não é booleano.")
    emit("NEGA")   # negação lógica: 1 - topo
    p[0] = 'bool'


def p_unary_minus(p):
    """unary : MINUS unary"""
    if p[2] not in NUMERIC:
        error(p.lineno(1), "erro semântico: o tipo de dado não é numérico.")
    emit("INVR")   # inverte o sinal do topo
    p[0] = p[2]


def p_unary_factor(p):
    """unary : factor"""
    p[0] = p[1]


def p_factor_paren(p):
    """factor : '(' bool ')'"""
    # Os parênteses não geram código: só mudam a forma da árvore, e com ela
    # a ordem em que as produções reduzem.
    p[0] = p[2]


def p_factor_num(p):
    """factor : NUM"""
    emit(f"CRCT {p[1]}")   # carrega constante
    p[0] = 'int'


def p_factor_real(p):
    """factor : REAL"""
    # O MEPA 5.0 só aceita constantes inteiras: este CRCT compila (como na
    # referência), mas o interpretador recusa o programa ao carregá-lo.
    emit(f"CRCT {p[1]}")
    p[0] = 'float'


def p_factor_bool(p):
    """factor : TRUE
              | FALSE"""
    emit("CRCT 1" if p[1] == 'true' else "CRCT 0")
    p[0] = 'bool'


# p_factor_id (carregar uma variável) fica no Passo 3, porque depende da
# tabela de símbolos.


# =============================================================================
# 3. PASSO 3 -- DECLARAÇÕES, ATRIBUIÇÃO, ESCRITA E BLOCOS
# =============================================================================
#
# SYMBOLS é a tabela de símbolos global: nome -> PILHA de declarações vivas
# desse nome, cada uma um par (deslocamento, tipo). O topo da pilha é a
# declaração mais interna visível. Assim um bloco interno pode declarar de
# novo um nome de fora (sombreamento), como em Env.java da referência, e ao
# sair do bloco a declaração externa volta a valer.
#
# OFFSET é o próximo deslocamento livre na memória do MEPA. Ele é GLOBAL e
# nunca volta atrás, nem ao entrar nem ao sair de um bloco '{ }': o
# compilador µC numera as variáveis numa sequência única, mesmo com blocos
# aninhados (Armadilha da Seção 8). Se o offset recomeçasse em cada '{', a
# variável de um bloco interno receberia o mesmo endereço de uma variável
# externa ainda viva, e o programa compilaria mas leria a memória errada.
#
# Largura de cada tipo (symbols/Type.java): char 1, bool 1, int 4, float 8.

SYMBOLS = {}
OFFSET = 0
WIDTH = {'char': 1, 'bool': 1, 'int': 4, 'float': 8}


def lookup(name, lineno):
    """(deslocamento, tipo) da declaração visível de `name`, ou erro claro.

    Nunca acessa SYMBOLS[name] sem conferir antes: um nome ausente levantaria
    KeyError e derrubaria o compilador com um traceback do Python.
    """
    if not SYMBOLS.get(name):
        error(lineno, "variável não declarada")
    return SYMBOLS[name][-1]


PROGRAM_DONE = False   # o bloco principal já terminou? (usado em p_error)


def p_program(p):
    """program : block"""
    # Reduz logo após o '}' final, sem esperar o próximo token (estado com
    # uma só ação). Se ainda vier algum token, p_error saberá que ele está
    # depois do fim do programa.
    global PROGRAM_DONE
    PROGRAM_DONE = True


def p_block(p):
    """block : '{' decls stmts '}'"""
    # Fim do bloco: as declarações dele saem de cena. p[2] é a lista de nomes
    # que 'decls' sintetizou. OFFSET NÃO volta atrás (ver acima).
    for name in p[2]:
        SYMBOLS[name].pop()
        if not SYMBOLS[name]:
            del SYMBOLS[name]


def p_decls_empty(p):
    """decls : empty"""
    p[0] = []          # nenhum nome declarado ainda neste bloco


def p_decls_list(p):
    """decls : decls decl"""
    global OFFSET
    names = p[1]                 # nomes já declarados NESTE bloco (sintetizado)
    typ, name, lineno = p[2]
    if name in names:
        # Mesmo bloco: redeclaração é erro (Env.put da referência). Num
        # bloco interno o mesmo nome é permitido e sombreia o de fora.
        error(lineno, f"erro semântico: variável redeclarada {name}")
    width = WIDTH[typ]
    SYMBOLS.setdefault(name, []).append((OFFSET, typ))      # top.put(tok, id)
    emit(f"AMEM {width}\t; {name} address: {OFFSET}")       # reserva memória
    OFFSET += width                                         # offset += width
    p[0] = names + [name]


def p_empty(p):
    """empty :"""


def p_decl(p):
    """decl : type ID ';'"""
    # Só sintetiza (tipo, nome, linha). O registro e o AMEM ficam em
    # p_decls_list, que reduz logo em seguida e conhece os nomes já
    # declarados no bloco -- necessário para detectar a redeclaração.
    p[0] = (p[1], p[2], p.lineno(2))


def p_type(p):
    """type : INT
            | FLOAT
            | CHAR
            | BOOL"""
    p[0] = p[1]   # atributo sintetizado: o nome do tipo sobe para decl


def p_stmts(p):
    """stmts : stmts stmt
             | empty"""


# Os comandos deste passo são "simples": não terminam com outro comando
# dentro deles, então nunca deixam um 'else' em aberto. Por isso entram na
# gramática como simple_stmt. A organização de stmt em matched_stmt e
# open_stmt está no Passo 4 (seção 4.4).

def p_stmt_assign(p):
    """simple_stmt : ID ASSIGN bool ';'"""
    # Quando esta produção reduz, o código de 'bool' já foi emitido e deixou
    # o valor no topo da pilha; ARMZ o guarda no endereço da variável.
    offset, typ = lookup(p[1], p.lineno(1))
    # Compatibilidade como em Parser.assign(): número com número (sem
    # conversão no código, como na referência) ou tipos iguais.
    if not ((typ in NUMERIC and p[3] in NUMERIC) or typ == p[3]):
        error(p.lineno(2), f"erro semântico: tipos {typ} e {p[3]} são incompatíveis")
    emit(f"ARMZ 0,{offset}\t; {p[1]}")


def p_stmt_print(p):
    """simple_stmt : PRINT '(' bool ')' ';'"""
    if p[3] == 'bool':
        error(p.lineno(1), "erro semântico: a expressão deveria ter valor numérico")
    emit("IMPR")   # imprime (e desempilha) o topo


def p_stmt_block(p):
    """simple_stmt : block"""
    # Blocos aninhados: { int a; { int b; ... } }. O '}' fecha o bloco, então
    # um 'else' depois dele nunca pertence a um if de dentro do bloco.


def p_stmt_empty(p):
    """simple_stmt : ';'"""
    # Comando vazio (stmt -> ; em Parser.java): não gera código.


def p_factor_id(p):
    """factor : ID"""
    offset, typ = lookup(p[1], p.lineno(1))
    emit(f"CRVL 0,{offset}\t; {p[1]}")   # carrega o valor da variável
    p[0] = typ


# =============================================================================
# 4. PASSO 4 -- COMANDO CONDICIONAL (if e if-else)
# =============================================================================
#
# -----------------------------------------------------------------------------
# 4.1 O problema do "rótulo no meio"
# -----------------------------------------------------------------------------
# Numa máquina de pilha, "if (B) S" se traduz assim:
#
#         <código de B>       deixa 1 (verdadeiro) ou 0 (falso) no topo
#         DSVF L1             se o topo for 0, desvia para L1 (e desempilha)
#         <código de S>
#     L1: ...                 primeira instrução depois do if
#
# O DSVF tem que sair ENTRE o código de B e o código de S. No livro, isso é
# uma ação no meio da produção:
#
#     S -> if ( B ) { emite DSVF L1 } S1 { posiciona L1 }
#
# Em Parser.java (descida recursiva) isso é natural: o método stmt() chama
# bool(), imprime o DSVF e só depois chama stmt() para o corpo. O código
# roda na ordem em que a entrada é lida.
#
# No PLY (LR, de baixo para cima) não existe ação no meio. A função p_* roda
# inteira, de uma vez, quando a produção REDUZ. "stmt : IF '(' bool ')' stmt"
# só reduz depois que o corpo S1 inteiro já foi lido e traduzido. Um DSVF
# emitido ali sairia DEPOIS do corpo: o desvio não pularia nada e o if seria
# ignorado. O programa compila e roda, mas produz o resultado errado
# (Armadilha da Seção 9.1).
#
# -----------------------------------------------------------------------------
# 4.2 A solução: uma regra auxiliar que reduz antes do corpo
# -----------------------------------------------------------------------------
# A produção é quebrada em duas:
#
#     stmt    : if_head stmt
#     if_head : IF '(' bool ')'        <- reduz aqui, logo depois do ')'
#
# O parser LR reduz if_head assim que termina de ler o ')'. Nesse momento:
#   - o código de bool JÁ foi emitido (as reduções de bool vieram antes);
#   - o código do corpo AINDA NÃO foi emitido (o corpo nem começou).
# Esse é exatamente o ponto em que o DSVF deve nascer. A ação de if_head roda
# no FIM de if_head, mas isso cai no MEIO da produção original do if. É assim
# que se simula uma ação no meio da produção em PLY: transforma-se o "meio"
# no fim de uma produção auxiliar.
#
# -----------------------------------------------------------------------------
# 4.3 Como o rótulo chega até o fim do if: a pilha IF_PENDING
# -----------------------------------------------------------------------------
# if_head CRIA o rótulo L1 e emite "DSVF L1". Mas quem precisa POSICIONAR L1
# no código é a regra "stmt : if_head stmt", que só reduz bem depois, quando o
# corpo termina. São duas funções p_* chamadas em momentos diferentes. Então
# L1 precisa ficar guardado em algum lugar entre uma chamada e outra.
#
# O livro chama essa informação de ATRIBUTO HERDADO: ela nasce num ponto da
# produção "pai" (o if) e é consumida mais adiante, na mesma produção. Em
# PLY, uma função p_* não recebe referência à produção pai. Por isso o valor
# viaja numa variável do módulo: a pilha IF_PENDING. (Em Parser.java, l1 e l2
# são variáveis locais de stmt(); a pilha de chamadas do Java faz o papel de
# IF_PENDING.) Cada entrada é a dupla (L1, L2) de UM if:
#
#   L1 = destino do DSVF. É o início do else ou, se não houver else, o fim
#        do if.
#   L2 = fim do if-else. Só é usado quando há else. O if simples cria L2 e
#        não usa, e por isso a numeração dos rótulos pode pular números e
#        diferir da referência. Não faz diferença (Seção 11.2).
#
# Por que PILHA e não uma variável simples? Por causa do aninhamento:
#
#     if (a) if (b) print(1);
#
# O if de dentro começa DEPOIS do de fora e termina ANTES dele. Com uma
# variável simples, o if interno sobrescreveria os rótulos do externo, e o
# externo posicionaria o rótulo errado no fim. A ordem "último a abrir,
# primeiro a fechar" é exatamente a disciplina de uma pilha (LIFO):
#
#   - p_if_head      EMPILHA (push) a dupla do if que está começando;
#   - p_else_mark    CONSULTA o topo ([-1]) sem retirar;
#   - o fim do if    DESEMPILHA (pop) e posiciona o rótulo.
#
# INVARIANTE: quando o fim de um if reduz, o topo da pilha é a dupla DESSE
# if. Isso vale porque qualquer if dentro do corpo já empilhou e desempilhou
# a sua própria dupla antes. As chamadas ficam sempre balanceadas, como
# parênteses. compile_source() confere no final que a pilha terminou vazia.
#
# Rastreamento de  "if (a) if (b) print(1);"  com a e b do tipo bool, nos
# endereços 0 e 1:
#
#   redução que acontece           emite         IF_PENDING depois
#   ----------------------------   -----------   ----------------------
#   factor : ID            (a)     CRVL 0,0      []
#   if_head                (ext.)  DSVF L1       [(L1,L2)]
#   factor : ID            (b)     CRVL 0,1      [(L1,L2)]
#   if_head                (int.)  DSVF L3       [(L1,L2), (L3,L4)]
#   factor : NUM           (1)     CRCT 1        [(L1,L2), (L3,L4)]
#   simple_stmt : PRINT ...        IMPR          [(L1,L2), (L3,L4)]
#   open_stmt : if_head stmt (int) rótulo L3     [(L1,L2)]          <- pop
#   open_stmt : if_head stmt (ext) rótulo L1     []                 <- pop
#
# L3 e L1 caem no mesmo ponto do código. Como o MEPA aceita um rótulo por
# linha, emit_label() gera "L3: NADA" e L1 vai para a instrução seguinte.
#
# Alternativa considerada: em vez da pilha, o if_head poderia devolver
# (L1, L2) em p[0], e o fim do if leria p[1] (atributo sintetizado). O
# else_mark, que é uma produção vazia, teria que espiar a pilha interna do
# parser com p[-3]. Isso funciona, mas depende da posição exata dos símbolos
# na pilha do PLY e quebra em silêncio se a produção mudar. A pilha explícita
# é a solução do roteiro e deixa o fluxo do atributo herdado visível.

IF_PENDING = []   # pilha de (L1, L2), uma dupla por if ainda aberto


def p_if_head(p):
    """if_head : IF '(' bool ')'"""
    # A condição precisa ser booleana (mesma regra de Parser.java).
    if p[3] != 'bool':
        error(p.lineno(4), "erro semântico: a expressão não tem valor booleano.")
    # Momento da redução: o código de bool acabou de ser emitido e o corpo
    # ainda não começou. É aqui que o DSVF tem que nascer.
    l1 = new_label()      # para onde ir se a condição for falsa
    l2 = new_label()      # fim do if-else (só se houver else)
    emit(f"DSVF {l1}")    # agora sim: entre a condição e o corpo
    # O fim do if vai precisar de L1 e L2, mas só reduz depois do corpo.
    # Empilha para não perder os rótulos. Se o corpo tiver outro if, ele
    # empilha por cima e desempilha antes de chegarmos de volta aqui.
    IF_PENDING.append((l1, l2))


def p_stmt_if(p):
    """open_stmt : if_head stmt"""
    # O corpo acabou de ser traduzido. Os ifs internos já tiraram as suas
    # duplas, então o topo é a dupla deste if. Desempilha e posiciona L1
    # logo depois do corpo: é para lá que o DSVF desvia quando B é falso.
    l1, _l2 = IF_PENDING.pop()   # L2 não é usado no if sem else
    emit_label(l1)


# if com else -- o mesmo padrão aplicado duas vezes:
#
#         <código de B>
#         DSVF L1            if_head: B falso -> vai para o senão
#         <código de S1>
#         DSVS L2            else_mark: o então acabou -> pula o senão
#     L1: <código de S2>     else_mark: o senão começa aqui
#     L2: ...                fim do if-else
#
# O DSVS e o rótulo L1 têm que sair ENTRE S1 e S2: é o mesmo problema do
# rótulo no meio, agora no meio do if-else. A solução também é a mesma, uma
# produção que reduz naquele ponto. else_mark é VAZIA e fica logo depois do
# ELSE: o parser a reduz assim que desloca o ELSE, antes de ler S2.

def p_else_mark(p):
    """else_mark :"""
    # Consulta o topo SEM desempilhar ([-1] em vez de pop()). O topo é a
    # dupla deste if, porque os ifs dentro de S1 já desempilharam as suas.
    # A dupla continua na pilha porque o fim do if-else ainda vai precisar
    # de L2.
    l1, l2 = IF_PENDING[-1]
    emit(f"DSVS {l2}")    # o então terminou: pula o senão
    emit_label(l1)        # o DSVF do if_head chega aqui: começo do senão


def p_stmt_if_else(p):
    """matched_stmt : if_head matched_stmt ELSE else_mark matched_stmt
       open_stmt    : if_head matched_stmt ELSE else_mark open_stmt"""
    # S2 acabou. Agora sim a dupla sai da pilha. L2 é posicionado depois
    # do senão: é o destino do DSVS emitido pelo else_mark.
    _l1, l2 = IF_PENDING.pop()
    emit_label(l2)


# -----------------------------------------------------------------------------
# 4.4 O "else pendente" resolvido pela gramática, sem conflito
# -----------------------------------------------------------------------------
# Em "if (a) if (b) S1 else S2", o else pode, em tese, pertencer a qualquer
# um dos dois ifs. A regra das linguagens da família C (e de Parser.java, que
# consome o else no if mais interno) é que ele pertence ao if mais próximo
# que ainda não tem else.
#
# Alternativas consideradas:
#   (A) A gramática do roteiro, "stmt : if_head stmt | if_head stmt ELSE
#       else_mark stmt". É ambígua: o PLY avisa 1 conflito shift/reduce e o
#       resolve deslocando o ELSE, o que por sorte é o comportamento certo.
#       Mas o resultado depende do padrão do PLY e o aviso fica na saída.
#   (B) Declarar precedence com %prec. Contraria a decisão do Passo 2 de
#       não usar tabela de precedência.
#   (C) Escolhida: separar os comandos em dois níveis, como no livro
#       (Aho et al., Seção 4.3.2). É a mesma ideia dos níveis bool/expr/term
#       do Passo 2, agora aplicada a comandos:
#
#     stmt         : matched_stmt | open_stmt
#     matched_stmt : if_head matched_stmt ELSE else_mark matched_stmt
#                  | while_head matched_stmt
#                  | simple_stmt
#     open_stmt    : if_head stmt
#                  | if_head matched_stmt ELSE else_mark open_stmt
#                  | while_head open_stmt
#
# Um matched_stmt tem todo if casado com um else. Um open_stmt tem algum if
# ainda sem else. Entre um if_head e o seu ELSE só pode aparecer um
# matched_stmt. Assim, um if sem else nunca fica entre um if e o else dele:
# o else sempre vai para o if mais próximo. Com isso, a gramática não tem
# nenhum conflito, e o PLY não emite aviso.

def p_stmt(p):
    """stmt : matched_stmt
            | open_stmt"""


def p_matched_simple(p):
    """matched_stmt : simple_stmt"""


# =============================================================================
# 5. PASSO 5 -- LAÇO (while) E break
# =============================================================================
#
# Tradução de "while (B) S" (a mesma de Parser.java, case Tag.WHILE):
#
#     L1: <código de B>       início do laço: o teste roda em toda volta
#         DSVF L2             B falso -> sai do laço
#         <código de S>
#         DSVS L1             volta para o teste
#     L2: ...                 primeira instrução depois do laço
#
# O laço é um if cujo último desvio aponta para trás. Metade do problema do
# Passo 4 some: quando o corpo termina, L1 já foi posicionado. Mas surge outra
# metade: L1 tem que ser posicionado ANTES do código de B. A redução de
# while_head acontece depois do ')', quando o código de B já foi emitido, e
# portanto é tarde demais para isso. O padrão de redução antecipada é usado
# de novo, agora com uma produção VAZIA posicionada antes de bool:
#
#     while_head  : WHILE '(' while_start bool ')'
#     while_start :                          <- reduz antes do 1º token de B
#
# Cada ponto de emissão tem a sua redução:
#   while_start  (antes de B)       cria L1/L2, posiciona L1, empilha
#   while_head   (entre B e S)      emite DSVF L2
#   fim do while (depois de S)      emite DSVS L1, posiciona L2, desempilha
#
# WHILE_PENDING funciona exatamente como IF_PENDING. Ela leva (L1, L2) do
# while_start até o fim do while, e é pilha porque laços se aninham.
#
# LOOP_EXITS é uma pilha PARALELA que guarda só os rótulos de SAÍDA dos laços
# ativos. O break precisa saber para onde pular: a saída do laço mais
# interno que o contém, por mais fundo que ele esteja em ifs e blocos. Por
# isso o break não pode olhar IF_PENDING, que mistura os ifs no meio do
# caminho. LOOP_EXITS só tem laços, então o topo é sempre a saída do laço
# mais interno. E "pilha vazia" quer dizer exatamente "não estou dentro de
# nenhum laço", que é o teste que rejeita o break solto (Parser.java usa um
# contador, loopDepth, que responde só a essa segunda pergunta). Ela fica
# separada de WHILE_PENDING porque outros laços (o do-while do Desafio 4.1,
# por exemplo) também empilhariam a sua saída ali. O break não precisa saber
# de que tipo é o laço.

WHILE_PENDING = []   # pilha de (L1, L2), uma dupla por while ainda aberto
LOOP_EXITS = []      # pilha das saídas dos laços ativos (destino do break)


def p_while_start(p):
    """while_start :"""
    # Reduz logo depois do '(' e antes de qualquer instrução de B. É o
    # último momento em que dá para marcar o início do teste.
    l1 = new_label()            # início do laço (destino do DSVS de volta)
    l2 = new_label()            # saída do laço (destino do DSVF e do break)
    emit_label(l1)              # gruda L1 na 1ª instrução do código de B
    WHILE_PENDING.append((l1, l2))
    LOOP_EXITS.append(l2)       # a partir daqui, um break sai por L2


def p_while_head(p):
    """while_head : WHILE '(' while_start bool ')'"""
    if p[4] != 'bool':
        error(p.lineno(5), "erro semântico: a expressão não tem valor booleano.")
    # O código de B já foi emitido e o do corpo ainda não. Lê o topo sem
    # desempilhar, porque o fim do while ainda precisa da dupla.
    _l1, l2 = WHILE_PENDING[-1]
    emit(f"DSVF {l2}")          # sai do laço se a condição for falsa


def p_stmt_while(p):
    """matched_stmt : while_head matched_stmt
       open_stmt    : while_head open_stmt"""
    # O corpo terminou e os laços internos já desempilharam. Desempilha a
    # dupla deste laço e a sua saída em LOOP_EXITS: depois deste ponto, um
    # break pertence ao laço de fora, se houver.
    l1, l2 = WHILE_PENDING.pop()
    LOOP_EXITS.pop()
    emit(f"DSVS {l1}")          # volta para o teste
    emit_label(l2)              # saída: destino do DSVF e dos breaks


def p_stmt_break(p):
    """simple_stmt : BREAK ';'"""
    if not LOOP_EXITS:
        error(p.lineno(1), "erro semântico: break fora de um laço")
    # Topo de LOOP_EXITS = saída do laço mais interno ativo.
    # Melhoria documentada (Seção 10.2): Parser.java valida o break mas não
    # gera o desvio, e o laço continua. Aqui o DSVS é gerado.
    emit(f"DSVS {LOOP_EXITS[-1]}\t; break")


# =============================================================================
# 6. DESAFIOS 4.1 (do-while) E 4.2 (read e blocos)
# =============================================================================
#
# -----------------------------------------------------------------------------
# 6.1 Desafio 4.1 -- "do S while (B);"   (Parser.java, case Tag.DO)
# -----------------------------------------------------------------------------
#
#     L1: <código de S>       o corpo vem primeiro: executa ao menos uma vez
#         <código de B>
#         DSVF L2             B falso -> sai do laço
#         DSVS L1             B verdadeiro -> repete
#     L2: ...
#
# O roteiro observa que aqui não há o problema do rótulo no meio. Isso vale
# para os DESVIOS: DSVF e DSVS saem depois de B, no fim da produção, e é
# justamente quando ela reduz. Mas o RÓTULO L1 tem que marcar o início do
# corpo, e quando a produção do do-while reduz o corpo já foi emitido. É o
# mesmo caso do L1 do while (while_start), e a solução é a mesma: uma regra
# que reduz logo depois do DO, antes do primeiro token do corpo.
#
#     simple_stmt : do_head stmt WHILE '(' bool ')' ';'
#     do_head     : DO                   <- reduz antes do corpo
#
# Alternativa considerada: guardar len(CODE) ao ver o DO e inserir o rótulo
# naquela posição no fim (backpatch). Funciona porque CODE é um buffer, mas
# reescreve código já emitido -- a tradução deixaria de ser de passagem
# única no sentido do roteiro.
#
# DO_PENDING leva (L1, L2) de do_head até o fim, como WHILE_PENDING. A saída
# L2 também entra em LOOP_EXITS, então um break no corpo sai do do-while sem
# nenhuma mudança em p_stmt_break: é por isso que LOOP_EXITS é uma pilha
# separada, que não sabe o tipo do laço.
#
# O do-while é um simple_stmt (fechado) porque termina com ';': um else
# depois dele nunca pertence a um if de dentro do corpo.

DO_PENDING = []   # pilha de (L1, L2), uma dupla por do-while ainda aberto


def p_do_head(p):
    """do_head : DO"""
    # Reduz logo depois do DO: o código do corpo ainda não começou.
    l1 = new_label()            # início do corpo (destino do DSVS de volta)
    l2 = new_label()            # saída do laço (destino do DSVF e do break)
    emit_label(l1)              # gruda L1 na 1ª instrução do corpo
    DO_PENDING.append((l1, l2))
    LOOP_EXITS.append(l2)       # um break no corpo sai por L2


def p_stmt_do_while(p):
    """simple_stmt : do_head stmt WHILE '(' bool ')' ';'"""
    if p[5] != 'bool':
        error(p.lineno(6), "erro semântico: a expressão não tem valor booleano.")
    # Corpo e condição já foram emitidos, nessa ordem. Os desvios vêm agora,
    # no fim da produção -- sem rótulo no meio.
    l1, l2 = DO_PENDING.pop()
    LOOP_EXITS.pop()
    emit(f"DSVF {l2}")          # condição falsa: sai
    emit(f"DSVS {l1}")          # condição verdadeira: volta ao corpo
    emit_label(l2)              # saída: destino do DSVF e dos breaks


# -----------------------------------------------------------------------------
# 6.2 Desafio 4.2 -- "read(x);" e blocos aninhados   (case Tag.READ)
# -----------------------------------------------------------------------------
# LEIT lê um inteiro da entrada e o empilha; ARMZ o guarda na variável. Como
# em Parser.java, o tipo da variável não é conferido (o MEPA só lê inteiros).
# Blocos aninhados já são comandos desde o Passo 3 (simple_stmt : block),
# com escopo próprio para as declarações.

def p_stmt_read(p):
    """simple_stmt : READ '(' ID ')' ';'"""
    offset, _typ = lookup(p[3], p.lineno(3))
    emit("LEIT")
    emit(f"ARMZ 0,{offset}\t; {p[3]}")


# =============================================================================
# 7. DRIVER
# =============================================================================

def p_error(tok):
    if tok is None:
        raise CompileError("erro de sintaxe: fim de arquivo inesperado")
    if PROGRAM_DONE:
        error(tok.lineno, "erro de sintaxe: token inesperado após o fim do programa")
    error(tok.lineno, f"erro de sintaxe: token inesperado {tok.value}")


def reset():
    """Zera todo o estado global, para compilar um programa do zero."""
    global OFFSET, _pending_label, _label_count, PROGRAM_DONE, LEX_FATAL
    PROGRAM_DONE = False
    LEX_FATAL = False
    CODE.clear()
    SYMBOLS.clear()
    LEX_ERRORS.clear()
    IF_PENDING.clear()
    WHILE_PENDING.clear()
    DO_PENDING.clear()
    LOOP_EXITS.clear()
    OFFSET = 0
    _pending_label = None
    _label_count = 0


_HERE = os.path.dirname(os.path.abspath(__file__))


def build_lexer():
    lexer = lex.lex()
    lexer.lineno = 1
    return lexer


def build_parser(debug=False):
    # write_tables=False: não deixa parsetab.py espalhado pela pasta.
    # debug=True grava parser.out com os estados LALR e eventuais conflitos.
    return yacc.yacc(debug=debug, write_tables=False, outputdir=_HERE)


def compile_source(text, debug=False):
    """Compila um programa µC e devolve a lista de linhas de código MEPA."""
    global LEX_FATAL
    reset()
    lexer = build_lexer()
    parser = build_parser(debug)
    LEX_FATAL = True

    emit("INPP")                     # inicia o programa principal
    parser.parse(text, lexer=lexer)  # cada redução emite seu código
    # Invariante dos Passos 4 e 5: cada push teve o seu pop.
    if IF_PENDING or WHILE_PENDING or DO_PENDING or LOOP_EXITS:
        raise CompileError("erro interno: pilhas de rótulos não vazias")
    emit("PARA")                     # fim da execução
    CODE.append("FIM")               # fim do arquivo de programa (MEPA 5.0)
    return list(CODE)


def dump_tokens(text):
    """Passo 1: lista os tokens no formato da Seção 6.2 do roteiro."""
    reset()
    lexer = build_lexer()
    lexer.input(text)
    for tok in lexer:
        print(f"{tok.lineno:3} {tok.type:8} {tok.value!r}")
    return not LEX_ERRORS


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    flags = {a for a in argv if a.startswith('--')}
    unknown = flags - {'--tokens', '--debug'}
    if unknown or len(args) != 1:
        warn("uso: python3 lab1_tds.py [--tokens] [--debug] programa.uc")
        return 2

    try:
        with open(args[0], encoding='utf-8', errors='replace') as f:
            text = f.read()
    except OSError as e:
        warn(f"nao foi possivel ler {args[0]!r}: {e.strerror}")
        return 2

    if '--tokens' in flags:
        return 0 if dump_tokens(text) else 1

    try:
        code = compile_source(text, debug='--debug' in flags)
    except CompileError as e:
        warn(str(e))
        return 1
    print("\n".join(code))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
