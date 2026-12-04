#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Interface do compilador.
python3 lab5_projeto/interface.py                  # abre o navegador
python3 lab5_projeto/interface.py --porta 8080
python3 lab5_projeto/interface.py --sem-navegador  # só o servidor
python3 lab5_projeto/interface.py --verificar      # confere a instalação
"""

import sys

if sys.version_info < (3, 8):
    sys.stderr.write("A interface precisa do Python 3.8 ou mais novo (este é %s).\n"
                     % sys.version.split()[0])
    sys.exit(2)

import errno
import glob
import json
import os
import platform
import re
import socket
import subprocess
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import caminhos
import observador
import mepa_passos

VERSAO = '1.0'
HOST = '127.0.0.1'
PORTA_PADRAO = 8000
MAX_CORPO = 1_000_000          # bytes por requisição
PAGINA = os.path.join(caminhos.WEB, 'index.html')

ENTRADA = re.compile(r'//\s*(?:entrada:\s*(.*)|execucao:\s*(.*?)\s*->)')


# =========================
# Informações do ambiente
# =========================

def _git(*args):
    try:
        r = subprocess.run(['git', '-C', caminhos.RAIZ] + list(args), capture_output=True,
                           text=True, encoding='utf-8', timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def info_ambiente():
    import ply
    linha = _git('log', '-1', '--format=%h %s')
    commit, assunto = (linha.split(' ', 1) + [''])[:2] if linha else (None, None)
    status = _git('status', '--porcelain', '--untracked-files=no')
    return {
        'versao': VERSAO,
        'python': platform.python_version(),
        'sistema': platform.system(),
        'ply': ply.__version__,
        'ply_embutido': os.path.normpath(os.path.dirname(ply.__file__)).startswith(
            os.path.normpath(caminhos.VENDOR)),
        'commit': commit,
        'assunto': assunto,
        'alteracoes_locais': bool(status) if status is not None else None,
        'compilador': 'lab3_gerador/lab3_gerador.py',
        'mepa': 'lab1_tds/mepa (MEPA 5.0 oficial)',
    }


def entrada_declarada(texto):
    """A entrada para LEIT declarada no programa: "// entrada: 5 3 9"."""
    m = ENTRADA.search(texto)
    if not m:
        return ''
    return (m.group(1) or m.group(2) or '').replace(',', ' ').strip()


def carrega_exemplos():
    grupos = [
        ('Demonstrações (Módulo 5)', os.path.join(caminhos.EXEMPLOS, '*.uc')),
        ('Corpus uc-full: válidos', os.path.join(caminhos.CORPUS, '*.uc')),
        ('Corpus uc-full: erros', os.path.join(caminhos.CORPUS, 'errors', '*.uc')),
        ('Lab 3: controle de fluxo e memória', os.path.join(caminhos.LAB3, 'exemplos', '*.uc')),
        ('Lab 3: Fibonacci', os.path.join(caminhos.LAB3, 'fib.uc')),
    ]
    exemplos = []
    for grupo, padrao in grupos:
        for path in sorted(glob.glob(padrao)):
            with open(path, encoding='utf-8', errors='replace') as f:
                texto = f.read()
            exemplos.append({'grupo': grupo, 'nome': os.path.basename(path),
                             'caminho': os.path.relpath(path, caminhos.RAIZ).replace(os.sep, '/'),
                             'fonte': texto, 'entrada': entrada_declarada(texto)})
    return exemplos


# ===========
# O servidor
# ===========

class ErroRequisicao(Exception):
    def __init__(self, status, msg):
        super().__init__(msg)
        self.status = status


class Manipulador(BaseHTTPRequestHandler):
    server_version = 'InterfaceUC/' + VERSAO
    timeout = 30
    protocol_version = 'HTTP/1.1'

    # --- respostas ---------------------------------------------------------------

    def _envia(self, status, corpo, tipo, extras=None):
        self.send_response(status)
        self.send_header('Content-Type', tipo)
        self.send_header('Content-Length', str(len(corpo)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        for k, v in (extras or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(corpo)

    def _json(self, status, obj):
        corpo = json.dumps(obj, separators=(',', ':'), allow_nan=False).encode('utf-8')
        self._envia(status, corpo, 'application/json; charset=utf-8')

    def _erro(self, status, msg):
        # Depois de um erro, a conexão é fechada: se o corpo da requisição não
        # foi lido.
        self.close_connection = True
        corpo = json.dumps({'erro': msg, 'status': status}).encode('utf-8')
        self._envia(status, corpo, 'application/json; charset=utf-8', {'Connection': 'close'})

    def log_message(self, formato, *args):          # o log padrão é ruim
        pass

    def _anota(self, texto):
        if not self.server.silencioso:
            print(f"[{time.strftime('%H:%M:%S')}] {texto}", flush=True)

    # --- verificações ---

    def _confere_host(self):
        """Só aceita requisições endereçadas a este computador."""
        host = (self.headers.get('Host') or '').strip().lower()
        if not host:
            return
        nome = host.rsplit(':', 1)[0] if not host.endswith(']') else host
        if nome not in ('127.0.0.1', 'localhost', '[::1]'):
            raise ErroRequisicao(403, f"host não permitido: {host}")

    def _corpo_json(self):
        tamanho = self.headers.get('Content-Length')
        if tamanho is None:
            raise ErroRequisicao(411, 'falta o cabeçalho Content-Length')
        try:
            tamanho = int(tamanho)
        except ValueError:
            raise ErroRequisicao(400, 'Content-Length inválido')
        if tamanho < 0:
            raise ErroRequisicao(400, 'Content-Length inválido')
        if tamanho > MAX_CORPO:
            self.close_connection = True
            raise ErroRequisicao(413, f'requisição grande demais ({tamanho} bytes; o limite é {MAX_CORPO})')
        bruto = self.rfile.read(tamanho)
        try:
            dados = json.loads(bruto.decode('utf-8'))
        except (UnicodeDecodeError, ValueError) as e:
            raise ErroRequisicao(400, f'JSON inválido: {e}')
        if not isinstance(dados, dict):
            raise ErroRequisicao(400, 'o corpo deve ser um objeto JSON')
        return dados

    @staticmethod
    def _texto(dados, campo, obrigatorio=True):
        v = dados.get(campo)
        if v is None and not obrigatorio:
            return ''
        if not isinstance(v, str):
            raise ErroRequisicao(400, f'o campo "{campo}" deve ser um texto')
        if len(v) > observador.MAX_FONTE:
            raise ErroRequisicao(413, f'o campo "{campo}" passa de {observador.MAX_FONTE} caracteres')
        return v

    # --- rotas ---

    def do_GET(self):
        self._trata(self._get)

    def do_HEAD(self):
        self._trata(self._get)

    def do_POST(self):
        self._trata(self._post)

    def _trata(self, rota):
        try:
            self._confere_host()
            rota()
        except ErroRequisicao as e:
            self._erro(e.status, str(e))
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            detalhe = traceback.format_exc()
            sys.stderr.write(detalhe)
            try:
                self._json(500, {'erro': 'erro interno do servidor', 'detalhe': detalhe, 'status': 500})
            except OSError:
                pass

    def _get(self):
        caminho = self.path.split('?', 1)[0]
        if caminho in ('/', '/index.html'):
            with open(PAGINA, 'rb') as f:
                corpo = f.read()
            self._envia(200, corpo, 'text/html; charset=utf-8', {
                'Content-Security-Policy': "default-src 'none'; script-src 'unsafe-inline'; "
                                           "style-src 'unsafe-inline'; connect-src 'self'; "
                                           "img-src data:; base-uri 'none'; form-action 'none'"})
        elif caminho == '/api/saude':
            self._json(200, dict(self.server.info, ok=True))
        elif caminho == '/api/exemplos':
            self._json(200, {'exemplos': carrega_exemplos()})
        elif caminho == '/favicon.ico':
            self._envia(204, b'', 'image/x-icon')
        elif caminho in ('/api/compilar', '/api/executar'):
            raise ErroRequisicao(405, f'use POST em {caminho}')
        else:
            raise ErroRequisicao(404, f'não encontrado: {caminho}')

    def _post(self):
        caminho = self.path.split('?', 1)[0]
        if caminho in ('/api/saude', '/api/exemplos', '/', '/index.html'):
            raise ErroRequisicao(405, f'use GET em {caminho}')
        if caminho not in ('/api/compilar', '/api/executar'):
            raise ErroRequisicao(404, f'não encontrado: {caminho}')
        dados = self._corpo_json()
        fonte = self._texto(dados, 'fonte')
        if caminho == '/api/compilar':
            r = observador.compilar(fonte)
            if r['ok']:
                self._anota(f"compilar: ok, {len(r['codigo'])} instruções, "
                            f"{r['estatisticas']['ms']} ms")
            else:
                self._anota(f"compilar: {r['erro']['msg']}")
            self._json(200, r)
        else:
            entrada = self._texto(dados, 'entrada', obrigatorio=False)
            r = observador.compilar(fonte)
            if not r['ok']:
                self._json(200, {'ok': False, 'erro': r['erro']})
                return
            t0 = time.perf_counter()
            ex = mepa_passos.executar(r['codigo_texto'], entrada)
            ms = round((time.perf_counter() - t0) * 1000, 1)
            self._anota(f"executar: {ex['executadas']} instruções, saída "
                        f"[{' '.join(ex['saida'][:10])}{' ...' if len(ex['saida']) > 10 else ''}]"
                        f"{', erro: ' + ex['erro'] if ex['erro'] else ''} ({ms} ms)")
            self._json(200, {'ok': True, 'codigo_texto': r['codigo_texto'], 'execucao': ex, 'ms': ms})


class Servidor(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False if os.name == 'nt' else True

    def __init__(self, endereco, info, silencioso=False):
        super().__init__(endereco, Manipulador)
        self.info = info
        self.silencioso = silencioso


def cria_servidor(porta=PORTA_PADRAO, tentar_outras=True, silencioso=False):
    """Abre o servidor na porta pedida ou na próxima livre."""
    info = info_ambiente()
    ultima = None
    for p in range(porta, porta + (20 if tentar_outras else 1)):
        try:
            return Servidor((HOST, p), info, silencioso)
        except OSError as e:
            if e.errno not in (errno.EADDRINUSE, errno.EACCES, getattr(errno, 'WSAEADDRINUSE', -1),
                               10048, 10013):
                raise
            ultima = e
    raise OSError(f"nenhuma porta livre entre {porta} e {porta + 19}: {ultima}")


def abre_navegador(url):
    """Abre o navegador só se tiver interface gráfica."""
    if sys.platform.startswith('linux') and not (os.environ.get('DISPLAY')
                                                 or os.environ.get('WAYLAND_DISPLAY')):
        return False
    try:
        return webbrowser.open(url)
    except Exception:
        return False


def verificar():
    """Confere a instalação sem abrir o servidor: compila e executa fib."""
    print(f"Python {platform.python_version()} ({platform.system()})")
    import ply
    print(f"PLY {ply.__version__} em {os.path.relpath(os.path.dirname(ply.__file__), caminhos.RAIZ)}")
    with open(os.path.join(caminhos.LAB3, 'fib.uc'), encoding='utf-8') as f:
        r = observador.compilar(f.read())
    if not r['ok']:
        print(f"FALHOU: fib.uc não compilou: {r['erro']['msg']}")
        return 1
    print(f"fib.uc: {len(r['tokens'])} tokens, {r['estatisticas']['reducoes']} reduções, "
          f"{len(r['simbolos'])} símbolos, {len(r['codigo'])} instruções")
    ex = mepa_passos.executar(r['codigo_texto'], '10')
    ok = ex['saida'] == ['10', '55'] and not ex['erro']
    print(f"MEPA oficial, entrada 10: saída {' '.join(ex['saida'])} em {ex['executadas']} instruções"
          f" -> {'OK' if ok else 'FALHOU (esperado: 10 55)'}")
    if not os.path.isfile(PAGINA):
        print(f"FALHOU: página não encontrada em {PAGINA}")
        return 1
    srv = cria_servidor(PORTA_PADRAO, silencioso=True)
    porta = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        with socket.create_connection((HOST, porta), timeout=5) as s:
            s.sendall(f"GET /api/saude HTTP/1.1\r\nHost: {HOST}:{porta}\r\nConnection: close\r\n\r\n"
                      .encode())
            resposta = b''
            while True:
                bloco = s.recv(65536)
                if not bloco:
                    break
                resposta += bloco
        http_ok = resposta.startswith(b'HTTP/1.1 200') or resposta.startswith(b'HTTP/1.0 200')
    finally:
        srv.shutdown()
        srv.server_close()
    print(f"servidor HTTP em {HOST}:{porta}: {'OK' if http_ok else 'FALHOU'}")
    tudo = ok and http_ok
    print("INSTALAÇÃO OK" if tudo else "HÁ PROBLEMAS (veja acima)")
    return 0 if tudo else 1


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(
        prog='interface.py',
        description='Interface do compilador µC (Módulo 5, trilha D): servidor local na porta indicada.')
    ap.add_argument('--porta', type=int, default=None,
                    help=f'porta TCP (padrão {PORTA_PADRAO}; se estiver ocupada, usa a próxima livre)')
    ap.add_argument('--sem-navegador', action='store_true', help='não abre o navegador')
    ap.add_argument('--silencioso', action='store_true', help='não escreve uma linha por compilação')
    ap.add_argument('--verificar', action='store_true',
                    help='confere a instalação (compila e executa fib.uc) e sai')
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(errors='replace')
    except (AttributeError, ValueError):
        pass
    if args.verificar:
        return verificar()
    porta = args.porta if args.porta is not None else PORTA_PADRAO
    try:
        srv = cria_servidor(porta, tentar_outras=args.porta is None, silencioso=args.silencioso)
    except OSError as e:
        print(f"Não foi possível abrir o servidor: {e}")
        if args.porta is not None:
            print("Tente outra porta, por exemplo: --porta 8080")
        return 1
    url = f"http://{HOST}:{srv.server_address[1]}/"
    info = srv.info
    commit = f"{info['commit']} {info['assunto']}" if info['commit'] else 'fora de um repositório git'
    print("Interface do compilador µC (Módulo 5, trilha D)")
    print(f"  commit:  {commit}{' (+ alterações locais)' if info['alteracoes_locais'] else ''}")
    print(f"  Python {info['python']}, PLY {info['ply']}"
          f"{' (embutido)' if info['ply_embutido'] else ''}")
    print(f"  Abra no navegador: {url}")
    print("  Ctrl+C encerra.", flush=True)
    if not args.sem_navegador:
        threading.Timer(0.5, abre_navegador, args=(url,)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrado.")
    finally:
        srv.server_close()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
