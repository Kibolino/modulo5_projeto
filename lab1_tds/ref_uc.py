#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ref_uc.py -- roda o compilador µC de REFERÊNCIA (../uc-full) pela linha de
comando, para comparar com o lab1_tds.py (Seção 11.2 do roteiro).

Uso:
    python3 ref_uc.py programa.uc            # código exatamente como a referência gera
    python3 ref_uc.py --mepa programa.uc     # já convertido para o MEPA 5.0

Na primeira execução, compila o uc-full (make) e o driver
ferramentas/RefCompile.java. Requer JDK 8+ (javac e java).

A referência escreve o rótulo numa linha própria ("L1:"), mas o MEPA 5.0
exige rótulo e instrução na mesma linha. Com --mepa, cada rótulo é juntado à
instrução seguinte -- é o passo de conversão da Seção 11.1. Diferente do
awk do roteiro, quando dois rótulos ficam seguidos o primeiro recebe um NADA,
em vez de ser descartado.
"""

import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
UC_FULL = os.path.normpath(os.path.join(HERE, '..', 'uc-full'))
UC_BIN = os.path.join(UC_FULL, 'bin')
TOOLS = os.path.join(HERE, 'ferramentas')
BUILD = os.path.join(TOOLS, 'build')
DRIVER_SRC = os.path.join(TOOLS, 'RefCompile.java')
DRIVER_CLASS = os.path.join(BUILD, 'RefCompile.class')

LABEL_ONLY = re.compile(r'^\s*(L\d+):\s*$')


def _newer(src, dst):
    return not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst)


def build():
    """Compila o uc-full e o driver, se ainda não estiverem compilados."""
    if not os.path.isdir(os.path.join(UC_BIN, 'parser')):
        subprocess.run(['make', '-s', '-C', UC_FULL], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if _newer(DRIVER_SRC, DRIVER_CLASS):
        os.makedirs(BUILD, exist_ok=True)
        subprocess.run(['javac', '-nowarn', '-cp', UC_BIN, '-d', BUILD, DRIVER_SRC],
                       check=True, stderr=subprocess.DEVNULL)


def compile_ref(path):
    """Devolve (código de saída, código gerado, mensagem de erro)."""
    build()
    tmp = os.path.join(BUILD, 'run')   # o Parser grava mvpOutput.txt no cwd
    os.makedirs(tmp, exist_ok=True)
    env = dict(os.environ)
    # Variáveis que fazem a JVM imprimir "Picked up ..." no stderr e
    # misturar esse aviso com a mensagem de erro do compilador.
    for var in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS', 'JDK_JAVA_OPTIONS'):
        env.pop(var, None)
    proc = subprocess.run(
        ['java', '-Djava.awt.headless=true', '-cp',
         os.pathsep.join([UC_BIN, BUILD]), 'RefCompile', os.path.abspath(path)],
        cwd=tmp, capture_output=True, text=True, encoding='utf-8', env=env)
    err = "\n".join(line for line in proc.stderr.splitlines()
                    if not line.startswith('Picked up '))
    return proc.returncode, proc.stdout, err.strip()


def to_mepa(code):
    """Junta cada rótulo isolado à instrução seguinte (formato MEPA 5.0)."""
    out, pending = [], None
    for line in code.splitlines():
        m = LABEL_ONLY.match(line)
        if m:
            if pending:
                out.append(f"{pending}: NADA")
            pending = m.group(1)
        elif pending and line.strip():
            out.append(f"{pending}: {line.strip()}")
            pending = None
        else:
            out.append(line)
    if pending:
        out.append(f"{pending}: NADA")
    return "\n".join(out) + "\n"


def main(argv):
    mepa = '--mepa' in argv
    args = [a for a in argv if a != '--mepa']
    if len(args) != 1:
        print("uso: python3 ref_uc.py [--mepa] programa.uc", file=sys.stderr)
        return 2
    rc, code, err = compile_ref(args[0])
    if rc != 0:
        print(err, file=sys.stderr)
        return 1
    sys.stdout.write(to_mepa(code) if mepa else code)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
