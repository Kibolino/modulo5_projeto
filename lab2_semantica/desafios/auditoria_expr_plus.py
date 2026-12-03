#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
auditoria_expr_plus.py -- Desafio 6.4 (Seção 7.4): auditoria da regra de
soma proposta por um modelo de linguagem.

A regra da IA é executada SEM ALTERAÇÕES, de duas formas:
  1. chamada direto nos 16 pares de tipos básicos, lado a lado com
     max_type (a função da referência) e com o nosso compilador;
  2. plugada dentro do nosso compilador (só a regra do + é trocada),
     compilando e executando no MEPA 5.0 os programas da auditoria.

Uso (a partir de lab2_semantica/):
    python3 desafios/auditoria_expr_plus.py

bateria_erros.py importa este módulo (Parte 4).
"""

import contextlib
import io
import os
import re
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
LAB2 = os.path.dirname(HERE)
sys.path.insert(0, LAB2)
sys.path.insert(0, os.path.join(os.path.dirname(LAB2), 'lab1_tds'))

import ply.yacc as yacc                           # noqa: E402
import lab2_semantica as L                        # noqa: E402
from lab2_semantica import Char, Bool, Int, Float, Pointer, emit  # noqa: E402,F401
import comparar                                   # noqa: E402  (run_mepa)


# --- Trecho proposto pela IA (Seção 7.4), exatamente como no roteiro --------

def p_expr_plus(p):
    """expr : expr PLUS term"""
    a, b = p[1], p[3]
    if a == b: p[0] = a  # (A)                       # noqa: E701
    elif a is Float or b is Float: p[0] = Float  # (B)  # noqa: E701
    else: p[0] = Int  # (C)                          # noqa: E701
    emit("SOMA")


# A regra da IA só cobre o +; o - continua com a nossa verificação.
def p_expr_minus(p):
    """expr : expr MINUS term"""
    p[0] = L.arith_check(p, "SUBT")


BASICS = [Char, Bool, Int, Float]


def ia_type(a, b):
    """Tipo que a regra da IA sintetiza para a + b -- chamando a própria regra."""
    fake = [None, a, '+', b]               # p[0], p[1], p[2], p[3]
    saved = list(L.CODE)
    p_expr_plus(fake)
    L.CODE[:] = saved                       # descarta o SOMA emitido
    return fake[0]


# --- Os dois compiladores: o nosso e o nosso com a regra da IA no + ----------

def _ai_parser():
    names = {k: getattr(L, k) for k in dir(L)}
    del names['p_expr_op']                  # a nossa regra de + e -
    names['p_expr_plus'] = p_expr_plus
    names['p_expr_minus'] = p_expr_minus
    return yacc.yacc(module=types.SimpleNamespace(**names), debug=False,
                     write_tables=False, errorlog=yacc.NullLogger())


OUR_PARSER = L.build_parser()
AI_PARSER = _ai_parser()


def compile_with(parser, text, trace=False):
    """Compila `text`. Devolve (aceito?, código ou mensagem, rastro --tipos)."""
    buf = io.StringIO()
    L.TRACE = trace
    try:
        with contextlib.redirect_stderr(buf):
            L.reset()
            lexer = L.build_lexer()
            L.LEX_FATAL = True
            L.emit("INPP")
            parser.parse(text, lexer=lexer)
            L.emit("PARA")
            L.CODE.append("FIM")
        return True, "\n".join(L.CODE) + "\n", buf.getvalue()
    except L.CompileError as e:
        return False, str(e), buf.getvalue()
    finally:
        L.TRACE = False


TRACE_OP = r"\[tipo\] linha \d+: {op}\s+\((\S+), (\S+)\) -> (\S+)"


def our_type(a, b, op='+'):
    """Tipo que o NOSSO compilador sintetiza para a op b: (nome, mensagem)."""
    src = f"{{ {a} x; {b} y; print(x {op} y); }}"
    ok, out, trace = compile_with(OUR_PARSER, src, trace=True)
    m = re.search(TRACE_OP.format(op=re.escape(op)), trace)
    if m:
        return m.group(3), ''
    return None, (out if not ok else 'sem rastro')


# --- Programas da auditoria (item 4 do "Sua vez") ----------------------------

# (título, programa, o que o NOSSO compilador deve fazer)
PROGRAMAS = [
    ("1. aceito indevidamente: int + bool",
     "{ int x;\n  x = 1 + true;\n  print(x); }", "rejeita"),
    ("1b. aceito indevidamente: bool + bool numa condição",
     "{ bool a; bool b;\n  a = true; b = true;\n  if (a + b) print(1); }", "rejeita"),
    ("2. rejeitado pelo motivo errado: o erro é apontado na atribuição",
     "{ int x; bool a;\n  a = true;\n  x = a\n      + a; }", "rejeita"),
    ("3. caso-limite com char: char + bool cai no 'senão é Int'",
     "{ char c; int x;\n  c = 'a';\n  x = c + true;\n  print(x); }", "rejeita"),
    ("3b. caso-limite com char: char + char -- (A) acerta por coincidência",
     "{ char c; char d; int x;\n  c = 'a'; d = c + c;\n  x = d;\n  print(x); }", "aceita"),
    ("4. (B) também aceita float + bool",
     "{ float f;\n  f = 2.5 + true; }", "rejeita"),
    ("5. (A) aceita até ponteiro + o mesmo ponteiro",
     "{ int x; int # p;\n  p = &x;\n  p = p + p; }", "rejeita"),
]


def describe(parser, src):
    ok, out, _trace = compile_with(parser, src)
    if not ok:
        return f"rejeita -> {out}"
    if 'print' in src:
        vals, _count, errs = comparar.run_mepa(out)
        res = f"aceita; MEPA [{' '.join(vals)}]"
        return res + (f" ERRO: {' / '.join(errs)}" if errs else '')
    return "aceita"


def main():
    print("DESAFIO 6.4 - auditoria da regra p_expr_plus proposta por IA\n")
    print("Tabela: tipo sintetizado para a + b\n")
    print(f"  {'a + b':16} {'max_type (ref.)':18} {'regra da IA':22} nosso compilador")
    divergent = 0
    for a in BASICS:
        for b in BASICS:
            ref = L.max_type(a, b)
            ai = ia_type(a, b)
            ours, msg = our_type(a, b)
            ref_s = str(ref) if ref else '— (erro)'
            flag = ''
            if (ref is None) != (ai is None) or (ref and ai is not ref):
                flag = '  <- ACEITA' if ref is None else '  <- DIFERE'
                divergent += 1
            ours_s = ours if ours else f"erro: {msg.split(': ', 1)[-1]}"
            print(f"  {f'{a} + {b}':16} {ref_s:18} {str(ai) + flag:22} {ours_s}")
    print(f"\n  A regra da IA diverge de max_type em {divergent} dos 16 pares"
          " (todos os não numéricos; nos 9 numéricos ela coincide).\n")

    print("Programas: o nosso compilador x o mesmo compilador com a regra da IA no +\n")
    for title, src, _expected in PROGRAMAS:
        print(f"--- {title}")
        for line in src.splitlines():
            print(f"    | {line}")
        print(f"  regra da IA: {describe(AI_PARSER, src)}")
        print(f"  nosso:       {describe(OUR_PARSER, src)}\n")
    return 0


if __name__ == '__main__':
    sys.exit(main())
