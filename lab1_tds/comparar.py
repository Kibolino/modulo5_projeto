#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
comparar.py -- compara o lab1_tds.py com o compilador µC de referência
(Seção 11.2 e Desafio 4.3 do roteiro).

Para cada programa .uc:
  1. compila com o nosso compilador e com a referência (ref_uc.py);
  2. compara as duas sequências de instruções, seguindo a Seção 11.2:
       - comentários (tudo depois de ';') são ignorados;
       - a linha "AMEM 4 ; temp (ponteiro)" da referência é ignorada;
       - os rótulos são renumerados pela ordem em que aparecem, porque a
         numeração pode diferir legitimamente;
  3. executa os dois códigos no MEPA 5.0 oficial (mepa/mepa_pt.py) e
     compara as saídas.

Uso:
    python3 comparar.py exemplos/passo5_while.uc
    python3 comparar.py exemplos/*.uc ../uc-full/examples/*.uc
    python3 comparar.py --entrada "10" programa.uc     # dados para LEIT

Se --entrada não for dado, usa a linha "// entrada: ..." do programa, se houver.
"""

import difflib
import os
import re
import subprocess
import sys
import tempfile

import ref_uc

HERE = os.path.dirname(os.path.abspath(__file__))
OURS = os.path.join(HERE, 'lab1_tds.py')
MEPA = os.path.join(HERE, 'mepa', 'mepa_pt.py')

PLY_NOISE = re.compile(r'^(WARNING: .*(not used|unused tokens)|Generating LALR tables)')
LABEL_DEF = re.compile(r'^(L\d+):\s*(.*)$')
LABEL_USE = re.compile(r'\bL\d+\b')
EXECUTED = re.compile(r'(\d+) instruções executadas')


def compile_ours(path):
    proc = subprocess.run([sys.executable, OURS, path],
                          capture_output=True, text=True, encoding='utf-8')
    err = "\n".join(l for l in proc.stderr.splitlines()
                    if l.strip() and not PLY_NOISE.match(l))
    return proc.returncode, proc.stdout, err


def normalize(code, drop_dmem=False):
    """Lista de instruções comparáveis (ver a docstring do módulo).

    Com drop_dmem=True, também descarta os DMEM da referência. O rótulo de
    uma linha descartada (temp ou DMEM) passa para a instrução seguinte: a
    referência às vezes marca o início de um laço justamente no
    "AMEM 4 ; temp (ponteiro)" do bloco do corpo.
    """
    instrs, carry = [], None
    for line in ref_uc.to_mepa(code).splitlines():
        is_temp = 'temp (ponteiro)' in line
        line = line.split(';', 1)[0].strip()
        if not line:
            continue
        m = LABEL_DEF.match(line)
        label, instr = (m.group(1), m.group(2)) if m else (None, line)
        instr = " ".join(instr.split())
        if is_temp or (drop_dmem and instr.startswith('DMEM')):
            if label:
                if carry:
                    instrs.append((carry, 'NADA'))
                carry = label
            continue
        if carry:
            if label:
                instrs.append((carry, 'NADA'))
            else:
                label = carry
            carry = None
        instrs.append((label, instr))
    # Renumera os rótulos pela ordem da primeira aparição.
    names = {}
    for label, instr in instrs:
        for name in ([label] if label else []) + LABEL_USE.findall(instr):
            names.setdefault(name, f"L{len(names) + 1}")
    out = []
    for label, instr in instrs:
        instr = LABEL_USE.sub(lambda m: names[m.group(0)], instr)
        out.append(f"{names[label]}: {instr}" if label else instr)
    return out


def run_mepa(code, entrada=""):
    """Executa no MEPA oficial. Devolve (valores impressos, nº instruções, erros).

    O mepa_pt.py termina com código 0 mesmo quando dá erro de execução, então
    os erros são as linhas do stderr que não são o contador de instruções.
    """
    with tempfile.NamedTemporaryFile('w', suffix='.mepa', delete=False,
                                     encoding='utf-8') as f:
        f.write(code)
        prog = f.name
    try:
        proc = subprocess.run([sys.executable, MEPA, '--progfile', prog, '--silent'],
                              input=entrada, capture_output=True, text=True,
                              encoding='utf-8', errors='replace',  timeout=60)
    finally:
        os.unlink(prog)
    count, errors = None, []
    for line in proc.stderr.splitlines():
        m = EXECUTED.search(line)
        if m:
            count = int(m.group(1))
        elif line.strip():
            errors.append(line.strip())
    return proc.stdout.split(), count, errors


def describe_run(values, count, errors, limit=20):
    shown = values if len(values) <= limit else values[:limit] + ['...']
    text = f"[{' '.join(shown)}]"
    if len(values) > limit:
        text += f" ({len(values)} valores)"
    if count is not None:
        text += f" em {count} instruções"
    if errors:
        text += "  ERRO: " + " / ".join(errors)
    return text


INPUT_HINT = re.compile(r'//\s*entrada:\s*(.*)')


def program_input(path):
    """Entrada para LEIT declarada no próprio programa: "// entrada: 10"."""
    with open(path, encoding='utf-8', errors='replace') as f:
        m = INPUT_HINT.search(f.read())
    return m.group(1).replace(',', ' ').strip() + "\n" if m else ""


def compare(path, entrada=""):
    """Imprime o relatório de um programa e devolve uma linha de resumo."""
    print(f"=== {os.path.relpath(path)}")
    entrada = entrada or program_input(path)
    if entrada:
        print(f"  entrada: {entrada.strip()}")
    rc_n, code_n, err_n = compile_ours(path)
    rc_r, code_r, err_r = ref_uc.compile_ref(path)
    ok_n, ok_r = rc_n == 0, rc_r == 0
    print(f"  nosso:      {'compilou' if ok_n else 'rejeitou -> ' + err_n}")
    print(f"  referência: {'compilou' if ok_r else 'rejeitou -> ' + err_r}")
    if not (ok_n and ok_r):
        same = 'os dois rejeitam' if not (ok_n or ok_r) else 'DIVERGEM'
        print(f"  resultado: {same}\n")
        return (path, ok_n, ok_r, None, None)

    a, b = normalize(code_n), normalize(code_r)
    if a == b:
        same_code = 'igual'
        print(f"  código: igual ({len(a)} instruções)")
    else:
        # A referência libera a memória de cada bloco com DMEM (Parser.block);
        # o nosso não. Quando essa é a ÚNICA diferença, o resumo diz isso.
        same_code = 'só DMEM' if a == normalize(code_r, drop_dmem=True) else 'difere'
        print(f"  código: {same_code} (nosso {len(a)} x referência {len(b)} instruções)")
        diff = difflib.unified_diff(a, b, 'nosso', 'referencia', n=1, lineterm='')
        for line in list(diff)[2:]:
            print(f"      {line}")

    run_n = run_mepa(code_n, entrada)
    run_r = run_mepa(ref_uc.to_mepa(code_r), entrada)
    print(f"  MEPA nosso:      {describe_run(*run_n)}")
    print(f"  MEPA referência: {describe_run(*run_r)}")
    if run_n[2] and run_r[2]:
        same_out = 'os 2 falham'      # ex.: CRCT 1.5 -- o MEPA só tem inteiros
    elif run_n[0] == run_r[0] and not run_n[2] and not run_r[2]:
        same_out = 'sim'
    else:
        same_out = 'NAO'
    text = {'sim': 'mesma saída', 'NAO': 'SAÍDAS DIFERENTES',
            'os 2 falham': 'os dois dão erro no MEPA'}[same_out]
    print(f"  resultado: {text}\n")
    return (path, ok_n, ok_r, same_code, same_out)


def main(argv):
    entrada = ""
    if '--entrada' in argv:
        i = argv.index('--entrada')
        entrada = argv[i + 1].replace(',', ' ') + "\n"
        argv = argv[:i] + argv[i + 2:]
    if not argv:
        print("uso: python3 comparar.py [--entrada 'v1 v2'] programa.uc ...",
              file=sys.stderr)
        return 2

    rows = [compare(p, entrada) for p in argv]
    if len(rows) > 1:
        def yn(v):
            return v or '-'
        print("RESUMO")
        print(f"  {'programa':40} {'nosso':8} {'ref':8} {'código':13} mesma saída")
        for path, ok_n, ok_r, same_code, same_out in rows:
            print(f"  {os.path.basename(path):40} {'ok' if ok_n else 'rejeita':8} "
                  f"{'ok' if ok_r else 'rejeita':8} {yn(same_code):13} {yn(same_out)}")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
