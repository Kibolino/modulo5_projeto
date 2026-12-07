# -*- coding: utf-8 -*-
"""
gerador_programas.py -- programas µC aleatórios, reproduzíveis por semente,
cada um com a saída esperada calculada por um interpretador independente.

Serve ao teste "programa ARBITRÁRIO compilado pela interface" (contrato da
trilha D): em vez de só os programas que a equipe escreveu, o teste compila
centenas de programas que ninguém escreveu à mão.

  gera(semente)          -> Programa(fonte, entrada, saida_esperada)
  gera_com_erro(semente) -> ProgramaErrado(fonte, linha, trecho_da_mensagem)

O interpretador (o "oráculo") segue a semântica que o MEPA dá ao código
gerado: inteiros sem limite; '/' é divisão inteira com piso (DIVI usa //);
comparações e conectivos produzem 0/1 e && e || avaliam os dois lados (CONJ e
DISJ não fazem curto-circuito); char é o código do caractere.

Os programas cobrem: blocos aninhados com sombreamento, int/bool/char,
arranjos de int, if, if-else, while, do-while, break, read e print. Laços
sempre têm um contador protegido (nenhum outro comando o altera), então todo
programa termina.
"""

import random

DIVISORES = (1, 2, 3, 4, 5, 7)
LETRAS = 'abcxyz'


class Programa:
    def __init__(self, fonte, entrada, saida):
        self.fonte, self.entrada, self.saida = fonte, entrada, saida


class ProgramaErrado:
    def __init__(self, fonte, linha, trecho, tipo):
        self.fonte, self.linha, self.trecho, self.tipo = fonte, linha, trecho, tipo


# =============================================================================
# Árvore dos programas gerados (tuplas simples) e o oráculo
# =============================================================================
#
# expressões:  ('num', n) ('chr', c) ('var', nome) ('idx', nome, k)
#              ('bin', op, a, b) ('neg', a) ('bool', True|False)
#              ('rel', op, a, b) ('e', a, b) ('ou', a, b) ('nao', a)
# comandos:    ('atr', nome, e) ('atr_idx', nome, k, e) ('print', e)
#              ('read', nome) ('if', c, s) ('ifelse', c, s1, s2)
#              ('while', cont, n, c, corpo) ('do', cont, n, c, corpo)
#              ('break',) ('bloco', decls, cmds)
# declarações: (tipo, nome, tamanho_ou_None)


class _Break(Exception):
    pass


class Oraculo:
    def __init__(self, entrada):
        self.entrada = list(entrada)
        self.saida = []
        self.escopos = []

    def _acha(self, nome):
        for esc in reversed(self.escopos):
            if nome in esc:
                return esc
        raise KeyError(nome)

    def valor(self, e):
        k = e[0]
        if k == 'num':
            return e[1]
        if k == 'chr':
            return ord(e[1])
        if k == 'bool':
            return 1 if e[1] else 0
        if k == 'var':
            return self._acha(e[1])[e[1]]
        if k == 'idx':
            return self._acha(e[1])[e[1]][e[2]]
        if k == 'neg':
            return -self.valor(e[1])
        if k == 'nao':
            return 1 - self.valor(e[1])
        if k == 'bin':
            a, b = self.valor(e[2]), self.valor(e[3])
            return {'+': a + b, '-': a - b, '*': a * b, '/': a // b if b else None}[e[1]]
        if k == 'rel':
            a, b = self.valor(e[2]), self.valor(e[3])
            return int({'<': a < b, '<=': a <= b, '>': a > b, '>=': a >= b,
                        '==': a == b, '!=': a != b}[e[1]])
        if k == 'e':
            a, b = self.valor(e[1]), self.valor(e[2])
            return int(bool(a and b))
        if k == 'ou':
            a, b = self.valor(e[1]), self.valor(e[2])
            return int(bool(a or b))
        raise ValueError(k)

    def executa(self, c):
        k = c[0]
        if k == 'atr':
            self._acha(c[1])[c[1]] = self.valor(c[2])
        elif k == 'atr_idx':
            self._acha(c[1])[c[1]][c[2]] = self.valor(c[3])
        elif k == 'print':
            self.saida.append(self.valor(c[1]))
        elif k == 'read':
            self._acha(c[1])[c[1]] = self.entrada.pop(0)
        elif k == 'if':
            if self.valor(c[1]):
                self.executa(c[2])
        elif k == 'ifelse':
            self.executa(c[2] if self.valor(c[1]) else c[3])
        elif k == 'while':
            _, cont, n, cond, corpo = c
            try:
                while self.valor(('e', ('rel', '<', ('var', cont), ('num', n)), cond)):
                    self.executa(corpo)
                    self._acha(cont)[cont] += 1
            except _Break:
                pass
        elif k == 'do':
            _, cont, n, cond, corpo = c
            try:
                while True:
                    self.executa(corpo)
                    self._acha(cont)[cont] += 1
                    if not self.valor(('e', ('rel', '<', ('var', cont), ('num', n)), cond)):
                        break
            except _Break:
                pass
        elif k == 'break':
            raise _Break()
        elif k == 'bloco':
            _, decls, cmds = c
            esc = {}
            for tipo, nome, tam in decls:
                esc[nome] = [0] * tam if tam else 0
            self.escopos.append(esc)
            try:
                for x in cmds:
                    self.executa(x)
            finally:
                self.escopos.pop()
        else:
            raise ValueError(k)


# =============================================================================
# Impressão como texto µC (um comando por linha)
# =============================================================================

def texto_expr(e):
    k = e[0]
    if k == 'num':
        return str(e[1])
    if k == 'chr':
        return f"'{e[1]}'"
    if k == 'bool':
        return 'true' if e[1] else 'false'
    if k == 'var':
        return e[1]
    if k == 'idx':
        return f"{e[1]}[{e[2]}]"
    if k == 'neg':
        return f"-{texto_expr(e[1])}" if e[1][0] in ('num', 'var') else f"-({texto_expr(e[1])})"
    if k == 'nao':
        return f"!({texto_expr(e[1])})"
    if k in ('bin', 'rel'):
        return f"({texto_expr(e[2])} {e[1]} {texto_expr(e[3])})"
    if k == 'e':
        return f"({texto_expr(e[1])} && {texto_expr(e[2])})"
    if k == 'ou':
        return f"({texto_expr(e[1])} || {texto_expr(e[2])})"
    raise ValueError(k)


def _guarda(cont, n, cond):
    return f"{cont} < {n} && {texto_expr(cond)}"


def texto_cmd(c, nivel, out):
    ind = '  ' * nivel
    k = c[0]
    if k == 'atr':
        out.append(f"{ind}{c[1]} = {texto_expr(c[2])};")
    elif k == 'atr_idx':
        out.append(f"{ind}{c[1]}[{c[2]}] = {texto_expr(c[3])};")
    elif k == 'print':
        out.append(f"{ind}print({texto_expr(c[1])});")
    elif k == 'read':
        out.append(f"{ind}read({c[1]});")
    elif k == 'break':
        out.append(f"{ind}break;")
    elif k == 'if':
        out.append(f"{ind}if ({texto_expr(c[1])})")
        texto_cmd(c[2], nivel + 1, out)
    elif k == 'ifelse':
        out.append(f"{ind}if ({texto_expr(c[1])})")
        texto_cmd(_casado(c[2]), nivel + 1, out)
        out.append(f"{ind}else")
        texto_cmd(c[3], nivel + 1, out)
    elif k in ('while', 'do'):
        # o corpo é um bloco: suas declarações, seus comandos e, no fim, o
        # incremento do contador (declarado no bloco de fora)
        _, cont, n, cond, corpo = c
        out.append(f"{ind}while ({_guarda(cont, n, cond)}) {{" if k == 'while' else f"{ind}do {{")
        for tipo, nome, tam in corpo[1]:
            out.append(f"{ind}  {tipo}{f'[{tam}]' if tam else ''} {nome};")
        for x in corpo[2]:
            texto_cmd(x, nivel + 1, out)
        out.append(f"{ind}  {cont} = {cont} + 1;")
        out.append(f"{ind}}}" if k == 'while' else f"{ind}}} while ({_guarda(cont, n, cond)});")
    elif k == 'bloco':
        _, decls, cmds = c
        out.append(f"{ind}{{")
        for tipo, nome, tam in decls:
            out.append(f"{ind}  {tipo}{f'[{tam}]' if tam else ''} {nome};")
        for x in cmds:
            texto_cmd(x, nivel + 1, out)
        out.append(f"{ind}}}")
    else:
        raise ValueError(k)


def _aberto(c):
    """O texto do comando termina num "if" sem else?"""
    if c[0] == 'if':
        return True
    if c[0] == 'ifelse':
        return _aberto(c[3])
    return False


def _casado(c):
    """Um "if" sem else no fim do "então" de um if-else casaria com o else
    errado (o else pendente). Envolvê-lo num bloco preserva o significado."""
    return ('bloco', [], [c]) if _aberto(c) else c


# =============================================================================
# O gerador
# =============================================================================

class _Gerador:
    def __init__(self, semente):
        self.r = random.Random(semente)
        self.n_nomes = 0
        self.orcamento = self.r.randint(10, 22)       # comandos no total
        self.entrada = []

    def nome(self, prefixo):
        self.n_nomes += 1
        return f"{prefixo}{self.n_nomes}"

    # --- expressões -------------------------------------------------------------

    def expr_int(self, amb, prof=0):
        r = self.r
        folhas = [('num', r.randint(0, 20))]
        ints = [n for n, t in amb.items() if t[0] in ('int', 'char') and not t[1]]
        arrs = [(n, t[1]) for n, t in amb.items() if t[0] == 'int' and t[1]]
        if ints:
            folhas.append(('var', r.choice(ints)))
        if arrs:
            n, tam = r.choice(arrs)
            folhas.append(('idx', n, r.randrange(tam)))
        if r.random() < 0.15:
            folhas.append(('chr', r.choice(LETRAS)))
        if prof >= 3 or r.random() < 0.45:
            return r.choice(folhas)
        x = r.random()
        if x < 0.12:
            return ('neg', self.expr_int(amb, prof + 1))
        if x < 0.25:
            return ('bin', '/', self.expr_int(amb, prof + 1), ('num', r.choice(DIVISORES)))
        return ('bin', r.choice('+-*'), self.expr_int(amb, prof + 1), self.expr_int(amb, prof + 1))

    def expr_bool(self, amb, prof=0):
        r = self.r
        bools = [n for n, t in amb.items() if t[0] == 'bool']
        x = r.random()
        if prof >= 2 or x < 0.5:
            if bools and r.random() < 0.3:
                return ('var', r.choice(bools))
            if r.random() < 0.1:
                return ('bool', r.random() < 0.5)
            return ('rel', r.choice(['<', '<=', '>', '>=', '==', '!=']),
                    self.expr_int(amb, 1), self.expr_int(amb, 1))
        if x < 0.7:
            return (r.choice(['e', 'ou']), self.expr_bool(amb, prof + 1), self.expr_bool(amb, prof + 1))
        return ('nao', self.expr_bool(amb, prof + 1))

    # --- comandos ---------------------------------------------------------------

    def bloco(self, amb, protegidos, prof, em_laco):
        """Um bloco: declarações, inicialização de todas elas e comandos."""
        r = self.r
        decls, cmds = [], []
        novo = dict(amb)
        for _ in range(r.randint(1 if prof == 0 else 0, 3)):
            tipo = r.choices(['int', 'bool', 'char', 'arr'], [5, 2, 1, 2])[0]
            # às vezes, sombreia um nome de fora
            visiveis = [n for n in amb if n not in protegidos and not amb[n][1] and amb[n][0] == 'int']
            if tipo == 'int' and visiveis and r.random() < 0.25:
                nome = r.choice(visiveis)
            else:
                nome = self.nome({'int': 'v', 'bool': 'b', 'char': 'c', 'arr': 'a'}[tipo])
            if any(d[1] == nome for d in decls):
                continue
            if tipo == 'arr':
                tam = r.randint(2, 4)
                decls.append(('int', nome, tam))
                novo[nome] = ('int', tam)
                for k in range(tam):
                    cmds.append(('atr_idx', nome, k, ('num', r.randint(0, 9))))
            else:
                decls.append((tipo, nome, None))
                novo[nome] = (tipo, None)
                if tipo == 'bool':
                    cmds.append(('atr', nome, ('bool', r.random() < 0.5)))
                elif tipo == 'char':
                    cmds.append(('atr', nome, ('chr', r.choice(LETRAS))))
                else:
                    cmds.append(('atr', nome, ('num', r.randint(0, 9))))
        protegidos = set(protegidos) - {d[1] for d in decls}
        for _ in range(r.randint(1, 4)):
            if self.orcamento <= 0:
                break
            cmds.append(self.comando(novo, protegidos, prof, em_laco))
        return ('bloco', decls, cmds)

    def comando(self, amb, protegidos, prof, em_laco):
        r = self.r
        self.orcamento -= 1
        atribuiveis = [n for n, t in amb.items() if n not in protegidos]
        opcoes = ['print', 'atr', 'atr', 'if', 'ifelse']
        if prof < 3:
            opcoes += ['while', 'do', 'bloco']
        if em_laco:
            opcoes += ['break']
        # read só fora de laços: cada read executa no máximo uma vez, então a
        # entrada gerada sempre basta
        if not em_laco and len(self.entrada) < 6 and \
                [n for n in atribuiveis if amb[n][0] == 'int' and not amb[n][1]]:
            opcoes += ['read']
        k = r.choice(opcoes)
        if k == 'print':
            return ('print', self.expr_int(amb))
        if k == 'atr' and atribuiveis:
            n = r.choice(atribuiveis)
            tipo, tam = amb[n]
            if tam:
                return ('atr_idx', n, r.randrange(tam), self.expr_int(amb))
            if tipo == 'bool':
                return ('atr', n, self.expr_bool(amb))
            if tipo == 'char':
                return ('atr', n, ('chr', r.choice(LETRAS)))
            return ('atr', n, self.expr_int(amb))
        if k == 'read':
            n = r.choice([n for n in atribuiveis if amb[n][0] == 'int' and not amb[n][1]])
            self.entrada.append(r.randint(-20, 99))
            return ('read', n)
        if k == 'break':
            return ('if', self.expr_bool(amb), ('break',))
        if k == 'if':
            return ('if', self.expr_bool(amb), self.simples(amb, protegidos, prof, em_laco))
        if k == 'ifelse':
            return ('ifelse', self.expr_bool(amb), self.simples(amb, protegidos, prof, em_laco),
                    self.simples(amb, protegidos, prof, em_laco))
        if k in ('while', 'do'):
            cont = self.nome('k')
            amb2 = dict(amb)
            amb2[cont] = ('int', None)
            corpo = self.bloco(amb2, set(protegidos) | {cont}, prof + 1, True)
            laco = (k, cont, r.randint(1, 4), self.expr_bool(amb2), corpo)
            # o contador vive num bloco próprio, declarado e zerado antes do laço
            return ('bloco', [('int', cont, None)], [('atr', cont, ('num', 0)), laco])
        if k == 'bloco':
            return self.bloco(amb, protegidos, prof + 1, em_laco)
        return ('print', self.expr_int(amb))

    def simples(self, amb, protegidos, prof, em_laco):
        if self.r.random() < 0.3 and prof < 3:
            return self.bloco(amb, protegidos, prof + 1, em_laco)
        c = self.comando(amb, protegidos, prof + 1, em_laco)
        return c


def _monta(gen):
    arvore = gen.bloco({}, set(), 0, False)
    linhas = [f"// programa aleatório gerado por gerador_programas.py"]
    texto_cmd(arvore, 0, linhas)
    return arvore, linhas


def gera(semente):
    """Um programa válido, a entrada para read() e a saída esperada."""
    gen = _Gerador(semente)
    arvore, linhas = _monta(gen)
    oraculo = Oraculo(gen.entrada)
    oraculo.executa(arvore)
    linhas.insert(1, f"// entrada: {' '.join(map(str, gen.entrada))}")
    return Programa("\n".join(linhas) + "\n", ' '.join(map(str, gen.entrada)),
                    [str(v) for v in oraculo.saida])


# Erros injetados: (tipo, comando inserido, trecho esperado da mensagem). O
# comando ocupa uma linha só, logo depois da abertura do bloco externo e das
# declarações -- a linha esperada do erro é a dele.
ERROS = [
    ('não declarada', 'zz9 = 1;', 'variável não declarada'),
    ('tipos', '{dest} = true;', 'tipos int e bool são incompatíveis'),
    ('sintaxe', '{dest} = 1 + ;', 'erro de sintaxe: token inesperado ;'),
    ('léxico', '{dest} = 1 @ 2;', "caractere ilegal '@'"),
    ('break', 'break;', 'break fora de um laço'),
    ('condição', 'if (1) {dest} = 2;', 'a expressão não tem valor booleano'),
    ('print bool', 'print(1 < 2);', 'a expressão deveria ter valor numérico'),
    ('redeclarada', 'int {dest};', 'variável redeclarada'),
]


def gera_com_erro(semente):
    """Um programa válido com UM erro inserido numa linha conhecida."""
    r = random.Random(semente * 7919 + 13)
    gen = _Gerador(semente)
    arvore, linhas = _monta(gen)
    tipo, cmd, trecho = ERROS[r.randrange(len(ERROS))]
    _, decls, _ = arvore
    ints = [d[1] for d in decls if d[0] == 'int' and d[2] is None]
    if not ints:
        decls.insert(0, ('int', 'w0', None))
        linhas = ["// programa aleatório gerado por gerador_programas.py"]
        texto_cmd(arvore, 0, linhas)
        ints = ['w0']
    dest = r.choice(ints)
    # Linha 1: comentário; linha 2: '{'; depois, uma linha por declaração. O
    # comando inserido vem logo depois das declarações (uma redeclaração
    # ainda conta como declaração; os outros são o 1º comando do bloco).
    pos = 2 + len(decls)
    linhas.insert(pos, '  ' + cmd.format(dest=dest))
    return ProgramaErrado("\n".join(linhas) + "\n", pos + 1, trecho, tipo)


if __name__ == '__main__':
    import sys
    s = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    p = gera(s)
    print(p.fonte)
    print("entrada:", p.entrada, "| saída esperada:", ' '.join(p.saida))
    e = gera_com_erro(s)
    print(e.fonte)
    print("erro esperado na linha", e.linha, ":", e.trecho)
