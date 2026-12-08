#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
conformidade.py -- Sprint 1, item 1: prova de conformidade do compilador-base.

O compilador do Módulo 4 (lab3_gerador.py, chamado pela linha de comando,
como um usuário chamaria) contra o corpus do uc-full:
  - 13 programas válidos: compilam, e o código executa no MEPA 5.0 oficial
    com o mesmo comportamento do código gerado pela referência;
  - 7 programas de erro: são rejeitados com a mesma mensagem da referência
    e com a linha exata do trecho culpado.
Depois roda os bancos de testes dos Labs 2 e 3.

Se a interface do Módulo 5 (observador.py) estiver presente, uma coluna a
mais confere que ela gera, para cada programa, o mesmo código e a mesma
mensagem que a linha de comando, byte a byte.

Gera:
  CONFORMIDADE.md             o relatório (tabelas e observações)
  saidas/conformidade.txt     a saída deste script
  saidas/bateria_lab2.txt     a saída do banco de testes do Lab 2
  saidas/testes_lab3.txt      a saída do banco de testes do Lab 3

Uso:
  python3 lab5_projeto/conformidade.py                   # com a referência (requer JDK 8+)
  python3 lab5_projeto/conformidade.py --sem-referencia  # sem Java: só o nosso lado
  python3 lab5_projeto/conformidade.py --sem-bancos      # não roda os bancos dos Labs 2 e 3
Código de saída: 0 se tudo passou.
"""

import datetime
import glob
import os
import platform
import re
import shutil
import subprocess
import sys

import caminhos

import comparar          # noqa: E402  (lab1_tds: MEPA oficial, entrada do programa)
import ref_uc            # noqa: E402  (lab1_tds: compilador de referência em Java)

# Para cada programa de erro: um trecho que identifica a linha culpada no
# fonte (e qual ocorrência dele) e o trecho esperado da mensagem (tabela da
# Seção 6 do Lab 2).
ERROS = {
    'undeclared_var.uc':         (r'=\s*y\s*;', 1, 'variável não declarada'),
    'redeclared_var.uc':         (r'int\s+x\s*;', 2, 'variável redeclarada x'),
    'type_mismatch.uc':          (r'=\s*true', 1, 'tipos int e bool são incompatíveis'),
    'break_outside_loop.uc':     (r'\bbreak\b', 1, 'break fora de um laço'),
    'comentario_nao_fechado.uc': (r'/\*', 1, 'comentário não fechado'),
    'expoente_sem_digitos.uc':   (r'1\.5e', 1, 'expoente sem dígitos'),
    'tokens_after_block.uc':     (r'garbage', 1, 'token inesperado após o fim do programa'),
}

CONSTANTE_REAL = re.compile(r'CRCT\s+[-+]?(\d*\.\d+|\d+\.\d*|\d+(\.\d*)?[eE][-+]?\d+)')
LINHA_MSG = re.compile(r'linha (\d+): (.*)', re.S)


def linha_culpada(path, padrao, ocorrencia):
    with open(path, encoding='utf-8') as f:
        achadas = [n for n, linha in enumerate(f, 1) if re.search(padrao, linha)]
    return achadas[ocorrencia - 1]


def separa(msg):
    """'linha 3: erro ...' -> (3, 'erro ...'); sem linha -> (None, msg)."""
    m = LINHA_MSG.match(msg.strip())
    return (int(m.group(1)), m.group(2)) if m else (None, msg.strip())


def nosso_cli(path):
    """O compilador do Lab 3 pela linha de comando, com o PLY embutido."""
    r = subprocess.run([sys.executable, caminhos.LAB3_COMPILADOR, path],
                       capture_output=True, text=True, encoding='utf-8',
                       env=caminhos.ambiente_subprocesso())
    return r.returncode, r.stdout, r.stderr.strip()


class Referencia:
    """O compilador de referência (uc-full), se houver JDK."""

    def __init__(self, ligada):
        self.motivo = ''
        if not ligada:
            self.motivo = 'desligada (--sem-referencia)'
        elif not (shutil.which('java') and shutil.which('javac')):
            self.motivo = 'JDK não encontrado (java/javac)'
        else:
            try:
                ref_uc.build()
            except (OSError, subprocess.CalledProcessError) as e:
                self.motivo = f'não foi possível compilar o uc-full ({e})'
        self.ok = not self.motivo

    def compila(self, path):
        return ref_uc.compile_ref(path) if self.ok else None


def interface_disponivel():
    """observador.py (a camada da interface), se já existir."""
    try:
        import observador
        return observador
    except ImportError:
        return None


def mepa(codigo, entrada):
    valores, total, erros = comparar.run_mepa(codigo, entrada)
    return {'valores': valores, 'total': total, 'erros': erros}


def descreve(run):
    if run['erros']:
        return 'recusado pelo MEPA: ' + ' / '.join(run['erros'])
    return f"[{' '.join(run['valores'])}] em {run['total']} instruções"


def versao_java():
    if not shutil.which('java'):
        return 'indisponível'
    r = subprocess.run(['java', '-version'], capture_output=True, text=True)
    linhas = [l for l in r.stderr.splitlines() if l.strip() and not l.startswith('Picked up')]
    return linhas[0].strip() if linhas else 'desconhecida'


def versao_ply():
    import ply
    return f"{ply.__version__} ({os.path.relpath(os.path.dirname(ply.__file__), caminhos.RAIZ)})"


# --- 13 válidos ---------------------------------------------------------------

def validos(ref, obs, out):
    out("13 PROGRAMAS VÁLIDOS (uc-full/examples)")
    linhas, ok_total = [], 0
    for path in sorted(glob.glob(os.path.join(caminhos.CORPUS, '*.uc'))):
        nome = os.path.basename(path)
        entrada = comparar.program_input(path)
        rc, codigo, err = nosso_cli(path)
        r = {'nome': nome, 'compilou': rc == 0, 'erro': err, 'instrucoes': 0}
        if rc == 0:
            r['instrucoes'] = len(codigo.splitlines()) - 1          # sem o FIM
            r['nosso'] = mepa(codigo, entrada)
            r['real'] = bool(CONSTANTE_REAL.search(codigo))
        refr = ref.compila(path)
        if refr is not None:
            rrc, rcodigo, rerr = refr
            r['ref_compilou'] = rrc == 0
            if rrc == 0:
                r['ref'] = mepa(ref_uc.to_mepa(rcodigo), entrada)
        if obs is not None:
            r['interface'] = obs.mesma_saida_que_cli(open(path, encoding='utf-8').read(),
                                                     codigo if rc == 0 else None, err)
        # Veredito: compila; e, com a referência, o mesmo comportamento no MEPA.
        ok = r['compilou']
        if ok and 'ref' in r:
            a, b = r['nosso'], r['ref']
            ok = (a['valores'] == b['valores'] and not a['erros'] and not b['erros']) or \
                 (bool(a['erros']) and bool(b['erros']))
        elif ok and refr is not None:
            ok = False                                              # a referência recusou
        if obs is not None:
            ok = ok and r['interface']
        r['ok'] = ok
        ok_total += ok
        if not r['compilou']:
            texto = f"NÃO COMPILOU: {err}"
        elif r['nosso']['erros'] and r.get('ref', {}).get('erros'):
            texto = "os dois são recusados pelo MEPA (constante real)"
        else:
            texto = descreve(r['nosso'])
            if 'ref' in r:
                texto += f" | referência {descreve(r['ref'])}"
        extra = '' if obs is None else (' | interface = CLI' if r['interface'] else ' | INTERFACE DIFERE')
        out(f"  {'OK    ' if ok else 'FALHOU'}  {nome:26} {texto}{extra}")
        linhas.append(r)
    out(f"  -> {ok_total}/{len(linhas)} compilam e executam como a referência\n")
    return linhas, ok_total


# --- 7 erros ------------------------------------------------------------------

def erros(ref, obs, out):
    out("7 PROGRAMAS DE ERRO (uc-full/examples/errors)  -- linha esperada = linha do trecho culpado")
    linhas, ok_total = [], 0
    for nome, (padrao, ocorrencia, esperado) in ERROS.items():
        path = os.path.join(caminhos.CORPUS, 'errors', nome)
        quer = linha_culpada(path, padrao, ocorrencia)
        rc, _, err = nosso_cli(path)
        linha, msg = separa(err)
        r = {'nome': nome, 'quer': quer, 'linha': linha, 'msg': msg, 'rejeitou': rc != 0}
        refr = ref.compila(path)
        if refr is not None:
            rrc, _, rerr = refr
            r['ref_rejeitou'] = rrc != 0
            r['ref_linha'], r['ref_msg'] = separa(rerr)
        if obs is not None:
            r['interface'] = obs.mesma_saida_que_cli(open(path, encoding='utf-8').read(), None, err)
        ok = rc != 0 and linha == quer and esperado in msg
        if refr is not None:
            ok = ok and r['ref_rejeitou'] and msg == r['ref_msg']
        if obs is not None:
            ok = ok and r['interface']
        r['ok'] = ok
        ok_total += ok
        texto = f"nosso: linha {linha} (esperada {quer}) \"{msg}\""
        if refr is not None:
            rl = f"linha {r['ref_linha']}" if r['ref_linha'] else 'sem linha'
            igual = 'mesma mensagem' if msg == r['ref_msg'] else f"\"{r['ref_msg']}\""
            texto += f" | referência: {rl}, {igual}"
        extra = '' if obs is None else (' | interface = CLI' if r['interface'] else ' | INTERFACE DIFERE')
        out(f"  {'OK    ' if ok else 'FALHOU'}  {nome:26} {texto}{extra}")
        linhas.append(r)
    out(f"  -> {ok_total}/{len(linhas)} rejeitados com a mensagem da referência e a linha exata\n")
    return linhas, ok_total


# --- Bancos de testes dos labs ------------------------------------------------

BANCOS = [
    ('Lab 2 (análise semântica)', os.path.join(caminhos.RAIZ, 'lab2_semantica', 'bateria_erros.py'),
     'bateria_lab2.txt'),
    ('Lab 3 (geração de código)', os.path.join(caminhos.LAB3, 'testes_integracao.py'),
     'testes_lab3.txt'),
]


def bancos(ref, out):
    out("BANCOS DE TESTES DOS LABORATÓRIOS")
    resultados = []
    os.makedirs(caminhos.SAIDAS, exist_ok=True)
    for titulo, script, arquivo in BANCOS:
        args = [sys.executable, script] + ([] if ref.ok else ['--sem-referencia'])
        r = subprocess.run(args, cwd=os.path.dirname(script), capture_output=True, text=True,
                           encoding='utf-8', env=caminhos.ambiente_subprocesso())
        with open(os.path.join(caminhos.SAIDAS, arquivo), 'w', encoding='utf-8') as f:
            f.write(r.stdout + (r.stderr and '\n[stderr]\n' + r.stderr))
        resumo = next((l for l in reversed(r.stdout.splitlines()) if l.startswith('RESUMO')),
                      f'(sem linha RESUMO; código de saída {r.returncode})')
        ok = r.returncode == 0
        out(f"  {'OK    ' if ok else 'FALHOU'}  {titulo}: {resumo}")
        out(f"          saída completa em saidas/{arquivo}")
        resultados.append((titulo, script, arquivo, resumo, ok))
    out('')
    return resultados


# --- O relatório --------------------------------------------------------------

def celula(texto):
    return str(texto).replace('|', '\\|').replace('\n', ' ')


def relatorio(info, val, err, bnc, ref, obs):
    v_ok = sum(r['ok'] for r in val)
    e_ok = sum(r['ok'] for r in err)
    L = []
    w = L.append
    w("# Prova de conformidade do compilador-base (Sprint 1)\n")
    w("> Arquivo gerado por `python3 lab5_projeto/conformidade.py`. Não edite à mão: rode o "
      "script de novo para conferir.\n")
    w(f"- **Gerado em:** {info['data']}")
    w(f"- **Compilador:** `lab3_gerador/lab3_gerador.py`, chamado pela linha de comando")
    w(f"- **Python:** {info['python']} · **PLY:** {info['ply']} · **Java:** {info['java']}")
    w(f"- **MEPA:** 5.0 oficial (`lab1_tds/mepa/mepa_pt.py`)")
    if not ref.ok:
        w(f"- **Referência:** não usada: {ref.motivo}")
    w('')
    w("## Resumo\n")
    w("| Verificação | Resultado |")
    w("|---|---|")
    w(f"| 13 programas válidos compilam e executam no MEPA como o código da referência | **{v_ok}/{len(val)}** |")
    w(f"| 7 programas de erro são rejeitados com a mensagem da referência e a linha exata | **{e_ok}/{len(err)}** |")
    for titulo, _script, arquivo, resumo, ok in bnc:
        w(f"| Banco de testes do {titulo} ([`saidas/{arquivo}`](saidas/{arquivo})) | "
          f"{'**OK**' if ok else '**FALHOU**'}: {celula(resumo.replace('RESUMO: ', ''))} |")
    if obs is not None:
        w("| A interface (`observador.py`) gera o mesmo código e as mesmas mensagens que a linha de "
          "comando, byte a byte, nos 20 programas | "
          f"**{sum(r['interface'] for r in val + err)}/{len(val) + len(err)}** |")
    w('')

    w("## 13 programas válidos\n")
    cols = "| Programa | Instruções geradas | Execução no MEPA (nosso) |"
    sep = "|---|---:|---|"
    if ref.ok:
        cols += " Execução no MEPA (referência) |"
        sep += "---|"
    w(cols + " Resultado |")
    w(sep + "---|")
    for r in val:
        if not r['compilou']:
            linha = f"| `{r['nome']}` | — | não compilou: {celula(r['erro'])} |"
            if ref.ok:
                linha += " — |"
        else:
            linha = f"| `{r['nome']}` | {r['instrucoes']} | {celula(descreve(r['nosso']))} |"
            if ref.ok:
                linha += f" {celula(descreve(r['ref'])) if 'ref' in r else 'não compilou'} |"
        w(linha + f" {'OK' if r['ok'] else '**FALHOU**'} |")
    w('')
    reais = [r['nome'] for r in val if r.get('real')]
    if reais:
        w(f"**Constantes reais.** {len(reais)} programas ({', '.join('`%s`' % n for n in reais)}) usam "
          "constantes `float`. Os dois compiladores os aceitam e geram `CRCT` com o valor real, que o "
          "MEPA 5.0 recusa ao carregar o programa (\"Argumento inválido\"): a máquina só tem inteiros. "
          "O comportamento é o mesmo nos dois lados. O número que o MEPA cita conta os argumentos já "
          "lidos, por isso difere entre os dois códigos.\n")

    w("## 7 programas de erro\n")
    cols = "| Programa | Linha culpada | Nossa mensagem | Nossa linha |"
    sep = "|---|---:|---|---:|"
    if ref.ok:
        cols += " Mensagem da referência | Linha da referência |"
        sep += "---|---:|"
    w(cols + " Resultado |")
    w(sep + "---|")
    for r in err:
        linha = f"| `{r['nome']}` | {r['quer']} | {celula(r['msg'])} | {r['linha']} |"
        if ref.ok:
            igual = 'igual à nossa' if r['msg'] == r['ref_msg'] else celula(r['ref_msg'])
            linha += f" {igual} | {r['ref_linha'] or 'sem linha'} |"
        w(linha + f" {'OK' if r['ok'] else '**FALHOU**'} |")
    w('')
    if ref.ok:
        difs = [r for r in err if r['ref_linha'] != r['quer']]
        if difs:
            w("**Linhas.** Nas mensagens, o texto é o mesmo da referência em todos os casos. A linha é "
              "conferida contra o trecho culpado no fonte (coluna \"Linha culpada\"). Nestes casos a "
              "referência cita outra linha, ou nenhuma:\n")
            for r in difs:
                cit = f"cita a linha {r['ref_linha']}" if r['ref_linha'] else "não cita linha"
                w(f"- `{r['nome']}`: o trecho culpado está na linha {r['quer']}; a referência {cit}.")
            w('')
    w("## Como a conformidade é verificada\n")
    w("- **Nosso compilador** roda como processo separado (`python3 lab3_gerador.py programa.uc`), "
      "com o PLY embutido em `lab5_projeto/vendor/`. A saída é o código que o MEPA executa.")
    w("- **Referência:** `lab1_tds/ref_uc.py` compila o uc-full e roda o `Parser` dele; o código é "
      "convertido para o formato do MEPA 5.0 (rótulo na mesma linha da instrução).")
    w("- **Execução:** os dois códigos rodam no `mepa_pt.py` oficial. \"Mesmo comportamento\" é a "
      "mesma lista de valores impressos, ou os dois recusados pelo MEPA.")
    w("- **Erros:** a mensagem tem de conter o trecho da tabela da Seção 6 do Lab 2, ser idêntica à "
      "da referência e citar a linha do trecho culpado, localizado no fonte por expressão regular.")
    w('')
    return "\n".join(L) + "\n"


def main(argv):
    desconhecidas = [a for a in argv if a not in ('--sem-referencia', '--sem-bancos')]
    if desconhecidas:
        print(__doc__)
        return 2
    texto = []

    def out(linha=''):
        print(linha, flush=True)
        texto.append(linha)

    ref = Referencia('--sem-referencia' not in argv)
    obs = interface_disponivel()
    info = {
        'data': datetime.datetime.now().strftime('%d/%m/%Y %H:%M'),
        'python': platform.python_version(),
        'ply': versao_ply(),
        'java': versao_java(),
    }
    out("CONFORMIDADE DO CORPUS -- lab3_gerador.py x referência (uc-full), MEPA 5.0 oficial")
    out(f"Python {info['python']} | PLY {info['ply']} | Java: {info['java']}")
    out(f"Referência: {'ligada' if ref.ok else ref.motivo}"
        f" | interface: {'conferida (observador.py)' if obs else 'ainda não existe'}\n")
    val, v_ok = validos(ref, obs, out)
    err, e_ok = erros(ref, obs, out)
    bnc = [] if '--sem-bancos' in argv else bancos(ref, out)
    tudo = v_ok == len(val) and e_ok == len(err) and all(b[4] for b in bnc)
    out(f"RESUMO: válidos {v_ok}/{len(val)} | erros {e_ok}/{len(err)} | "
        f"bancos {sum(b[4] for b in bnc)}/{len(bnc)} | {'TUDO OK' if tudo else 'HÁ FALHAS'}")

    os.makedirs(caminhos.SAIDAS, exist_ok=True)
    with open(os.path.join(caminhos.SAIDAS, 'conformidade.txt'), 'w', encoding='utf-8') as f:
        f.write("\n".join(texto) + "\n")
    with open(os.path.join(caminhos.AQUI, 'CONFORMIDADE.md'), 'w', encoding='utf-8') as f:
        f.write(relatorio(info, val, err, bnc, ref, obs))
    return 0 if tudo else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
