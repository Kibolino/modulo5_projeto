#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lab2_semantica.py -- Laboratório 2 de Compiladores (ECOI2219 - UNIFEI Itabira)
Análise semântica com PLY.

Evolui o compilador do Lab 1 (../lab1_tds/lab1_tds.py): o código MEPA 5.0
continua nascendo em passagem única, mas agora cada programa é VERIFICADO
antes de virar código. O compilador recusa, com mensagem e linha, o que não
faz sentido -- a + true, if (a) com a int, print(true), break fora de laço.

Componentes, na ordem do roteiro:
  - Seção 2: sistema de tipos -- Type, Array, Pointer, Record; max_type;
             matches (compatibilidade estrutural);
  - Seção 3: tabela de símbolos -- Id (nome, tipo, deslocamento) e Env
             (lista ligada de ambientes); OFFSET global;
  - Seção 4: síntese de tipos -- p[0] carrega o TIPO de cada expressão,
             de factor até bool;
  - Seção 5: verificação de comandos -- if/while exigem bool, print exige
             número, read exige l-value, quatro formas de atribuição,
             contexto de laço para o break.

Também compila arranjos, registros e ponteiros, com o mesmo código do
compilador de referência (../uc-full), para que os 13 programas válidos de
uc-full/examples continuem compilando.

Desafios:
  - 6.1: literal de caractere 'a' (token CHARLIT, tipo Char, CRCT com o
         código do caractere) -- seção 1 e p_factor_char;
  - 6.4: auditoria da regra de soma proposta por IA -- arith_check e
         desafios/desafio_6_4_auditoria.md.

Uso:
    python3 lab2_semantica.py programa.uc                  # código MEPA no stdout
    python3 lab2_semantica.py --tipos programa.uc          # + rastro da síntese de tipos (stderr)
    python3 lab2_semantica.py --tokens programa.uc         # só o léxico
    python3 lab2_semantica.py --debug programa.uc          # grava parser.out (LALR)
    python3 ../lab1_tds/mepa/mepa_pt.py --progfile mvpOutput.txt --silent

Erros vão para o stderr no formato "linha N: mensagem" (as mensagens são as
de Parser.java); nesse caso nada é impresso no stdout e o código de saída é 1.

Organização:
    0. Infraestrutura de emissão e de erros
    1. Analisador léxico
    2. Sistema de tipos                       (roteiro, Seção 2)
    3. Tabela de símbolos e escopos           (roteiro, Seção 3)
    4. Síntese de tipos nas expressões        (roteiro, Seção 4)
    5. Verificação de comandos                (roteiro, Seção 5)
    6. Controle de fluxo: if, while, do-while, break (Lab 1)
    7. Driver
"""

import os
import sys

import ply.lex as lex
import ply.yacc as yacc


# =============================================================================
# 0. INFRAESTRUTURA DE EMISSÃO E DE ERROS  (igual ao Lab 1)
# =============================================================================
#
# O código é acumulado em CODE e só é impresso no fim, no formato do MEPA 5.0:
# "    INSTR" sem rótulo, "L1: INSTR" com rótulo (na mesma linha) e FIM na
# última linha.

CODE = []
_pending_label = None
_label_count = 0
TRACE = False          # --tipos: mostra a síntese de tipos no stderr


class CompileError(Exception):
    """Erro de compilação já formatado ("linha N: mensagem")."""


def emit(instr):
    """Acrescenta uma instrução; um rótulo pendente vai na mesma linha."""
    global _pending_label
    if _pending_label is not None:
        CODE.append(f"{_pending_label}: {instr}")
        _pending_label = None
    else:
        CODE.append(f"    {instr}")


def new_label():
    """Rótulo novo e único: 'L1', 'L2', ..."""
    global _label_count
    _label_count += 1
    return f"L{_label_count}"


def emit_label(label):
    """Posiciona o rótulo na próxima instrução (dois seguidos: NADA)."""
    global _pending_label
    if _pending_label is not None:
        emit("NADA")
    _pending_label = label


def warn(msg):
    sys.stdout.flush()
    print(msg, file=sys.stderr)


def error(lineno, msg):
    """Interrompe a compilação com "linha N: msg" -- nunca com traceback."""
    raise CompileError(f"linha {lineno}: {msg}")


def synth(lineno, rule, result, *operands):
    """--tipos: registra uma síntese de tipo (evidência para o relato)."""
    if TRACE:
        ops = ", ".join(str(t) for t in operands)
        arrow = f"({ops}) -> " if operands else "-> "
        warn(f"  [tipo] linha {lineno}: {rule:28} {arrow}{result}")


# =============================================================================
# 1. ANALISADOR LÉXICO  (Lab 1 + os símbolos de arranjo, registro e ponteiro)
# =============================================================================

reserved = {
    'if': 'IF', 'else': 'ELSE', 'while': 'WHILE', 'do': 'DO',
    'break': 'BREAK', 'print': 'PRINT', 'read': 'READ',
    'true': 'TRUE', 'false': 'FALSE',
    'int': 'INT', 'float': 'FLOAT', 'char': 'CHAR', 'bool': 'BOOL',
    'record': 'RECORD',
}

tokens = [
    'ID', 'NUM', 'REAL', 'CHARLIT',
    'PLUS', 'MINUS', 'TIMES', 'DIVIDE',
    'EQ', 'NE', 'LT', 'LE', 'GT', 'GE',
    'AND', 'OR', 'NOT',
    'ASSIGN',
] + list(reserved.values())

# '[' ']' arranjos, '.' campo de registro, '#' ponteiro, '&' endereço.
# Literais só são tentados quando nenhuma regra casa: '&&' continua AND.
literals = '{}();[].#&'

t_ignore = ' \t\r'

# Operadores como regras-string: o PLY as ordena da maior para a menor,
# garantindo o maximal munch ('<=' antes de '<', '==' antes de '=').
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

LEX_ERRORS = []
LEX_FATAL = False


def lex_error(lineno, msg):
    """Compilando, o 1º erro léxico interrompe (como Lexer.java)."""
    text = f"linha {lineno}: {msg}"
    if LEX_FATAL:
        raise CompileError(text)
    LEX_ERRORS.append(text)
    warn(text)


def t_COMMENT_LINE(t):
    r'//[^\n]*'


def t_COMMENT_BLOCK(t):
    r'/\*(.|\n)*?\*/'
    t.lexer.lineno += t.value.count('\n')


def t_COMMENT_UNCLOSED(t):
    r'/\*(.|\n)*'
    lex_error(t.lexer.lineno, "comentário não fechado")
    t.lexer.lineno += t.value.count('\n')


def t_EXPONENT_ERROR(t):
    r'\d+(\.\d*)?[eE](?![+-]?\d)[+-]?'
    lex_error(t.lexer.lineno, "expoente sem dígitos")


# Desafio 6.1 -- literal de caractere: 'a', '0', ' ', e as sequências de
# escape '\n' '\t' '\r' '\0' '\'' '\\'. O valor do token é o CÓDIGO do
# caractere (ord), porque é isso que o MEPA guarda: 'a' vira CRCT 97.
# Lexer.java não tem esse token (para a referência, "'" é um símbolo solto).

CHAR_ESCAPES = {'n': '\n', 't': '\t', 'r': '\r', '0': '\0', "'": "'", '\\': '\\'}


def t_CHARLIT(t):
    r"'(\\.|[^'\\\n])'"
    text = t.value[1:-1]
    if text.startswith('\\'):
        if text[1] not in CHAR_ESCAPES:
            lex_error(t.lexer.lineno, f"sequência de escape inválida '{text}'")
            return None
        text = CHAR_ESCAPES[text[1]]
    t.value = ord(text)
    return t


def t_CHARLIT_ERROR(t):
    r"'"
    # Só casa quando t_CHARLIT falhou: '' (vazio), 'ab' (dois caracteres) ou
    # 'a sem o apóstrofo de fechamento.
    lex_error(t.lexer.lineno, "literal de caractere mal formado")


def t_REAL(t):
    r'\d+(\.\d*([eE][+-]?\d+)?|[eE][+-]?\d+)'
    t.value = float(t.value)
    return t


def t_NUM(t):
    r'\d+'
    t.value = int(t.value)
    return t


def t_ID(t):
    r'[a-zA-Z_][a-zA-Z0-9_]*'
    t.type = reserved.get(t.value, 'ID')
    return t


def t_newline(t):
    r'\n+'
    t.lexer.lineno += len(t.value)


def t_error(t):
    lex_error(t.lexer.lineno, f"caractere ilegal {t.value[0]!r}")
    t.lexer.skip(1)


# =============================================================================
# 2. SISTEMA DE TIPOS  (roteiro, Seção 2; symbols/Type.java, Array.java,
#    Pointer.java, Record.java)
# =============================================================================
#
# No Lab 1, p[0] carregava qualquer coisa. Agora carrega um OBJETO Type, e
# é esse objeto que permite aceitar ou rejeitar o programa.
#
# Os tipos básicos são SINGLETONS: existe um único objeto Int, um único
# Float... Por isso "os tipos são o mesmo?" se responde por identidade
# (a is b). Tipos compostos são criados a cada declaração: dois "int[3]"
# declarados em pontos diferentes são objetos diferentes, mas são o mesmo
# tipo. Para eles a pergunta é "são compatíveis?", respondida por
# matches(), que compara a ESTRUTURA recursivamente (Seção 2.3).

class Type:
    """Tipo básico: nome e largura em bytes (endereços do MEPA)."""

    def __init__(self, name, width):
        self.name = name
        self.width = width

    def matches(self, other):
        # Tipo básico: só é compatível consigo mesmo (singleton).
        return self is other

    def __str__(self):
        return self.name


class Array(Type):
    """Arranjo: `size` elementos do tipo `of`."""

    def __init__(self, size, of):
        super().__init__('[]', size * of.width)
        self.size = size
        self.of = of

    def matches(self, other):
        # Estrutural: mesmo tamanho e elementos compatíveis.
        return (isinstance(other, Array) and self.size == other.size
                and self.of.matches(other.of))

    def __str__(self):
        return f"[{self.size}]{self.of}"


class Pointer(Type):
    """Ponteiro para `of`. Ocupa 4 bytes, como em Pointer.java."""

    def __init__(self, of):
        super().__init__('#', 4)
        self.of = of

    def matches(self, other):
        return isinstance(other, Pointer) and self.of.matches(other.of)

    def __str__(self):
        return f"# of {self.of}"


class Record(Type):
    """Registro: os campos ficam no seu próprio Env (deslocamentos relativos)."""

    def __init__(self, env):
        super().__init__('record', env.usage)
        self.env = env

    # matches herdado: identidade. Cada declaração "record { ... }" cria um
    # tipo novo, como em Record.java (equivalência por nome, não por
    # estrutura).

    def field(self, name):
        # Só os campos DESTE registro: não sobe para os escopos de fora (em
        # Env.java, env.get() subiria e acharia variáveis comuns como campos).
        return self.env.table.get(name)

    def __str__(self):
        return f"record with {self.width} bytes."


Char = Type('char', 1)
Bool = Type('bool', 1)
Int = Type('int', 4)
Float = Type('float', 8)

BASIC = {'char': Char, 'bool': Bool, 'int': Int, 'float': Float}


def is_numeric(t):
    """char, int e float são numéricos; bool não (Type.isNumeric)."""
    return t is Char or t is Int or t is Float


def max_type(a, b):
    """Tipo resultante de uma operação entre dois números (Type.max).

    float absorve int e char; int absorve char. Se algum lado não for
    numérico, não há tipo resultante (None). Atenção (Armadilha da Seção
    2.2): como char é numérico, char c; int x; c = x; é ACEITO.
    """
    if not (is_numeric(a) and is_numeric(b)):
        return None
    if a is Float or b is Float:
        return Float
    if a is Int or b is Int:
        return Int
    return Char


def is_aggregate(t):
    """Arranjo ou registro: um valor que ocupa várias posições de memória."""
    return isinstance(t, (Array, Record))


def assign_compatible(target, value):
    """O valor pode ser guardado no destino? (as quatro formas, Seção 5.3)

    Número com número (com coerção implícita, como em Parser.assign) ou
    tipos compatíveis por estrutura.
    """
    return (is_numeric(target) and is_numeric(value)) or target.matches(value)


# =============================================================================
# 3. TABELA DE SÍMBOLOS E ESCOPOS  (roteiro, Seção 3; symbols/Env.java, Id.java)
# =============================================================================
#
# Cada símbolo guarda três informações (Seção 3.1): o NOME (para a busca), o
# TIPO (para verificar compatibilidade) e o DESLOCAMENTO (o endereço relativo
# que o gerador de código usa em CRVL/ARMZ/CREN).
#
# Escopos encadeados (Seção 3.2): cada bloco cria um ambiente novo, cujo
# ponteiro `prev` aponta para o ambiente de fora -- uma lista ligada. A busca
# (get) começa no ambiente mais interno e sobe até achar o nome; por isso um
# bloco interno pode redeclarar um nome de fora (sombreamento), enquanto
# redeclarar no MESMO ambiente é erro (put).
#
#     { int a;            TOP -> Env{a: off 0} -> None
#       { int a;          TOP -> Env{a: off 4} -> Env{a: off 0} -> None
#         a = 2; }        get('a') acha o de dentro (off 4)
#       print(a); }       de volta: TOP -> Env{a: off 0}; get('a') -> off 0
#
# O escopo muda; o OFFSET NÃO (Armadilha da Seção 3). OFFSET é global e
# segue numa sequência única, mesmo com blocos aninhados: no exemplo acima o
# segundo 'a' fica no endereço 4, e não 0. A única exceção são os REGISTROS:
# os campos são numerados a partir de 0 (deslocamento dentro do registro), e
# o OFFSET global é restaurado ao fim da declaração do registro.


class Id:
    """Um símbolo da tabela: nome, tipo e deslocamento."""

    def __init__(self, name, type_, offset):
        self.name = name
        self.type = type_
        self.offset = offset

    def __str__(self):
        return self.name


class Env:
    """Um ambiente (escopo): tabela própria + ponteiro para o de fora."""

    def __init__(self, prev=None):
        self.table, self.prev, self.usage = {}, prev, 0

    def put(self, name, id_, lineno):
        if name in self.table:
            error(lineno, f"erro semântico: variável redeclarada {name}")
        self.table[name] = id_
        self.usage += id_.type.width

    def get(self, name):
        env = self
        while env is not None:
            if name in env.table:
                return env.table[name]
            env = env.prev          # sobe para o escopo externo
        return None


TOP = None          # ambiente do escopo atual (topo da lista ligada)
OFFSET = 0          # próximo deslocamento livre -- global, nunca recomeça
IN_RECORD = 0       # > 0 enquanto se declaram campos de registro
SAVED_OFFSETS = []  # OFFSET de fora, guardado ao entrar num registro


def lookup(name, lineno):
    """Símbolo visível com esse nome, ou erro claro (nunca KeyError)."""
    id_ = TOP.get(name)
    if id_ is None:
        error(lineno, "variável não declarada")
    return id_


PROGRAM_DONE = False

# Símbolo inicial explícito. Sem esta linha o PLY usa a regra de MENOR
# número de linha -- aqui, por acaso, p_program. Uma regra trazida de outro
# arquivo (como a da IA em desafios/auditoria_expr_plus.py) viraria o
# símbolo inicial, e todo programa daria erro de sintaxe já no '{'.
start = 'program'


def p_program(p):
    """program : block"""
    global PROGRAM_DONE
    PROGRAM_DONE = True


def p_block(p):
    """block : block_open decls stmts '}'"""
    # Fim do bloco: o ambiente dele sai de cena e o de fora volta a valer.
    # OFFSET não volta atrás.
    global TOP
    TOP = TOP.prev


def p_block_open(p):
    """block_open : '{'"""
    # Reduz logo depois do '{', antes das declarações: é o ponto de criar o
    # ambiente novo (mesmo padrão de redução antecipada do if_head, Lab 1).
    global TOP
    TOP = Env(TOP)


def p_decls(p):
    """decls : decls decl
             | empty"""


def p_empty(p):
    """empty :"""


def p_decl(p):
    """decl : type ID ';'"""
    global OFFSET
    type_, name = p[1], p[2]
    id_ = Id(name, type_, OFFSET)
    TOP.put(name, id_, p.lineno(2))          # redeclarada no mesmo escopo?
    if not IN_RECORD:
        # Variável: reserva memória. Campo de registro: não -- a memória é
        # reservada uma vez só, pela variável do tipo registro.
        emit(f"AMEM {type_.width}\t; {name} address: {OFFSET}")
    OFFSET += type_.width
    synth(p.lineno(2), f"decl {name}", f"{type_}, offset {id_.offset}")


def p_type_basic(p):
    """type : INT
            | FLOAT
            | CHAR
            | BOOL"""
    p[0] = BASIC[p[1]]            # o singleton do tipo básico


def p_type_array(p):
    """type : type '[' NUM ']'"""
    # Como em Parser.dims(): cada [n] embrulha o tipo construído até aqui.
    # int[3][4] vira Array(4, Array(3, int)): o 1º índice anda de 12 em 12.
    p[0] = Array(p[3], p[1])


def p_type_pointer(p):
    """type : type '#'"""
    p[0] = Pointer(p[1])


def p_type_record(p):
    """type : record_head decls '}'"""
    # Os campos já estão no ambiente do registro (TOP), com deslocamentos a
    # partir de 0. Monta o tipo, volta ao ambiente e ao OFFSET de fora.
    global TOP, OFFSET, IN_RECORD
    p[0] = Record(TOP)
    TOP = TOP.prev
    OFFSET = SAVED_OFFSETS.pop()
    IN_RECORD -= 1


def p_record_head(p):
    """record_head : RECORD '{'"""
    # Antes dos campos: ambiente próprio e numeração recomeçando em 0 -- o
    # único caso em que o µC reinicia o offset.
    global TOP, OFFSET, IN_RECORD
    TOP = Env(TOP)
    SAVED_OFFSETS.append(OFFSET)
    OFFSET = 0
    IN_RECORD += 1


def p_stmts(p):
    """stmts : stmts stmt
             | empty"""


# =============================================================================
# 4. SÍNTESE DE TIPOS NAS EXPRESSÕES  (roteiro, Seção 4)
# =============================================================================
#
# A cascata tem sete níveis, e cada um devolve em p[0] o tipo que sintetizou
# (atributo SINTETIZADO: o tipo de cima é construído a partir dos de baixo):
#
#     bool     -> bool || join            Bool   (operandos Bool)
#     join     -> join && equality        Bool   (operandos Bool)
#     equality -> equality (==|!=) rel    Bool   (cmp_check)
#     rel      -> expr (<|<=|>|>=) expr   Bool   (cmp_check)
#     expr     -> expr (+|-) term         numérico (arith_check)
#     term     -> term (*|/) unary        numérico (arith_check)
#     unary    -> ! unary | - unary       Bool / numérico
#     factor   -> ( bool ) | loc | & ID | NUM | REAL | true | false
#
# A precedência continua vindo da estrutura em níveis (sem 'precedence').

REL_OPS = {'<': 'CMME\t; <', '<=': 'CMEG\t; <=',
           '>=': 'CMAG\t; >=', '>': 'CMMA\t; >'}


def arith_check(p, instr):
    """+ - * /: dois números; o resultado é o mais abrangente (coerção).

    Desafio 6.4 -- a regra proposta pela IA na Seção 7.4 decidia o tipo
    olhando primeiro se os dois lados eram IGUAIS (a == b -> a) e caía num
    "senão é Int" no fim. As duas coisas aceitam operandos que não são
    números: bool + bool vira bool, e 1 + true vira int. Aqui a ordem é a
    da referência (Type.max): primeiro "os dois são números?", e só então
    "qual é o mais abrangente?". Auditoria completa, com a prova executável,
    em desafios/desafio_6_4_auditoria.md.
    """
    a, b = p[1], p[3]
    if not (is_numeric(a) and is_numeric(b)):
        error(p.lineno(2), f"erro semântico: tipos {a} e {b} são incompatíveis")
    emit(instr)
    result = max_type(a, b)                  # int + float = float
    synth(p.lineno(2), f"{p[2]}", result, a, b)
    return result


def cmp_check(p, instr):
    """== != < <= > >=: o caso em que a coerção aparece de verdade (4.4).

    Dois números podem ser comparados mesmo com tipos diferentes; se um
    deles for float, a referência emite CONV para converter o topo. Fora
    disso, só tipos compatíveis (matches) podem ser comparados. O resultado
    é SEMPRE Bool.
    """
    a, b = p[1], p[3]
    if is_numeric(a) and is_numeric(b):
        if max_type(a, b) is Float:
            # CONV não existe no MEPA 5.0 (Armadilha da Seção 4.4): o
            # programa compila, como na referência, mas o MEPA o recusa.
            emit("CONV")
    elif is_aggregate(a) or is_aggregate(b):
        # CMIG/CMME comparam UMA posição de memória; arranjos e registros
        # ocupam várias. Aceitar seria gerar código que compara só a
        # primeira posição -- melhor recusar.
        error(p.lineno(2), f"erro semântico: tipos {a} e {b} não podem ser comparados")
    elif a.matches(b):
        pass                                 # tipos iguais: comparação direta
    else:
        error(p.lineno(2), f"erro semântico: tipos {a} e {b} são incompatíveis")
    emit(instr)
    synth(p.lineno(2), f"{p[2]}", Bool, a, b)
    return Bool


def p_bool_or(p):
    """bool : bool OR join"""
    if p[1] is not Bool or p[3] is not Bool:
        error(p.lineno(2), "erro semântico: operandos de || devem ser booleanos")
    emit("DISJ\t; ||")
    synth(p.lineno(2), "||", Bool, p[1], p[3])
    p[0] = Bool


def p_bool_join(p):
    """bool : join"""
    p[0] = p[1]


def p_join_and(p):
    """join : join AND equality"""
    if p[1] is not Bool or p[3] is not Bool:
        error(p.lineno(2), "erro semântico: operandos de && devem ser booleanos")
    emit("CONJ\t; &&")
    synth(p.lineno(2), "&&", Bool, p[1], p[3])
    p[0] = Bool


def p_join_equality(p):
    """join : equality"""
    p[0] = p[1]


def p_equality_op(p):
    """equality : equality EQ rel
                | equality NE rel"""
    p[0] = cmp_check(p, "CMIG\t; ==" if p[2] == '==' else "CMDG\t; !=")


def p_equality_rel(p):
    """equality : rel"""
    p[0] = p[1]


def p_rel_op(p):
    """rel : expr LT expr
           | expr LE expr
           | expr GE expr
           | expr GT expr"""
    p[0] = cmp_check(p, REL_OPS[p[2]])


def p_rel_expr(p):
    """rel : expr"""
    p[0] = p[1]


def p_expr_op(p):
    """expr : expr PLUS term
            | expr MINUS term"""
    p[0] = arith_check(p, "SOMA" if p[2] == '+' else "SUBT")


def p_expr_term(p):
    """expr : term"""
    p[0] = p[1]


def p_term_op(p):
    """term : term TIMES unary
            | term DIVIDE unary"""
    p[0] = arith_check(p, "MULT" if p[2] == '*' else "DIVI")


def p_term_unary(p):
    """term : unary"""
    p[0] = p[1]


def p_unary_not(p):
    """unary : NOT unary"""
    if p[2] is not Bool:
        error(p.lineno(1), "erro semântico: o tipo de dado não é booleano.")
    emit("NEGA")
    synth(p.lineno(1), "!", Bool, p[2])
    p[0] = Bool


def p_unary_minus(p):
    """unary : MINUS unary"""
    if not is_numeric(p[2]):
        error(p.lineno(1), "erro semântico: o tipo de dado não é numérico.")
    emit("INVR")
    synth(p.lineno(1), "- unário", p[2], p[2])
    p[0] = p[2]                              # o sinal não muda o tipo


def p_unary_factor(p):
    """unary : factor"""
    p[0] = p[1]


# --- factor: o ponto de entrada da síntese (Seção 4.2) -----------------------

def p_factor_paren(p):
    """factor : '(' bool ')'"""
    p[0] = p[2]


def p_factor_num(p):
    """factor : NUM"""
    emit(f"CRCT {p[1]}")
    synth(p.lineno(1), f"literal {p[1]}", Int)
    p[0] = Int                               # tipo do literal


def p_factor_real(p):
    """factor : REAL"""
    # O MEPA 5.0 só aceita constantes inteiras: compila, mas não executa.
    emit(f"CRCT {p[1]}")
    synth(p.lineno(1), f"literal {p[1]}", Float)
    p[0] = Float


def p_factor_bool(p):
    """factor : TRUE
              | FALSE"""
    emit("CRCT 1" if p[1] == 'true' else "CRCT 0")
    synth(p.lineno(1), f"literal {p[1]}", Bool)
    p[0] = Bool


def p_factor_char(p):
    """factor : CHARLIT"""
    # Desafio 6.1: o literal 'a' é do tipo Char e carrega o código do
    # caractere. Como char é numérico, entra na coerção normalmente:
    #     c + 1    -> max_type(Char, Int)  = Int
    #     c + 'b'  -> max_type(Char, Char) = Char
    #     c + 1.5  -> max_type(Char, Float) = Float
    emit(f"CRCT {p[1]}\t; {chr(p[1])!r}")
    synth(p.lineno(1), f"literal {chr(p[1])!r}", Char)
    p[0] = Char


def p_factor_loc(p):
    """factor : loc"""
    # O caso interessante: o tipo vem da TABELA, não do texto (Seção 4.2).
    loc = p[1]
    if is_aggregate(loc.type):
        # Arranjo/registro inteiro: carrega todas as posições (CRVM k), a
        # partir do endereço. Só serve para atribuir (a = b); qualquer
        # operação sobre ele é recusada pela verificação de tipos.
        if not loc.indirect:
            emit(f"CREN 0,{loc.sym.offset}\t; &{loc.sym}")
        emit(f"CRVM {loc.type.width}")
    elif loc.indirect:
        emit("CONT")                         # o endereço já está no topo
    else:
        emit(f"CRVL 0,{loc.sym.offset}\t; {loc.sym}")
    p[0] = loc.type


def p_factor_address(p):
    """factor : '&' ID"""
    id_ = lookup(p[2], p.lineno(2))
    emit(f"CREN 0,{id_.offset}\t; &{id_}")
    p[0] = Pointer(id_.type)                 # &x : ponteiro para o tipo de x
    synth(p.lineno(1), f"&{id_}", p[0])


# =============================================================================
# 5. VERIFICAÇÃO DE COMANDOS  (roteiro, Seção 5)
# =============================================================================
#
# 5.2 -- Um l-value não é uma expressão. 'loc' é o que pode RECEBER um valor:
# uma variável, um elemento de arranjo, um campo de registro ou o apontado de
# um ponteiro. read e o lado esquerdo da atribuição usam loc; print usa bool.
# Como loc não deriva expressões, read(1 + 2) é rejeitado já na análise
# SINTÁTICA -- a restrição está na própria gramática.
#
#     loc : ID                 x        variável escalar     (endereço fixo)
#         | ID '[' bool ']'... a[i][j]  elemento de arranjo  (endereço calculado)
#         | ID '.' ID          r.c      campo de registro    (endereço calculado)
#         | '#' ID             #p       apontado             (endereço no ponteiro)
#         | '#' ID '.' ID      #p.c     campo via ponteiro   (endereço calculado)
#
# Um loc "indireto" deixa o ENDEREÇO no topo da pilha (CREN/INDX ou o valor
# do ponteiro). Para ler, factor completa com CONT; para escrever, a
# atribuição grava com ARVM (Seção 5.3).


class Loc:
    """Um l-value reconhecido: símbolo base, tipo final e se é indireto."""

    def __init__(self, sym, type_, indirect, note="grava no endereço"):
        self.sym = sym
        self.type = type_
        self.indirect = indirect
        self.note = note                     # comentário da gravação


def p_loc_id(p):
    """loc : ID"""
    id_ = lookup(p[1], p.lineno(1))
    synth(p.lineno(1), f"id {id_}", id_.type)
    p[0] = Loc(id_, id_.type, indirect=False)


def p_loc_deref(p):
    """loc : '#' ID"""
    id_ = lookup(p[2], p.lineno(2))
    if not isinstance(id_.type, Pointer):
        error(p.lineno(2), f"erro semântico: a variável {id_} não é um ponteiro")
    emit(f"CRVL 0,{id_.offset}\t; {id_}")    # o valor do ponteiro é o endereço
    synth(p.lineno(1), f"#{id_}", id_.type.of, id_.type)
    p[0] = Loc(id_, id_.type.of, indirect=True)


def field_access(id_, base, fname, lineno):
    """Tipo do campo `fname` do registro `base`, emitindo o cálculo do endereço."""
    if not isinstance(base, Record):
        error(lineno, f"erro semântico: a variável {id_} não é um registro")
    f = base.field(fname)
    if f is None:
        error(lineno, f"erro semântico: campo {fname} não encontrado no registro")
    emit(f"CRCT {f.offset}")                 # deslocamento do campo
    emit("INDX 1")                           # base + deslocamento
    synth(lineno, f"{id_}.{fname}", f.type)
    return f.type


def p_loc_field(p):
    """loc : ID '.' ID"""
    id_ = lookup(p[1], p.lineno(1))
    if isinstance(id_.type, Record):
        emit(f"CREN 0,{id_.offset}\t; &{id_}")
    t = field_access(id_, id_.type, p[3], p.lineno(2))
    p[0] = Loc(id_, t, indirect=True, note=f"{id_}.campo")


def p_loc_deref_field(p):
    """loc : '#' ID '.' ID"""
    id_ = lookup(p[2], p.lineno(2))
    if not isinstance(id_.type, Pointer):
        error(p.lineno(2), f"erro semântico: a variável {id_} não é um ponteiro")
    if isinstance(id_.type.of, Record):
        emit(f"CRVL 0,{id_.offset}\t; {id_}")
    t = field_access(id_, id_.type.of, p[4], p.lineno(3))
    p[0] = Loc(id_, t, indirect=True, note=f"{id_}.campo")


def p_loc_array(p):
    """loc : array_access"""
    p[0] = p[1]


# Arranjo: o endereço base (CREN) precisa sair ANTES do código do índice --
# é de novo o "rótulo no meio" do Lab 1, resolvido com uma redução
# antecipada: array_base reduz logo depois do '['.

def p_array_base(p):
    """array_base : ID '['"""
    id_ = lookup(p[1], p.lineno(1))
    if not isinstance(id_.type, Array):
        error(p.lineno(1), f"erro semântico: a variável {id_} não é um arranjo")
    emit(f"CREN 0,{id_.offset}\t; &{id_}[0]")
    p[0] = (id_, id_.type)                   # (símbolo, arranjo ainda por indexar)


def index_step(p, base, array_t, index_t, lineno):
    """Um índice: confere, emite INDX e devolve o tipo do elemento."""
    if index_t is not Int:
        error(lineno, "erro semântico: o índice do arranjo deve ser inteiro")
    emit(f"INDX {array_t.of.width}")         # endereço += índice * largura
    synth(lineno, f"{base}[...]", array_t.of, array_t, index_t)
    return array_t.of


def p_array_access_first(p):
    """array_access : array_base bool ']'"""
    id_, array_t = p[1]
    elem = index_step(p, id_, array_t, p[2], p.lineno(3))
    p[0] = Loc(id_, elem, indirect=True)


def p_array_access_more(p):
    """array_access : array_access '[' bool ']'"""
    loc = p[1]
    if not isinstance(loc.type, Array):
        error(p.lineno(2), f"erro semântico: a variável {loc.sym} não é um arranjo")
    elem = index_step(p, loc.sym, loc.type, p[3], p.lineno(2))
    p[0] = Loc(loc.sym, elem, indirect=True)


# --- Atribuição: quatro formas (Seção 5.3) ------------------------------------
#
#     forma     o que verificar               referência          aqui
#     x = e     e compatível com x            ARMZ 0,x            ARMZ 0,x
#     a[i] = e  e compatível com o elemento   ARMZ temp; ARMI     ARVM 1
#     r.c = e   e compatível com o campo      ARMZ temp; ARMI     ARVM 1
#     #p = e    e compatível com o apontado   ARMZ temp; ARMI     ARVM 1
#
# Nas três formas indiretas o endereço do destino é calculado ANTES de e e
# fica no topo da pilha; depois vem o valor de e. A referência copia o
# endereço para um slot temporário (ARMZ) e grava com ARMI, que lê o endereço
# de uma variável. Só que esse slot precisa de um endereço próprio:
#   - se entrar na sequência global de OFFSET, desloca as variáveis dos
#     blocos internos (o 'a' interno da Seção 3.2 iria para 8, não 4);
#   - se não entrar (como na referência, que usa o tamanho do bloco), ele
#     cai no mesmo endereço de uma variável de bloco interno.
# Por isso usamos ARVM k ("armazena múltiplo", instrução do MEPA 5.0 para
# arranjos): grava os k valores do topo no endereço que está logo abaixo
# deles e desempilha tudo. Sem slot temporário, os deslocamentos ficam
# exatamente os da Seção 3. Com k = largura, ARVM também copia arranjos e
# registros inteiros (a = b), que a referência copia só na 1ª posição.

def p_assign_lhs(p):
    """assign_lhs : loc ASSIGN"""
    # Redução antecipada: roda depois do '=' e antes do código de e. Se o
    # destino é um arranjo/registro inteiro guardado numa variável, o
    # endereço dele tem de ir para a pilha agora, ANTES do valor.
    loc = p[1]
    if is_aggregate(loc.type) and not loc.indirect:
        emit(f"CREN 0,{loc.sym.offset}\t; &{loc.sym}")
    p[0] = (loc, p.lineno(2))


def p_stmt_assign(p):
    """simple_stmt : assign_lhs bool ';'"""
    (loc, lineno), value = p[1], p[2]
    if not assign_compatible(loc.type, value):
        error(lineno, f"erro semântico: tipos {loc.type} e {value} são incompatíveis")
    if is_aggregate(loc.type):
        emit(f"ARVM {loc.type.width}\t; copia {loc.type}")
    elif loc.indirect:
        emit(f"ARVM 1\t; {loc.note}")       # endereço e valor já na pilha
    else:
        emit(f"ARMZ 0,{loc.sym.offset}\t; {loc.sym}")
    synth(lineno, "atribuição", "ok", loc.type, value)


# --- E/S (Seção 5.1) ----------------------------------------------------------

def p_stmt_print(p):
    """simple_stmt : PRINT '(' bool ')' ';'"""
    # O MEPA só imprime números: print(true) é rejeitado, assim como
    # ponteiros, arranjos e registros inteiros. (A referência só rejeita
    # bool; aqui a exigência é a da mensagem: valor NUMÉRICO.)
    if not is_numeric(p[3]):
        error(p.lineno(1), "erro semântico: a expressão deveria ter valor numérico")
    emit("IMPR")


def p_stmt_read(p):
    """simple_stmt : READ '(' loc ')' ';'"""
    # A exigência de l-value é sintática (loc). Além disso, o LEIT do MEPA
    # só lê inteiros, então o destino tem de ser numérico (a referência não
    # confere isso).
    loc = p[3]
    if not is_numeric(loc.type):
        error(p.lineno(1), f"erro semântico: read exige uma variável numérica, não {loc.type}")
    if loc.indirect:
        emit("LEIT")                         # endereço já na pilha; lê o valor
        emit(f"ARVM 1\t; {loc.note}")
    else:
        emit("LEIT")
        emit(f"ARMZ 0,{loc.sym.offset}\t; {loc.sym}")


def p_stmt_block(p):
    """simple_stmt : block"""


def p_stmt_empty(p):
    """simple_stmt : ';'"""


# =============================================================================
# 6. CONTROLE DE FLUXO  (Lab 1, Passos 4 e 5 e Desafio 4.1)
# =============================================================================
#
# A mecânica das reduções antecipadas e das pilhas IF_PENDING, WHILE_PENDING,
# DO_PENDING e LOOP_EXITS está explicada em detalhe em ../lab1_tds/lab1_tds.py
# (seções 4 a 6). Aqui entra a parte semântica:
#   - if, while e do-while exigem condição Bool (Seção 5.1);
#   - break só vale dentro de um laço (Seção 5.4). LOOP_EXITS serve para as
#     duas coisas: "pilha vazia" = fora de laço (o que a referência faz com
#     o contador loopDepth), e o topo é o destino do DSVS do break.
#
# O else pendente é resolvido pela gramática (matched_stmt / open_stmt).

IF_PENDING = []
WHILE_PENDING = []
DO_PENDING = []
LOOP_EXITS = []


def require_bool(type_, lineno):
    if type_ is not Bool:
        error(lineno, "erro semântico: a expressão não tem valor booleano.")


def p_stmt(p):
    """stmt : matched_stmt
            | open_stmt"""


def p_matched_simple(p):
    """matched_stmt : simple_stmt"""


def p_if_head(p):
    """if_head : IF '(' bool ')'"""
    require_bool(p[3], p.lineno(4))          # if (a) com a int: rejeitado
    l1, l2 = new_label(), new_label()
    emit(f"DSVF {l1}")
    IF_PENDING.append((l1, l2))


def p_stmt_if(p):
    """open_stmt : if_head stmt"""
    l1, _l2 = IF_PENDING.pop()
    emit_label(l1)


def p_else_mark(p):
    """else_mark :"""
    l1, l2 = IF_PENDING[-1]
    emit(f"DSVS {l2}")
    emit_label(l1)


def p_stmt_if_else(p):
    """matched_stmt : if_head matched_stmt ELSE else_mark matched_stmt
       open_stmt    : if_head matched_stmt ELSE else_mark open_stmt"""
    _l1, l2 = IF_PENDING.pop()
    emit_label(l2)


def p_while_start(p):
    """while_start :"""
    l1, l2 = new_label(), new_label()
    emit_label(l1)
    WHILE_PENDING.append((l1, l2))
    LOOP_EXITS.append(l2)                    # entra num contexto de laço


def p_while_head(p):
    """while_head : WHILE '(' while_start bool ')'"""
    require_bool(p[4], p.lineno(5))
    _l1, l2 = WHILE_PENDING[-1]
    emit(f"DSVF {l2}")


def p_stmt_while(p):
    """matched_stmt : while_head matched_stmt
       open_stmt    : while_head open_stmt"""
    l1, l2 = WHILE_PENDING.pop()
    LOOP_EXITS.pop()                         # sai do contexto de laço
    emit(f"DSVS {l1}")
    emit_label(l2)


def p_do_head(p):
    """do_head : DO"""
    l1, l2 = new_label(), new_label()
    emit_label(l1)
    DO_PENDING.append((l1, l2))
    LOOP_EXITS.append(l2)


def p_stmt_do_while(p):
    """simple_stmt : do_head stmt WHILE '(' bool ')' ';'"""
    require_bool(p[5], p.lineno(6))
    l1, l2 = DO_PENDING.pop()
    LOOP_EXITS.pop()
    emit(f"DSVF {l2}")
    emit(f"DSVS {l1}")
    emit_label(l2)


def p_stmt_break(p):
    """simple_stmt : BREAK ';'"""
    if not LOOP_EXITS:
        error(p.lineno(1), "erro semântico: break fora de um laço")
    emit(f"DSVS {LOOP_EXITS[-1]}\t; break")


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
    global _pending_label, _label_count, LEX_FATAL, PROGRAM_DONE
    global TOP, OFFSET, IN_RECORD
    CODE.clear()
    LEX_ERRORS.clear()
    for stack in (IF_PENDING, WHILE_PENDING, DO_PENDING, LOOP_EXITS, SAVED_OFFSETS):
        stack.clear()
    _pending_label, _label_count = None, 0
    LEX_FATAL = PROGRAM_DONE = False
    TOP, OFFSET, IN_RECORD = None, 0, 0


_HERE = os.path.dirname(os.path.abspath(__file__))


def build_lexer():
    lexer = lex.lex()
    lexer.lineno = 1
    return lexer


def build_parser(debug=False):
    return yacc.yacc(debug=debug, write_tables=False, outputdir=_HERE)


def compile_source(text, debug=False):
    """Compila um programa µC e devolve a lista de linhas de código MEPA."""
    global LEX_FATAL
    reset()
    lexer = build_lexer()
    parser = build_parser(debug)
    LEX_FATAL = True
    emit("INPP")
    parser.parse(text, lexer=lexer)
    if IF_PENDING or WHILE_PENDING or DO_PENDING or LOOP_EXITS:
        raise CompileError("erro interno: pilhas de rótulos não vazias")
    emit("PARA")
    CODE.append("FIM")
    return list(CODE)


def dump_tokens(text):
    reset()
    lexer = build_lexer()
    lexer.input(text)
    for tok in lexer:
        print(f"{tok.lineno:3} {tok.type:8} {tok.value!r}")
    return not LEX_ERRORS


def main(argv):
    global TRACE
    args = [a for a in argv if not a.startswith('--')]
    flags = {a for a in argv if a.startswith('--')}
    if flags - {'--tokens', '--debug', '--tipos'} or len(args) != 1:
        warn("uso: python3 lab2_semantica.py [--tipos] [--tokens] [--debug] programa.uc")
        return 2
    try:
        with open(args[0], encoding='utf-8', errors='replace') as f:
            text = f.read()
    except OSError as e:
        warn(f"nao foi possivel ler {args[0]!r}: {e.strerror}")
        return 2

    if '--tokens' in flags:
        return 0 if dump_tokens(text) else 1

    TRACE = '--tipos' in flags
    try:
        code = compile_source(text, debug='--debug' in flags)
    except CompileError as e:
        warn(str(e))
        return 1
    print("\n".join(code))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
