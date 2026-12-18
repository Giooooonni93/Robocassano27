"""Misura un modello della linea (es. Cross3) sul dataset degli incroci (cartelle per classe: Dx, Sx, Fr = verde PRIMA
dell'incrocio, da seguire; FDx, FSx, FFr = verde DOPO l'incrocio, da ignorare).

    python3 YOLO/strumenti/misura_dataset.py Modelli_YOLO/best_ncnn_model_Cross3 YOLO/dati/incroci_vecchi

Stampa, per ogni classe, quante risposte "come il robot" sono giuste e quante volte YOLO da solo vede il verde giusto
(anche se poi la regola dei verdi in alto lo trasforma in "Ln": il robot aspetta di essere più vicino).
"""
import collections
import glob
import os
import sys

import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yolo_ncnn import Modello  # noqa: E402

GIUSTO = {"Dx": "Dx", "Sx": "Sx", "Fr": "Fr"}


def main():
    modello, cartella = Modello(sys.argv[1]), sys.argv[2]
    print(f"{'classe':6s} {'foto':>5s}  {'come il robot':>14s}  {'verde visto da YOLO':>20s}   risposte del robot")
    tot = ok_tot = 0
    for classe in ("Dx", "Sx", "Fr", "FDx", "FSx", "FFr"):
        foto = sorted(glob.glob(os.path.join(cartella, "*", classe, "*.jpg")))
        if not foto:
            continue
        risposte, ok, visto = collections.Counter(), 0, 0
        for f in foto:
            img = cv2.imread(f)
            r, _ = modello.come_il_robot(img)
            risposte[r] += 1
            verdi = {c for c, s, _ in modello.riquadri(img, soglia=0.7) if c in ("Dx", "Sx", "Fr")}
            if classe in GIUSTO:
                ok += r == GIUSTO[classe]
                visto += GIUSTO[classe] in verdi
            else:
                ok += r not in ("Dx", "Sx", "Fr")
                visto += not verdi
        tot += len(foto)
        ok_tot += ok
        print(f"{classe:6s} {len(foto):5d}  {ok:6d} ({100 * ok / len(foto):3.0f}%)  {visto:11d} ({100 * visto / len(foto):3.0f}%)   "
              f"{dict(risposte.most_common())}")
    print(f"TOTALE {tot} foto, giuste come il robot {ok_tot} ({100 * ok_tot / max(1, tot):.0f}%)")


if __name__ == "__main__":
    main()
