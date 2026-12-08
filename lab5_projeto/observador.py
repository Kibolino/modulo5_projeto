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

    
    # --- escopos e símbolos (antes/depois da ação original) -----------------------

    def _antes(self, nome, sl):
        if nome == 'p_block_close' and L.BLOCKS:
            ctx = L.BLOCKS[-1]
            return {'folga': ctx['pad'], 'uso': ctx['env'].usage}
        return None

    

    def _registro_de(self, tipo):
        while isinstance(tipo, (L.Array, L.Pointer)):
            tipo = tipo.of
        return self.escopo_de_registro.get(id(tipo)) if isinstance(tipo, L.Record) else None

    

   
    def _evento(self, **ev):
        ev['k'] = self.k_atual
        ev['no'] = self.atual['id'] if self.atual else None
        self.remendos.append(ev)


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
# Pós-processamento: código, mapeamentos
# =============================================================================


def _linha_ancora(c, no):
    """Linha que melhor representa a ação de um nó: a do 1º terminal da
    própria regra (if, while, '=', '+', '}'...); senão, o início do nó."""
    for f in no['f']:
        folha = c.nos[f]
        if 'tok' in folha and folha['tok'] is not None:
            return c.tokens[folha['tok']]['linha']
    return no['l0']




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
