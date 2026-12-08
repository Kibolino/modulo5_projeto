#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
testes_interface.py -- testes automatizados da interface (Módulo 5, trilha D).

Tudo passa pela interface DE VERDADE: um servidor HTTP é aberto numa porta
livre e os programas são enviados à API, como a página faz. O que volta é
comparado com os caminhos de sempre (a linha de comando do compilador e o
mepa_pt.py oficial), byte a byte.

Parte 0  O compilador e o MEPA estão intactos: lab3_gerador.py e lab1_tds/mepa
         são os mesmos do Módulo 4 (git), e a interface devolve ao módulo
         todas as funções que embrulha.
Parte 1  Paridade da compilação: todos os programas dos labs, as
         demonstrações e N programas aleatórios -- o código devolvido pela API
         é idêntico ao stdout de "python3 lab3_gerador.py prog.uc"; para
         programas com erro, a mensagem é idêntica ao stderr.
Parte 2  Paridade da execução: a execução passo a passo (API) tem a mesma
         saída, a mesma mensagem de erro e o mesmo número de instruções que o
         mepa_pt.py oficial; e, em todo passo, a altura real da pilha é a
         prevista pelo verificador estático do compilador.
Parte 3  Invariantes dos artefatos: as folhas da árvore são, em ordem, os
         tokens; toda instrução (menos INPP e PARA) tem um nó de origem; o
         deslocamento de cada símbolo bate com o comentário do seu AMEM; todo
         desvio pendente é remendado exatamente uma vez; símbolos e usos
         apontam para o nome certo no texto.
Parte 4  Erros com a linha exata: os 7 erros do corpus e erros injetados em
         programas aleatórios (8 tipos, nas três fases de análise).
Parte 5  Programas aleatórios contra um oráculo: a saída no MEPA é a que um
         interpretador independente, em Python, calcula para o programa.
Parte 6  Robustez HTTP: JSON inválido, campos errados, corpo grande demais,
         rotas e métodos errados, host estranho, texto vazio, aninhamento
         profundo, Unicode, laço infinito, programa grande demais para o MEPA.
Parte 7  Repetibilidade e concorrência: o mesmo programa dá o mesmo
         resultado sempre, inclusive com requisições simultâneas.

Uso:
    python3 lab5_projeto/testes_interface.py                  # 150 programas aleatórios
    python3 lab5_projeto/testes_interface.py --rapido         # 30 programas aleatórios
    python3 lab5_projeto/testes_interface.py --aleatorios 500 --semente 2026
Código de saída: 0 se tudo passou.
"""

import argparse
import concurrent.futures
import glob
import http.client
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

import caminhos
import gerador_programas as G
import interface
import mepa_passos
import observador
import comparar           # lab1_tds: run_mepa (MEPA oficial em subprocesso)
import lab3_gerador as L

TRABALHADORES = max(2, min(8, os.cpu_count() or 2))


# =============================================================================
# Infraestrutura: servidor, cliente, relatório
# =============================================================================

class Cliente:
    def __init__(self, porta):
        self.porta = porta

    def req(self, metodo, caminho, corpo=None, cabecalhos=None, bruto=None):
        con = http.client.HTTPConnection('127.0.0.1', self.porta, timeout=120)
        dados = bruto if bruto is not None else (
            json.dumps(corpo).encode('utf-8') if corpo is not None else None)
        h = {'Content-Type': 'application/json'}
        h.update(cabecalhos or {})
        con.request(metodo, caminho, body=dados, headers=h)
        r = con.getresponse()
        texto = r.read()
        con.close()
        try:
            j = json.loads(texto.decode('utf-8'))
        except ValueError:
            j = None
        return r.status, j, texto

    def compilar(self, fonte):
        st, j, _ = self.req('POST', '/api/compilar', {'fonte': fonte})
        assert st == 200, f"HTTP {st}"
        return j

    def executar(self, fonte, entrada):
        st, j, _ = self.req('POST', '/api/executar', {'fonte': fonte, 'entrada': entrada})
        assert st == 200, f"HTTP {st}"
        return j

    def bruto(self, dados):
        """Envia bytes crus (para cabeçalhos que o http.client não deixa errar)."""
        with socket.create_connection(('127.0.0.1', self.porta), timeout=30) as s:
            s.sendall(dados)
            resp = b''
            while True:
                try:
                    bloco = s.recv(65536)
                except ConnectionResetError:
                    break
                if not bloco:
                    break
                resp += bloco
        linha = resp.split(b'\r\n', 1)[0].decode('latin-1')
        return int(linha.split()[1]) if len(linha.split()) > 1 else 0


class Relatorio:
    def __init__(self):
        self.resumo = []
        self.tudo_ok = True

    def parte(self, titulo):
        print(f"\n{titulo}\n")
        self._ok = self._total = 0

    def item(self, ok, texto, detalhe=''):
        self._total += 1
        self._ok += bool(ok)
        if not ok:
            self.tudo_ok = False
        print(f"  [{'OK' if ok else 'FALHOU'}] {texto}" + (f"\n         {detalhe}" if detalhe and not ok else ''))
        return ok

    def conta(self, ok, total, texto, falhas):
        """Um item que resume muitas verificações; mostra até 8 falhas."""
        self._total += 1
        self._ok += ok == total
        if ok != total:
            self.tudo_ok = False
        print(f"  [{'OK' if ok == total else 'FALHOU'}] {texto}: {ok}/{total}")
        for f in falhas[:8]:
            print(f"         - {f}")
        if len(falhas) > 8:
            print(f"         ... e mais {len(falhas) - 8}")

    def fecha(self, nome):
        print(f"\n  Resultado: {self._ok}/{self._total}")
        self.resumo.append(f"{nome} {self._ok}/{self._total}")


# =============================================================================
# Os programas
# =============================================================================

def programas_dos_labs():
    padroes = [
        os.path.join(caminhos.CORPUS, '*.uc'), os.path.join(caminhos.CORPUS, 'errors', '*.uc'),
        os.path.join(caminhos.LAB1, 'exemplos', '*.uc'),
        os.path.join(caminhos.RAIZ, 'lab2_semantica', 'exemplos', '*.uc'),
        os.path.join(caminhos.LAB3, 'exemplos', '*.uc'), os.path.join(caminhos.LAB3, 'fib.uc'),
        os.path.join(caminhos.EXEMPLOS, '*.uc'),
    ]
    progs = []
    for padrao in padroes:
        for path in sorted(glob.glob(padrao)):
            with open(path, encoding='utf-8', errors='replace') as f:
                texto = f.read()
            progs.append({'nome': os.path.relpath(path, caminhos.RAIZ).replace(os.sep, '/'),
                          'fonte': texto, 'entrada': interface.entrada_declarada(texto), 'arquivo': path})
    return progs


def programas_aleatorios(n, semente, pasta):
    progs = []
    for k in range(n):
        p = G.gera(semente + k)
        path = os.path.join(pasta, f"aleatorio_{semente + k}.uc")
        with open(path, 'w', encoding='utf-8') as f:
            f.write(p.fonte)
        progs.append({'nome': f"aleatório #{semente + k}", 'fonte': p.fonte, 'entrada': p.entrada,
                      'arquivo': path, 'esperado': p.saida})
    return progs


def programas_com_erro(n, semente, pasta):
    progs = []
    for k in range(n):
        p = G.gera_com_erro(semente + k)
        path = os.path.join(pasta, f"erro_{semente + k}.uc")
        with open(path, 'w', encoding='utf-8') as f:
            f.write(p.fonte)
        progs.append({'nome': f"erro injetado #{semente + k} ({p.tipo})", 'fonte': p.fonte,
                      'arquivo': path, 'linha': p.linha, 'trecho': p.trecho, 'tipo': p.tipo})
    return progs


def cli(path):
    """O compilador pela linha de comando: (código de saída, stdout, stderr)."""
    r = subprocess.run([sys.executable, caminhos.LAB3_COMPILADOR, path], capture_output=True,
                       text=True, encoding='utf-8', env=caminhos.ambiente_subprocesso())
    return r.returncode, r.stdout, r.stderr.strip()


def em_paralelo(funcao, itens):
    with concurrent.futures.ThreadPoolExecutor(TRABALHADORES) as ex:
        return list(ex.map(funcao, itens))


def sem_tempo(r):
    r = json.loads(json.dumps(r))
    r.get('estatisticas', {}).pop('ms', None)
    r.pop('ms', None)
    return r


# =============================================================================
# Partes
# =============================================================================

def parte0(rel):
    rel.parte("PARTE 0 - o compilador e o MEPA do Módulo 4 estão intactos")
    if shutil.which('git'):
        r = subprocess.run(['git', '-C', caminhos.RAIZ, 'diff', '--quiet', 'ca01ddc', '--',
                            'lab3_gerador/lab3_gerador.py', 'lab1_tds/mepa'],
                           capture_output=True, text=True)
        if r.returncode in (0, 1):
            rel.item(r.returncode == 0, "lab3_gerador.py e lab1_tds/mepa idênticos aos da entrega do "
                     "Lab 3 (commit ca01ddc)", r.stdout + r.stderr)
        else:
            print("  [pulado] commit ca01ddc indisponível (clone raso?)")
    else:
        print("  [pulado] git não encontrado")
    nomes = ['lookup', 'synth', 'emit_marked', 'emit_here', 'backpatch', 'patch', 'build_lexer', 'lex_error']
    antes = {n: getattr(L, n) for n in nomes}
    for texto in ('{ int x; x = 1; print(x); }', '{ int x; x = true; }', '{ x = 1 @ }'):
        observador.compilar(texto)
    rel.item(all(getattr(L, n) is f for n, f in antes.items()),
             "depois de compilar (com e sem erro), as funções embrulhadas voltam a ser as originais")
    rel.item(observador._COLETA is None, "nenhuma observação fica pendurada no módulo")
    rel.fecha("intacto")


def parte1(rel, cli_res, api_res, progs):
    rel.parte("PARTE 1 - paridade da compilação: API HTTP = linha de comando, byte a byte")
    grupos = {}
    for p in progs:
        g = 'aleatórios (válidos)' if 'esperado' in p else (
            'aleatórios (com erro)' if 'trecho' in p else p['nome'].split('/')[0])
        grupos.setdefault(g, []).append(p)
    for g, lista in grupos.items():
        ok, falhas = 0, []
        for p in lista:
            rc, out, err = cli_res[p['nome']]
            r = api_res[p['nome']]
            if rc == 0:
                bom = r['ok'] and r['codigo_texto'] == out
                if not bom:
                    falhas.append(f"{p['nome']}: código diferente do CLI")
            else:
                bom = not r['ok'] and r['erro']['msg'] == err
                if not bom:
                    falhas.append(f"{p['nome']}: API '{(r['erro'] or {}).get('msg')}' x CLI '{err}'")
            ok += bom
        aceitos = sum(1 for p in lista if cli_res[p['nome']][0] == 0)
        rel.conta(ok, len(lista), f"{g:24} ({aceitos} aceitos, {len(lista) - aceitos} recusados)", falhas)
    rel.fecha("paridade")


def parte2(rel, cliente, api_res, progs):
    rel.parte("PARTE 2 - paridade da execução: passo a passo (API) = mepa_pt.py oficial")
    validos = [p for p in progs if api_res[p['nome']]['ok']]

    def roda(p):
        ex = cliente.executar(p['fonte'], p['entrada'])
        entrada = mepa_passos.normaliza_entrada(p['entrada'])
        vals, total, erros = comparar.run_mepa(ex['codigo_texto'], entrada)
        return ex, (vals, total, erros)

    resultados = em_paralelo(roda, validos)
    ok = alturas_ok = 0
    falhas, falhas_alt = [], []
    n_passos = n_erros = 0
    for p, (ex, (vals, total, erros)) in zip(validos, resultados):
        e = ex['execucao']
        oficial = ' / '.join(erros)
        bom = (e['saida'] == vals and e['erro'] == oficial
               and (not e['parou'] or e['executadas'] == total)
               and ex['codigo_texto'] == api_res[p['nome']]['codigo_texto'])
        ok += bom
        if not bom:
            falhas.append(f"{p['nome']}: API {e['saida'][:6]} '{e['erro']}' ({e['executadas']}) x "
                          f"oficial {vals[:6]} '{oficial}' ({total})")
        n_passos += len(e['passos'])
        n_erros += bool(e['erro'])
        # altura real (s + 1) = altura estática do verificador, em todo passo
        alt = [c['altura'] for c in api_res[p['nome']]['codigo']]
        s, bate = -1, True
        for passo in e['passos']:
            if passo['i'] < len(alt) and alt[passo['i']] is not None and alt[passo['i']] != s + 1:
                bate = False
                falhas_alt.append(f"{p['nome']}: instrução {passo['i']}: real {s + 1}, prevista {alt[passo['i']]}")
                break
            s = passo['s']
        alturas_ok += bate
    rel.conta(ok, len(validos), f"mesma saída, mesmo erro e mesmo nº de instruções "
              f"({n_passos} passos; {n_erros} execuções terminam em erro do MEPA)", falhas)
    rel.conta(alturas_ok, len(validos), "altura real da pilha = altura prevista pelo verificador "
              "estático, em todo passo", falhas_alt)
    rel.fecha("execução")


def folhas(r):
    out, pilha = [], [r['raiz']]
    while pilha:
        n = r['nos'][pilha.pop()]
        if 'tok' in n:
            out.append(n['tok'])
        else:
            pilha.extend(reversed(n['f']))
    return out


def parte3(rel, api_res, progs):
    rel.parte("PARTE 3 - invariantes dos artefatos (programas aceitos)")
    validos = [(p, api_res[p['nome']]) for p in progs if api_res[p['nome']]['ok']]
    checagens = {
        'as folhas da árvore são, em ordem, a lista de tokens do analisador léxico': [],
        'só INPP e PARA não têm nó de origem; cada instrução cai no trecho de linhas do seu nó': [],
        'o deslocamento de cada símbolo bate com o comentário "nome address: desl" do seu AMEM': [],
        'cada desvio emitido pendente (emit_marked) é remendado exatamente uma vez': [],
        'símbolos e usos apontam para o próprio nome no texto do programa': [],
        'número de reduções = número de nós internos; a raiz é "program"': [],
    }
    chaves = list(checagens)
    for p, r in validos:
        nome, texto = p['nome'], observador.normaliza(p['fonte'])
        if folhas(r) != list(range(len(r['tokens']))):
            checagens[chaves[0]].append(nome)
        sem_dono = [c['i'] for c in r['codigo'] if c['no'] is None]
        fora = [c['i'] for c in r['codigo'] if c['no'] is not None and r['nos'][c['no']]['l0'] is not None
                and not r['nos'][c['no']]['l0'] <= c['linha'] <= r['nos'][c['no']]['l1']]
        if sem_dono != [0, len(r['codigo']) - 1] or fora:
            checagens[chaves[1]].append(f"{nome}: sem dono {sem_dono[:4]}, fora do trecho {fora[:4]}")
        for s in r['simbolos']:
            if s['amem'] is not None:
                c = r['codigo'][s['amem']]
                if c['op'] != 'AMEM' or c['coment'] != f"{s['nome']} address: {s['desl']}":
                    checagens[chaves[2]].append(f"{nome}: {s['nome']}")
        pend = sorted(e['instr'] for e in r['remendos'] if e['tipo'] == 'pendente')
        rem = sorted(e['instr'] for e in r['remendos'] if e['tipo'] == 'remendo')
        if pend != rem:
            checagens[chaves[3]].append(f"{nome}: pendentes {pend} x remendos {rem}")
        ruins = [s['nome'] for s in r['simbolos'] if texto[s['ini']:s['fim']] != s['nome']]
        ruins += [u['nome'] for u in r['usos'] if u['ini'] is not None and texto[u['ini']:u['fim']] != u['nome']]
        ruins += [u['nome'] for u in r['usos'] if u['simbolo'] is None]
        if ruins:
            checagens[chaves[4]].append(f"{nome}: {ruins[:3]}")
        internos = [n for n in r['nos'] if 'nt' in n]
        if len(internos) != r['estatisticas']['reducoes'] or r['nos'][r['raiz']]['nt'] != 'program':
            checagens[chaves[5]].append(nome)
    for texto, falhas in checagens.items():
        rel.conta(len(validos) - len(falhas), len(validos), texto, falhas)
    rel.fecha("invariantes")


def parte4(rel, cli_res, api_res, progs):
    import conformidade
    rel.parte("PARTE 4 - erros com a linha exata, a fase certa e a mensagem do CLI")
    ok, falhas = 0, []
    for nome_arq, (padrao, ocorrencia, esperado) in conformidade.ERROS.items():
        p = next(x for x in progs if x['nome'].endswith('errors/' + nome_arq))
        quer = conformidade.linha_culpada(p['arquivo'], padrao, ocorrencia)
        e = api_res[p['nome']]['erro']
        bom = e is not None and e['linha'] == quer and esperado in e['msg'] and e['msg'] == cli_res[p['nome']][2]
        ok += bom
        if not bom:
            falhas.append(f"{nome_arq}: linha {e and e['linha']} (esperada {quer}) '{e and e['msg']}'")
    rel.conta(ok, len(conformidade.ERROS), "corpus uc-full: os 7 programas de erro", falhas)
    fase_de = {'sintaxe': 'sintática', 'léxico': 'léxica'}
    injetados = [p for p in progs if 'trecho' in p]
    por_tipo = {}
    for p in injetados:
        e = api_res[p['nome']]['erro']
        fase = fase_de.get(p['tipo'], 'semântica')
        bom = (e is not None and e['linha'] == p['linha'] and p['trecho'] in e['msg']
               and e['fase'] == fase and e['msg'] == cli_res[p['nome']][2]
               and e['ini'] is not None and e['ini'] <= len(p['fonte']))
        t = por_tipo.setdefault(p['tipo'], [0, 0, []])
        t[0] += bom
        t[1] += 1
        if not bom:
            t[2].append(f"{p['nome']}: linha {e and e['linha']} (esperada {p['linha']}), fase "
                        f"{e and e['fase']}, '{e and e['msg']}'")
    for tipo, (o, n, f) in sorted(por_tipo.items()):
        rel.conta(o, n, f"injetado: {tipo:14} (fase {fase_de.get(tipo, 'semântica')})", f)
    rel.fecha("erros")


def parte5(rel, cliente, progs):
    rel.parte("PARTE 5 - programas aleatórios: saída no MEPA = oráculo independente em Python")
    alvos = [p for p in progs if 'esperado' in p]
    resultados = em_paralelo(lambda p: cliente.executar(p['fonte'], p['entrada']), alvos)
    ok, falhas, impressos, grandes = 0, [], 0, 0
    for p, r in zip(alvos, resultados):
        e = r['execucao'] if r['ok'] else None
        if e is not None and not e['carregou'] and 'muito grande' in e['erro']:
            grandes += 1
            continue
        bom = e is not None and not e['erro'] and e['saida'] == p['esperado']
        ok += bom
        impressos += len(p['esperado'])
        if not bom:
            falhas.append(f"{p['nome']}: MEPA {e and e['saida'][:8]} '{e and e['erro']}' x oráculo {p['esperado'][:8]}")
    rel.conta(ok, len(alvos) - grandes, f"saídas iguais às do oráculo ({impressos} valores impressos no total; "f"{grandes} programa(s) acima do limite de 500 instruções do MEPA ficaram de fora)", falhas)
    rel.fecha("oráculo")


def parte6(rel, cliente, porta):
    rel.parte("PARTE 6 - robustez da interface HTTP")
    st, _, html = cliente.req('GET', '/')
    texto = html.decode('utf-8')
    rel.item(st == 200 and '<title>' in texto, "GET / devolve a página (200)")
    externos = [m for m in ('src="http', "src='http", 'href="http', "href='http", '@import', 'url(http')
                if m in texto]
    rel.item(not externos, "a página não carrega nada de fora (sem CDN, sem fontes externas)", str(externos))
    st, j, _ = cliente.req('GET', '/api/saude')
    rel.item(st == 200 and j['ok'] and j['ply'] == '3.11', "GET /api/saude: PLY 3.11 embutido", str(j))
    st, j, _ = cliente.req('GET', '/api/exemplos')
    rel.item(st == 200 and sum(1 for e in j['exemplos'] if e['grupo'].startswith('Demonstr')) >= 6,
             f"GET /api/exemplos: {len(j['exemplos'])} programas, com as demonstrações")
    casos = [
        ('JSON inválido', ('POST', '/api/compilar', None, None, b'{"fonte": '), 400),
        ('corpo que não é objeto', ('POST', '/api/compilar', [1, 2], None, None), 400),
        ('falta o campo "fonte"', ('POST', '/api/compilar', {'texto': 'x'}, None, None), 400),
        ('"fonte" não é texto', ('POST', '/api/compilar', {'fonte': 42}, None, None), 400),
        ('"entrada" não é texto', ('POST', '/api/executar', {'fonte': '{ }', 'entrada': [1]}, None, None), 400),
        ('fonte com mais de 200 mil caracteres', ('POST', '/api/compilar', {'fonte': ' ' * 200_001}, None, None), 413),
        ('GET numa rota de POST', ('GET', '/api/compilar', None, None, None), 405),
        ('POST numa rota de GET', ('POST', '/api/saude', {}, None, None), 405),
        ('rota inexistente', ('GET', '/nada', None, None, None), 404),
        ('Host de outro site (DNS rebinding)', ('GET', '/api/saude', None, {'Host': 'evil.example:80'}, None), 403),
    ]
    for nome, (m, c, corpo, cab, bruto), esperado in casos:
        st, j, _ = cliente.req(m, c, corpo, cab, bruto)
        rel.item(st == esperado and isinstance(j, dict) and 'erro' in j,
                 f"{nome}: HTTP {esperado} com mensagem", f"veio HTTP {st}: {j}")
    st = cliente.bruto(f"POST /api/compilar HTTP/1.1\r\nHost: 127.0.0.1:{porta}\r\n"
                       f"Content-Type: application/json\r\nContent-Length: 5000000\r\n\r\n".encode())
    rel.item(st == 413, "corpo anunciado com 5 MB: HTTP 413 sem ler o corpo", f"veio {st}")
    st = cliente.bruto(f"POST /api/compilar HTTP/1.1\r\nHost: 127.0.0.1:{porta}\r\n\r\n".encode())
    rel.item(st == 411, "POST sem Content-Length: HTTP 411", f"veio {st}")
    # Programas extremos: a API não quebra e continua igual ao CLI
    extremos = [
        ('texto vazio', ''),
        ('300 blocos aninhados', '{ int x; x = 1; ' + '{ ' * 300 + 'print(x); ' + '} ' * 300 + '}'),
        ('expressão com 400 parênteses', '{ int x; x = ' + '(' * 400 + '1' + ')' * 400 + '; print(x); }'),
        ('Unicode fora do BMP', '{ int x; x = 2; // comentário com 😀\n print(x); } é'),
        ('caractere NUL', '{ int x; \x00 }'),
        ('fim de linha \\r (Mac antigo)', '{ int x;\rx = true; }'),
        ('constante real 1e999 (infinita em Python)', '{ float f; f = 1e999; }'),
    ]
    with tempfile.TemporaryDirectory() as pasta:
        for nome, fonte in extremos:
            path = os.path.join(pasta, 'p.uc')
            with open(path, 'w', encoding='utf-8', newline='') as f:
                f.write(fonte)
            rc, out, err = cli(path)
            r = cliente.compilar(fonte)
            igual = (r['ok'] and rc == 0 and r['codigo_texto'] == out) or \
                    (not r['ok'] and rc != 0 and r['erro']['msg'] == err)
            rel.item(igual, f"{nome}: {'compila' if rc == 0 else 'recusa: ' + err[:50]} -- igual ao CLI",
                     f"API: {r['erro'] and r['erro']['msg']}")
    st, j, _ = cliente.req('POST', '/api/compilar', {'fonte': '{ int x; x = 1; } \ud800'})
    rel.item(st == 200 and j['erro'] and 'caractere ilegal' in j['erro']['msg'],
             "surrogate solto no JSON: erro léxico, sem erro 500", str(j and j.get('erro')))
    # Execução: limites do MEPA oficial
    laco = '{ int i; i = 0; while (true) { i = i + 1; } }'
    r = cliente.executar(laco, '')
    e = r['execucao']
    vals, total, erros = comparar.run_mepa(r['codigo_texto'], '')
    rel.item(len(e['passos']) == 10000 and e['erro'] == ' / '.join(erros) and 'excedido (10000)' in e['erro'],
             "laço infinito: para em 10000 instruções, com a mensagem do MEPA oficial", e['erro'])
    grande = '{ int x; x = 0; ' + 'x = x + 1; ' * 130 + 'print(x); }'
    r = cliente.executar(grande, '')
    e = r['execucao']
    vals, total, erros = comparar.run_mepa(r['codigo_texto'], '')
    rel.item(not e['carregou'] and e['erro'] == ' / '.join(erros) and 'muito grande' in e['erro'],
             f"programa com {len(r['codigo_texto'].splitlines()) - 1} instruções: recusado como no MEPA oficial "
             "(limite de 500)", e['erro'])
    r = cliente.executar('{ int x; read(x); read(x); }', '7')
    e = r['execucao']
    vals, total, erros = comparar.run_mepa(r['codigo_texto'], '7\n')
    rel.item(e['erro'] == ' / '.join(erros) and 'Fim inesperado' in e['erro'],
             "entrada que acaba antes do read: a mesma mensagem do MEPA oficial", e['erro'])
    r = cliente.executar('{ int x; read(x); print(x * 2); }', '21')
    rel.item(r['execucao']['saida'] == ['42'],
             "entrada sem '\\n' no fim: o último número não se perde (o read oficial descarta o último caractere)",
             str(r['execucao']['saida']))
    rel.fecha("robustez")


def parte7(rel, cliente, progs):
    rel.parte("PARTE 7 - repetibilidade e concorrência")
    amostra = [p for p in progs if p['nome'].startswith(('lab5_projeto/exemplos', 'uc-full'))][:12]
    ref = {p['nome']: sem_tempo(cliente.compilar(p['fonte'])) for p in amostra}
    de_novo = {p['nome']: sem_tempo(cliente.compilar(p['fonte'])) for p in reversed(amostra)}
    rel.item(ref == de_novo, f"{len(amostra)} programas compilados de novo, em outra ordem: resultados idênticos")
    validos = [p for p in amostra if ref[p['nome']]['ok']]
    ex_ref = {p['nome']: sem_tempo(cliente.executar(p['fonte'], p['entrada'])) for p in validos}
    pedidos = [(p, k % 2) for k in range(6) for p in amostra]
    erros = []

    def pede(item):
        p, executa = item
        if executa and p['nome'] in ex_ref:
            if sem_tempo(cliente.executar(p['fonte'], p['entrada'])) != ex_ref[p['nome']]:
                erros.append(p['nome'])
        elif sem_tempo(cliente.compilar(p['fonte'])) != ref[p['nome']]:
            erros.append(p['nome'])

    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        list(ex.map(pede, pedidos))
    rel.item(not erros, f"{len(pedidos)} requisições simultâneas (8 de cada vez, compilar e executar "
             "misturados): cada resposta igual à sequencial", str(erros[:5]))
    rel.fecha("repetibilidade")


# =============================================================================

def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--aleatorios', type=int, default=150, help='quantos programas aleatórios válidos')
    ap.add_argument('--semente', type=int, default=2026, help='semente do gerador')
    ap.add_argument('--rapido', action='store_true', help='30 programas aleatórios')
    args = ap.parse_args(argv)
    n = 30 if args.rapido else args.aleatorios
    inicio = time.time()
    srv = interface.cria_servidor(0, tentar_outras=False, silencioso=True)
    porta = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    cliente = Cliente(porta)
    rel = Relatorio()
    print("TESTES DA INTERFACE (Módulo 5, trilha D)")
    print(f"servidor de teste em 127.0.0.1:{porta} | Python {sys.version.split()[0]} | "
          f"{n} programas aleatórios válidos e {n // 2} com erro (semente {args.semente})")
    try:
        with tempfile.TemporaryDirectory() as pasta:
            progs = (programas_dos_labs() + programas_aleatorios(n, args.semente, pasta)
                     + programas_com_erro(n // 2, args.semente, pasta))
            cli_res = dict(zip([p['nome'] for p in progs], em_paralelo(lambda p: cli(p['arquivo']), progs)))
            api_res = {p['nome']: cliente.compilar(p['fonte']) for p in progs}
            parte0(rel)
            parte1(rel, cli_res, api_res, progs)
            parte2(rel, cliente, api_res, progs)
            parte3(rel, api_res, progs)
            parte4(rel, cli_res, api_res, progs)
            parte5(rel, cliente, progs)
            parte6(rel, cliente, porta)
            parte7(rel, cliente, progs)
    finally:
        srv.shutdown()
        srv.server_close()
    print(f"\nRESUMO: {' | '.join(rel.resumo)} | {'TUDO OK' if rel.tudo_ok else 'HÁ FALHAS'}"
          f" ({time.time() - inicio:.0f} s)")
    return 0 if rel.tudo_ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
