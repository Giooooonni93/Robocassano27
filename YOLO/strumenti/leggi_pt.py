"""Legge i dati scritti dentro un modello .pt di Ultralytics SENZA installare torch (19/12).

    python3 -I YOLO/strumenti/leggi_pt.py cartella/*.pt

Per ogni file una riga JSON: data dell'addestramento, versione di Ultralytics, classi, dimensione delle foto (imgsz),
epoche, dataset usato (percorso sul PC di chi l'ha addestrato), modello di partenza, risultati (mAP o accuratezza).
Usato per riconoscere i modelli trovati nella cartella pi del Raspberry. Non esegue il modello: lo legge soltanto, con
classi "finte" al posto di quelle di torch e Ultralytics (un .pt è uno zip con un pickle dentro).
"""
import zipfile, pickle, sys, json, os
class Finto:
    def __init__(self, *a, **k): self._a = a
    def __setstate__(self, s): self.__dict__['_stato'] = s
    def __call__(self, *a, **k): return Finto()
class Unp(pickle.Unpickler):
    def find_class(self, mod, name):
        if mod == 'collections' and name == 'OrderedDict':
            import collections; return collections.OrderedDict
        if mod == 'builtins' and name in ('set','frozenset','slice','getattr'):
            return getattr(__builtins__, name) if name != 'getattr' else (lambda *a: Finto())
        return type(name, (Finto,), {'__module__': mod})
    def persistent_load(self, pid): return None
def leggi(p):
    z = zipfile.ZipFile(p)
    pk = [n for n in z.namelist() if n.endswith('data.pkl')][0]
    d = Unp(z.open(pk)).load()
    out = {}
    if isinstance(d, dict):
        for k in ('date','version','epoch','best_fitness','train_metrics','license','docs'):
            if k in d: out[k] = d[k]
        ta = d.get('train_args') or {}
        if isinstance(ta, dict):
            out['train'] = {k: ta.get(k) for k in ('model','data','imgsz','epochs','batch','task','name','project','fliplr','pretrained') if k in ta}
        m = d.get('model') or d.get('ema')
        st = getattr(m, '_stato', None) or getattr(m, '__dict__', {})
        if isinstance(st, dict):
            out['names'] = st.get('names')
            y = st.get('yaml')
            if isinstance(y, dict): out['yaml_file'] = y.get('yaml_file'); out['nc'] = y.get('nc'); out['scale']=y.get('scale')
            out['tipo_modello'] = type(m).__name__
            a = st.get('args')
            if isinstance(a, dict) and 'train' not in out: out['train'] = {k: a.get(k) for k in ('model','data','imgsz','epochs','task','name') if k in a}
    return out
for p in sys.argv[1:]:
    try: r = leggi(p)
    except Exception as e: r = {'errore': repr(e)[:200]}
    print(json.dumps({'file': os.path.basename(p), 'MB': round(os.path.getsize(p)/1e6,1), **r}, default=str, ensure_ascii=False))
