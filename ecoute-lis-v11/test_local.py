"""Tests sans poids du modèle : aucune mesure de vitesse réelle."""
import server as s
from collections import OrderedDict
import threading, urllib.request, json, unittest
class Fake(s.Engine):
    def __init__(self):self.cache=OrderedDict();self.calls=[]
    def _infer(self,texts,lang):self.calls.append((texts,lang));return [f'{lang}:{x}' for x in texts]
class Tests(unittest.TestCase):
    def test_cache_corrections_and_general_words(self):
        e=Fake(); q=['rectangle','Calcule le périmètre du rectangle.','astronomie','astronomie']
        a=e.translate_many(q,'tr');self.assertEqual(a[:2],['dikdörtgen','Dikdörtgenin çevresini hesapla.']);self.assertEqual(e.calls,[(['astronomie'],'tr')]);self.assertEqual(e.translate_many(q,'tr'),a);self.assertEqual(len(e.calls),1)
        self.assertEqual(e.translate('Calcule le périmètre du rectangle.','ar'),'احسب محيط المستطيل.')
        for l in s.CODES:self.assertEqual(e.translate('inédit',l),l+':inédit')
    def test_http(self):
        s.ENGINE=Fake();s.STATE.update(state='ready',languages=list(s.CODES),backend='fake');srv=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler);t=threading.Thread(target=srv.serve_forever,daemon=True);t.start();url=f'http://127.0.0.1:{srv.server_port}'
        try:
            self.assertIn(b'V14',urllib.request.urlopen(url+'/?utm_source=test').read());self.assertEqual(json.load(urllib.request.urlopen(url+'/health'))['state'],'ready')
            for path,q in [('/translate','rectangle'),('/batch',['rectangle','inédit'])]:
                req=urllib.request.Request(url+path,data=json.dumps(dict(q=q,source='fr',target='tr')).encode(),headers={'Content-Type':'application/json'});d=json.load(urllib.request.urlopen(req));self.assertEqual(d['translatedText'] if path=='/translate' else d['translations'][0]['translatedText'],'dikdörtgen')
        finally:srv.shutdown();srv.server_close();t.join()
    def test_ct2_mapping(self):
        from types import SimpleNamespace
        e=s.QuantizedEngine.__new__(s.QuantizedEngine)
        e.tokenizer=SimpleNamespace(encode=lambda x:x.split(),convert_ids_to_tokens=lambda x:x,convert_tokens_to_ids=lambda x:x,decode=lambda x,**kw:' '.join(x))
        e.translator=SimpleNamespace(translate_batch=lambda x,target_prefix,**kw:[SimpleNamespace(hypotheses=[p+['traduit']]) for p in target_prefix]);self.assertEqual(e._infer(['mot','une phrase'],'ka'),['traduit','traduit'])
if __name__=='__main__':unittest.main()
