#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
comparar_referencia.py -- comparação sistemática do lab3_gerador.py com o
compilador de referência (critério de avaliação do Lab 3), reaproveitando o
comparar.py do Lab 1 com o nosso compilador no lugar do lab1_tds.py.

Para cada programa: compila com os dois, compara as instruções (sem
comentários nem a linha "temp (ponteiro)", rótulos renumerados; o resumo
diz se a única diferença são os DMEM) e executa os dois no MEPA 5.0.

Uso:  python3 comparar_referencia.py fib.uc exemplos/*.uc ../uc-full/examples/*.uc
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'lab1_tds'))

import comparar  # noqa: E402

comparar.OURS = os.path.join(HERE, 'lab3_gerador.py')

if __name__ == '__main__':
    sys.exit(comparar.main(sys.argv[1:]))
