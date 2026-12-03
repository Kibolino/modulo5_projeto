#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bateria_erros.py -- banco de testes automatizado do Lab 2 (Seção 6.1).

Parte 1  Os 7 programas de erro da referência (uc-full/examples/errors):
         cada um tem de ser REJEITADO com a mensagem esperada (tabela da
         Seção 6). Mostra, caso a caso, a saída do nosso compilador e a do
         compilador de referência -- o item 2 da entrega (Seção 8).
Parte 2  Os 13 programas válidos da referência (uc-full/examples) continuam
         compilando, e a execução no MEPA 5.0 oficial dá o mesmo resultado
         que o código da referência.
Parte 3  Casos próprios em exemplos/: cada arquivo declara o que espera em
         comentários no início:
             // espera: aceito            ou   // espera: <trecho da mensagem>
             // saida: 1 2 3              (valores impressos no MEPA)
             // entrada: 4 5              (dados para read)
             // contem: <trecho>          (deve aparecer no código gerado)
             // rastro: <trecho>          (deve aparecer em --tipos)
         Inclui os casos dos Desafios 6.1 (char) e 6.4 (erros da regra da IA).
Parte 4  Desafio 6.4 -- promoção de tipos: os 4 operadores aritméticos nos 16
         pares de tipos básicos (64 verificações) têm de dar max_type, ou
         erro quando um lado não é numérico. Mostra, para o +, o que a regra
         proposta pela IA (Seção 7.4) faria, e confere o nosso veredito nos
         programas da auditoria (desafios/auditoria_expr_plus.py).
Repetibilidade: a bateria inteira roda duas vezes e os resultados têm de
ser idênticos (critério "Você conseguiu?" da Seção 6).

As mensagens são comparadas sem acento e sem maiúsculas: "nao declarada"
casa com "não declarada".

Uso:
    python3 bateria_erros.py                    # tudo, com a referência (Java)
    python3 bateria_erros.py --sem-referencia   # não roda o compilador Java
    python3 bateria_erros.py --uma-vez          # pula a 2ª execução
Código de saída: 0 se tudo passou, 1 caso contrário.
"""

import glob
import os
import re
import subprocess
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
COMPILER = os.path.join(HERE, 'lab2_semantica.py')
UC_EXAMPLES = os.path.join(ROOT, 'uc-full', 'examples')

# Ferramentas do Lab 1: MEPA oficial e o driver do compilador de referência.
sys.path.insert(0, os.path.join(ROOT, 'lab1_tds'))
import comparar   # noqa: E402  (run_mepa, describe_run)
import ref_uc     # noqa: E402  (compile_ref, to_mepa)

# Tabela da Seção 6: arquivo -> (trecho esperado, fase).
ESPERADOS = {
    'undeclared_var.uc': ('nao declarada', 'semântica'),
    'redeclared_var.uc': ('redeclarada', 'semântica'),
    'type_mismatch.uc': ('incompatíveis', 'semântica'),
    'break_outside_loop.uc': ('break fora', 'semântica'),
    'comentario_nao_fechado.uc': ('comentário não fechado', 'léxica'),
    'expoente_sem_digitos.uc': ('expoente sem dígitos', 'léxica'),
    'tokens_after_block.uc': ('token inesperado', 'sintática'),
}

DIRECTIVE = re.compile(r'^\s*//\s*(espera|saida|entrada|contem|rastro):\s*(.*?)\s*$')


def plain(text):
    """Sem acentos e em minúsculas, para comparar mensagens."""
    nfkd = unicodedata.normalize('NFKD', text)
    return ''.join(c for c in nfkd if not unicodedata.combining(c)).lower()


def run_ours(path, tipos=False):
    cmd = [sys.executable, COMPILER] + (['--tipos'] if tipos else []) + [path]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout, r.stderr.strip()


class Reference:
    """Compilador de referência; desliga-se sozinho se o Java faltar."""

    def __init__(self, enabled):
        self.enabled, self.reason = enabled, 'desligada (--sem-referencia)'

    def compile(self, path):
        if not self.enabled:
            return None
        try:
            return ref_uc.compile_ref(path)
        except (OSError, subprocess.CalledProcessError) as e:
            self.enabled, self.reason = False, f'indisponível ({e})'
            return None

    def describe(self, path):
        res = self.compile(path)
        if res is None:
            return f'(referência {self.reason})'
        rc, _code, err = res
        return 'aceito' if rc == 0 else err


def phase_of(message):
    m = plain(message)
    if 'erro semantico' in m or 'nao declarada' in m:
        return 'semântica'
    if 'erro de sintaxe' in m:
        return 'sintática'
    return 'léxica'


def first_line(text):
    return text.splitlines()[0] if text else ''


# --- Parte 1 ------------------------------------------------------------------

def parte1(ref, out):
    out("PARTE 1 - os 7 programas de erro da referência (Seção 6)\n")
    results = []
    for path in sorted(glob.glob(os.path.join(UC_EXAMPLES, 'errors', '*.uc'))):
        name = os.path.basename(path)
        expected, phase = ESPERADOS.get(name, (None, '?'))
        rc, _code, err = run_ours(path)
        ok = rc != 0 and expected is not None and plain(expected) in plain(err)
        results.append((name, ok, first_line(err)))
        out(f"  [{'OK' if ok else 'FALHOU'}] {name}   fase: {phase}   esperado: \"{expected}\"")
        out(f"      nosso:      {first_line(err) if rc else 'ACEITO (deveria rejeitar)'}")
        out(f"      referência: {ref.describe(path)}")
        out("")
    passed = sum(ok for _, ok, _ in results)
    out(f"  Resultado: {passed}/{len(ESPERADOS)}\n")
    return results


# --- Parte 2 ------------------------------------------------------------------

def parte2(ref, out):
    out("PARTE 2 - os 13 programas válidos da referência continuam compilando\n")
    results = []
    for path in sorted(glob.glob(os.path.join(UC_EXAMPLES, '*.uc'))):
        name = os.path.basename(path)
        rc, code, err = run_ours(path)
        if rc != 0 or not code.rstrip().endswith('FIM'):
            results.append((name, False, err))
            out(f"  [FALHOU] {name}: {first_line(err) or 'código sem FIM'}")
            continue
        vals, count, errs = comparar.run_mepa(code)
        line = f"MEPA nosso {comparar.describe_run(vals, count, errs)}"
        ok = True
        res = ref.compile(path)
        if res is not None and res[0] == 0:
            r_vals, r_count, r_errs = comparar.run_mepa(ref_uc.to_mepa(res[1]))
            same = vals == r_vals and bool(errs) == bool(r_errs)
            ok = same
            line += f" | referência {comparar.describe_run(r_vals, r_count, r_errs)}"
            line += " | igual" if same else " | DIFERENTE"
        results.append((name, ok, vals))
        out(f"  [{'OK' if ok else 'FALHOU'}] {name:26} {line}")
    passed = sum(ok for _, ok, _ in results)
    out(f"\n  Resultado: {passed}/{len(results)} compilam"
        + (" com a mesma execução da referência" if ref.enabled else "") + "\n")
    out("  (float: o MEPA 5.0 só aceita constantes inteiras, então CRCT 3.14 é"
        " recusado nos dois compiladores)\n")
    return results


# --- Parte 3 ------------------------------------------------------------------

def directives(path):
    d = {'contem': [], 'rastro': []}
    with open(path, encoding='utf-8') as f:
        for line in f:
            m = DIRECTIVE.match(line)
            if m:
                key, value = m.groups()
                if key in ('contem', 'rastro'):
                    d[key].append(value)
                else:
                    d[key] = value
    return d


def parte3(ref, out):
    out("PARTE 3 - casos próprios (exemplos/)\n")
    results = []
    for path in sorted(glob.glob(os.path.join(HERE, 'exemplos', '*.uc'))):
        name = os.path.basename(path)
        d = directives(path)
        expect = d.get('espera', 'aceito')
        rc, code, err = run_ours(path, tipos=bool(d['rastro']))
        problems = []
        if plain(expect) == 'aceito':
            if rc != 0:
                problems.append(f"rejeitado: {first_line(err)}")
            for piece in d['contem']:
                if piece not in code:
                    problems.append(f"código sem \"{piece}\"")
            for piece in d['rastro']:
                if " ".join(piece.split()) not in " ".join(err.split()):
                    problems.append(f"rastro sem \"{piece}\"")
            got = 'aceito'
            if rc == 0 and 'saida' in d:
                entrada = d.get('entrada', '').replace(',', ' ') + "\n"
                vals, _count, errs = comparar.run_mepa(code, entrada)
                got += f", MEPA [{' '.join(vals)}]"
                if vals != d['saida'].split() or errs:
                    problems.append(f"MEPA deu {vals} {errs}, esperado {d['saida']}")
            if rc == 0 and d['contem']:
                got += ", código contém " + ", ".join(f'"{c}"' for c in d['contem'])
        else:
            got = first_line(err) if rc else 'ACEITO'
            if rc == 0:
                problems.append("aceito, mas deveria ser rejeitado")
            elif plain(expect) not in plain(err):
                problems.append(f"mensagem diferente da esperada (\"{expect}\")")
        ok = not problems
        results.append((name, ok, got))
        tag = 'OK' if ok else 'FALHOU'
        fase = '' if plain(expect) == 'aceito' or rc == 0 else f" ({phase_of(err)})"
        out(f"  [{tag}] {name:30} {got}{fase}")
        out(f"         referência: {ref.describe(path)}")
        for prob in problems:
            out(f"         !! {prob}")
    passed = sum(ok for _, ok, _ in results)
    out(f"\n  Resultado: {passed}/{len(results)}\n")
    return results


# --- Parte 4 ------------------------------------------------------------------

def parte4(out):
    out("PARTE 4 - Desafio 6.4: promoção de tipos (4 operadores x 16 pares)\n")
    sys.path.insert(0, os.path.join(HERE, 'desafios'))
    import auditoria_expr_plus as A          # importa só quando a parte roda

    results = []
    for op in '+-*/':
        for a in A.BASICS:
            for b in A.BASICS:
                expected = A.L.max_type(a, b)
                got, msg = A.our_type(a, b, op)
                if expected is None:
                    ok = got is None and 'incompatíveis' in msg
                else:
                    ok = got == str(expected)
                results.append((f"{a} {op} {b}", ok, got))
                if op == '+':
                    ai = A.ia_type(a, b)
                    exp_s = str(expected) if expected else 'erro'
                    got_s = got if got else 'erro'
                    ai_s = str(ai) + ('  <- aceita indevidamente' if expected is None
                                      else '')
                    out(f"  [{'OK' if ok else 'FALHOU'}] {f'{a} + {b}':14} "
                        f"esperado {exp_s:6} nosso {got_s:6} | regra da IA: {ai_s}")
    for op in '-*/':
        part = [r for r in results if f" {op} " in r[0]]
        out(f"  operador {op}: {sum(ok for _, ok, _ in part)}/{len(part)} pares corretos")
    for name, ok, got in results:
        if not ok:
            out(f"  !! {name}: nosso deu {got}")

    out("\n  Programas da auditoria (nosso compilador x regra da IA no +):")
    for title, src, expected in A.PROGRAMAS:
        accepted, text, _ = A.compile_with(A.OUR_PARSER, src)
        ai_accepted, ai_text, _ = A.compile_with(A.AI_PARSER, src)
        ok = accepted == (expected == 'aceita')
        ours = 'aceita' if accepted else first_line(text)
        ia = 'aceita' if ai_accepted else first_line(ai_text)
        results.append((title, ok, ours))
        out(f"  [{'OK' if ok else 'FALHOU'}] {title}")
        out(f"         nosso: {ours}")
        out(f"         IA:    {ia}")
    passed = sum(ok for _, ok, _ in results)
    out(f"\n  Resultado: {passed}/{len(results)}\n")
    return results


def run_all(ref, out):
    return parte1(ref, out), parte2(ref, out), parte3(ref, out), parte4(out)


def main(argv):
    ref = Reference('--sem-referencia' not in argv)
    print("Bateria do Lab 2 -- lab2_semantica.py\n")
    first = run_all(ref, print)

    totals = [(sum(ok for _, ok, _ in part), len(part)) for part in first]
    all_ok = all(p == n for p, n in totals)

    if '--uma-vez' not in argv:
        second = run_all(ref, lambda *_: None)     # 2ª execução, silenciosa
        same = first == second
        print(f"Repetibilidade: 2 execuções, resultados "
              f"{'idênticos' if same else 'DIFERENTES'}")
        all_ok = all_ok and same

    p1, p2, p3, p4 = totals
    print(f"RESUMO: erros da referência {p1[0]}/{p1[1]} | válidos {p2[0]}/{p2[1]}"
          f" | casos próprios {p3[0]}/{p3[1]} | promoção (6.4) {p4[0]}/{p4[1]}"
          f" | {'TUDO OK' if all_ok else 'HÁ FALHAS'}")
    return 0 if all_ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
