#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
armadilhas.py -- reintroduz, um de cada vez, os bugs descritos no roteiro do
Lab 3 (e dois encontrados ao implementá-lo) e mostra o efeito no MEPA 5.0.

Cada experimento troca UMA função de lab3_gerador.py por uma versão com o
bug, compila o programa e executa; depois restaura a função original.

  1. Seção 2.3 (Sua vez): OFFSET = 0 no p_block_open        -> 2 2 em vez de 2 1
  2. Seção 5.3 (Armadilha): DSVS no lugar do DSVF do if     -> 0 em vez de 1
  3. Seção 4.2 do roteiro: emit_here(L1) ANTES do DSVS      -> o else nunca executa
  4. break sem o DMEM dos blocos do laço                    -> a pilha vaza a cada volta

Uso (a partir de lab3_gerador/):  python3 desafios/armadilhas.py
"""

import contextlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB3 = os.path.dirname(HERE)
sys.path.insert(0, LAB3)
sys.path.insert(0, os.path.join(os.path.dirname(LAB3), 'lab1_tds'))

import lab3_gerador as L                 # noqa: E402
import comparar                          # noqa: E402  (run_mepa, describe_run)


@contextlib.contextmanager
def swapped(**functions):
    """Troca funções do módulo L durante o bloco 'with' e depois restaura."""
    saved = {name: getattr(L, name) for name in functions}
    for name, fn in functions.items():
        setattr(L, name, fn)
    try:
        yield
    finally:
        for name, fn in saved.items():
            setattr(L, name, fn)


def run(path, entradas, check_stack=True):
    """Compila (parser novo, para pegar as funções trocadas) e executa."""
    with open(os.path.join(LAB3, path), encoding='utf-8') as f:
        text = f.read()
    try:
        if check_stack:
            code = L.compile_source(text)
        else:
            with swapped(stack_check=lambda code: (0, {})):
                code = L.compile_source(text)
    except L.CompileError as e:
        return [f"compilação recusada: {e}"]
    prog = "\n".join(code) + "\n"
    out = []
    for entrada in entradas:
        vals, count, errs = comparar.run_mepa(prog, entrada + "\n")
        out.append(f"entrada [{entrada}] -> {comparar.describe_run(vals, count, errs)}")
    return out


def show(title, path, entradas, **kw):
    print(f"--- {title}")
    for line in run(path, entradas, **kw):
        print(f"    {line}")


# --- 1. OFFSET = 0 a cada bloco (Seção 2.3) ----------------------------------

_orig_block_open = L.p_block_open
_orig_decl = L.p_decl


def p_block_open(p):
    """block_open : '{'"""
    L.OFFSET = 0                           # o bug: o offset recomeça em cada bloco
    _orig_block_open(p)


def p_decl(p):
    """decl : type ID ';'"""
    # A mesma declaração, sem a conferência OFFSET == HEIGHT (que pegaria o bug
    # na compilação) -- para ver o efeito na execução.
    type_, name = p[1], p[2]
    id_ = L.Id(name, type_, L.OFFSET)
    L.TOP.put(name, id_, p.lineno(2))
    if not L.IN_RECORD:
        L.alloc(type_.width, f"{name} address: {L.OFFSET}")
    L.OFFSET += type_.width


# --- 2. DSVS no lugar do DSVF (Armadilha da Seção 5.3) -------------------------

def p_if_head(p):
    """if_head : IF '(' bool ')'"""
    L.require_bool(p[3], p.lineno(4))
    idx = L.emit_marked("DSVS")            # o bug: desvia SEMPRE
    L.IFS.append({'falses': L.make_list(idx), 'exits': []})


# --- 3. A ordem do if_else_head do roteiro (Seção 4.2) -------------------------

def p_if_else_head(p):
    """if_else_head : if_head matched_stmt ELSE"""
    ctx = L.IFS[-1]
    l1 = L.new_label()
    L.emit_here(l1)                        # como no roteiro: rótulo primeiro...
    L.backpatch(ctx['falses'], l1)
    idx = L.emit_marked("DSVS")            # ...e o DSVS recebe o rótulo L1
    ctx['exits'] = L.make_list(idx)


# --- 4. break sem devolver a memória dos blocos --------------------------------

def p_stmt_break(p):
    """simple_stmt : BREAK ';'"""
    if not L.WHILES:
        L.error(p.lineno(1), "erro semântico: break fora de um laço")
    idx = L.emit_marked("DSVS", "break")   # sem o DMEM antes
    L.WHILES[-1]['exits'].append(idx)


def main():
    print("ARMADILHAS DO LAB 3 -- cada bug reintroduzido, executado no MEPA\n")

    print("1. Seção 2.3: OFFSET = 0 no p_block_open")
    show("correto (offset global)", "exemplos/blocos_secao_2_3.uc", [""])
    with swapped(p_block_open=p_block_open, p_decl=p_decl):
        show("com o bug", "exemplos/blocos_secao_2_3.uc", [""])
    with swapped(p_block_open=p_block_open):
        show("com o bug, mas com a conferência OFFSET == HEIGHT do p_decl",
             "exemplos/blocos_secao_2_3.uc", [""])
    print()

    print("2. Armadilha da Seção 5.3: if (x == 0) x = 1; com DSVS no lugar do DSVF")
    show("correto (DSVF)", "exemplos/if_sem_else.uc", ["0", "7"])
    with swapped(p_if_head=p_if_head):
        show("com DSVS, com o verificador de pilha", "exemplos/if_sem_else.uc", ["0", "7"])
        show("com DSVS, sem o verificador", "exemplos/if_sem_else.uc", ["0", "7"],
             check_stack=False)
    print()

    print("3. Seção 4.2 do roteiro: emit_here(L1) antes de emit_marked('DSVS')")
    show("ordem corrigida (DSVS, depois L1)", "exemplos/if_else.uc", ["5", "-5"])
    with swapped(p_if_else_head=p_if_else_head):
        show("ordem do roteiro", "exemplos/if_else.uc", ["5", "-5"])
    print()

    print("4. break sem o DMEM dos blocos do laço (300 voltas do laço externo)")
    show("correto (DMEM 4 antes do DSVS)", "exemplos/break_em_bloco.uc", [""])
    with swapped(p_stmt_break=p_stmt_break):
        show("sem o DMEM, com o verificador de pilha", "exemplos/break_em_bloco.uc", [""])
        show("sem o DMEM, sem o verificador", "exemplos/break_em_bloco.uc", [""],
             check_stack=False)
    return 0


if __name__ == '__main__':
    sys.exit(main())
