#!/usr/bin/env python3
"""V19 classroom relay. Only a fixed local V16 backend; never Google Cloud."""
import argparse, ipaddress, json, secrets, urllib.request, urllib.error
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from threading import BoundedSemaphore
ROOT=Path(__file__).resolve().parent
UPSTREAM='http://127.0.0.1:8765'
LANGS={'tr','ka','ps','ar','uk','ru','en','de','ro','bs','sr'}
SLOTS=BoundedSemaphore(4)
PORT=8767
# Never use system HTTP proxy for loopback traffic.
OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}))
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,status,data,ctype='application/json; charset=utf-8'):
        body=json.dumps(data,ensure_ascii=False).encode() if isinstance(data,dict) else data
        self.send_response(status);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def route(self):
        host=self.headers.get('Host','');origin=self.headers.get('Origin');allowed=self.server.allowed_hosts
        if host not in allowed or (origin is not None and origin!='http://'+host):return None
        path=urlsplit(self.path).path;prefix=self.server.prefix
        if not path.startswith(prefix):return None
        return path[len(prefix):]
    def upstream(self,path,data=None):
        req=urllib.request.Request(UPSTREAM+path,data=None if data is None else json.dumps(data,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'} if data is not None else {})
        try:
            with OPENER.open(req,timeout=55 if data else 3) as res:return res.status,json.load(res)
        except urllib.error.HTTPError as e:return e.code,{'error':'Moteur INT8 indisponible ou requête refusée.'}
        except (OSError,ValueError):return 503,{'error':'Démarre la V16 sur le port 8765.'}
    def do_GET(self):
        route=self.route()
        if route is None:return self.reply(403,{'error':'Accès non autorisé.'})
        if route in ('','index.html'):return self.reply(200,(ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        if route=='health':
            status,d=self.upstream('/health');return self.reply(status,{'state':d.get('state','unavailable'),'languages':d.get('languages',[]),'error':d.get('error',''),'backend':d.get('backend','')})
        return self.reply(404,{'error':'Route inconnue.'})
    def do_POST(self):
        route=self.route()
        if route is None:return self.reply(403,{'error':'Accès non autorisé.'})
        if route!='batch':return self.reply(404,{'error':'Route inconnue.'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=16000 or self.headers.get_content_type()!='application/json':raise ValueError()
            d=json.loads(self.rfile.read(n));qs=d['q'];lang=d['target']
            if d.get('source')!='fr' or lang not in LANGS or not isinstance(qs,list) or not 1<=len(qs)<=4 or any(not isinstance(q,str) or not q.strip() or len(q)>1000 for q in qs):raise ValueError()
        except (ValueError,TypeError,KeyError):return self.reply(400,{'error':'Requête invalide.'})
        if not SLOTS.acquire(False):return self.reply(429,{'error':'Moteur occupé. Réessaie.'})
        try:
            status,result=self.upstream('/batch',{'q':qs,'source':'fr','target':lang});self.reply(status,result)
        finally:SLOTS.release()
def make_server(host='127.0.0.1',port=PORT,token=None):
    s=ThreadingHTTPServer((host,port),Handler);p=s.server_port;s.allowed_hosts={f'{host}:{p}'}
    if host=='127.0.0.1':s.allowed_hosts.add(f'localhost:{p}')
    s.prefix='/'+token+'/' if token else '/';return s
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--classe',metavar='IP_PRIVEE',help='Mode réseau local autorisé uniquement');args=a.parse_args();host='127.0.0.1';token=None
    if args.classe:
        ip=ipaddress.IPv4Address(args.classe)
        if not any(ip in ipaddress.IPv4Network(net) for net in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):a.error('Adresse privée IPv4 requise.')
        host=str(ip);token=secrets.token_urlsafe(16)
    with make_server(host,PORT,token) as s:
        print(f'Écoute & Lis V19 : http://{host}:{s.server_port}{s.prefix}',flush=True)
        print('V16 doit rester active sur 127.0.0.1:8765. Aucun appel Google Cloud.',flush=True)
        if token:print('Réseau local HTTP : textes non personnels uniquement, lien réservé à la classe. Arrêter après la séance. Chrome natif peut être indisponible : INT8 prend le relais.',flush=True)
        try:s.serve_forever()
        except KeyboardInterrupt:pass
