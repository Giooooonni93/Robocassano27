"""Quanti zeri dei laser si toglierebbero tenendo l'ultima distanza buona per 0,3 / 0,5 / 1 / 2 / 3 s, e di quanto si sbaglia
(22/12). Scatole nere del 15 e 18/12 (sketch V6). Dalla cartella del repository: python3 -I Strumenti_prove_Claude/misura_zeri_laser.py"""
import json,glob,collections,statistics as st
def righe(p):
    for l in open(p,errors='ignore'):
        try: yield json.loads(l)
        except ValueError: pass
H=(.3,.5,1,2,3)
for idx,nome in ((1,'DAVANTI'),(0,'SINISTRO')):
    zeri=0;senza=0;salv=collections.Counter();err=collections.defaultdict(list);fermi=collections.Counter();mano=collections.Counter()
    for p in glob.glob('ScatoleNere/run_2026-12-15*.jsonl')+glob.glob('ScatoleNere/run_2026-12-18*.jsonl'):
        prev=t_ok=lt=ini=None;mosso=False
        for r in righe(p):
            if r.get('tipo')!='c':continue
            d=r.get('d');ok=not str(r.get('stato','')).startswith('In attesa') and r.get('ard') and isinstance(d,list) and d!=[0,0,0]
            if not ok or (lt and r['t']-lt>.5): prev=ini=None;lt=r['t'];continue
            lt=r['t'];v=d[idx];m=r.get('mot') or ['Stop',0,0]
            k='fermo' if m[0]=='Stop' else ('gira' if abs(m[2])>=100 else 'avanza')
            mano[k]+=1
            if v==0:
                zeri+=1;fermi[k]+=1
                if prev is None: senza+=1;continue
                ini=ini or r['t']
                mosso=mosso or k!='fermo'
                for h in H:
                    if r['t']-t_ok<=h: salv[h]+=1
            else:
                if ini is not None:
                    dt=r['t']-t_ok
                    for a,b in ((0,.3),(.3,.5),(.5,1),(1,2),(2,3),(3,99)):
                        if a<dt<=b: err[b].append(abs(v-prev))
                prev=v;t_ok=r['t'];ini=None;mosso=False
    print(nome,'zeri',zeri,'senza valore prima',senza)
    print('  tolti tenendo il valore per:',{h:f'{100*salv[h]/zeri:.0f}%' for h in H})
    print('  errore del valore tenuto (cm) mediana/p90:',{b:(len(e),st.median(e),sorted(e)[int(.9*len(e))]) for b,e in sorted(err.items())})
    print('  % di zeri per movimento:',{k:f'{100*fermi[k]/mano[k]:.0f}%' for k in mano})
