"""Quante volte un modello della linea vede i quadrati verdi nelle foto VERE delle scatole nere (campo img_l: foto della
camera linea, una ogni 0,5 s, 176 x 104).

Una foto "ha un verde" se nella metà bassa (dove il robot decide) ci sono almeno 1500 pixel verdi (colore HSV, su 224 x 224).
Attenzione: il controllo del colore non sa se il verde è PRIMA o DOPO l'incrocio; e ogni incrocio compare in più foto.

    python3 -I YOLO/strumenti/verdi_nelle_scatole.py Modelli_YOLO/best_ncnn_model_Cross3 ScatoleNere/run_2026-12-*.jsonl
"""
import base64
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yolo_ncnn import Modello  # noqa: E402


def foto_seguilinea(percorso):
    """(t, immagine 224 x 224) di ogni foto della camera linea scattata durante il seguilinea."""
    for riga in open(percorso, encoding="utf-8"):
        if '"img_l"' not in riga:
            continue
        try:
            r = json.loads(riga)
        except ValueError:
            continue
        if not r.get("img_l") or not str(r.get("stato", "")).startswith("Seguilinea"):
            continue
        img = cv2.imdecode(np.frombuffer(base64.b64decode(r["img_l"]), np.uint8), 1)
        if img is not None:
            yield r["t"], cv2.resize(img, (224, 224), interpolation=cv2.INTER_AREA)


def ha_un_verde(img):
    verde = cv2.inRange(cv2.cvtColor(img, cv2.COLOR_BGR2HSV), (40, 80, 50), (90, 255, 255))
    return cv2.countNonZero(verde[112:, :]) >= 1500


def main():
    modello = Modello(sys.argv[1])
    tot = visti = 0
    for percorso in sys.argv[2:]:
        n = v = 0
        for _, img in foto_seguilinea(percorso):
            if not ha_un_verde(img):
                continue
            n += 1
            v += any(c in ("Dx", "Sx", "Fr") for c, _, _ in modello.riquadri(img, soglia=0.7))
        if n:
            print(f"{os.path.basename(percorso):40s} foto col verde {n:4d}  visto {v:4d} ({100 * v / n:3.0f}%)")
        tot += n
        visti += v
    print(f"TOTALE foto col verde {tot}, il modello lo vede {visti} ({100 * visti / max(1, tot):.0f}%)")


if __name__ == "__main__":
    main()
