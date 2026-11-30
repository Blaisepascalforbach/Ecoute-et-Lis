"""Local experimental NLLB translator; no document persistence or remote inference."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import json, threading, os, webbrowser, time, sys, gc, shutil, unicodedata, re
from collections import OrderedDict
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
ROOT=Path(__file__).resolve().parent
CODES={'tr':'tur_Latn','ka':'kat_Geor','ps':'pbt_Arab','ar':'arb_Arab','uk':'ukr_Cyrl','ru':'rus_Cyrl','en':'eng_Latn','de':'deu_Latn','ro':'ron_Latn','bs':'bos_Latn','sr':'srp_Cyrl'}
STATE={'state':'loading','languages':[], 'stage':'Installation du modèle local'}
ENGINE=None
# A single inference at a time; user requests outrank queued lexical preparation.
class InferenceGate:
    def __init__(self):
        self.cv=threading.Condition(); self.busy=False; self.waiting=0
    def run(self, fn, priority=True):
        with self.cv:
            if priority: self.waiting+=1
            try:
                self.cv.wait_for(lambda: not self.busy and (priority or not self.waiting))
                self.busy=True
            finally:
                if priority: self.waiting-=1
        try: return fn()
        finally:
            with self.cv:
                self.busy=False; self.cv.notify_all()
GATE=InferenceGate()
MODEL='facebook/nllb-200-distilled-600M'
PROBES=['Amicalement','contenus','Le professeur distribue une feuille.','Calcule le périmètre du rectangle.']
# Targeted corrections for demonstrated errors, not a substitute for inference.
# Exact matches only: no substitution inside arbitrary sentences.
CORRECTIONS={
 'tr':{'rectangle':'dikdörtgen','périmètre':'çevre','calcule le périmètre du rectangle':'Dikdörtgenin çevresini hesapla.'},
 'ar':{'rectangle':'مستطيل','périmètre':'محيط','amicalement':'مع أطيب التحيات','calcule le périmètre du rectangle':'احسب محيط المستطيل.'},
}
def correction(text,lang):
    key=unicodedata.normalize('NFC',text).strip().lower().rstrip('.!?…').strip()
    return CORRECTIONS.get(lang,{}).get(key)

class Engine:
    def __init__(self):
        import torch
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        self.torch=torch
        torch.set_num_threads(min(4,os.cpu_count() or 2))
        self.tokenizer=AutoTokenizer.from_pretrained(MODEL,src_lang='fra_Latn',trust_remote_code=False)
        STATE['stage']='Chargement des poids du modèle'
        self.model=AutoModelForSeq2SeqLM.from_pretrained(MODEL,trust_remote_code=False).eval()
        self.device='cpu'; self.backend='pytorch'; self.cache=OrderedDict()
        if os.environ.get('ECOUTE_DEVICE','auto')!='cpu' and torch.backends.mps.is_available():
            try:
                self.model.to('mps'); self.device='mps'
            except (RuntimeError, NotImplementedError):
                self.model.to('cpu'); self.device='cpu'
        STATE['device']=self.device
        for code in CODES.values():
            if self.tokenizer.convert_tokens_to_ids(code)==self.tokenizer.unk_token_id: raise RuntimeError('Code langue absent : '+code)
    def _infer(self, texts, lang):
        t=self.tokenizer(texts,return_tensors='pt',padding=True,truncation=False)
        size=t['input_ids'].shape[1]
        if size>480: raise ValueError('Passage trop long (480 tokens maximum).')
        # Short lexical requests use greedy decoding; sentences retain beam search.
        beams=1 if all(len(x.split())==1 for x in texts) else 2
        limit=min(512,max(48,4*size+24))
        def generate():
            with self.torch.inference_mode():
                return self.model.generate(**{k:v.to(self.device) for k,v in t.items()},forced_bos_token_id=self.tokenizer.convert_tokens_to_ids(CODES[lang]),max_new_tokens=limit,num_beams=beams).cpu()
        try: out=generate()
        except (RuntimeError, NotImplementedError):
            if self.device!='mps': raise
            print('Accélération MPS indisponible : retour au processeur.',flush=True)
            self.model.to('cpu'); self.device='cpu'; STATE['device']='cpu'
            self.torch.mps.empty_cache()
            out=generate()
        if out.shape[1]>=limit: raise ValueError('Traduction potentiellement tronquée.')
        values=[x.strip() for x in self.tokenizer.batch_decode(out,skip_special_tokens=True)]
        if len(values)!=len(texts): raise RuntimeError('Réponse incomplète du modèle.')
        return values
    def translate_many(self, texts, lang):
        missing=list(dict.fromkeys(t for t in texts if (lang,t) not in self.cache and not correction(t,lang)))
        fresh=dict(zip(missing,self._infer(missing,lang))) if missing else {}
        values=[]
        for t in texts:
            key=(lang,t); value=correction(t,lang) or self.cache.get(key,fresh.get(t,'')); values.append(value)
            if value: self.cache[key]=value; self.cache.move_to_end(key)
        while len(self.cache)>4000: self.cache.popitem(last=False)
        return values

    def translate(self,text,lang):
        value=self.translate_many([text],lang)[0]
        if not value: raise ValueError('Traduction vide.')
        return value

class QuantizedEngine(Engine):
    def __init__(self):
        import ctranslate2 as ct
        from transformers import AutoTokenizer
        from huggingface_hub import snapshot_download
        self.cache=OrderedDict(); self.device='cpu'; self.backend='ctranslate2-int8'
        source=Path(snapshot_download(MODEL,local_files_only=True))
        self.tokenizer=AutoTokenizer.from_pretrained(str(source),src_lang='fra_Latn',local_files_only=True,trust_remote_code=False)
        dest=ROOT/'modele-ct2-int8-v1'
        if not (dest/'model.bin').is_file():
            STATE['stage']='Conversion locale INT8 (une seule fois)'
            print('Conversion du modèle déjà téléchargé vers INT8…',flush=True)
            tmp=ROOT/'modele-ct2-int8-v1.tmp'
            if tmp.exists(): shutil.rmtree(tmp)
            converter=ct.converters.TransformersConverter(str(source),trust_remote_code=False)
            converter.convert(str(tmp),quantization='int8')
            if dest.exists(): shutil.rmtree(dest)
            tmp.rename(dest)
            del converter; gc.collect()
        STATE['stage']='Chargement du moteur optimisé'
        self.translator=ct.Translator(str(dest),device='cpu',compute_type='int8',intra_threads=min(4,os.cpu_count() or 2),inter_threads=1)
        for code in CODES.values():
            if self.tokenizer.convert_tokens_to_ids(code)==self.tokenizer.unk_token_id: raise RuntimeError('Code langue absent : '+code)
    def _infer(self,texts,lang):
        tokens=[self.tokenizer.convert_ids_to_tokens(self.tokenizer.encode(x)) for x in texts]
        if any(len(x)>480 for x in tokens): raise ValueError('Passage trop long (480 tokens maximum).')
        # Keep word and sentence batches separate to avoid excessive decoding.
        values=['']*len(texts)
        for lexical in (True,False):
            ids=[i for i,t in enumerate(texts) if (len(t.split())==1)==lexical]
            if not ids: continue
            source=[tokens[i] for i in ids]
            limit=min(512,max(32 if lexical else 48,4*max(map(len,source))+24))
            outputs=self.translator.translate_batch(source,target_prefix=[[CODES[lang]] for _ in source],beam_size=1 if lexical else 2,max_input_length=480,max_decoding_length=limit)
            if len(outputs)!=len(ids): raise RuntimeError('Réponse incomplète du modèle.')
            for i,result in zip(ids,outputs):
                hyp=result.hypotheses[0]
                if not hyp or hyp[0]!=CODES[lang]: raise RuntimeError('Préfixe de langue inattendu.')
                if len(hyp)>=limit-1: raise ValueError('Traduction potentiellement tronquée.')
                values[i]=self.tokenizer.decode(self.tokenizer.convert_tokens_to_ids(hyp[1:]),skip_special_tokens=True).strip()
        return values

def load(diagnostic=False):
    global ENGINE
    try:
        print('Chargement du modèle NLLB depuis le cache local si disponible.',flush=True)
        if os.environ.get('ECOUTE_BACKEND')=='pytorch':
            e=Engine()
        else:
            try:
                e=QuantizedEngine()
                start=time.monotonic()
                if not e._infer(['Bonjour.'],'tr')[0]: raise RuntimeError('Test INT8 vide')
                probe_seconds=time.monotonic()-start
            except Exception as exc:
                STATE['optimization_error']=str(exc)[:500]
                print('INT8 indisponible : '+str(exc)+' ; retour explicite au moteur V13.',flush=True)
                gc.collect(); e=Engine()
        ENGINE=e
        STATE.update(device=e.device,backend=e.backend)
        STATE['stage']='Test de démarrage (une traduction)'
        start=time.monotonic()
        if e.backend=='ctranslate2-int8': elapsed=probe_seconds
        else:
            if not e._infer(['Bonjour.'],'tr')[0]: raise RuntimeError('Test de démarrage vide.')
            elapsed=time.monotonic()-start
        print('Test de démarrage : '+str(round(elapsed,1))+' s ; moteur '+e.device,flush=True)
        STATE.update(state='ready',stage='Prêt',languages=list(CODES),validated=['tr'],startup_probe_seconds=round(elapsed,3))
        print('Traducteur prêt. Les autres langues sont disponibles, mais non testées à ce démarrage.',flush=True)
        if diagnostic:
            for l in CODES:
                start=time.monotonic(); values=e.translate_many(PROBES,l)
                if not all(values): raise RuntimeError('Réponse vide pour '+l)
                print('Test technique '+l+' ('+str(round(time.monotonic()-start,1))+' s) : '+json.dumps(dict(zip(PROBES,values)),ensure_ascii=False),flush=True)
                if l not in STATE['validated']: STATE['validated'].append(l)
    except Exception as e:
        STATE.update(state='error',error=str(e)[:500]); print('Erreur de chargement :',e,flush=True)
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,status,data,typ='application/json; charset=utf-8'):
        b=json.dumps(data,ensure_ascii=False).encode() if isinstance(data,dict) else data
        self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers()
        try: self.wfile.write(b)
        except (BrokenPipeError,ConnectionResetError): pass
    def valid(self):
        port=self.server.server_port
        return self.headers.get('Host') in (f'127.0.0.1:{port}',f'localhost:{port}') and self.headers.get('Origin') in (None,f'http://127.0.0.1:{port}',f'http://localhost:{port}')
    def do_GET(self):
        if not self.valid():return self.reply(403,{'error':'Accès local uniquement.'})
        path=urlsplit(self.path).path
        if path=='/health':return self.reply(200,dict(STATE))
        if path in ('/','/index.html'):return self.reply(200,(ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        return self.reply(404,{'error':'Page introuvable.'})
    def do_POST(self):
        if not self.valid() or self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.reply(403,{'error':'Requête refusée.'})
        path=urlsplit(self.path).path
        if path not in ('/translate','/batch'):return self.reply(404,{'error':'Route inconnue.'})
        if STATE['state']!='ready':return self.reply(503,{'error':'Traducteur non prêt.'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=16000:raise ValueError('Requête trop longue.')
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict):raise ValueError('Requête invalide.')
            lang=d.get('target'); batch=path=='/batch'; qs=d.get('q') if batch else [d.get('q')]
            if d.get('source')!='fr' or lang not in CODES or not isinstance(qs,list) or not 1<=len(qs)<=8 or any(not isinstance(q,str) or not q.strip() or len(q)>1500 for q in qs):raise ValueError('Texte ou langue invalide.')
            values=GATE.run(lambda: ENGINE.translate_many(qs,lang),priority=not(batch and d.get('background') is True))
            if len(values)!=len(qs):raise RuntimeError('Réponse incomplète.')
            if batch:return self.reply(200,{'translations':[{'translatedText':v} if v else {'error':'Traduction vide.'} for v in values]})
            if not values[0]:raise ValueError('Traduction vide.')
            self.reply(200,{'translatedText':values[0]})
        except (ValueError,TypeError) as e:self.reply(400,{'error':str(e)})
        except Exception as e:self.reply(500,{'error':'Erreur du moteur de traduction.'});print('Erreur de traduction :',type(e).__name__,flush=True)
if __name__=='__main__':
    if '--benchmark' in sys.argv:
        load();
        if STATE['state']!='ready': sys.exit(1)
        print('Moteur :',ENGINE.backend,ENGINE.device,flush=True)
        for lang in ('tr','ka','ps','ar'):
            start=time.monotonic(); raw=ENGINE._infer(PROBES,lang); elapsed=time.monotonic()-start
            print(json.dumps({'lang':lang,'secondes_inference_brute':round(elapsed,3),'brut':dict(zip(PROBES,raw))},ensure_ascii=False),flush=True)
            start=time.monotonic(); corrected=ENGINE.translate_many(PROBES,lang); uncached=time.monotonic()-start
            start=time.monotonic(); warm=ENGINE.translate_many(PROBES,lang); cached=time.monotonic()-start
            print(json.dumps({'lang':lang,'secondes_requete':round(uncached,3),'secondes_cache':round(cached,4),'reponses':dict(zip(PROBES,corrected))},ensure_ascii=False),flush=True)
        sys.exit(0)
    if '--diagnostic' in sys.argv:
        load(diagnostic=True);sys.exit(0 if STATE['state']=='ready' else 1)
    s=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
    threading.Thread(target=load,daemon=True).start()
    threading.Timer(1,lambda:webbrowser.open('http://127.0.0.1:8765/')).start()
    print('Écoute & Lis : http://127.0.0.1:8765/ — Ctrl+C pour quitter.',flush=True)
    try:s.serve_forever()
    except KeyboardInterrupt:pass
    finally:s.server_close()
