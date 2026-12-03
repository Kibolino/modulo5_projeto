#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
testes_integracao.py -- testes automatizados do Lab 3 (geração de código com
backpatch), executando tudo no MEPA 5.0 oficial.

Parte 1  Fibonacci, o teste integrador (Seção 6): fib.uc com as entradas 1,
         10 e 20 deve imprimir "1 1", "10 55" e "20 6765". O mesmo programa
         é compilado e executado também pela referência.
Parte 2  Controle de fluxo (exemplos/): if, if-else, while, do-while, break,
         blocos e memória. Cada arquivo declara o que espera:
             // espera: aceito  |  // espera: <trecho da mensagem de erro>
             // execucao: <entrada> -> <saída esperada>     (pode repetir)
             // contem: <trecho do código gerado>           (pode repetir)
         Ao lado, o resultado do compilador de referência.
Parte 3  Regressão: os casos dos Labs 1 e 2 continuam com o mesmo resultado
         (lab2_semantica/exemplos com as diretivas do Lab 2; lab1_tds/exemplos
         comparados com a execução do lab1_tds.py -- as mudanças esperadas,
         correções de memória, estão listadas em MUDANCAS_ESPERADAS).
Parte 4  uc-full: os 7 programas de erro continuam recusados com a mensagem
         esperada; os 13 válidos compilam e executam igual à referência.
Parte 5  Desafios: 5.1 (backpatch e pilha de rótulos geram o mesmo código em
         todos os programas aceitos) e 5.3 (o emit_marked com len(CODE) é
         recusado pelo patch protegido; os dois break são remendados).
Repetibilidade: tudo roda duas vezes; os resultados têm de ser idênticos.

Todo programa aceito também passa pelo verificador estático da pilha
(lab3_gerador.stack_check): um desbalanceamento seria erro de compilação.

Uso:
    python3 testes_integracao.py                    # tudo (referência em Java)
    python3 testes_integracao.py --sem-referencia
    python3 testes_integracao.py --uma-vez
Código de saída: 0 se tudo passou.
"""

import contextlib
import glob
import io
import os
import re
import subprocess
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
UC_EXAMPLES = os.path.join(ROOT, 'uc-full', 'examples')
LAB1 = os.path.join(ROOT, 'lab1_tds')
LAB2 = os.path.join(ROOT, 'lab2_semantica')

sys.path.insert(0, HERE)
sys.path.insert(0, LAB1)
import lab3_gerador as L    # noqa: E402
import comparar             # noqa: E402  (MEPA oficial: run_mepa, describe_run, normalize)
import ref_uc               # noqa: E402  (compilador de referência)

PARSER = L.build_parser()   # um parser só, para todos os programas

FIB = os.path.join(HERE, 'fib.uc')
FIB_CASOS = [("1", "1 1"), ("10", "10 55"), ("20", "20 6765")]

# Tabela da Seção 6 do Lab 2: arquivo -> trecho esperado.
ERROS_REF = {
    'undeclared_var.uc': 'nao declarada', 'redeclared_var.uc': 'redeclarada',
    'type_mismatch.uc': 'incompatíveis', 'break_outside_loop.uc': 'break fora',
    'comentario_nao_fechado.uc': 'comentário não fechado',
    'expoente_sem_digitos.uc': 'expoente sem dígitos',
    'tokens_after_block.uc': 'token inesperado',
}

# Programas do Lab 1 cuja execução MUDA de propósito no Lab 3.
MUDANCAS_ESPERADAS = {
    'limitacao_nosso_amem_if.uc': ('10', "o bloco pulado pelo if agora pula AMEM "
                                         "e DMEM juntos; o Lab 1 imprimia 14"),
}

DIRECTIVE = re.compile(r'^\s*//\s*(espera|saida|entrada|contem|rastro|execucao):\s*(.*?)\s*$')


def plain(text):
    nfkd = unicodedata.normalize('NFKD', text)
    return ''.join(c for c in nfkd if not unicodedata.combining(c)).lower()


def first_line(text):
    return text.splitlines()[0] if text else ''


def read(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        return f.read()


def directives(path):
    d = {'contem': [], 'rastro': [], 'execucao': []}
    for line in read(path).splitlines():
        m = DIRECTIVE.match(line)
        if m:
            key, value = m.groups()
            if key in ('contem', 'rastro', 'execucao'):
                d[key].append(value)
            else:
                d[key] = value
    if 'saida' in d:                       # formato do Lab 2
        d['execucao'].append(f"{d.get('entrada', '')} -> {d['saida']}")
    return d


# --- Compiladores e MEPA ------------------------------------------------------

def ours(text, mode='backpatch', trace=False):
    """Nosso compilador, no mesmo processo: (aceito?, código ou mensagem, rastro)."""
    buf = io.StringIO()
    L.TRACE = trace
    try:
        with contextlib.redirect_stderr(buf):
            code = L.compile_source(text, mode=mode, parser=PARSER)
        return True, "\n".join(code) + "\n", buf.getvalue()
    except L.CompileError as e:
        return False, str(e), buf.getvalue()
    finally:
        L.TRACE = False


def same_run(a, b):
    """Duas execuções equivalentes: mesmos valores, e as duas com ou sem erro.

    (Programas com float falham no MEPA nos dois compiladores -- o MEPA 5.0 não
    tem constantes reais --, com o número da linha do erro diferente.)
    """
    va, _, ea = a.partition(' ERRO:')
    vb, _, eb = b.partition(' ERRO:')
    return va.split() == vb.split() and bool(ea) == bool(eb)


def short(run, limit=12):
    """Resumo de uma execução longa (a referência não implementa break e
    roda até o limite de 10000 instruções do MEPA)."""
    if run is None:
        return run
    values, sep, err = run.partition(' ERRO:')
    vals = values.split()
    if len(vals) > limit:
        values = ' '.join(vals[:limit]) + f" ... ({len(vals)} valores)"
    return values + (sep + err if sep else '')


def mepa(code, entrada):
    vals, _count, errs = comparar.run_mepa(code, entrada.replace(',', ' ') + "\n")
    return " ".join(vals) + (f" ERRO: {' / '.join(errs)}" if errs else '')


_CACHE = {}


def cached(key, fn):
    if key not in _CACHE:
        _CACHE[key] = fn()
    return _CACHE[key]


class Reference:
    def __init__(self, enabled):
        self.enabled, self.reason = enabled, 'desligada (--sem-referencia)'

    def compile(self, path):
        if not self.enabled:
            return None
        try:
            return cached(('ref', path), lambda: ref_uc.compile_ref(path))
        except (OSError, subprocess.CalledProcessError) as e:
            self.enabled, self.reason = False, f'indisponível ({e})'
            return None

    def run(self, path, entrada):
        """Saída da referência no MEPA, ou None se ela não compilou / está desligada."""
        res = self.compile(path)
        if res is None or res[0] != 0:
            return None
        return cached(('refrun', path, entrada),
                      lambda: mepa(ref_uc.to_mepa(res[1]), entrada))

    def verdict(self, path):
        res = self.compile(path)
        if res is None:
            return f'(referência {self.reason})'
        return 'aceito' if res[0] == 0 else res[2]


def lab1_run(path, entrada):
    """O lab1_tds.py como oráculo de regressão (resultado guardado em cache)."""
    def go():
        r = subprocess.run([sys.executable, os.path.join(LAB1, 'lab1_tds.py'), path],
                           capture_output=True, text=True, encoding='utf-8')
        if r.returncode != 0:
            return 'rejeita: ' + first_line(r.stderr.strip())
        return mepa(r.stdout, entrada)
    return cached(('lab1', path, entrada), go)


# --- Verificação de um programa com diretivas ----------------------------------

def check_program(path, d, ref=None):
    """Confere um programa contra as diretivas; devolve (ok, resumo, problemas, ref)."""
    expect = d.get('espera', 'aceito')
    ok_c, out, trace = ours(read(path), trace=bool(d['rastro']))
    problems, runs = [], []
    if plain(expect) == 'aceito':
        if not ok_c:
            problems.append(f"rejeitado: {first_line(out)}")
        else:
            for piece in d['contem']:
                if piece not in out:
                    problems.append(f"código sem \"{piece}\"")
            for piece in d['rastro']:
                if " ".join(piece.split()) not in " ".join(trace.split()):
                    problems.append(f"rastro sem \"{piece}\"")
            for ex in d['execucao']:
                entrada, _, saida = ex.partition('->')
                got = mepa(out, entrada.strip())
                runs.append(f"[{entrada.strip()}] -> {got}")
                if got.split() != saida.split():
                    problems.append(f"entrada [{entrada.strip()}]: MEPA deu [{got}], "
                                    f"esperado [{saida.strip()}]")
        summary = 'aceito' + (f"; MEPA {'; '.join(runs)}" if runs else '')
    else:
        summary = first_line(out) if not ok_c else 'ACEITO'
        if ok_c:
            problems.append("aceito, mas deveria ser rejeitado")
        elif plain(expect) not in plain(out):
            problems.append(f"mensagem diferente da esperada (\"{expect}\")")
    ref_text = None
    if ref is not None:
        verdict = ref.verdict(path)
        if verdict == 'aceito' and d['execucao'] and ref.enabled:
            ref_runs = [f"[{ex.partition('->')[0].strip()}] -> "
                        f"{short(ref.run(path, ex.partition('->')[0].strip()))}"
                        for ex in d['execucao']]
            ref_text = 'aceito; MEPA ' + '; '.join(ref_runs)
        else:
            ref_text = verdict
    return not problems, summary, problems, ref_text


# --- Parte 1: Fibonacci --------------------------------------------------------

def parte1(ref, out):
    out("PARTE 1 - Fibonacci, o teste integrador (Seção 6)\n")
    results = []
    r = subprocess.run([sys.executable, os.path.join(HERE, 'lab3_gerador.py'), FIB],
                       capture_output=True, text=True, encoding='utf-8')
    if r.returncode != 0:
        out(f"  [FALHOU] fib.uc não compilou: {r.stderr.strip()}")
        return [('fib.uc', False, r.stderr.strip())]
    out(f"  $ python3 lab3_gerador.py fib.uc > mvpOutput.txt   "
        f"({len(r.stdout.splitlines())} linhas)")
    for entrada, esperado in FIB_CASOS:
        got = mepa(r.stdout, entrada)
        ok = got.split() == esperado.split()
        results.append((f"fib {entrada}", ok, got))
        refgot = ref.run(FIB, entrada)
        reftxt = f"   | referência: [{short(refgot)}]" if refgot is not None else ''
        out(f"  [{'OK' if ok else 'FALHOU'}] echo {entrada:2} | mepa_pt.py -> [{got}]"
            f"   esperado [{esperado}]{reftxt}")
    res = ref.compile(FIB)
    if res is not None and res[0] == 0:
        a = comparar.normalize(r.stdout, drop_dmem=True)
        b = comparar.normalize(res[1], drop_dmem=True)
        same = a == b
        out(f"  Código x referência (sem comentários, temp e DMEM; rótulos "
            f"renumerados): {'igual' if same else 'difere'} "
            f"({len(a)} x {len(b)} instruções)")
    passed = sum(ok for _, ok, _ in results)
    out(f"\n  Resultado: {passed}/{len(results)}\n")
    return results


# --- Parte 2: controle de fluxo ------------------------------------------------

def parte2(ref, out):
    out("PARTE 2 - controle de fluxo com backpatch (exemplos/)\n")
    results = []
    for path in sorted(glob.glob(os.path.join(HERE, 'exemplos', '*.uc'))):
        name = os.path.basename(path)
        ok, summary, problems, ref_text = check_program(path, directives(path), ref)
        results.append((name, ok, summary))
        out(f"  [{'OK' if ok else 'FALHOU'}] {name:24} {summary}")
        out(f"         referência: {ref_text}")
        for prob in problems:
            out(f"         !! {prob}")
    passed = sum(ok for _, ok, _ in results)
    out(f"\n  Resultado: {passed}/{len(results)}\n")
    return results


# --- Parte 3: regressão dos Labs 1 e 2 -----------------------------------------

def parte3(_ref, out):
    out("PARTE 3 - regressão: os casos dos Labs 1 e 2\n")
    results = []
    lab2_files = sorted(glob.glob(os.path.join(LAB2, 'exemplos', '*.uc')))
    for path in lab2_files:
        ok, summary, problems, _ = check_program(path, directives(path))
        results.append((f"lab2/{os.path.basename(path)}", ok, summary))
        if not ok:
            out(f"  [FALHOU] lab2/{os.path.basename(path)}: {'; '.join(problems)}")
    p2 = sum(ok for _, ok, _ in results)
    out(f"  Lab 2 (diretivas espera/saida/contem/rastro): {p2}/{len(lab2_files)}")

    lab1_files = sorted(glob.glob(os.path.join(LAB1, 'exemplos', '*.uc')))
    lab1_results = []
    for path in lab1_files:
        name = os.path.basename(path)
        entrada = directives(path).get('entrada', '')
        before = lab1_run(path, entrada)
        ok_c, out_c, _ = ours(read(path))
        after = mepa(out_c, entrada) if ok_c else 'rejeita: ' + first_line(out_c)
        if name in MUDANCAS_ESPERADAS:
            expected, why = MUDANCAS_ESPERADAS[name]
            ok = after == expected
            out(f"  [{'OK' if ok else 'FALHOU'}] lab1/{name}: Lab 1 [{before}] -> "
                f"Lab 3 [{after}] (mudança esperada: {why})")
        else:
            ok = before == after
            if not ok:
                out(f"  [FALHOU] lab1/{name}: Lab 1 [{before}] x Lab 3 [{after}]")
        lab1_results.append((f"lab1/{name}", ok, after))
    p1 = sum(ok for _, ok, _ in lab1_results)
    out(f"  Lab 1 (mesma execução ou mesma mensagem do lab1_tds.py): {p1}/{len(lab1_files)}")
    results += lab1_results
    passed = sum(ok for _, ok, _ in results)
    out(f"\n  Resultado: {passed}/{len(results)}\n")
    return results


# --- Parte 4: uc-full ----------------------------------------------------------

def parte4(ref, out):
    out("PARTE 4 - uc-full: 7 erros e 13 válidos\n")
    results = []
    for path in sorted(glob.glob(os.path.join(UC_EXAMPLES, 'errors', '*.uc'))):
        name = os.path.basename(path)
        ok_c, msg, _ = ours(read(path))
        ok = not ok_c and plain(ERROS_REF[name]) in plain(msg)
        results.append((name, ok, msg))
        out(f"  [{'OK' if ok else 'FALHOU'}] {name:26} {first_line(msg)}")
    for path in sorted(glob.glob(os.path.join(UC_EXAMPLES, '*.uc'))):
        name = os.path.basename(path)
        ok_c, code, _ = ours(read(path))
        if not ok_c:
            results.append((name, False, code))
            out(f"  [FALHOU] {name:26} rejeitado: {first_line(code)}")
            continue
        got = mepa(code, '')
        refgot = ref.run(path, '')
        ok = refgot is None or same_run(got, refgot)
        results.append((name, ok, got))
        tail = f" | referência [{short(refgot)}]" if refgot is not None else ''
        out(f"  [{'OK' if ok else 'FALHOU'}] {name:26} MEPA [{got}]{tail}")
    passed = sum(ok for _, ok, _ in results)
    out(f"\n  Resultado: {passed}/{len(results)}\n")
    return results


# --- Parte 5: desafios ---------------------------------------------------------

def parte5(_ref, out):
    out("PARTE 5 - Desafios 5.1 e 5.3\n")
    results = []
    files = (sorted(glob.glob(os.path.join(HERE, 'exemplos', '*.uc')))
             + sorted(glob.glob(os.path.join(LAB2, 'exemplos', '*.uc'))) + [FIB])
    same = total = 0
    for path in files:
        ok_b, code_b, _ = ours(read(path), mode='backpatch')
        if not ok_b:
            continue
        ok_r, code_r, _ = ours(read(path), mode='rotulos')
        total += 1
        eq = ok_r and comparar.normalize(code_b) == comparar.normalize(code_r)
        same += eq
        if not eq:
            out(f"  [FALHOU] 5.1 {os.path.basename(path)}: as duas técnicas diferem")
    results.append(("5.1", same == total, f"{same}/{total}"))
    out(f"  [{'OK' if same == total else 'FALHOU'}] 5.1: backpatch e pilha de rótulos geram "
        f"as mesmas instruções em {same}/{total} programas aceitos")

    text = read(os.path.join(HERE, 'exemplos', 'dois_breaks.uc'))

    def emit_marked_ia(op, comment=None):
        L._append(op, None, comment)
        return len(L.CODE)                  # (A) do Desafio 5.3

    saved = L.emit_marked
    L.emit_marked = emit_marked_ia
    try:
        ok_ia, msg_ia, _ = ours(text)
    finally:
        L.emit_marked = saved
    ok = not ok_ia and 'não é desvio' in msg_ia
    results.append(("5.3 (A)", ok, msg_ia))
    out(f"  [{'OK' if ok else 'FALHOU'}] 5.3: emit_marked com len(CODE) é recusado: "
        f"{first_line(msg_ia)}")

    ok_c, code, _ = ours(text)
    lines = code.splitlines()
    breaks = [ln.split()[1] for ln in lines if ln.strip().endswith('; break')]
    exit_of_loop = next(ln.split()[1] for ln in lines
                        if ln.split()[0] == 'DSVF' or ln.split()[1:2] == ['DSVF'])
    ok = ok_c and len(breaks) == 2 and set(breaks) == {exit_of_loop}
    results.append(("5.3 breaks", ok, ' '.join(breaks)))
    out(f"  [{'OK' if ok else 'FALHOU'}] 5.3: os {len(breaks)} break de dois_breaks.uc vão "
        f"para {', '.join(sorted(set(breaks)))}, a saída do laço ({exit_of_loop})")
    passed = sum(ok for _, ok, _ in results)
    out(f"\n  Resultado: {passed}/{len(results)}\n")
    return results


PARTS = [parte1, parte2, parte3, parte4, parte5]
NAMES = ['Fibonacci', 'controle de fluxo', 'regressão', 'uc-full', 'desafios']


def main(argv):
    ref = Reference('--sem-referencia' not in argv)
    print("Testes de integração do Lab 3 -- lab3_gerador.py\n")
    first = [part(ref, print) for part in PARTS]
    totals = [(sum(ok for _, ok, _ in r), len(r)) for r in first]
    all_ok = all(p == n for p, n in totals)
    if '--uma-vez' not in argv:
        second = [part(ref, lambda *_: None) for part in PARTS]
        same = first == second
        print(f"Repetibilidade: 2 execuções, resultados {'idênticos' if same else 'DIFERENTES'}")
        all_ok = all_ok and same
    print("RESUMO: " + " | ".join(f"{n} {p}/{t}" for n, (p, t) in zip(NAMES, totals))
          + f" | {'TUDO OK' if all_ok else 'HÁ FALHAS'}")
    return 0 if all_ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
