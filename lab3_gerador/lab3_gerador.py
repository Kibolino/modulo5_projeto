#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lab3_gerador.py -- Laboratório 3 de Compiladores (ECOI2219 - UNIFEI Itabira)
Geração de código (MVP) com PLY e BACKPATCH.

Evolui o compilador do Lab 2 (../lab2_semantica/lab2_semantica.py), que já
verifica tipos e escopos. O que muda é a SÍNTESE:

  - Seção 0: o código passa a ser um buffer de instruções estruturadas
    ({'label', 'op', 'arg', 'comment'}) com o motor de backpatch do roteiro:
    emit_marked, make_list, patch e backpatch (Seção 3.2);
  - Seção 3: cada bloco reserva memória com AMEM e a devolve com DMEM ao
    fechar (block_close); o OFFSET continua global (Seção 2.3);
  - Seção 6: if, if-else, while, do-while e break resolvem os desvios para
    frente por backpatch -- listas de pendências em IFS e WHILES -- em vez
    de alocar rótulos antecipadamente como no Lab 1 (Seções 3.3 e 4);
  - Seção 7: verificador estático da pilha: confere, em todo programa
    gerado, a "regra de ouro" da Seção 2.1 (pilha balanceada em todos os
    caminhos).

O tipo de cada expressão, a tabela de símbolos e as quatro formas de
atribuição vêm do Lab 2 sem mudanças (seções 1, 2, 4 e 5).

Uso:
    python3 lab3_gerador.py fib.uc > mvpOutput.txt
    echo 10 | python3 ../lab1_tds/mepa/mepa_pt.py --progfile mvpOutput.txt --silent
    python3 lab3_gerador.py --pilha programa.uc     # + relatório da pilha (stderr)
    python3 lab3_gerador.py --remendos programa.uc  # + cada pendência e remendo
    python3 lab3_gerador.py --tipos programa.uc     # + rastro da síntese de tipos
    python3 lab3_gerador.py --rotulos programa.uc   # if/if-else com rótulos
                                                    # antecipados (Desafio 5.1)
    python3 lab3_gerador.py --tokens | --debug programa.uc

O código sai no formato do MEPA 5.0 (rótulo e instrução na mesma linha, FIM
no fim), sem passo de conversão. Erros: "linha N: mensagem" no stderr,
nada no stdout, código de saída 1.

Organização:
    0. Emissão estruturada e o motor de backpatch     (roteiro, Seções 1 e 3)
    1. Analisador léxico                              (Labs 1 e 2)
    2. Sistema de tipos                               (Lab 2)
    3. Tabela de símbolos, escopos e memória          (Lab 2 + roteiro, 2.3)
    4. Síntese de tipos nas expressões                (Lab 2)
    5. Verificação de comandos                        (Lab 2)
    6. Controle de fluxo com backpatch                (roteiro, Seções 3.3 e 4)
    7. Verificação estática da pilha                  (roteiro, Seção 2.1)
    8. Driver
"""

import os
import sys

import ply.lex as lex
import ply.yacc as yacc


# =============================================================================
# 0. EMISSÃO ESTRUTURADA E O MOTOR DE BACKPATCH  (roteiro, Seções 1 e 3)
# =============================================================================
#
# Nos Labs 1 e 2, CODE era uma lista de LINHAS prontas. O backpatch precisa
# voltar a uma instrução já emitida e preencher o argumento dela, então CODE
# passa a guardar cada instrução como um dicionário:
#
#     {'label': 'L3' | None, 'op': 'DSVF', 'arg': 'L5' | None, 'comment': ...}
#
# Um desvio cujo destino ainda não existe é emitido com arg=None; o índice
# dele vai para uma lista de pendências (patchlist), e o argumento só é
# preenchido quando o rótulo de destino é posicionado.
#
# O texto só é montado no fim (render), no formato do MEPA 5.0: rótulo e
# instrução na MESMA linha -- "L1: CRVL 0,4" -- e FIM na última linha. Um
# rótulo sozinho na linha faria o MEPA reclamar "Falta código de instrução"
# (Armadilha da Seção 1.3); por isso o rótulo é ADIADO e prefixado à
# próxima instrução emitida (emit_here).

CODE = []               # instruções estruturadas, na ordem de emissão
_pending_label = None   # rótulo à espera da próxima instrução
_label_count = 0
TRACE = False           # --tipos: rastro da síntese de tipos no stderr
TRACE_BP = False        # --remendos: rastro do backpatch no stderr
MODE = 'backpatch'      # 'rotulos': if/if-else à moda do Lab 1 (Desafio 5.1)
JUMPS = ('DSVS', 'DSVF')


class CompileError(Exception):
    """Erro de compilação já formatado ("linha N: mensagem")."""


def _append(op, arg, comment=None):
    """Põe uma instrução no fim de CODE e devolve o índice dela (base 0)."""
    global _pending_label
    CODE.append({'label': _pending_label, 'op': op, 'arg': arg,
                 'comment': comment})
    _pending_label = None
    return len(CODE) - 1


def emit(text):
    """Emite uma instrução escrita como no MEPA: "CRVL 0,4\\t; k".

    Separa operação, argumento e comentário e guarda o dicionário em CODE;
    devolve o índice da instrução. (Mantém a forma de chamada dos Labs 1 e 2,
    usada por todas as regras de expressão e de atribuição.)
    """
    text, _, comment = text.partition('\t; ')
    op, _, arg = text.partition(' ')
    return _append(op, arg or None, comment or None)


def new_label():
    """Rótulo novo e único: 'L1', 'L2', ... (só o nome)."""
    global _label_count
    _label_count += 1
    return f"L{_label_count}"


def emit_here(label):
    """Posiciona `label` na próxima instrução emitida (mesma linha).

    Dois rótulos no mesmo ponto: o primeiro fica num NADA, porque o MEPA
    aceita um rótulo por linha. No fim do programa o PARA absorve o que
    estiver pendente.
    """
    global _pending_label
    if _pending_label is not None:
        emit("NADA")
    _pending_label = label
    if TRACE_BP:
        warn(f"  [remendo] rótulo {label} posicionado na instrução {len(CODE)}")


# --- O motor de backpatch (Seção 3.2) ----------------------------------------
#
#     situação                         o que fazer
#     desvio para rótulo DESCONHECIDO  emit_marked e guardar o índice numa lista
#     rótulo DEFINIDO                  backpatch em todos os índices pendentes

def emit_marked(op, comment=None):
    """Emite um desvio com destino PENDENTE (arg=None); devolve o seu índice.

    O índice é len(CODE) - 1, e não len(CODE): depois do append, a
    instrução recém-emitida é a ÚLTIMA da lista, e os índices em Python
    começam em 0. len(CODE) apontaria para a instrução SEGUINTE, que ainda
    nem existe (Desafio 5.3, item 1). _append já devolve len(CODE) - 1.
    """
    idx = _append(op, None, comment)
    if TRACE_BP:
        warn(f"  [remendo] instrução {idx}: {op} ___   (pendente)")
    return idx


def make_list(idx):
    """Lista de pendências com um só índice."""
    return [idx]


def merge(*lists):
    """Junta listas de pendências (todas irão para o mesmo rótulo)."""
    return [idx for lst in lists for idx in lst]


def patch(idx, label):
    """Remenda o desvio na posição idx com o rótulo de destino.

    Duas proteções (Desafio 5.3, item 2), porque um remendo errado é
    SILENCIOSO -- o programa compila e só a execução revela o problema:
      - só desvios (DSVS/DSVF) podem ser remendados: um índice errado
        apontaria para outra instrução e sobrescreveria o argumento dela
        (um "CRCT 7" viraria "CRCT L5");
      - um desvio já remendado com OUTRO rótulo não é sobrescrito.
    """
    if not 0 <= idx < len(CODE):
        raise CompileError(f"erro interno: backpatch no índice {idx}, fora do "
                           f"código (0..{len(CODE) - 1})")
    instr = CODE[idx]
    if instr['op'] not in JUMPS:
        raise CompileError(f"erro interno: backpatch na instrução {idx} "
                           f"({instr['op']} {instr['arg']}), que não é desvio")
    if instr['arg'] is not None and instr['arg'] != label:
        raise CompileError(f"erro interno: instrução {idx} já remendada com "
                           f"{instr['arg']}; recusando sobrescrever com {label}")
    instr['arg'] = label
    if TRACE_BP:
        warn(f"  [remendo] instrução {idx}: {instr['op']} {label}   (remendada)")


def backpatch(lst, label):
    """Remenda todas as referências pendentes de uma lista."""
    for idx in lst:
        patch(idx, label)


def render(code=None, strict=True):
    """Texto final no formato do MEPA 5.0.

    strict: um desvio que ficou sem destino é erro interno -- todo
    emit_marked tem de ter recebido o seu backpatch.
    """
    lines = []
    for i, ins in enumerate(CODE if code is None else code):
        arg = ins['arg']
        if arg is None and ins['op'] in JUMPS:
            if strict:
                raise CompileError(f"erro interno: desvio {ins['op']} sem destino "
                                   f"na instrução {i} (faltou backpatch)")
            arg = 'None'
        text = ins['op'] + (f" {arg}" if arg is not None else '')
        if ins['comment']:
            text += f"\t; {ins['comment']}"
        prefix = f"{ins['label']}: " if ins['label'] else "    "
        lines.append(prefix + text)
    lines.append("FIM")
    return lines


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
# 3. TABELA DE SÍMBOLOS, ESCOPOS E MEMÓRIA  (Lab 2; roteiro do Lab 3, Seção 2.3)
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

# --- Memória dos blocos (roteiro, Seção 2.3) ----------------------------------
#
# Cada bloco reserva memória com AMEM (uma por variável declarada) e a
# devolve com DMEM ao fechar (block_close). Com AMEM e DMEM sempre em pares,
# dentro do mesmo bloco, a altura da pilha num ponto do programa não depende
# do caminho de execução: um if que pula o bloco pula os dois; um laço
# executa os dois a cada volta. Por isso a altura pode ser acompanhada
# ESTATICAMENTE, durante a compilação: é HEIGHT.
#
# O OFFSET, porém, continua global (Armadilha da Seção 2.3): um bloco irmão
# não reaproveita os endereços de um bloco que já fechou. Isso cria uma
# folga: depois de { int b; } fechar, HEIGHT volta atrás mas OFFSET não, e a
# próxima variável receberia um endereço ACIMA do topo da pilha -- onde a
# avaliação de qualquer expressão a sobrescreveria. (É o defeito que o
# compilador de referência tem com vários blocos irmãos; ver
# exemplos/blocos_irmaos.uc.) A correção: ao abrir um bloco, se OFFSET >
# HEIGHT, um "AMEM folga" alinha a pilha com o OFFSET antes das declarações.
# Assim toda variável fica exatamente em [HEIGHT, HEIGHT + largura).

HEIGHT = 0    # células alocadas por AMEM e ainda não devolvidas (estático)
BLOCKS = []   # um contexto por bloco aberto: {'env', 'prev_top', 'pad'}


def alloc(n, comment):
    global HEIGHT
    emit(f"AMEM {n}\t; {comment}")
    HEIGHT += n


def dealloc(n, comment):
    global HEIGHT
    emit(f"DMEM {n}\t; {comment}")
    HEIGHT -= n


def lookup(name, lineno):
    """Símbolo visível com esse nome, ou erro claro (nunca KeyError)."""
    id_ = TOP.get(name)
    if id_ is None:
        error(lineno, "variável não declarada")
    return id_


PROGRAM_DONE = False

# Símbolo inicial explícito. Sem esta linha o PLY usa a regra de MENOR
# número de linha -- aqui, por acaso, p_program. Uma regra trazida de outro
# arquivo (como a da IA em ../lab2_semantica/desafios/auditoria_expr_plus.py) viraria o
# símbolo inicial, e todo programa daria erro de sintaxe já no '{'.
start = 'program'


def p_program(p):
    """program : block"""
    global PROGRAM_DONE
    PROGRAM_DONE = True


def p_block(p):
    """block : block_open decls stmts block_close"""


def p_block_open(p):
    """block_open : '{'"""
    # Reduz logo depois do '{', antes das declarações: cria o ambiente novo
    # (lista ligada de Env, Lab 2) e alinha a pilha com o OFFSET global.
    global TOP
    pad = max(0, OFFSET - HEIGHT)            # nunca negativa (OFFSET >= HEIGHT)
    if pad > 0:
        alloc(pad, f"folga: alinha a pilha com o offset {OFFSET}")
    env = Env(TOP)
    BLOCKS.append({'env': env, 'prev_top': TOP, 'pad': pad})
    TOP = env


def p_block_close(p):
    """block_close : '}'"""
    # Fim do bloco (Seção 2.3): devolve TUDO o que o bloco reservou -- as
    # variáveis dele (env.usage) e a folga, se houve -- e restaura o
    # ambiente de fora. OFFSET não volta atrás.
    global TOP
    ctx = BLOCKS.pop()
    n = ctx['pad'] + ctx['env'].usage
    if n > 0:
        dealloc(n, "fim do bloco")
    TOP = ctx['prev_top']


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
        # Variável: reserva memória exatamente no endereço dela. (Campo de
        # registro: não -- a memória vem da variável do tipo registro.)
        if OFFSET != HEIGHT:
            raise CompileError(f"erro interno: offset {OFFSET} != altura {HEIGHT}")
        alloc(type_.width, f"{name} address: {OFFSET}")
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
# 6. CONTROLE DE FLUXO COM BACKPATCH  (roteiro, Seções 3.3 e 4)
# =============================================================================
#
# O problema (Seção 3.1): ao traduzir "if (B) S", o DSVF sai logo depois de
# B, mas o rótulo para onde ele salta só existe depois de S. O Lab 1 resolvia
# isso ALOCANDO o rótulo antes (new_label no if_head) e posicionando-o
# depois. Aqui o desvio é emitido SEM destino (emit_marked), o índice dele
# vai para uma lista de pendências, e o destino é preenchido (backpatch)
# quando o rótulo finalmente é criado e posicionado. O rótulo só nasce
# quando a posição dele já é conhecida.
#
# As listas viajam em duas pilhas -- o mesmo papel de atributo herdado das
# pilhas do Lab 1, mas agora carregando ÍNDICES de instruções pendentes:
#
#   IFS     um contexto por if aberto:  {'falses': [...], 'exits': [...]}
#             falses: os DSVF da condição      -> início do else / fim do if
#             exits:  o DSVS do fim do "então" -> fim do if-else
#   WHILES  um contexto por laço aberto: {'begin': rótulo, 'exits': [...],
#                                         'height': HEIGHT na entrada}
#             begin:  rótulo do início (já conhecido: desvio para TRÁS)
#             exits:  o DSVF da condição e TODOS os break -> saída do laço
#
# Por que o DSVF precisa de backpatch e o DSVS de volta ao início do laço
# não (Sua vez, Seção 3.3)? Quando o DSVF é emitido, o corpo ainda não foi
# traduzido -- o destino não existe; quando o DSVS de volta é emitido, o
# rótulo do início já foi posicionado -- o destino é conhecido.
#
# O while, com o momento de cada emissão e de cada remendo:
#
#     while_start  ->  L1: ...                begin = L1 (posicionado já)
#                      <código de B>
#     while_head   ->      DSVF ___           emit_marked; exits = [i]
#                      <código de S>          (cada break: DSVS ___, exits += [j])
#     fim do while ->      DSVS L1            para trás: destino conhecido
#                      L2: ...                L2 criado agora;
#                                             backpatch(exits, L2) remenda
#                                             o DSVF e os break de uma vez
#
# O else pendente continua resolvido pela gramática (matched_stmt /
# open_stmt, Lab 1): if_else_head só aceita um matched_stmt antes do ELSE.
#
# Desafio 5.1: com --rotulos, if e if-else usam a técnica do Lab 1 (rótulos
# alocados antecipadamente), no mesmo arquivo, para comparar as duas.

IFS = []
WHILES = []


def require_bool(type_, lineno):
    if type_ is not Bool:
        error(lineno, "erro semântico: a expressão não tem valor booleano.")


def p_stmt(p):
    """stmt : matched_stmt
            | open_stmt"""


def p_matched_simple(p):
    """matched_stmt : simple_stmt"""


# --- 4.1 if sem else ----------------------------------------------------------

def p_if_head(p):
    """if_head : IF '(' bool ')'"""
    require_bool(p[3], p.lineno(4))          # if (a) com a int: rejeitado
    if MODE == 'rotulos':
        l1, l2 = new_label(), new_label()    # Lab 1: os rótulos nascem antes
        emit(f"DSVF {l1}")
        IFS.append({'l1': l1, 'l2': l2})
    else:
        idx = emit_marked("DSVF")            # destino ainda não existe
        IFS.append({'falses': make_list(idx), 'exits': []})


def p_stmt_if(p):
    """open_stmt : if_head stmt"""
    ctx = IFS.pop()
    if MODE == 'rotulos':
        emit_here(ctx['l1'])
    else:
        l1 = new_label()                     # agora a posição existe
        emit_here(l1)
        backpatch(ctx['falses'], l1)         # remenda o DSVF da condição


# --- 4.2 if-else --------------------------------------------------------------
#
#         <código de B>
#         DSVF ___       if_head:      falses = [i]
#         <código de S1>
#         DSVS ___       if_else_head: exits = [j]       (1º: o salto do "então")
#     L1: <código de S2> if_else_head: L1 criado; backpatch(falses, L1)
#     L2: ...            fim:          L2 criado; backpatch(exits, L2)
#
# A ORDEM no if_else_head importa. O roteiro (Seção 4.2) faz emit_here(L1)
# ANTES de emit_marked("DSVS"): como o rótulo é prefixado à PRÓXIMA instrução
# emitida, L1 cairia no próprio DSVS -- o DSVF da condição saltaria para o
# DSVS, que salta para o fim, e o else NUNCA executaria. Aqui o DSVS vem
# primeiro. (Demonstração em desafios/armadilhas.py.)

def p_if_else_head(p):
    """if_else_head : if_head matched_stmt ELSE"""
    ctx = IFS[-1]
    if MODE == 'rotulos':
        emit(f"DSVS {ctx['l2']}")
        emit_here(ctx['l1'])
    else:
        idx = emit_marked("DSVS")            # pendência: pular o else
        ctx['exits'] = make_list(idx)
        l1 = new_label()
        emit_here(l1)                        # aqui começa o else
        backpatch(ctx['falses'], l1)         # remenda o DSVF da condição


def p_stmt_if_else(p):
    """matched_stmt : if_else_head matched_stmt
       open_stmt    : if_else_head open_stmt"""
    ctx = IFS.pop()
    if MODE == 'rotulos':
        emit_here(ctx['l2'])
    else:
        l2 = new_label()
        emit_here(l2)
        backpatch(ctx['exits'], l2)          # remenda o DSVS do fim do então


# --- 3.3 while ----------------------------------------------------------------

def p_while_start(p):
    """while_start :"""
    begin = new_label()
    emit_here(begin)                         # o rótulo de início JÁ existe
    WHILES.append({'begin': begin, 'exits': [], 'height': HEIGHT})


def p_while_head(p):
    """while_head : WHILE '(' while_start bool ')'"""
    require_bool(p[4], p.lineno(5))
    idx = emit_marked("DSVF")                # desvio pendente: saída do laço
    WHILES[-1]['exits'] += make_list(idx)


def p_stmt_while(p):
    """matched_stmt : while_head matched_stmt
       open_stmt    : while_head open_stmt"""
    w = WHILES.pop()
    emit(f"DSVS {w['begin']}")               # volta ao teste: destino conhecido
    l2 = new_label()
    emit_here(l2)
    backpatch(w['exits'], l2)                # remenda o DSVF e todos os break


# --- 4.3 do-while: o caso mais simples ----------------------------------------
#
# O corpo vem primeiro; quando o DSVF da condição é emitido, o rótulo de
# saída pode ser criado na hora -- ele será posicionado logo abaixo. Nenhum
# backpatch, exceto para os break do corpo.

def p_do_start(p):
    """do_start : DO"""
    begin = new_label()
    emit_here(begin)
    WHILES.append({'begin': begin, 'exits': [], 'height': HEIGHT})


def p_stmt_do(p):
    """simple_stmt : do_start stmt WHILE '(' bool ')' ';'"""
    require_bool(p[5], p.lineno(6))
    w = WHILES.pop()
    l2 = new_label()
    emit(f"DSVF {l2}")                       # l2 JÁ tem nome: vem logo abaixo
    emit(f"DSVS {w['begin']}")               # condição verdadeira: repete
    emit_here(l2)
    if w['exits']:
        backpatch(w['exits'], l2)            # só para break dentro do corpo


# --- 4.4 break: a razão da lista ----------------------------------------------
#
# Um laço pode ter vários break: cada um acrescenta uma pendência à MESMA
# lista exits, e o backpatch do fim do laço remenda todos de uma vez
# (exemplos/dois_breaks.uc). Um rótulo de saída único por laço bastaria se
# houvesse um break só.
#
# O break sai do laço e, junto, dos blocos abertos dentro dele -- pulando os
# DMEM desses blocos. Antes do DSVS, um DMEM devolve o que eles reservaram
# (HEIGHT agora menos HEIGHT na entrada do laço). Sem isso, cada break
# deixaria memória presa na pilha; num laço externo, ela se acumularia a cada
# volta. O verificador da seção 7 confere que a altura na saída do laço é a
# mesma pelos dois caminhos (condição falsa e break).

def p_stmt_break(p):
    """simple_stmt : BREAK ';'"""
    if not WHILES:
        error(p.lineno(1), "erro semântico: break fora de um laço")
    w = WHILES[-1]
    unwind = HEIGHT - w['height']
    if unwind > 0:
        emit(f"DMEM {unwind}\t; break: devolve os blocos do laço")
    idx = emit_marked("DSVS", "break")
    w['exits'].append(idx)


# =============================================================================
# 7. VERIFICAÇÃO ESTÁTICA DA PILHA  (roteiro, Seção 2.1: a regra de ouro)
# =============================================================================
#
# "Cada subexpressão deixa exatamente um valor na pilha; se o gerador violar
# essa regra, o programa executa e produz lixo." Em vez de confiar nisso,
# todo programa gerado é verificado: a partir do efeito de cada instrução
# na pilha, calcula-se a altura na entrada de cada instrução, seguindo os
# desvios. A pilha está balanceada se
#   - todo rótulo é alcançado com a MESMA altura por todos os caminhos
#     (por exemplo, a saída de um laço pela condição e pelo break);
#   - a altura nunca fica negativa;
#   - o PARA é alcançado com a pilha vazia (todo AMEM teve seu DMEM).
# É o que a JVM faz ao carregar uma classe (o bytecode verifier).

STACK_EFFECT = {
    'CRCT': 1, 'CRVL': 1, 'CREN': 1, 'LEIT': 1,
    'ARMZ': -1, 'IMPR': -1, 'DSVF': -1, 'INDX': -1,
    'SOMA': -1, 'SUBT': -1, 'MULT': -1, 'DIVI': -1, 'CONJ': -1, 'DISJ': -1,
    'CMME': -1, 'CMMA': -1, 'CMIG': -1, 'CMDG': -1, 'CMEG': -1, 'CMAG': -1,
    'INVR': 0, 'NEGA': 0, 'CONT': 0, 'NADA': 0, 'CONV': 0, 'DSVS': 0,
    'PARA': 0, 'INPP': 0,
}


def stack_effect(op, arg):
    if op == 'AMEM':
        return int(arg)
    if op == 'DMEM':
        return -int(arg)
    if op == 'CRVM':                         # troca o endereço por k valores
        return int(arg) - 1
    if op == 'ARVM':                         # consome o endereço e os k valores
        return -(int(arg) + 1)
    return STACK_EFFECT[op]


def stack_check(code):
    """Verifica o balanceamento; devolve (altura máxima, altura em cada rótulo)."""
    labels = {ins['label']: i for i, ins in enumerate(code) if ins['label']}
    depth = [None] * len(code)
    work = [(0, 0)]
    highest = 0
    while work:
        i, d = work.pop()
        if i >= len(code):
            raise CompileError("erro interno: o código termina sem PARA")
        if depth[i] is not None:
            if depth[i] != d:
                where = code[i]['label'] or f"instrução {i}"
                raise CompileError(f"erro interno: pilha desbalanceada em {where}: "
                                   f"alcançado com altura {depth[i]} e {d}")
            continue
        depth[i] = d
        op, arg = code[i]['op'], code[i]['arg']
        after = 0 if op == 'INPP' else d + stack_effect(op, arg)
        if after < 0:
            raise CompileError(f"erro interno: pilha negativa na instrução {i} ({op})")
        highest = max(highest, after)
        if op == 'PARA':
            if d != 0:
                raise CompileError(f"erro interno: PARA com {d} posições ainda na pilha")
        elif op == 'DSVS':
            work.append((labels[arg], after))
        elif op == 'DSVF':
            work.append((labels[arg], after))
            work.append((i + 1, after))
        else:
            work.append((i + 1, after))
    at_labels = {lbl: depth[i] for lbl, i in labels.items()}
    return highest, at_labels


# =============================================================================
# 8. DRIVER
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
    global TOP, OFFSET, IN_RECORD, HEIGHT
    CODE.clear()
    LEX_ERRORS.clear()
    for stack in (IFS, WHILES, BLOCKS, SAVED_OFFSETS):
        stack.clear()
    _pending_label, _label_count = None, 0
    LEX_FATAL = PROGRAM_DONE = False
    TOP, OFFSET, IN_RECORD, HEIGHT = None, 0, 0, 0


_HERE = os.path.dirname(os.path.abspath(__file__))
STACK_REPORT = None     # (altura máxima, alturas nos rótulos) do último programa


def build_lexer():
    lexer = lex.lex()
    lexer.lineno = 1
    return lexer


def build_parser(debug=False):
    return yacc.yacc(debug=debug, write_tables=False, outputdir=_HERE)


def compile_source(text, debug=False, mode='backpatch', parser=None):
    """Compila um programa µC e devolve a lista de linhas de código MEPA."""
    global LEX_FATAL, MODE, STACK_REPORT
    reset()
    MODE = mode
    lexer = build_lexer()
    parser = parser or build_parser(debug)
    LEX_FATAL = True
    emit("INPP")
    parser.parse(text, lexer=lexer)
    if IFS or WHILES or BLOCKS:
        raise CompileError("erro interno: pilhas de controle não vazias")
    emit("PARA")
    lines = render()                         # todo desvio tem destino?
    STACK_REPORT = stack_check(CODE)         # a pilha está balanceada?
    return lines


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
    known = {'--tokens', '--debug', '--tipos', '--pilha', '--rotulos', '--remendos'}
    if flags - known or len(args) != 1:
        warn("uso: python3 lab3_gerador.py [--pilha] [--remendos] [--tipos] "
             "[--rotulos] [--tokens] [--debug] programa.uc")
        return 2
    try:
        with open(args[0], encoding='utf-8', errors='replace') as f:
            text = f.read()
    except OSError as e:
        warn(f"nao foi possivel ler {args[0]!r}: {e.strerror}")
        return 2

    if '--tokens' in flags:
        return 0 if dump_tokens(text) else 1

    global TRACE_BP
    TRACE = '--tipos' in flags
    TRACE_BP = '--remendos' in flags
    mode = 'rotulos' if '--rotulos' in flags else 'backpatch'
    try:
        code = compile_source(text, debug='--debug' in flags, mode=mode)
    except CompileError as e:
        warn(str(e))
        return 1
    print("\n".join(code))
    if '--pilha' in flags:
        highest, at_labels = STACK_REPORT
        marks = ", ".join(f"{lbl}={d}" for lbl, d in sorted(
            at_labels.items(), key=lambda kv: int(kv[0][1:])))
        warn(f"pilha balanceada: altura máxima {highest}; altura nos rótulos: "
             f"{marks or '(nenhum)'}")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
