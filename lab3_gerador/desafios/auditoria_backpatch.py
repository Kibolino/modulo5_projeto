#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
auditoria_backpatch.py -- Desafio 5.3 (Seção 7.3): auditoria do emit_marked
e do patch propostos por um modelo de linguagem.

    def emit_marked(op):
        CODE.append({'op': op, 'arg': None})
        return len(CODE)            # (A)

    def patch(idx, label):
        CODE[idx]['arg'] = label    # (B)

O trecho é plugado no nosso gerador (só essas duas funções são trocadas) e
compila exemplos/dois_breaks.uc -- um laço com DOIS break, cujas três
pendências (o DSVF da condição e os dois DSVS) vão para a mesma lista.

Uso (a partir de lab3_gerador/):  python3 desafios/auditoria_backpatch.py
"""

import contextlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB3 = os.path.dirname(HERE)
sys.path.insert(0, LAB3)
sys.path.insert(0, os.path.join(os.path.dirname(LAB3), 'lab1_tds'))

import lab3_gerador as L                 # noqa: E402
import comparar                          # noqa: E402

PROGRAMA = os.path.join(LAB3, 'exemplos', 'dois_breaks.uc')
ENTRADAS = ["3", "9"]                     # 1º break (k == 3) e 2º break (k >= 5)
ESPERADO = {"3": "1 2 300", "9": "1 2 3 4 500"}


# --- O trecho da IA (Seção 7.3), com a nossa estrutura de instrução ----------

def emit_marked_ia(op, comment=None):
    L._append(op, None, comment)
    return len(L.CODE)          # (A)


def patch_ia(idx, label):
    L.CODE[idx]['arg'] = label  # (B)


@contextlib.contextmanager
def swapped(**functions):
    saved = {name: getattr(L, name) for name in functions}
    for name, fn in functions.items():
        setattr(L, name, fn)
    try:
        yield
    finally:
        for name, fn in saved.items():
            setattr(L, name, fn)


def compile_raw(text):
    """Compila como um gerador ingênuo: sem conferir desvios nem a pilha."""
    L.reset()
    parser = L.build_parser()
    lexer = L.build_lexer()
    L.LEX_FATAL = True
    L.emit("INPP")
    parser.parse(text, lexer=lexer)
    L.emit("PARA")
    return L.render(strict=False)


def execute(lines):
    prog = "\n".join(lines) + "\n"
    return [f"entrada [{e}] -> {comparar.describe_run(*comparar.run_mepa(prog, e + chr(10)))}"
            f"   (esperado [{ESPERADO[e]}])" for e in ENTRADAS]


def show_code(lines, around=('DSVF', 'DSVS', 'L')):
    for n, line in enumerate(lines):
        mark = '   <--' if ('None' in line or 'CRVL L' in line or 'CRCT L' in line
                            or 'ARMZ L' in line or 'IMPR L' in line) else ''
        print(f"    {n:2} | {line}{mark}")


def main():
    with open(PROGRAMA, encoding='utf-8') as f:
        text = f.read()
    print("DESAFIO 5.3 - auditoria do emit_marked / patch gerados por IA")
    print(f"Programa: {os.path.relpath(PROGRAMA, LAB3)} (dois break no mesmo laço)\n")

    print("--- 1. Trecho da IA: (A) len(CODE) e (B) patch sem proteção")
    with swapped(emit_marked=emit_marked_ia, patch=patch_ia):
        try:
            lines = compile_raw(text)
        except Exception as e:                            # noqa: BLE001
            print(f"    o gerador quebrou: {type(e).__name__}: {e}")
            lines = None
    if lines:
        print("    O gerador NÃO reclama. Código gerado (<-- = estragado):")
        show_code(lines)
        for line in execute(lines):
            print(f"    MEPA {line}")
    print()

    print("--- 2. Só (A), com o nosso patch protegido")
    with swapped(emit_marked=emit_marked_ia):
        try:
            L.compile_source(text)
            print("    compilou (não deveria)")
        except L.CompileError as e:
            print(f"    recusado na compilação: {e}")
    print()

    print("--- 3. (B) sem proteção: remendar de novo um desvio já remendado")
    L.reset()
    i = L.emit_marked("DSVS")
    L.emit_here("L1")
    L.emit("NADA")
    patch_ia(i, "L1")
    patch_ia(i, "L9")                  # a mesma pendência numa segunda lista
    print(f"    patch da IA: o DSVS foi para {L.CODE[i]['arg']} (era L1) -- sem aviso")
    L.reset()
    i = L.emit_marked("DSVS")
    L.emit_here("L1")
    L.emit("NADA")
    L.patch(i, "L1")
    try:
        L.patch(i, "L9")
    except L.CompileError as e:
        print(f"    nosso patch: {e}")
    print()

    print("--- 4. Corrigido (lab3_gerador.py): len(CODE) - 1 e patch protegido")
    lines = L.compile_source(text)
    show_code(lines)
    breaks = [ln for ln in lines if ln.strip().endswith('; break')]
    exit_label = breaks[0].split()[1] if breaks else None
    print(f"    {len(breaks)} break, ambos remendados para "
          f"{', '.join(sorted({ln.split()[1] for ln in breaks}))}; "
          f"o rótulo de saída do laço é {exit_label}")
    for line in execute(lines):
        print(f"    MEPA {line}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
