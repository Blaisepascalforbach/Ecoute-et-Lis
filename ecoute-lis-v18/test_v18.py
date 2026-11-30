import json, threading, unittest, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import relay
class FakeV16(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def out(self,d):
  b=json.dumps(d).encode();self.send_response(200);self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
 def do_GET(self):self.out({'state':'ready','languages':sorted(relay.LANGS),'backend':'ctranslate2-int8'})
 def do_POST(self):
  assert self.path=='/batch';d=json.loads(self.rfile.read(int(self.headers['Content-Length'])));self.out({'translations':[{'translatedText':d['target']+': '+q} for q in d['q']]})
class Test(unittest.TestCase):
 def setUp(self):
  self.up=ThreadingHTTPServer(('127.0.0.1',0),FakeV16);threading.Thread(target=self.up.serve_forever,daemon=True).start();self.old=relay.UPSTREAM;relay.UPSTREAM=f'http://127.0.0.1:{self.up.server_port}';self.s=relay.make_server(port=0,token='test');threading.Thread(target=self.s.serve_forever,daemon=True).start();self.base=f'http://127.0.0.1:{self.s.server_port}'
 def tearDown(self):
  for s in (self.s,self.up):s.shutdown();s.server_close()
  relay.UPSTREAM=self.old
 def req(self,path,data=None,origin=None):
  h={'Content-Type':'application/json'}
  if origin:h['Origin']=origin
  req=urllib.request.Request(self.base+path,headers=h,data=None if data is None else json.dumps(data).encode())
  try:
   with urllib.request.urlopen(req) as r:return r.status,r.read()
  except urllib.error.HTTPError as e:return e.code,e.read()
 def test(self):
  self.assertEqual(self.req('/')[0],403);self.assertEqual(self.req('/test/')[0],200);self.assertEqual(self.req('/test/health')[0],200)
  for lang in relay.LANGS:
   code,b=self.req('/test/batch',{'q':['Bonjour'],'source':'fr','target':lang});self.assertEqual(code,200);self.assertEqual(json.loads(b)['translations'][0]['translatedText'],lang+': Bonjour')
  self.assertEqual(self.req('/test/batch',{'q':['Bonjour'],'source':'fr','target':'xx'})[0],400);self.assertEqual(self.req('/test/health',origin='https://other.example')[0],403)
  self.up.shutdown();self.up.server_close();self.assertEqual(self.req('/test/health')[0],503)
if __name__=='__main__':unittest.main()
