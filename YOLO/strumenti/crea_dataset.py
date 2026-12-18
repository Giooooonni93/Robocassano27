"""Mette insieme il dataset per addestrare il modello della linea (formato YOLO, classi e ordine di Cross3).

  - pista nuova (prepara_foto_pista.py): le foto con le etichette sicure, più quelle controllate dai ragazzi
    (revisioni.json accanto a proposte.json: {"nome": [[classe, x1, y1, x2, y2], ...] oppure "scarta"});
    le foto "da controllare" non ancora controllate restano fuori.
  - incroci vecchi (dataset_cls di "RETEIA Robot"): la cartella dice il tipo; i riquadri si calcolano coi colori
    (Dx/Sx/Fr: un riquadro per ogni quadrato verde prima dell'incrocio; FDx/FSx/FFr: "Ln" su tutta la foto).

Divisione: le gare in PROVA (--prova) non entrano mai nell'addestramento: servono a misurare il modello su foto che
non ha mai visto. Delle altre, una gara ogni 5 va in "val" (per scegliere l'epoca migliore).

    python3 -I YOLO/strumenti/crea_dataset.py ClaudeRob_V72.2 YOLO/dati/pista_nuova YOLO/dati/incroci_vecchi <uscita> \
        --prova 2026-12-15_08-48-01 2026-12-18_09-13-35
"""
import argparse
import glob
import json
import os
import shutil
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prepara_foto_pista import CLASSI, LATO, carica_versione, macchie_verdi, riga_yolo  # noqa: E402


def etichette_vecchie(img, tipo, ns, conf):
    """Riquadri per una foto del dataset vecchio, o None se i colori non sono d'accordo con la cartella."""
    if tipo in ("FDx", "FSx", "FFr"):
        return [("Ln", 0, 0, LATO, LATO)]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    verde = cv2.morphologyEx(cv2.inRange(hsv, ns["lower_green"], ns["upper_green"]), cv2.MORPH_OPEN,
                             np.ones((5, 5), np.uint8))
    macchie = macchie_verdi(verde, hsv, conf)
    if not macchie:
        return None
    soglia = int(cv2.threshold(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 0, 255, cv2.THRESH_OTSU)[0])
    ns["lower_black"] = np.array([0, 0, 0])
    ns["upper_black"] = np.array([180, 150, max(60, min(170, soglia))])
    dettagli = {}
    try:
        geo, _ = ns["VerdiGeometria"](img, dettagli)
    except ValueError:
        geo = None
    if geo == tipo:
        return [(tipo, x, y, x + w, y + h) for x, y, w, h, t in dettagli.get("macchie", []) if t == "valido"]
    if geo is None and len(macchie) == (2 if tipo == "Fr" else 1):   # i colori non giudicano: basta che i conti tornino
        return [(tipo, x, y, x + w, y + h) for x, y, w, h, _ in macchie]
    return None


def copia(dest, parte, nome, img_src, righe):
    for sotto in ("images", "labels"):
        os.makedirs(os.path.join(dest, parte, sotto), exist_ok=True)
    shutil.copyfile(img_src, os.path.join(dest, parte, "images", nome + ".jpg"))
    with open(os.path.join(dest, parte, "labels", nome + ".txt"), "w", encoding="utf-8") as f:
        f.write("".join(r + "\n" for r in righe))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("versione")
    ap.add_argument("pista_nuova")
    ap.add_argument("vecchie")
    ap.add_argument("uscita")
    ap.add_argument("--prova", nargs="*", default=[])
    ap.add_argument("--senza_vecchie", action="store_true")
    a = ap.parse_args()
    ns, conf = carica_versione(os.path.abspath(a.versione))
    if os.path.exists(a.uscita):
        shutil.rmtree(a.uscita)
    conta = {}

    def aggiungi(parte, nome, src, box):
        copia(a.uscita, parte, nome, src, [riga_yolo(*b) for b in box])
        k = (parte, box[0][0] if box else "vuota")
        conta[k] = conta.get(k, 0) + 1

    # pista nuova
    d = json.load(open(os.path.join(a.pista_nuova, "proposte.json"), encoding="utf-8"))
    rev_file = os.path.join(a.pista_nuova, "revisioni.json")
    revisioni = json.load(open(rev_file, encoding="utf-8")) if os.path.exists(rev_file) else {}
    gare = sorted({p["run"] for p in d["foto"]} - set(a.prova))
    val = set(gare[2::5])
    for p in d["foto"]:
        box = p["riquadri"]
        if p["nome"] in revisioni:
            if revisioni[p["nome"]] == "scarta":
                continue
            box = revisioni[p["nome"]]
        elif p["da_controllare"]:
            continue
        parte = "test" if p["run"] in a.prova else "val" if p["run"] in val else "train"
        aggiungi(parte, "pn_" + p["nome"], os.path.join(a.pista_nuova, "images", p["nome"] + ".jpg"), box)

    # incroci vecchi: "val" del dataset vecchio -> val, "test" -> train (le foto di train sono rimaste sul Mac)
    if not a.senza_vecchie:
        scartate = 0
        for src in sorted(glob.glob(os.path.join(a.vecchie, "*", "*", "*.jpg"))):
            parte_v, tipo = src.split(os.sep)[-3:-1]
            img = cv2.resize(cv2.imread(src), (LATO, LATO))
            box = etichette_vecchie(img, tipo, ns, conf)
            if box is None:
                scartate += 1
                continue
            aggiungi("val" if parte_v == "val" else "train", f"v_{tipo}_{os.path.basename(src)[:-4]}", src, box)
        print("foto vecchie scartate (colori non d'accordo con la cartella):", scartate)

    with open(os.path.join(a.uscita, "data.yaml"), "w", encoding="utf-8") as f:
        f.write(f"path: {os.path.abspath(a.uscita)}\ntrain: train/images\nval: val/images\ntest: test/images\n")
        f.write("names:\n" + "".join(f"  {i}: {c}\n" for i, c in enumerate(CLASSI)))
    for parte in ("train", "val", "test"):
        righe = {k[1]: v for k, v in conta.items() if k[0] == parte}
        print(parte, sum(righe.values()), dict(sorted(righe.items())))
    print("gare in val:", sorted(val), " in prova:", a.prova)


if __name__ == "__main__":
    main()
