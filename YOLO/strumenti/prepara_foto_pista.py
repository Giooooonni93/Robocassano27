"""Prepara le foto della PISTA NUOVA per addestrare il modello della linea, con le etichette proposte da sole.

Prende dalle scatole nere le foto della camera linea scattate durante il seguilinea (campo img_l, 176 x 104, una ogni
~0,5 s), le porta a 224 x 224 come fa il robot prima di YOLO (VerificaVerde: resize "schiacciato", senza bordi), toglie
quelle quasi uguali alla precedente (robot fermo) e per ognuna propone le etichette nel formato YOLO:

  - foto con un VERDE: decide il controllo dei colori del robot (VerdiGeometria del codice della versione: dove sono i
    quadrati rispetto alla linea di traverso). Un riquadro per ogni quadrato verde valido (prima dell'incrocio) con la
    classe Sx / Dx / Fr; se i verdi sono tutti dopo l'incrocio, "Ln" su tutta la foto. Se i colori non possono giudicare
    (incrocio troppo in alto o storto) la foto va CONTROLLATA da una persona.
  - foto SENZA verde: si tiene la risposta di Cross3 (riquadro più sicuro, sopra 0,7) se i colori sono d'accordo
    (rosso per "Ro", poco nero per "Bi", ...); se no la foto va CONTROLLATA.

Scrive in <uscita>/: images/<nome>.jpg, labels/<nome>.txt (formato YOLO) e proposte.json (per la pagina di controllo).

    python3 -I YOLO/strumenti/prepara_foto_pista.py ClaudeRob_V72.2 Modelli_YOLO/best_ncnn_model_Cross3 \
        YOLO/dati/pista_nuova ScatoleNere/run_2026-11-2[4-9]*.jsonl ScatoleNere/run_2026-12-*.jsonl
"""
import ast
import base64
import json
import os
import sys
import types

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yolo_ncnn import Modello  # noqa: E402

CLASSI = ["Bi", "Di", "Dx", "Fr", "In", "Ln", "Ro", "Sx"]      # le stesse di Cross3, nello stesso ordine
LATO = 224
SATURAZIONE_MIN = 100    # saturazione media (0-255) di un quadrato verde vero
DIFF_MIN = 5.0            # differenza media (0-255) dalla foto tenuta prima: sotto è la stessa foto (robot fermo)
LENTE_WIDE_DAL = "run_2026-12-03"   # da qui il bordo del robot entra negli angoli in basso (FIX 188)


def carica_versione(cartella):
    """VerdiGeometria e i colori di ViennaClsWebCam.py, MascheraRobot da RwdFoto.py, i parametri da ViennaDataConf.py."""
    spec = os.path.join(cartella, "ViennaDataConf.py")
    conf = types.ModuleType("ViennaDataConf")
    conf.__file__ = spec
    exec(compile(open(spec, encoding="utf-8").read(), spec, "exec"), conf.__dict__)
    ns = {"RwdConf": conf, "cv2": cv2, "np": np}
    for file, nomi in (("ViennaClsWebCam.py", {"VerdiGeometria"}), ("RwdFoto.py", {"MascheraRobot"})):
        albero = ast.parse(open(os.path.join(cartella, file), encoding="utf-8").read())
        corpo = [n for n in albero.body if isinstance(n, ast.FunctionDef) and n.name in nomi]
        corpo += [n for n in albero.body if isinstance(n, ast.Assign) and len(n.targets) == 1
                  and getattr(n.targets[0], "id", "") in ("lower_green", "upper_green", "lower_red1", "upper_red1",
                                                           "lower_red2", "upper_red2")]
        exec(compile(ast.Module(body=corpo, type_ignores=[]), file, "exec"), ns)
    return ns, conf


def foto_della_scatola(percorso):
    """(t, stato, immagine 224 x 224, soglia del nero) delle foto del seguilinea."""
    soglia = None
    for riga in open(percorso, encoding="utf-8"):
        try:
            r = json.loads(riga)
        except ValueError:
            continue
        if r.get("tipo") == "evento" and soglia is None and "soglia " in str(r.get("testo", "")):
            try:
                soglia = int(str(r["testo"]).split("soglia ")[1].split()[0].strip("(),"))
            except (IndexError, ValueError):
                pass
        if r.get("tipo") != "c" or not r.get("img_l") or not str(r.get("stato", "")).startswith("Seguilinea"):
            continue
        img = cv2.imdecode(np.frombuffer(base64.b64decode(r["img_l"]), np.uint8), 1)
        if img is not None:
            yield r["t"], str(r["stato"]), cv2.resize(img, (LATO, LATO), interpolation=cv2.INTER_LINEAR), soglia


def riga_yolo(classe, x1, y1, x2, y2):
    x1, y1, x2, y2 = (max(0.0, min(float(LATO), v)) for v in (x1, y1, x2, y2))
    return (f"{CLASSI.index(classe)} {(x1 + x2) / 2 / LATO:.5f} {(y1 + y2) / 2 / LATO:.5f} "
            f"{(x2 - x1) / LATO:.5f} {(y2 - y1) / LATO:.5f}")


def macchie_verdi(verde, hsv, conf):
    """I quadrati verdi veri, con gli stessi filtri di VerdiGeometria (il nastro nero che in foto tende al verde e le
    ombre danno macchie sottili o sfilacciate) e in più molto saturi: il cartone dell'ostacolo e le ombre sono
    "verdi" anche per il robot, ma con saturazione media 60-100; i quadrati veri 110-220."""
    n, lab, st, _ = cv2.connectedComponentsWithStats(verde)
    return [st[i] for i in range(1, n) if st[i][4] >= conf.VERDE_AREA_MIN and min(st[i][2], st[i][3]) >= conf.VERDE_LATO_MIN
            and st[i][4] >= conf.VERDE_RIEMPIMENTO * st[i][2] * st[i][3] and hsv[..., 1][lab == i].mean() >= SATURAZIONE_MIN]


def proponi(img, soglia, ns, conf, modello, lente_wide):
    """(riquadri [(classe, x1, y1, x2, y2)], da_controllare, perché, risposta di Cross3)."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    verde = cv2.inRange(hsv, ns["lower_green"], ns["upper_green"])
    verde = cv2.morphologyEx(verde, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    rosso = cv2.countNonZero(cv2.inRange(hsv, ns["lower_red1"], ns["upper_red1"])
                             | cv2.inRange(hsv, ns["lower_red2"], ns["upper_red2"]))
    nero = cv2.countNonZero(cv2.inRange(hsv, np.array([0, 0, 0]), np.array([180, 150, soglia])))
    cross = modello.riquadri(img, soglia=0.5)
    c3 = cross[0][0] if cross and cross[0][1] >= 0.7 else None
    risposta = [(c, round(p, 2), [round(v) for v in b]) for c, p, b in cross[:6]]

    guardo = img
    if lente_wide and "MascheraRobot" in ns:   # il bordo del robot non è la linea né un verde (FIX 188)
        guardo = cv2.resize(ns["MascheraRobot"](cv2.resize(img, (440, 260))), (LATO, LATO))
        verde = cv2.morphologyEx(cv2.inRange(cv2.cvtColor(guardo, cv2.COLOR_BGR2HSV), ns["lower_green"],
                                             ns["upper_green"]), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    sature = macchie_verdi(verde, cv2.cvtColor(guardo, cv2.COLOR_BGR2HSV), conf)
    if sature:
        ns["lower_black"] = np.array([0, 0, 0])
        ns["upper_black"] = np.array([180, 150, soglia])
        dettagli = {}
        try:
            geo, perche = ns["VerdiGeometria"](guardo, dettagli)
        except ValueError:      # riga più piena con esattamente 0,9 x VERDE_NERO_RIGA pixel: errore del robot (da correggere)
            geo, perche = None, "errore in VerdiGeometria"
        if geo in ("Sx", "Dx", "Fr"):
            box = [(geo, x, y, x + w, y + h) for x, y, w, h, tipo in dettagli.get("macchie", []) if tipo == "valido"]
            # un quadrato "valido" che non è un quadrato saturo è una striscia sul bordo del nastro o un pezzo di
            # cerchio (rotonda): il 18/12 così uscivano falsi "Fr". Se ce n'è uno, la foto va controllata.
            veri = [b for b in box if any(abs(b[1] - m[0]) <= 3 and abs(b[2] - m[1]) <= 3 for m in sature)]
            if len(veri) < len(box) or not veri:
                return box, True, "colori: " + perche + " (macchia non satura)", risposta
            return box, False, "colori: " + perche, risposta
        if geo == "Ln":
            return [("Ln", 0, 0, LATO, LATO)], False, "colori: verdi dopo l'incrocio, " + perche, risposta
        return ([(c, *b) for c, p, b in cross if c == c3] if c3 else []), True, "verde: " + perche, risposta

    # niente verde
    if c3 is None:
        return [], True, "Cross3 non è sicuro", risposta
    if c3 in ("Sx", "Dx", "Fr"):
        return [], True, f"Cross3 dice {c3} ma non c'è verde", risposta
    if c3 == "Ro" and rosso < 300:
        return [(c3, *cross[0][2])], True, "Cross3 dice Ro ma c'è poco rosso", risposta
    if c3 != "Ro" and rosso >= 1500:
        return [(c3, *cross[0][2])], True, f"Cross3 dice {c3} ma c'è il rosso", risposta
    if c3 == "Bi" and nero > 2500:
        return [(c3, *cross[0][2])], True, "Cross3 dice Bi ma c'è del nero", risposta
    box = [(c, *b) for c, p, b in cross if c == c3 and p >= 0.5]
    return box, False, f"Cross3 {c3} {cross[0][1]:.2f}", risposta


def main():
    versione, cartella_modello, uscita = sys.argv[1:4]
    ns, conf = carica_versione(os.path.abspath(versione))
    modello = Modello(cartella_modello)
    os.makedirs(os.path.join(uscita, "images"), exist_ok=True)
    os.makedirs(os.path.join(uscita, "labels"), exist_ok=True)
    proposte = []
    for percorso in sys.argv[4:]:
        run = os.path.basename(percorso)[4:23]
        lente_wide = os.path.basename(percorso) >= LENTE_WIDE_DAL
        prima = None
        tenute = 0
        for t, stato, img, soglia in foto_della_scatola(percorso):
            piccola = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (56, 56)).astype(np.float32)
            if prima is not None and float(np.abs(piccola - prima).mean()) < DIFF_MIN:
                continue
            prima = piccola
            box, dubbio, perche, risposta = proponi(img, soglia or getattr(conf, "SOGLIA_NERO", 110), ns, conf,
                                                    modello, lente_wide)
            nome = f"{run}_t{t:06.1f}"
            cv2.imwrite(os.path.join(uscita, "images", nome + ".jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
            with open(os.path.join(uscita, "labels", nome + ".txt"), "w", encoding="utf-8") as f:
                f.write("".join(riga_yolo(*b) + "\n" for b in box))
            proposte.append({"nome": nome, "run": run, "t": t, "stato": stato, "riquadri": [[b[0]] + [int(round(float(v))) for v in b[1:]] for b in box],
                             "da_controllare": dubbio, "perche": perche, "cross3": risposta})
            tenute += 1
        print(f"{run}: {tenute} foto")
    with open(os.path.join(uscita, "proposte.json"), "w", encoding="utf-8") as f:
        json.dump({"classi": CLASSI, "lato": LATO, "foto": proposte}, f, ensure_ascii=False, indent=0)
    dubbie = sum(p["da_controllare"] for p in proposte)
    conta = {}
    for p in proposte:
        if not p["da_controllare"]:
            for b in p["riquadri"][:1]:
                conta[b[0]] = conta.get(b[0], 0) + 1
    print(f"TOTALE {len(proposte)} foto, {dubbie} da controllare; etichette sicure: {conta}")


if __name__ == "__main__":
    main()
