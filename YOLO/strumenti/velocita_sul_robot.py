"""Quanto è veloce YOLO sul Raspberry? Misura i millisecondi per foto di ogni modello NCNN, come li usa il robot
(Ultralytics, immagine 224 x 224). NON apre finestre, NON usa camere, motori o Arduino: si può lanciare via SSH.

Sul robot, con il programma di gara FERMO (se no si misura anche lui), dopo aver copiato questo file in ~/:
    python3 ~/velocita_sul_robot.py ~/ClaudeRob_V72.2
    python3 velocita_sul_robot.py ~/ClaudeRob_V72.2 300        # 300 foto per modello invece di 100

Stampa per ogni modello: millisecondi a foto (mediana e il 90% delle volte sotto), foto al secondo, e la temperatura
del processore prima e dopo. La camera della linea fa 20 foto al secondo = 50 ms: se YOLO della linea ne prende 30,
per il resto del programma ne restano 20.
"""
import glob
import os
import statistics
import sys
import time

import numpy as np


def temperatura():
    try:
        return int(open("/sys/class/thermal/thermal_zone0/temp").read()) / 1000
    except OSError:
        return None


def main():
    cartella = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else ".")
    quante = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    from ultralytics import YOLO          # la stessa libreria del robot

    modelli = sorted(glob.glob(os.path.join(cartella, "best_ncnn_model_*")))
    if not modelli:
        print("Nessuna cartella best_ncnn_model_* in", cartella)
        return
    rng = np.random.default_rng(1)
    foto = [rng.integers(0, 255, (224, 224, 3), dtype=np.uint8) for _ in range(10)]
    print(f"Temperatura all'inizio: {temperatura()} °C")
    for m in modelli:
        modello = YOLO(m, task="detect")
        for f in foto[:5]:                # le prime foto servono a "scaldare" il modello
            modello.predict(f, conf=0.7, verbose=False)
        tempi = []
        for i in range(quante):
            t0 = time.perf_counter()
            modello.predict(foto[i % len(foto)], conf=0.7, verbose=False)
            tempi.append((time.perf_counter() - t0) * 1000)
        tempi.sort()
        med = statistics.median(tempi)
        p90 = tempi[int(0.9 * (len(tempi) - 1))]
        print(f"{os.path.basename(m):32s} {med:6.1f} ms (90%: {p90:6.1f} ms)  ->  {1000 / med:5.1f} foto/s")
    print(f"Temperatura alla fine: {temperatura()} °C")


if __name__ == "__main__":
    main()
