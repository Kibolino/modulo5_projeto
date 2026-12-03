#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
desafio_5_1.py -- Desafio 5.1 (Seção 7.1): backpatch x pilha de rótulos.

lab3_gerador.py implementa if e if-else das duas formas, no mesmo arquivo:
  - padrão:     backpatch (emit_marked + lista de pendências em IFS);
  - --rotulos:  pilha de rótulos do Lab 1 (rótulos alocados antes, em IFS).

Este script gera código para os mesmos programas com as duas técnicas e
mostra lado a lado: as instruções são as mesmas, só a NUMERAÇÃO dos
rótulos muda (na pilha de rótulos, if_head cria L1 e L2 já na entrada).

Uso (a partir de lab3_gerador/):  python3 desafios/desafio_5_1.py
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB3 = os.path.dirname(HERE)
sys.path.insert(0, LAB3)
sys.path.insert(0, os.path.join(os.path.dirname(LAB3), 'lab1_tds'))

import lab3_gerador as L                 # noqa: E402
import comparar                          # noqa: E402  (normalize, run_mepa)

PROGRAMAS = [
    ("exemplos/if_else.uc", ["5", "-5"]),
    ("exemplos/if_aninhado.uc", ["1 1", "1 0", "0 1"]),
    ("exemplos/else_if.uc", ["-3", "0", "8"]),
]


def compile_mode(path, mode):
    with open(os.path.join(LAB3, path), encoding='utf-8') as f:
        return L.compile_source(f.read(), mode=mode)


def main():
    print("DESAFIO 5.1 - o mesmo if-else com backpatch e com pilha de rótulos\n")
    all_same = True
    for path, entradas in PROGRAMAS:
        bp = compile_mode(path, 'backpatch')
        pr = compile_mode(path, 'rotulos')
        same = comparar.normalize("\n".join(bp)) == comparar.normalize("\n".join(pr))
        all_same &= same
        print(f"=== {path}")
        width = max(len(x.expandtabs(4)) for x in bp) + 2
        print(f"    {'backpatch':{width}} pilha de rótulos (--rotulos)")
        for a, b in zip(bp, pr):
            flag = '' if a == b else '   *'
            print(f"    {a.expandtabs(4):{width}} {b.expandtabs(4)}{flag}")
        runs = []
        for e in entradas:
            v1 = comparar.run_mepa("\n".join(bp) + "\n", e + "\n")[0]
            v2 = comparar.run_mepa("\n".join(pr) + "\n", e + "\n")[0]
            all_same &= v1 == v2
            runs.append(f"[{e}] -> {' '.join(v1)} / {' '.join(v2)}")
        print(f"    instruções iguais (rótulos renumerados): {'sim' if same else 'NAO'}")
        print(f"    MEPA (backpatch / rótulos): {'; '.join(runs)}\n")
    print("* = linha em que só o nome do rótulo difere")
    print(f"Conclusão: as duas técnicas geram {'o mesmo código' if all_same else 'CÓDIGOS DIFERENTES'}.")
    return 0 if all_same else 1


if __name__ == '__main__':
    sys.exit(main())
