"""Confronta due (o più) modelli della linea "come il robot" sulle foto di un dataset (crea_dataset.py), di solito la parte
"test" = le gare che il modello nuovo non ha mai visto.

Per ogni foto: la risposta del robot (VerificaVerde: riquadro più sicuro sopra 0,7; verde in alto, y1 e y2 < 80, = "Ln";
niente riquadro = "No") contro l'etichetta giusta (la classe del primo riquadro, con la stessa regola dell'altezza).

    python3 YOLO/strumenti/confronta_modelli.py <dataset>/test Modelli_YOLO/best_ncnn_model_Cross3 <nuovo>/best_ncnn_model_Linea
"""
import glob
import os
import sys

import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prepara_foto_pista import CLASSI, LATO  # noqa: E402
from yolo_ncnn import Modello  # noqa: E402

VERDI = ("Dx", "Sx", "Fr")


def giusta(file_etichetta):
    righe = [r.split() for r in open(file_etichetta, encoding="utf-8") if r.strip()]
    if not righe:
        return None
    classe = CLASSI[int(righe[0][0])]
    if classe in VERDI:
        y2 = max((float(r[2]) + float(r[4]) / 2) * LATO for r in righe)
        if y2 < 80:                                   # come il robot: verde ancora lontano = linea
            return "Ln"
    return classe


def main():
    cartella, modelli = sys.argv[1], [Modello(m) for m in sys.argv[2:]]
    nomi = [os.path.basename(m.rstrip("/")).replace("best_ncnn_model_", "") for m in sys.argv[2:]]
    foto = []
    for img in sorted(glob.glob(os.path.join(cartella, "images", "*.jpg"))):
        g = giusta(os.path.join(cartella, "labels", os.path.basename(img)[:-4] + ".txt"))
        if g is not None:
            foto.append((img, g))
    risposte = [[m.come_il_robot(cv2.imread(f))[0] or "No" for f, _ in foto] for m in modelli]
    classi = sorted({g for _, g in foto}, key=lambda c: (c not in VERDI, c))
    print(f"{len(foto)} foto in {cartella}\n")
    print(f"{'classe giusta':14s}{'foto':>6s}" + "".join(f"{n:>14s}" for n in nomi))
    for c in classi:
        idx = [i for i, (_, g) in enumerate(foto) if g == c]
        print(f"{c:14s}{len(idx):6d}" + "".join(f"{100 * sum(r[i] == c for i in idx) / len(idx):13.0f}%" for r in risposte))
    tot = len(foto)
    print(f"{'TUTTE':14s}{tot:6d}" + "".join(f"{100 * sum(r[i] == g for i, (_, g) in enumerate(foto)) / tot:13.0f}%"
                                         for r in risposte))
    verdi = [i for i, (_, g) in enumerate(foto) if g in VERDI]
    altre = [i for i, (_, g) in enumerate(foto) if g not in VERDI]
    print()
    for n, r in zip(nomi, risposte):
        visti = sum(r[i] == foto[i][1] for i in verdi)
        falsi = sum(r[i] in VERDI for i in altre)
        print(f"{n}: verdi giusti {visti}/{len(verdi)}; verdi INVENTATI (svolte sbagliate) {falsi}/{len(altre)}")
    if len(modelli) == 2:
        diverse = [(os.path.basename(foto[i][0]), foto[i][1], risposte[0][i], risposte[1][i])
                   for i in range(tot) if risposte[0][i] != risposte[1][i]]
        print(f"\nfoto in cui i due modelli rispondono diverso: {len(diverse)}")
        for d in diverse[:40]:
            print("  {:42s} giusta {:3s} {} {:3s} {} {:3s}".format(d[0], d[1], nomi[0], d[2], nomi[1], d[3]))


if __name__ == "__main__":
    main()
