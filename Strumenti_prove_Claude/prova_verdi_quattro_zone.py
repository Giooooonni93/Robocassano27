"""Prova: riconoscere i verdi SENZA YOLO, con il metodo "a quattro zone" dei campioni del mondo 2024 (Overengineering²,
TDP 2024, sezione "Line detection algorithm"; idea riscritta qui, il loro codice è GPL e non è copiato).

Per ogni quadrato verde si guarda se c'è nero in quattro strisce attorno: sopra, sotto, a sinistra, a destra.
  - nero SOPRA e a SINISTRA  -> il verde è a destra della linea e prima dell'incrocio -> Dx
  - nero SOPRA e a DESTRA    -> Sx
  - un verde per lato        -> Fr (dietrofront)
  - altrimenti (nero sotto: il verde è dopo l'incrocio) -> Ln
Non serve trovare la linea di traverso in tutta la foto (VerdiGeometria): ogni quadrato si giudica da solo, anche se
l'incrocio è storto.

Si misura sulle foto della pista nuova etichettate il 18/12 (YOLO/dati/pista_nuova): le "sicure" (giudicate da
VerdiGeometria: il confronto le favorisce) e le "controllate a mano" (quelle in cui VerdiGeometria NON sapeva dire).

    python3 -I Strumenti_prove_Claude/prova_verdi_quattro_zone.py YOLO/dati/pista_nuova [cartella per le foto sbagliate]

RISULTATO (18/12/2026, 263 foto col verde della pista nuova): il metodo a quattro zone riconosce 56 verdi validi su 185 (76
anche tenendo i verdi che toccano il fondo della foto, che loro scartano), Cross3 170. Svolte sbagliate: 4 zone 1-3, Cross3
16, ma 13 di queste sono verdi in alto (y2 < 80) che il robot trasforma già in "Ln": restano 3 (lato scambiato). Usato
solo per TOGLIERE i verdi di Cross3 non ne toglie nessuno sbagliato. Conclusione: per noi NON conviene, Cross3 + i
controlli coi colori va meglio. (Le nostre foto sono miniature 176 x 104: con le foto vere potrebbe andare meglio.)
"""
import json
import os
import sys

import cv2
import numpy as np

W, H = 440, 260
VERDE_BASSO, VERDE_ALTO = (40, 55, 55), (80, 255, 255)     # come ViennaClsWebCam.py
SOGLIA_NERO = 110
AREA_MIN = 2500                    # pixel su 440 x 260 (loro: 2500 su 448 x 252)
SATURAZIONE_MIN = 100              # come prepara_foto_pista.py: niente cartone né nastro "verdastro"
ZONA_ROBOT = [[(0, 215), (140, 259), (0, 259)], [(260, 259), (439, 198), (439, 259)]]   # FIX 188
K = np.ones((3, 3), np.uint8)


def maschere(img, lente_wide):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    verde = cv2.inRange(hsv, VERDE_BASSO, VERDE_ALTO)
    nero = cv2.inRange(hsv, (0, 0, 0), (180, 150, SOGLIA_NERO))
    nero[verde > 0] = 0
    if lente_wide:
        for t in ZONA_ROBOT:
            cv2.fillPoly(nero, [np.array(t, np.int32)], 0)
    # pulizia come la loro: via i puntini, poi si chiudono i buchi
    nero = cv2.erode(cv2.dilate(cv2.erode(nero, K, iterations=5), K, iterations=17), K, iterations=9)
    verde = cv2.erode(cv2.dilate(cv2.erode(verde, K, iterations=1), K, iterations=11), K, iterations=9)
    return hsv, verde, nero


def c_e_nero(nero, y0, y1, x0, x1):
    y0, y1, x0, x1 = max(0, int(y0)), min(H, int(y1)), max(0, int(x0)), min(W, int(x1))
    return int(y1 > y0 and x1 > x0 and float(nero[y0:y1, x0:x1].mean()) > 125)   # int: in numpy True + True = True


def quattro_zone(img, lente_wide):
    """('Dx' / 'Sx' / 'Fr' / 'Ln', numero di quadrati verdi guardati)."""
    hsv, verde, nero = maschere(img, lente_wide)
    n, lab, st, _ = cv2.connectedComponentsWithStats(verde)
    sx = dx = sx_in_fondo = dx_in_fondo = 0
    guardati = 0
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if area < AREA_MIN or hsv[..., 1][lab == i].mean() < SATURAZIONE_MIN:
            continue
        guardati += 1
        striscia = 0.8 * h
        sotto = c_e_nero(nero, y + h, y + h + striscia, x, x + w)
        sopra = c_e_nero(nero, y - striscia, y, x, x + w)
        sinistra = c_e_nero(nero, y, y + h, x - striscia, x)
        destra = c_e_nero(nero, y, y + h, x + w, x + w + striscia)
        if sopra + sotto + sinistra + destra != 2 or not sopra:
            continue
        in_fondo = y + h > 0.95 * H            # il quadrato tocca il fondo: forse l'incrocio è già passato
        if sinistra:
            dx += 1
            dx_in_fondo += in_fondo
        elif destra:
            sx += 1
            sx_in_fondo += in_fondo
    if sx and dx and not (sx_in_fondo and dx_in_fondo):
        return "Fr", guardati
    if dx and not sx and not dx_in_fondo:
        return "Dx", guardati
    if sx and not dx and not sx_in_fondo:
        return "Sx", guardati
    return "Ln", guardati


def main():
    cartella = sys.argv[1]
    uscita = sys.argv[2] if len(sys.argv) > 2 else None
    if uscita:
        os.makedirs(uscita, exist_ok=True)
    d = json.load(open(os.path.join(cartella, "proposte.json"), encoding="utf-8"))
    rev = json.load(open(os.path.join(cartella, "revisioni.json"), encoding="utf-8"))
    gruppi = {"sicure (giudicate da VerdiGeometria)": [], "controllate a mano (VerdiGeometria non giudicava)": []}
    for p in d["foto"]:
        if p["nome"] in rev:
            box = rev[p["nome"]]
            gruppo = "controllate a mano (VerdiGeometria non giudicava)"
            if box == "scarta" or not p["perche"].startswith("verde"):
                continue
        elif not p["da_controllare"] and p["perche"].startswith("colori"):
            box = p["riquadri"]
            gruppo = "sicure (giudicate da VerdiGeometria)"
        else:
            continue
        if not box:
            continue
        giusta = box[0][0]
        if giusta not in ("Dx", "Sx", "Fr", "Ln"):
            continue
        img = cv2.resize(cv2.imread(os.path.join(cartella, "images", p["nome"] + ".jpg")), (W, H))
        mio, _ = quattro_zone(img, p["run"] >= "2026-12-03")
        c3 = p["cross3"][0][0] if p["cross3"] and p["cross3"][0][1] >= 0.7 else "No"
        geo = giusta if gruppo.startswith("sicure") else "non giudica"
        gruppi[gruppo].append((p["nome"], giusta, mio, c3, geo))
        if uscita and mio != giusta:
            cv2.imwrite(os.path.join(uscita, f"{p['nome']}_giusta{giusta}_quattrozone{mio}.jpg"), img)
    for nome, righe in gruppi.items():
        print(f"\n== {nome}: {len(righe)} foto col verde")
        print(f"{'giusta':8s}{'foto':>6s}{'4 zone':>10s}{'Cross3':>10s}")
        for c in ("Dx", "Sx", "Fr", "Ln"):
            r = [x for x in righe if x[1] == c]
            if r:
                print(f"{c:8s}{len(r):6d}{100 * sum(x[2] == c for x in r) / len(r):9.0f}%"
                      f"{100 * sum(x[3] == c for x in r) / len(r):9.0f}%")
        if righe:
            print(f"{'TUTTE':8s}{len(righe):6d}{100 * sum(x[2] == x[1] for x in righe) / len(righe):9.0f}%"
                  f"{100 * sum(x[3] == x[1] for x in righe) / len(righe):9.0f}%")
            svolte_sbagliate = sum(x[2] in ("Dx", "Sx", "Fr") and x[2] != x[1] for x in righe)
            svolte_c3 = sum(x[3] in ("Dx", "Sx", "Fr") and x[3] != x[1] for x in righe)
            print(f"svolte SBAGLIATE (verde inventato o lato sbagliato): 4 zone {svolte_sbagliate}, Cross3 {svolte_c3}")


if __name__ == "__main__":
    main()
