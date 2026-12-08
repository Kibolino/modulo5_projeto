# -*- coding: utf-8 -*-
"""
observador.py -- compila um programa µC com o compilador do Lab 3 e coleta os
artefatos de cada fase, SEM alterar lab3_gerador.py.

Como funciona (ver ARQUITETURA.md):
  1. Passe léxico não fatal: o lexer do próprio compilador (build_lexer) lê
     o texto inteiro; os erros léxicos são anotados com a posição exata, sem
     interromper, para que a lista de tokens fique completa.
  2. Compilação de verdade: lab3_gerador.compile_source(texto, parser=PARSER),
     o mesmo caminho do CLI. A diferença é o PARSER: ele é montado pelo PLY a
     partir das MESMAS regras (mesmos docstrings, mesma ordem, mesmo símbolo
     inicial), mas cada função p_* vem embrulhada. O embrulho chama a ação
     original e, em volta dela, anota o nó da árvore, a redução, o trecho de
     código emitido e o tipo sintetizado.
  3. Durante a compilação, algumas funções do módulo são trocadas por versões
     que anotam e chamam a original (synth, lookup, emit_marked, emit_here,
     backpatch, patch, lex_error, build_lexer). Ao fim, as originais voltam.

O compilador guarda estado em variáveis de módulo; por isso tudo acontece
sob TRAVA (uma compilação por vez).

Formato do resultado de compilar(texto) -- um dicionário que vira JSON:
  ok              True se compilou
  tokens          [{i, tipo, lex, valor, linha, col, ini, fim}]
  erros_lexicos   todos os erros léxicos do texto: [{msg, linha, ini, fim}]
  nos             a árvore, achatada: nós internos {id, nt, f (ids dos filhos),
                  k (nº da redução), l0, l1 (linhas), p0, p1 (posições no
                  texto), c0, cp, c1 (código: subárvore [c0,c1), ação própria
                  [cp,c1)), t (tipo sintetizado), e (True se o erro ocorreu
                  na ação deste nó)} e folhas {id, tok (índice em tokens)}
  raiz            id do nó 'program' (None se não compilou)
  floresta        em erro: ids das raízes parciais (a pilha do parser)
  escopos         [{id, tipo: bloco|registro, pai, l0, l1, p0, p1, no, folga, uso}]
  simbolos        [{id, nome, tipo, largura, desl, escopo, linha, ini, fim,
                    categoria: variável|campo, amem (índice do seu AMEM),
                    sombra (símbolo de fora que ele esconde), registro (escopo
                    dos campos, se o tipo for registro), dims/base (arranjos)}]
  usos            [{simbolo, nome, linha, ini, fim, no}]
  tipos           [{linha, regra, resultado, operandos, no}]
  remendos        eventos do backpatch, em ordem: pendente | rotulo |
                  backpatch | remendo, cada um com k (redução) e no
  codigo          [{i, texto, rotulo, op, arg, coment, no, linha, k, altura,
                    destino, pendente_k, remendo_k}] -- vazio se houve erro
  codigo_texto    exatamente o que o CLI imprime (stdout) -- '' se houve erro
  codigo_parcial  em erro: as instruções emitidas até o erro
  alocacoes       {índice do AMEM: id do símbolo | 'folga'}
  pilha           {maxima, rotulos} -- o verificador estático do compilador
  erro            None ou {msg, linha, fase, ini, fim, regra, esperados}
  estatisticas    {tokens, reducoes, nos, instrucoes, ms}
"""

import threading
import time
import traceback
import types

import caminhos  # noqa: F401  (PLY embutido e Lab 3 no sys.path)
import ply.yacc as yacc
import lab3_gerador as L

TRAVA = threading.RLock()
MAX_FONTE = 200_000          # caracteres; a interface recusa textos maiores

FASE_LEXICA, FASE_SINTATICA, FASE_SEMANTICA, FASE_INTERNA = (
    'léxica', 'sintática', 'semântica', 'interna')

_COLETA = None               # a coleta da compilação em andamento (sob TRAVA)


# =============================================================================
# O parser instrumentado
# =============================================================================

def _embrulha(nome, acao_original):
    """A mesma ação semântica, com a anotação da árvore em volta."""
    def acao(p):
        if _COLETA is None:                      # fora de uma observação
            return acao_original(p)
        return _COLETA.reduz(nome, acao_original, p)
    acao.__doc__ = acao_original.__doc__         # a gramática (o PLY lê o docstring)
    acao.__name__ = acao_original.__name__
    # O PLY ordena as regras pela linha da função; sem isto, a ordem das
    # regras mudaria e, com ela, o símbolo inicial e a resolução de empates.
    acao.co_firstlineno = acao_original.__code__.co_firstlineno
    return acao


def _erro_sintatico(tok):
    if _COLETA is not None:
        _COLETA.antes_do_erro_sintatico(tok)
    return L.p_error(tok)                        # a original: levanta CompileError


def _monta_parser():
    nomes = {k: getattr(L, k) for k in dir(L)}
    for k, v in list(nomes.items()):
        if k.startswith('p_') and k != 'p_error' and isinstance(v, types.FunctionType):
            nomes[k] = _embrulha(k, v)
    nomes['p_error'] = _erro_sintatico
    return yacc.yacc(module=types.SimpleNamespace(**nomes), debug=False,
                     write_tables=False, errorlog=yacc.NullLogger())


PARSER = _monta_parser()


# =============================================================================
# A coleta de UMA compilação
# =============================================================================

def _coluna(texto, pos):
    return pos - (texto.rfind('\n', 0, pos) + 1) + 1


def _valor(tok):
    """Valor do token para exibição (JSON não tem inf/nan; floats viram texto)."""
    v = tok.value
    if isinstance(v, float):
        return repr(v)
    if tok.type == 'CHARLIT':
        return v                                  # o código do caractere (ord)
    return v


def _tipo_de(valor):
    """O tipo sintetizado que uma regra deixou em p[0], se houver."""
    if isinstance(valor, L.Type):
        return str(valor)
    if isinstance(valor, L.Loc):
        return str(valor.type)
    if isinstance(valor, tuple) and valor:
        primeiro = valor[0]
        if isinstance(primeiro, L.Loc):            # assign_lhs: (loc, linha)
            return str(primeiro.type)
        if isinstance(primeiro, L.Id) and len(valor) > 1 and isinstance(valor[1], L.Type):
            return str(valor[1])                   # array_base: (símbolo, arranjo)
    return None


class _Coleta:

    def __init__(self, texto, tokens):
        self.texto = texto
        self.tokens = tokens
        self.tok_por_pos = {t['ini']: t['i'] for t in tokens}
        self.nos = []
        self.k = 0                                # nº de reduções feitas
        self.k_atual = None                       # redução em andamento
        self.atual = None                         # nó cuja ação está executando
        self.no_erro = None
        self.escopos, self.pilha_escopos = [], []
        self.simbolos, self.sym_por_obj, self.escopo_de_registro = [], {}, {}
        self.usos, self.tipos, self.remendos = [], [], []
        self.alocacoes = {}
        self.fase = None
        self.local_erro = None                    # (ini, fim) do trecho culpado
        self.esperados = None
        self.lexer = None

    # --- folhas e nós ----------------------------------------------------------

    def _folha(self, sym):
        idx = self.tok_por_pos.get(getattr(sym, 'lexpos', None))
        no = {'id': len(self.nos), 'tok': idx}
        if idx is None:                           # não deveria acontecer
            no['tipo'] = sym.type
        self.nos.append(no)
        return no['id']

    def _filho(self, sym):
        nid = getattr(sym, 'no_obs', None)
        if nid is not None:
            return nid
        return self._folha(sym)

    def _span(self, ids):
        """(l0, l1, p0, p1) de uma sequência de nós (folhas ou internos)."""
        l0 = l1 = p0 = p1 = None
        for nid in ids:
            no = self.nos[nid]
            if 'tok' in no:
                if no['tok'] is None:
                    continue
                t = self.tokens[no['tok']]
                a, b, la, lb = t['ini'], t['fim'], t['linha'], t['linha']
            elif no.get('p0') is not None:
                a, b, la, lb = no['p0'], no['p1'], no['l0'], no['l1']
            else:
                continue
            if p0 is None:
                p0, l0 = a, la
            p1, l1 = b, lb
        return l0, l1, p0, p1

    # --- a redução ---------------------------------------------------------------

    def reduz(self, nome, acao_original, p):
        sl = p.slice
        filhos = [self._filho(s) for s in sl[1:]]
        cp = len(L.CODE)
        c0 = next((self.nos[f]['c0'] for f in filhos if 'c0' in self.nos[f]), cp)
        l0, l1, p0, p1 = self._span(filhos)
        no = {'id': len(self.nos), 'nt': sl[0].type, 'f': filhos, 'k': self.k,
              'l0': l0, 'l1': l1, 'p0': p0, 'p1': p1, 'c0': c0, 'cp': cp, 'c1': cp}
        self.nos.append(no)
        self.atual, self.k_atual = no, self.k
        self.k += 1
        antes = self._antes(nome, sl)
        try:
            acao_original(p)
        except BaseException:
            no['e'] = True
            no['c1'] = len(L.CODE)
            self.no_erro = no['id']
            raise
        finally:
            self.atual, self.k_atual = None, None
        no['c1'] = len(L.CODE)
        t = _tipo_de(sl[0].value)
        if t is not None:
            no['t'] = t
        self._depois(nome, sl, no, antes)
        sl[0].no_obs = no['id']                   # o pai encontra este nó em p.slice

    # --- escopos e símbolos (antes/depois da ação original) -----------------------

    def _antes(self, nome, sl):
        if nome == 'p_block_close' and L.BLOCKS:
            ctx = L.BLOCKS[-1]
            return {'folga': ctx['pad'], 'uso': ctx['env'].usage}
        return None

    def _depois(self, nome, sl, no, antes):
        if nome in ('p_block_open', 'p_record_head'):
            tok = sl[-1]                          # o '{'
            esc = {'id': len(self.escopos),
                   'tipo': 'bloco' if nome == 'p_block_open' else 'registro',
                   'pai': self.pilha_escopos[-1] if self.pilha_escopos else None,
                   'l0': tok.lineno, 'p0': tok.lexpos, 'l1': None, 'p1': None,
                   'no': no['id'], 'folga': 0, 'uso': 0}
            self.escopos.append(esc)
            self.pilha_escopos.append(esc['id'])
            if nome == 'p_block_open' and no['c1'] > no['cp']:
                self.alocacoes[no['cp']] = 'folga'
        elif nome in ('p_block_close', 'p_type_record'):
            if self.pilha_escopos:
                esc = self.escopos[self.pilha_escopos.pop()]
                tok = sl[-1]                      # o '}'
                esc['l1'], esc['p1'] = tok.lineno, tok.lexpos + 1
                if antes:
                    esc['folga'], esc['uso'] = antes['folga'], antes['uso']
                if nome == 'p_type_record':
                    esc['uso'] = sl[0].value.width
                    self.escopo_de_registro[id(sl[0].value)] = esc['id']
        elif nome == 'p_decl':
            self._declara(sl, no)

    def _registro_de(self, tipo):
        while isinstance(tipo, (L.Array, L.Pointer)):
            tipo = tipo.of
        return self.escopo_de_registro.get(id(tipo)) if isinstance(tipo, L.Record) else None

    def _declara(self, sl, no):
        nome = sl[2].value
        id_ = L.TOP.table.get(nome)
        if id_ is None:
            return
        campo = bool(L.IN_RECORD)
        sombra = None
        if not campo and L.TOP.prev is not None:
            fora = L.TOP.prev.get(nome)
            if fora is not None:
                sombra = self.sym_por_obj.get(id(fora))
        s = {'id': len(self.simbolos), 'nome': nome, 'tipo': str(id_.type),
             'largura': id_.type.width, 'desl': id_.offset,
             'escopo': self.pilha_escopos[-1] if self.pilha_escopos else None,
             'linha': sl[2].lineno, 'ini': sl[2].lexpos, 'fim': sl[2].lexpos + len(nome),
             'categoria': 'campo' if campo else 'variável',
             'amem': None if campo or no['c1'] == no['cp'] else no['cp'],
             'sombra': sombra, 'registro': self._registro_de(id_.type), 'no': no['id']}
        dims, base = [], id_.type
        while isinstance(base, L.Array):          # int[3][4] m: [[4, 12], [3, 4]]
            dims.append([base.size, base.of.width])
            base = base.of
        if dims:
            s['dims'], s['base'] = dims, str(base)
        self.simbolos.append(s)
        self.sym_por_obj[id(id_)] = s['id']
        if s['amem'] is not None:
            self.alocacoes[s['amem']] = s['id']

    # --- ganchos trocados no módulo durante a compilação ---------------------------

    def gancho_lookup(self, original):
        def lookup(name, lineno):
            no = self.atual
            ini = fim = None
            if no is not None:                    # o ID entre os filhos diretos da regra
                for f in no['f']:
                    folha = self.nos[f]
                    if 'tok' in folha and folha['tok'] is not None:
                        t = self.tokens[folha['tok']]
                        if t['tipo'] == 'ID' and t['lex'] == name:
                            ini, fim = t['ini'], t['fim']
                            break
            id_ = original(name, lineno)          # pode levantar "não declarada"
            self.usos.append({'simbolo': self.sym_por_obj.get(id(id_)), 'nome': name,
                              'linha': lineno, 'ini': ini, 'fim': fim,
                              'no': no['id'] if no else None})
            return id_
        return lookup

    def gancho_synth(self, original):
        def synth(lineno, rule, result, *operands):
            self.tipos.append({'linha': lineno, 'regra': rule, 'resultado': str(result),
                               'operandos': [str(o) for o in operands],
                               'no': self.atual['id'] if self.atual else None})
            return original(lineno, rule, result, *operands)
        return synth

    def _evento(self, **ev):
        ev['k'] = self.k_atual
        ev['no'] = self.atual['id'] if self.atual else None
        self.remendos.append(ev)

    def gancho_emit_marked(self, original):
        def emit_marked(op, comment=None):
            idx = original(op, comment)
            self._evento(tipo='pendente', instr=idx, op=op, coment=comment)
            return idx
        return emit_marked

    def gancho_emit_here(self, original):
        def emit_here(label):
            self._evento(tipo='rotulo', rotulo=label)
            return original(label)
        return emit_here

    def gancho_backpatch(self, original):
        def backpatch(lst, label):
            self._evento(tipo='backpatch', lista=list(lst), rotulo=label)
            return original(lst, label)
        return backpatch

    def gancho_patch(self, original):
        def patch(idx, label):
            self._evento(tipo='remendo', instr=idx, rotulo=label)
            return original(idx, label)
        return patch

    def gancho_build_lexer(self, original):
        def build_lexer():
            self.lexer = original()
            return self.lexer
        return build_lexer

    def gancho_lex_error(self, original):
        def lex_error(lineno, msg):
            # Com LEX_FATAL (compilando), o 1º erro léxico interrompe; anota
            # a fase e o trecho antes de a original levantar CompileError.
            self.fase = FASE_LEXICA
            self.local_erro = _trecho_lexico(self.lexer, msg)
            return original(lineno, msg)
        return lex_error

    def antes_do_erro_sintatico(self, tok):
        self.fase = FASE_SINTATICA
        if tok is None:
            n = len(self.texto)
            self.local_erro = (n, n)
        else:
            idx = self.tok_por_pos.get(tok.lexpos)
            fim = self.tokens[idx]['fim'] if idx is not None else tok.lexpos + 1
            self.local_erro = (tok.lexpos, fim)
        try:
            acoes = PARSER.action[PARSER.state]
            self.esperados = sorted('fim do arquivo' if a == '$end' else a for a in acoes)
        except (AttributeError, KeyError):
            self.esperados = None

    def floresta(self):
        """Raízes parciais: o que está na pilha do parser quando o erro ocorre."""
        ids = []
        for sym in getattr(PARSER, 'symstack', [])[1:]:   # [0] é o $end
            nid = getattr(sym, 'no_obs', None)
            if nid is None and hasattr(sym, 'lexpos'):
                nid = self._folha(sym)
            if nid is not None:
                ids.append(nid)
        if self.no_erro is not None:
            ids.append(self.no_erro)
        return ids


def _trecho_lexico(lexer, msg):
    """(ini, fim) do trecho que provocou um erro léxico.

    Dentro de uma regra t_*, o lexer do PLY guarda o casamento atual em
    lexmatch; no t_error (caractere ilegal), lexpos já é o caractere.
    """
    if lexer is None:
        return None
    if msg.startswith('caractere ilegal') or lexer.lexmatch is None:
        return (lexer.lexpos, lexer.lexpos + 1)
    m = lexer.lexmatch
    return (m.start(), m.end())


# =============================================================================
# Passe léxico (não fatal)
# =============================================================================

def tokens_de(texto):
    """Todos os tokens e todos os erros léxicos, sem interromper no 1º erro."""
    L.reset()                                     # LEX_FATAL = False
    erros, lexer_box = [], []

    def registra(lineno, msg):
        ini, fim = _trecho_lexico(lexer_box[0], msg)
        erros.append({'msg': f"linha {lineno}: {msg}", 'linha': lineno, 'ini': ini, 'fim': fim})

    original = L.lex_error
    L.lex_error = registra
    try:
        lexer = L.build_lexer()
        lexer_box.append(lexer)
        lexer.input(texto)
        tokens = []
        while True:
            tok = lexer.token()
            if tok is None:
                break
            fim = lexer.lexpos
            tokens.append({'i': len(tokens), 'tipo': tok.type, 'lex': texto[tok.lexpos:fim],
                           'valor': _valor(tok), 'linha': tok.lineno,
                           'col': _coluna(texto, tok.lexpos), 'ini': tok.lexpos, 'fim': fim})
    finally:
        L.lex_error = original
        L.reset()
    return tokens, erros


# =============================================================================
# Pós-processamento: código, alturas, mapeamentos
# =============================================================================

def _alturas(code):
    """Altura da pilha na ENTRADA de cada instrução (mesmo cálculo do
    stack_check do compilador, com os mesmos efeitos de L.stack_effect)."""
    rotulos = {ins['label']: i for i, ins in enumerate(code) if ins['label']}
    altura = [None] * len(code)
    trabalho = [(0, 0)]
    while trabalho:
        i, d = trabalho.pop()
        if i >= len(code) or altura[i] is not None:
            continue
        altura[i] = d
        op, arg = code[i]['op'], code[i]['arg']
        try:
            depois = 0 if op == 'INPP' else d + L.stack_effect(op, arg)
        except (KeyError, ValueError, TypeError):
            continue
        if op == 'PARA':
            continue
        if op in ('DSVS', 'DSVF') and arg in rotulos:
            trabalho.append((rotulos[arg], depois))
        if op != 'DSVS':
            trabalho.append((i + 1, depois))
    return altura


def _linha_ancora(c, no):
    """Linha que melhor representa a ação de um nó: a do 1º terminal da
    própria regra (if, while, '=', '+', '}'...); senão, o início do nó."""
    for f in no['f']:
        folha = c.nos[f]
        if 'tok' in folha and folha['tok'] is not None:
            return c.tokens[folha['tok']]['linha']
    return no['l0']


def _instrucoes(c, code, linhas_render):
    dono = [None] * len(code)
    for no in c.nos:
        if 'cp' in no:
            for i in range(no['cp'], min(no['c1'], len(code))):
                dono[i] = no['id']
    pendente_k, remendo_k = {}, {}
    for ev in c.remendos:
        if ev['tipo'] == 'pendente':
            pendente_k[ev['instr']] = ev['k']
        elif ev['tipo'] == 'remendo':
            remendo_k.setdefault(ev['instr'], ev['k'])
    rotulos = {ins['label']: i for i, ins in enumerate(code) if ins['label']}
    alturas = _alturas(code) if linhas_render is not None else [None] * len(code)
    final_k = c.k
    out = []
    for i, ins in enumerate(code):
        nid = dono[i]
        no = c.nos[nid] if nid is not None else None
        texto = linhas_render[i] if linhas_render is not None else None
        out.append({
            'i': i, 'texto': texto, 'rotulo': ins['label'], 'op': ins['op'], 'arg': ins['arg'],
            'coment': ins['comment'], 'no': nid,
            'linha': _linha_ancora(c, no) if no else None,
            'k': no['k'] if no else (-1 if i == 0 else final_k),
            'altura': alturas[i],
            'destino': rotulos.get(ins['arg']) if ins['op'] in L.JUMPS else None,
            'pendente_k': pendente_k.get(i), 'remendo_k': remendo_k.get(i),
        })
    return out


# =============================================================================
# A API
# =============================================================================

def normaliza(texto):
    """Fim de linha como o CLI vê o arquivo (open() em modo texto: universal
    newlines). Sem isto, um '\\r' sozinho contaria como espaço aqui e como
    quebra de linha no CLI, e as linhas dos erros divergiriam."""
    return texto.replace('\r\n', '\n').replace('\r', '\n')


def compilar(texto):
    """Compila e coleta os artefatos. Nunca levanta exceção por causa do
    programa: erros do programa voltam em resultado['erro']."""
    global _COLETA
    texto = normaliza(texto)
    inicio = time.perf_counter()
    with TRAVA:
        tokens, erros_lexicos = tokens_de(texto)
        c = _Coleta(texto, tokens)
        trocas = {
            'lookup': c.gancho_lookup, 'synth': c.gancho_synth,
            'emit_marked': c.gancho_emit_marked, 'emit_here': c.gancho_emit_here,
            'backpatch': c.gancho_backpatch, 'patch': c.gancho_patch,
            'build_lexer': c.gancho_build_lexer, 'lex_error': c.gancho_lex_error,
        }
        originais = {nome: getattr(L, nome) for nome in trocas}
        linhas, erro, falha_interna = None, None, None
        _COLETA = c
        for nome, gancho in trocas.items():
            setattr(L, nome, gancho(originais[nome]))
        try:
            linhas = L.compile_source(texto, parser=PARSER)
        except L.CompileError as e:
            erro = str(e)
        except RecursionError:
            erro = "erro interno: programa aninhado demais para o compilador"
            falha_interna = traceback.format_exc(limit=3)
        except Exception as e:                     # defeito no compilador: não derruba o servidor
            erro = f"erro interno do compilador: {type(e).__name__}: {e}"
            falha_interna = traceback.format_exc()
        finally:
            for nome, f in originais.items():
                setattr(L, nome, f)
            _COLETA = None
        code = [dict(ins) for ins in L.CODE]
        relatorio_pilha = L.STACK_REPORT if linhas is not None else None
        floresta = c.floresta() if linhas is None else []
        L.reset()

    raiz = None
    if linhas is not None:
        raiz = next((n['id'] for n in reversed(c.nos) if n.get('nt') == 'program'), None)
    resultado = {
        'ok': linhas is not None,
        'tokens': tokens,
        'erros_lexicos': erros_lexicos,
        'nos': c.nos,
        'raiz': raiz,
        'floresta': floresta,
        'escopos': c.escopos,
        'simbolos': c.simbolos,
        'usos': c.usos,
        'tipos': c.tipos,
        'remendos': c.remendos,
        'codigo': _instrucoes(c, code, linhas) if linhas is not None else [],
        'codigo_texto': "\n".join(linhas) + "\n" if linhas is not None else '',
        'codigo_parcial': [] if linhas is not None else _instrucoes(c, code, None),
        'alocacoes': {str(k): v for k, v in c.alocacoes.items()},
        'pilha': None,
        'erro': None,
        'estatisticas': {'tokens': len(tokens), 'reducoes': c.k, 'nos': len(c.nos),
                         'instrucoes': len(code)},
    }
    if relatorio_pilha is not None:
        maxima, nos_rotulos = relatorio_pilha
        resultado['pilha'] = {'maxima': maxima, 'rotulos': nos_rotulos}
    if erro is not None:
        resultado['erro'] = _descreve_erro(c, erro, falha_interna)
    resultado['estatisticas']['ms'] = round((time.perf_counter() - inicio) * 1000, 1)
    return resultado


def _descreve_erro(c, msg, falha_interna):
    linha = None
    if msg.startswith('linha '):
        try:
            linha = int(msg[6:msg.index(':')])
        except ValueError:
            linha = None
    fase = c.fase
    if fase is None:
        if msg.startswith('erro interno') or falha_interna:
            fase = FASE_INTERNA
        elif c.no_erro is not None:
            fase = FASE_SEMANTICA
        else:
            fase = FASE_SINTATICA                  # "fim de arquivo inesperado"
    ini = fim = None
    if c.local_erro:
        ini, fim = c.local_erro
    elif c.no_erro is not None and fase == FASE_SEMANTICA:
        no = c.nos[c.no_erro]
        ini, fim = no['p0'], no['p1']
    if linha is None and ini is not None and fase != FASE_INTERNA:
        linha = c.texto.count('\n', 0, ini) + 1
    regra = None
    if c.no_erro is not None:
        no = c.nos[c.no_erro]
        regra = {'no': no['id'], 'nt': no['nt']}
    d = {'msg': msg, 'linha': linha, 'fase': fase, 'ini': ini, 'fim': fim,
         'regra': regra, 'esperados': c.esperados}
    if falha_interna:
        d['detalhe'] = falha_interna
    return d


def mesma_saida_que_cli(texto, stdout_cli, stderr_cli):
    """A interface produz o mesmo que o CLI? (usado por conformidade.py)

    stdout_cli: o código impresso pelo CLI, ou None se o CLI recusou o
    programa -- nesse caso compara a mensagem de erro (stderr_cli).
    """
    r = compilar(texto)
    if stdout_cli is not None:
        return r['ok'] and r['codigo_texto'] == stdout_cli
    return (not r['ok']) and r['erro']['msg'] == (stderr_cli or '').strip()
