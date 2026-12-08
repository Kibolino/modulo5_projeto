# -*- coding: utf-8 -*-
"""
mepa_passos.py -- execução instrução a instrução com o MEPA 5.0 OFICIAL.

Nada do interpretador é reimplementado. O programa é carregado pelas funções
do próprio mepa_defs (inputProgram, fixArgs, makeMepa), e cada instrução é
executada pela função correspondente do mepa_interp ("ldct(5)", "jmpf(12)"...),
no namespace dele, como faz o laço de execute(). Entre uma instrução e a
seguinte, o estado da máquina (i, s e a memória M) é lido e anotado.

Para anotar as escritas sem copiar a memória a cada passo, M é uma subclasse
de list que registra os índices escritos. Ela se comporta exatamente como a
lista do interpretador oficial (mesmo tamanho, mesmas operações).

Mensagens de erro, limite de instruções (10000) e tamanho máximo do
programa (500) são os do mepa_pt.py com as opções padrão, para que a
execução na interface seja a mesma da linha de comando.

Resultado de executar(codigo, entrada):
  carregou      False se o MEPA recusou o programa ao carregar
  passos        [{i, s, w, o}]: i = instrução executada; s = topo depois
                dela; w = escritas [[endereço, valor, tipo], ...];
                o = texto impresso (só em IMPR)
  saida         valores impressos (lista de textos), como no stdout oficial
  erro          '' ou a mensagem do MEPA oficial
  executadas    instruções executadas com sucesso (o contador do oficial)
  parou         True se chegou ao PARA
"""

import io
import os
import sys
import threading

import caminhos

TRAVA = threading.RLock()     # mepa_interp guarda o estado em variáveis de módulo
LIMITE = 10000                # padrão do mepa_pt.py (--limit)


def _importa_mepa():
    """mepa_defs escolhe as instruções em português olhando o nome do script
    (sys.argv[0] termina em "mepa_pt.py"). Fingimos esse nome só durante a
    importação."""
    if 'mepa_defs' in sys.modules:
        import mepa_defs
        import mepa_interp
        return mepa_defs, mepa_interp
    if not sys.argv:
        sys.argv.append('')
    original = sys.argv[0]
    sys.argv[0] = caminhos.MEPA_PT
    try:
        import mepa_defs
        import mepa_interp
    finally:
        sys.argv[0] = original
    if mepa_defs.END_INSTR != 'FIM':
        raise ImportError("mepa_defs foi carregado com as instruções em inglês")
    return mepa_defs, mepa_interp


mepa_defs, mepa_interp = _importa_mepa()


class Memoria(list):
    """A memória M do MEPA, anotando cada posição escrita."""

    def __init__(self, conteudo):
        super().__init__(conteudo)
        self.escritas = []

    def __setitem__(self, k, v):
        n = len(self)
        super().__setitem__(k, v)
        if isinstance(k, slice):
            ini, _, _ = k.indices(n)
            self.escritas.extend(range(ini, ini + len(v)))
        else:
            self.escritas.append(k + n if k < 0 else k)


def normaliza_entrada(entrada):
    """A entrada como o MEPA espera: linhas terminadas em '\\n'.

    O read() oficial descarta o último caractere de cada linha lida
    (inputline[:-1]), supondo que seja o '\\n'. Sem o '\\n' final, o último
    dígito digitado sumiria ("10" seria lido como "1").
    """
    entrada = (entrada or '').replace('\r\n', '\n').replace('\r', '\n')
    if entrada and not entrada.endswith('\n'):
        entrada += '\n'
    return entrada


def _numero(v):
    # Comparações deixam True/False na pilha (o oficial imprime com %d);
    # inteiros acima de 2**53 viram texto para não perder precisão no JSON.
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, int) and abs(v) > 2 ** 53:
        return str(v)
    return v


def _celula(c):
    return [None, None] if c is None else [_numero(c[0]), c[1]]


def executar(codigo, entrada='', limite=LIMITE):
    """Executa o código MEPA (texto com FIM) e devolve o passo a passo."""
    entrada = normaliza_entrada(entrada)
    with TRAVA:
        return _executar(codigo, entrada, limite)


def _executar(codigo, entrada, limite):
    defs = mepa_defs
    defs.PROG_FILE = io.StringIO(codigo)
    defs.MESS_FILE = io.StringIO()
    resultado = {'carregou': False, 'passos': [], 'saida': [], 'erro': '',
                 'executadas': 0, 'parou': False, 'limite': limite, 'entrada': entrada}
    try:
        P, rotulos = defs.inputProgram()
        defs.fixArgs(P, rotulos)
        MP = defs.makeMepa(P)
    except SystemExit:
        resultado['erro'] = defs.MESS_FILE.getvalue().strip()
        return resultado
    resultado['carregou'] = True
    resultado['programa'] = [p[3].strip() for p in P]

    g = mepa_interp.__dict__
    saida = io.StringIO()
    M = Memoria(defs.OPTIONS_DICT['stacksize'] * [None, None])
    g.update(inf=io.StringIO(entrada), outf=saida, labels=rotulos, inputline=[],
             i=0, s=-1, D=defs.OPTIONS_DICT['displaysize'] * [None], M=M,
             debug=False, nocheck=False, check=True, stepexec=False)
    # Cada instrução compilada uma vez para bytecode ("ldct(5)" -> código).
    compiladas = [compile(ins, '<mepa>', 'eval') for ins in MP]
    salta = [ins[:ins.find('(')] in mepa_interp.JMP_INSTR for ins in MP]

    passos, erro, contador = resultado['passos'], '', 0
    while True:
        i = g['i']                                # o "li" do execute() oficial
        if not 0 <= i < len(MP):
            erro = defs.PROG_END                     # MP[i] falharia no oficial
            break
        if not salta[i]:
            g['i'] = i + 1
        M.escritas = []
        tam_saida = saida.tell()
        try:
            eval(compiladas[i], g)
            contador += 1
        except AssertionError:
            erro = defs.ILLEGAL_ARGUMENT_TYPE
        except SystemExit:
            erro = defs.MESS_FILE.getvalue().strip()
        except Exception:
            erro = defs.ILLEGAL_VALUE % i
        passo = {'i': i, 's': g['s'],
                 'w': [[a] + _celula(M[a]) if 0 <= a < len(M) else [a, None, None]
                       for a in dict.fromkeys(M.escritas)]}
        if saida.tell() != tam_saida:
            passo['o'] = saida.getvalue()[tam_saida:].strip()
        passos.append(passo)
        if erro:
            break
        if g['i'] < 0:                            # halt()
            resultado['parou'] = True
            break
        if contador >= limite:
            erro = defs.MAXIMUM_INSTRUCTIONS_EXCEEDED % limite
            break
    resultado['erro'] = erro
    resultado['executadas'] = contador
    resultado['saida'] = saida.getvalue().split()
    return resultado


if __name__ == '__main__':
    # python3 mepa_passos.py programa.mepa [entrada]: resumo da execução
    with open(sys.argv[1], encoding='utf-8') as f:
        r = executar(f.read(), sys.argv[2] if len(sys.argv) > 2 else '')
    print(f"saída {r['saida']}  |  {r['executadas']} instruções  |  "
          f"erro: {r['erro'] or '-'}  |  parou: {r['parou']}")
    sys.exit(0 if not r['erro'] else 1)
