#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
auditoria_ia.py -- Desafio 4.4 (Seção 12.4 do roteiro): executa a regra de
while proposta por um modelo de linguagem DENTRO do nosso compilador e
mostra, no MEPA 5.0 oficial, o efeito de cada um dos dois erros.

Três versões do compilador, todas montadas a partir de lab1_tds.py, trocando
só a tradução do while:

  1. IA, como está no roteiro   -- o trecho da Seção 12.4, sem alterações;
  2. IA com l2 criado           -- corrige só o erro 1;
  3. lab1_tds.py                -- versão correta (while_start + while_head).

Uso (a partir de lab1_tds/):
    python3 desafios/auditoria_ia.py                      # usa exemplos/passo5_while.uc
    python3 desafios/auditoria_ia.py exemplos/outro.uc
"""

import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
sys.path.insert(0, LAB)

import ply.yacc as yacc   # noqa: E402
import lab1_tds as lab    # noqa: E402
import comparar           # noqa: E402  (run_mepa, describe_run)
import ref_uc             # noqa: E402  (to_mepa)


# O trecho da IA segue a convenção do roteiro: new_label() devolve um
# inteiro e o texto do rótulo é montado com f"L{n}"; o rótulo é emitido numa
# linha própria. Este new_label usa o mesmo contador do lab1_tds.py.
def new_label():
    return int(lab.new_label()[1:])


emit = lab.emit


# --- 1. Trecho proposto pela IA (Seção 12.4), exatamente como no roteiro ---
def p_stmt_while_ia(p):
    """stmt : WHILE '(' bool ')' stmt"""
    l1 = new_label()
    emit(f"L{l1}:")  # (A)
    emit(f"DSVF L{l2}")  # (B)  # noqa: F821 -- l2 nunca é criado (erro 1)
    emit(f"DSVS L{l1}")  # (C)
    emit(f"L{l2}:")  # (D)  # noqa: F821


# --- 2. O mesmo trecho com o erro 1 corrigido (l2 criado) ---
def p_stmt_while_ia_l2(p):
    """stmt : WHILE '(' bool ')' stmt"""
    l1 = new_label()
    l2 = new_label()  # correção do erro 1
    emit(f"L{l1}:")  # (A)
    emit(f"DSVF L{l2}")  # (B)
    emit(f"DSVS L{l1}")  # (C)
    emit(f"L{l2}:")  # (D)


def build_variant(rule):
    """Parser do lab1_tds.py com o while trocado por `rule`."""
    names = {k: getattr(lab, k) for k in dir(lab)}
    for k in ('p_while_start', 'p_while_head', 'p_stmt_while'):
        del names[k]
    names[rule.__name__] = rule
    return yacc.yacc(module=types.SimpleNamespace(**names), debug=False,
                     write_tables=False, errorlog=yacc.NullLogger())


def compile_variant(parser, text):
    """Mesmo fluxo de lab1_tds.compile_source, com outro parser."""
    lab.reset()
    lexer = lab.build_lexer()
    lab.LEX_FATAL = True
    lab.emit("INPP")
    parser.parse(text, lexer=lexer)
    lab.emit("PARA")
    lab.CODE.append("FIM")
    return "\n".join(lab.CODE) + "\n"


def show(title, compile_fn, text):
    print(f"--- {title}")
    try:
        code = compile_fn(text)
    except Exception as e:                      # noqa: BLE001
        print(f"  o compilador quebrou: {type(e).__name__}: {e}\n")
        return
    print("  código gerado:")
    for line in code.splitlines():
        print(f"    | {line}")
    # O trecho da IA emite o rótulo numa linha própria; para o MEPA, junta
    # com a instrução seguinte (passo da Seção 11.1).
    values, count, errors = comparar.run_mepa(ref_uc.to_mepa(code))
    print(f"  MEPA: {comparar.describe_run(values, count, errors)}\n")


def main(argv):
    path = argv[0] if argv else os.path.join(LAB, 'exemplos', 'passo5_while.uc')
    with open(path, encoding='utf-8') as f:
        text = f.read()
    print(f"Programa: {os.path.relpath(path)}")
    for line in text.strip().splitlines():
        print(f"    {line}")
    print()
    show("1. Regra da IA, como está no roteiro",
         lambda t: compile_variant(build_variant(p_stmt_while_ia), t), text)
    show("2. Regra da IA com l2 criado (erro 1 corrigido; erro 2 continua)",
         lambda t: compile_variant(build_variant(p_stmt_while_ia_l2), t), text)
    show("3. lab1_tds.py (while_start + while_head + WHILE_PENDING)",
         lambda t: "\n".join(lab.compile_source(t)) + "\n", text)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
