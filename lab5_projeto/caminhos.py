# -*- coding: utf-8 -*-
"""
caminhos.py onde está cada parte do projeto, e o sys.path para importa elas.
Todo script do Módulo 5 importa este módulo antes de qualquer outro. Ele:
põe o PLY embutido na frente do sys.path, para
que a interface rode sem pip install e sempre com a mesma versão;
dá acesso ao compilador do Lab 3, que é importado
como está;
dá acesso ao MEPA 5 e às ferramentas de
comparação do Lab 1;
desliga os arquivos .pyc, para que rodar a interface não deixe
pycache nas pastas dos laboratórios.
"""

import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)

VENDOR = os.path.join(AQUI, 'vendor')                 # PLY 3.11 embutido
WEB = os.path.join(AQUI, 'web')                       # a página da interface
EXEMPLOS = os.path.join(AQUI, 'exemplos')             # programas de demonstração
SAIDAS = os.path.join(AQUI, 'saidas')                 # evidências geradas

LAB3 = os.path.join(RAIZ, 'lab3_gerador')             # o compilador
LAB3_COMPILADOR = os.path.join(LAB3, 'lab3_gerador.py')
LAB1 = os.path.join(RAIZ, 'lab1_tds')                 # comparar.py, ref_uc.py
MEPA_DIR = os.path.join(LAB1, 'mepa')                 # MEPA 5
MEPA_PT = os.path.join(MEPA_DIR, 'mepa_pt.py')
CORPUS = os.path.join(RAIZ, 'uc-full', 'examples')    # 13 válidos + errors/ (7)


def configurar():
    """Ajusta o sys.path: vendor primeiro, depois os labs."""
    sys.dont_write_bytecode = True
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'       # vale para os subprocessos
    os.environ['PYTHONIOENCODING'] = 'utf-8'           # subprocessos escrevem em UTF-8
    for pasta in (MEPA_DIR, LAB1, LAB3, VENDOR):       # o último fica na frente
        while pasta in sys.path:
            sys.path.remove(pasta)
        sys.path.insert(0, pasta)


def ambiente_subprocesso():
    """
    Variáveis de ambiente para rodar o CLI do compilador num subprocesso.
    O subprocesso também precisa achar o PLY embutido, e não vai gravar .
    pyc nas pastas do repositório.
    """
    env = dict(os.environ)
    partes = [VENDOR] + [p for p in env.get('PYTHONPATH', '').split(os.pathsep) if p]
    env['PYTHONPATH'] = os.pathsep.join(partes)
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    env['PYTHONIOENCODING'] = 'utf-8'
    return env


configurar()
