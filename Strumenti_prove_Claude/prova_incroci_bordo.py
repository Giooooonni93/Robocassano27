"""Prova dei FALSI INCROCI (FIX 188, scatola nera 18/12 09:13, V72.1): il controllo "incrocio senza verde" della versione
(AnalizzaIncrocio, e MascheraRobot dalla V72.2) fatto girare sulle foto vere della camera linea salvate nella scatola nera
(campo img_l, una ogni ~0,5 s), solo durante il seguilinea. Stampa le foto in cui la versione vedrebbe un incrocio e con
che correzione: dal 03/12 (lente Wide) il bordo del robot in fondo all'immagine faceva vedere incroci dappertutto.

Uso:  python3 -I prova_incroci_bordo.py <cartella versione> <scatola nera .jsonl> [cartella dove salvare le foto]
"""
import ast
import base64
import json
import os
import sys
import types

import cv2
import numpy as np


def carica(versione):
    sorgente = open(os.path.join(versione, "RwdFoto.py"), encoding="utf-8").read()
    albero = ast.parse(sorgente)
    nomi = {"AnalizzaIncrocio", "MascheraRobot"}
    fn = [n for n in albero.body if isinstance(n, ast.FunctionDef) and n.name in nomi]
    spec = os.path.join(versione, "ViennaDataConf.py")
    conf = types.ModuleType("ViennaDataConf")
    conf.__file__ = spec
    exec(compile(open(spec, encoding="utf-8").read(), spec, "exec"), conf.__dict__)
    ns = {"RwdConf": conf, "cv2": cv2, "np": np}
    exec(compile(ast.Module(body=fn, type_ignores=[]), "RwdFoto.py", "exec"), ns)
    return ns, conf


def main():
    versione, scatola = os.path.abspath(sys.argv[1]), sys.argv[2]
    uscita = sys.argv[3] if len(sys.argv) > 3 else None
    if uscita:
        os.makedirs(uscita, exist_ok=True)
    ns, conf = carica(versione)
    maschera = ns.get("MascheraRobot", lambda img: img)
    soglia = None
    trovati, foto = [], 0
    for riga in open(scatola, encoding="utf-8"):
        r = json.loads(riga)
        if r.get("tipo") == "evento" and soglia is None and "soglia" in str(r.get("testo", "")):
            try:
                soglia = int(str(r["testo"]).split("soglia ")[1].split()[0])
            except (IndexError, ValueError):
                pass
        if r.get("tipo") != "c" or not r.get("img_l") or not str(r.get("stato", "")).startswith("Seguilinea"):
            continue
        foto += 1
        img = cv2.imdecode(np.frombuffer(base64.b64decode(r["img_l"]), np.uint8), 1)
        img = cv2.resize(img, (440, 260))
        ok, ang, y = ns["AnalizzaIncrocio"](maschera(img), soglia or getattr(conf, "SOGLIA_NERO", 110))
        if ok and y >= 0.35 * img.shape[0]:
            trovati.append((r["t"], ang))
            if uscita:
                cv2.imwrite(os.path.join(uscita, f"t{r['t']:06.1f}_ang{ang:+.0f}.jpg"), img)
    grandi = [x for x in trovati if abs(x[1]) >= 45]
    print(f"== {os.path.basename(versione)}: {foto} foto del seguilinea, soglia del nero {soglia}")
    print("   incroci visti:", len(trovati), " con correzione >= 45 gradi:", len(grandi))
    print("   " + ", ".join(f"{t:.1f} s ({a:+.0f})" for t, a in trovati))


if __name__ == "__main__":
    main()
