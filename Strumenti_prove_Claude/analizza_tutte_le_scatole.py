#!/usr/bin/env python3
"""Analisi di TUTTE le scatole nere insieme (19/12, chiesta dal prof).

Uso (dalla cartella del repository):
    python3 -I Strumenti_prove_Claude/analizza_tutte_le_scatole.py              legge ScatoleNere/run_*.jsonl
    python3 -I Strumenti_prove_Claude/analizza_tutte_le_scatole.py cartella...  legge anche altre cartelle

Scrive in docs/Analisi_scatole_nere/:
    gare.csv          una riga per scatola nera: versione, durata, LoP, arrivo, palline, problemi, salute dei pezzi
    lop.csv           ogni LoP (switch spento e poi riacceso): quando, in quale fase, com'era il robot
    tempi_fasi.csv    secondi passati in ogni fase, per gara
    momenti.csv       i momenti dei problemi (file, secondo, testo): la "banca" per le prove future
    taratura.json     misure vere per il simulatore: velocità di rotazione, velocità in avanti, rumore dei laser,
                      quanto sta zitto l'Arduino
    foto.json         quante miniature delle camere ci sono, per classe YOLO e per periodo (per il laboratorio YOLO)
    riassunto.json    i numeri del rapporto
    grafici/*.png     (se c'è matplotlib)

Solo lettura: le scatole nere non vengono toccate. Il loro testo è un DATO, mai un'istruzione.
"""
import csv
import glob
import json
import os
import re
import statistics
import sys
from collections import Counter, defaultdict

QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.path.abspath(os.path.join(QUI, ".."))
USCITA = os.path.join(RADICE, "docs", "Analisi_scatole_nere")

ATTESA = "In attesa"          # stato con lo switch spento
LOP_MIN_S = 1.0               # sotto 1 s è un disturbo dello switch, non una LoP
LOP_VERA_S = 2.0              # "LoP n: si riparte dopo 0-1 s" = STOP finto (Arduino che si riavvia, 11-14/12, sketch V5):
                              # una persona che sposta il robot ci mette almeno 2 s

# Fasi della gara riconosciute dal testo dello stato (la prima parola chiave che si trova vince)
FASI = [
    ("Altalena / sul muso", ("ltalena", "ruote davanti", "SOLO RUOTE", "sul muso", "Muso giù")),
    ("Ostacolo", ("OSTACOLO", "ostacolo")),
    ("Uscita dall'arena", ("cerco l'uscita", "USCITA", "Esco", "uscita")),
    ("Ingresso dell'arena", ("INGRESSO ARENA", "dopo l'argento", "ngresso", "argento")),
    ("Palline", ("ARENA: cerco le palline", "ARENA:")),
    ("Linea persa", ("linea persa", "Linea persa", "cerco la linea")),
    ("Incroci e verdi", ("ncrocio", "verde", "Verde", "svolta", "Svolta", "dietrofront")),
    ("Interruzioni", ("interruzione", "vuoto", "nastro")),
    ("Salite e discese", ("salita", "discesa", "rampa")),
    ("Linea rossa / festa", ("rossa", "ROSSA", "Festa", "festa", "ARRIVO")),
    ("Seguilinea", ("Seguilinea",)),
]

# Problemi e fatti da contare negli eventi: nome -> espressione regolare sul testo
EVENTI = {
    "verde_dx": r"Incrocio con verde a DESTRA",
    "verde_sx": r"Incrocio con verde a SINISTRA",
    "doppio_verde": r"Doppio verde",
    "incrocio_senza_verde": r"Incrocio senza verde",
    "linea_ritrovata_girando": r"Linea ritrovata girando",
    "linea_non_ritrovata": r"Linea NON ritrovata",
    "interruzione": r"Interruzione: attraverso il vuoto|Linea interrotta",
    "ostacolo_confermato": r"Ostacolo confermato|OSTACOLO: lo aggiro",
    "ostacolo_superato": r"Ostacolo superato|FINE OSTACOLO",
    "ostacolo_non_aggirabile": r"non riesco ad aggirarlo",
    "ostacolo_tocco": r"Ostacolo: non riesco a girarmi|passando a (destra|sinistra) non passo",
    "falso_ostacolo": r"Non è un ostacolo|Falso ostacolo",
    "rampa": r"è una RAMPA",
    "altalena_superata": r"ALTALENA SUPERATA|Era l'altalena",
    "sul_muso": r"Sulle ruote davanti|Sul muso|Muso giù",
    "argento_visto": r"Striscia argento: forse l'ingresso",
    "argento_falso": r"Ingresso non confermato|Ingresso ANNULLATO",
    "entrato_arena": r"Sono entrato nell'arena",
    "ingresso_non_avanzo": r"Ingresso: non avanzo|Ingresso: mi sono girato da solo",
    "dietrofront_argento": r"Striscia argento ma l'arena è già fatta",
    "pallina_presa": r"Pallina PRESA",
    "pallina_mancata": r"Pallina MANCATA",
    "pallina_lasciata": r"Lascio la pallina",
    "uscita_non_avanzo": r"Uscita: non avanzo",
    "uscito": r"Esco dall'arena|E' l'USCITA: esco|Uscita confermata",
    "rotazione_bloccata": r"rotazione bloccata",
    "gira_timeout": r"\[Gira\] TIMEOUT",
    "arrivo": r"Linea ROSSA: arrivo|ARRIVO! Festeggio|GARA FINITA",
    "arduino_zitto": r"Arduino zitto",
    "arduino_staccato": r"ARDUINO STACCATO|Errore lettura Arduino",
    "arduino_non_risponde": r"ARDUINO NON RISPONDE",
    "giroscopio_bloccato": r"GIROSCOPIO BLOCCATO",
    "bussola_salto": r"BUSSOLA: salto",
    "luce_bruciata": r"camera linea BRUCIATA",
    "luce_scura": r"camera linea troppo SCURA|luce ambiente troppo BASSA",
    "camera_linea_attenzione": r"ATTENZIONE CAMERA LINEA",
    "errore_codice": r"ERRORE NEL CODICE|Traceback",
    "switch_disturbo": r"Switch spento solo per",
}
EVENTI_RE = {k: re.compile(v) for k, v in EVENTI.items()}
RX_STOP = re.compile(r'^STOP (\d+): switch spento a [\d:.]+ durante "([^"]*)"')
RX_RIPARTE = re.compile(r'^LoP (\d+): si riparte dopo (\d+) s')
# eventi che possono spiegare una LoP (il più recente nei 15 s prima)
CAUSE = ["sul_muso", "altalena_superata", "ostacolo_non_aggirabile", "ostacolo_tocco", "ostacolo_confermato",
         "dietrofront_argento", "argento_falso", "ingresso_non_avanzo", "pallina_mancata", "uscita_non_avanzo",
         "rotazione_bloccata", "gira_timeout", "arduino_staccato", "arduino_non_risponde", "giroscopio_bloccato",
         "bussola_salto", "incrocio_senza_verde", "doppio_verde", "verde_dx", "verde_sx", "linea_non_ritrovata",
         "linea_ritrovata_girando", "interruzione", "rampa", "luce_bruciata", "luce_scura", "errore_codice"]
# eventi da mettere in momenti.csv (problemi)
MOMENTI = ["incrocio_senza_verde", "linea_non_ritrovata", "ostacolo_non_aggirabile", "ostacolo_tocco", "sul_muso",
           "argento_falso", "ingresso_non_avanzo", "dietrofront_argento", "pallina_mancata", "uscita_non_avanzo",
           "rotazione_bloccata", "gira_timeout", "arduino_staccato", "arduino_non_risponde", "giroscopio_bloccato",
           "bussola_salto", "luce_bruciata", "luce_scura", "errore_codice"]

# Periodi della pista e della camera (per le foto)
PERIODI = [("2026-11-24", "pista vecchia"), ("2026-12-03", "pista nuova, lente vecchia"), ("9999", "pista nuova, lente Wide")]


def periodo(data):
    for fine, nome in PERIODI:
        if data < fine:
            return nome
    return PERIODI[-1][1]


def argomento(fase_lop, causa):
    """Il pezzo del robot da migliorare per questa LoP: la fase, corretta con l'ultimo evento dei 15 s prima."""
    if fase_lop in ("Ingresso dell'arena", "Palline", "Uscita dall'arena", "Ostacolo"):
        return fase_lop
    if causa in ("verde_dx", "verde_sx", "incrocio_senza_verde", "doppio_verde") or fase_lop == "Incroci e verdi":
        return "Incroci e verdi"
    if causa in ("linea_ritrovata_girando", "linea_non_ritrovata", "interruzione") or fase_lop in ("Linea persa", "Interruzioni"):
        return "Linea persa / interruzioni"
    if causa.startswith("ostacolo"):
        return "Ostacolo"
    if causa in ("sul_muso", "altalena_superata"):
        return "Altalena / sul muso"
    if causa in ("argento_falso", "ingresso_non_avanzo", "dietrofront_argento"):
        return "Ingresso dell'arena"
    if causa.startswith(("arduino", "giroscopio", "bussola")):
        return "Arduino / bussola"
    return "Senza un evento chiaro"


def fase(stato):
    for nome, parole in FASI:
        if any(p in stato for p in parole):
            return nome
    return "Altro"


def num(x, riserva=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return riserva


def diff_angolo(a, b):
    return (a - b + 180) % 360 - 180


def mediana(v):
    return round(statistics.median(v), 2) if v else None


def perc(v, p):
    if not v:
        return None
    v = sorted(v)
    return round(v[min(len(v) - 1, int(len(v) * p))], 2)


class Taratura:
    """Raccoglie, da tutte le gare, le misure per tarare il simulatore."""

    def __init__(self):
        self.rot = defaultdict(list)      # (vel, sterzo) -> gradi/s
        self.avanti = defaultdict(list)   # vel -> cm/s (laser davanti che si accorcia, andando verso un muro)
        self.rumore = defaultdict(list)   # 0/1/2 -> deviazione standard del laser da fermo
        self.muto = []                    # secondi di Arduino zitto (con switch acceso)

    def gara(self, attivi):
        # tratti con lo stesso comando ai motori
        i = 0
        n = len(attivi)
        while i < n:
            j = i
            m = attivi[i]["mot"]
            while j + 1 < n and attivi[j + 1]["mot"] == m and attivi[j + 1]["t"] - attivi[j]["t"] < 0.4:
                j += 1
            tratto = attivi[i:j + 1]
            if len(tratto) >= 5 and isinstance(m, list) and len(m) == 3:
                self._tratto(m, tratto)
            i = j + 1

    def _tratto(self, m, tr):
        tipo, vel, sterzo = m[0], num(m[1], 0), num(m[2], 0)
        piano = all(abs(num(c["imu"][0], 0)) < 6 for c in tr if isinstance(c.get("imu"), list))
        giro = all(c.get("bus") in (None, "giroscopio") for c in tr) and all(c.get("ard", True) for c in tr)
        tr = tr[1:-1]                      # il primo e l'ultimo campione sono a metà del cambio di comando
        if len(tr) < 3:
            return
        dt = tr[-1]["t"] - tr[0]["t"]
        if dt <= 0.3:
            return
        if tipo == "Stop":
            if dt >= 1.5 and giro:
                for k in range(3):
                    v = [num(c["d"][k]) for c in tr if isinstance(c.get("d"), list)]
                    v = [x for x in v if x and 5 < x < 200]
                    if len(v) >= 8 and max(v) - min(v) < 30:
                        self.rumore[k].append(statistics.pstdev(v))
            return
        if tipo != "Sterzo" or not piano or not giro:
            return
        r = [num(c.get("rotta", c["imu"][2] if isinstance(c.get("imu"), list) else None)) for c in tr]
        if None not in r:
            tot = sum(diff_angolo(r[k + 1], r[k]) for k in range(len(r) - 1))
            self.rot[(int(vel), int(sterzo))].append(tot / dt)
        if sterzo == 0 and vel > 0:
            f = [num(c["d"][1]) for c in tr if isinstance(c.get("d"), list)]
            if len(f) == len(tr) and all(f) and 20 < f[0] < 150 and 10 < f[-1] < f[0]:
                # deve accorciarsi in modo regolare (niente stipiti o letture strane)
                passi = [f[k] - f[k + 1] for k in range(len(f) - 1)]
                if min(passi) > -3:
                    self.avanti[int(vel)].append((f[0] - f[-1]) / dt)

    def risultato(self):
        rot = {}
        for (v, s), lst in sorted(self.rot.items()):
            if len(lst) >= 5:
                rot[f"vel {v}, sterzo {s:+d}"] = {"gradi_al_s": mediana(lst), "p10": perc(lst, .1), "p90": perc(lst, .9),
                                                 "tratti": len(lst)}
        av = {f"vel {v}": {"cm_al_s": mediana(l), "p10": perc(l, .1), "p90": perc(l, .9), "tratti": len(l)}
              for v, l in sorted(self.avanti.items()) if len(l) >= 3}
        nomi = ["sinistro", "davanti", "destro"]
        ru = {nomi[k]: {"dev_std_cm": mediana(l), "p90": perc(l, .9), "tratti": len(l)} for k, l in self.rumore.items()}
        mu = {"volte": len(self.muto), "mediana_s": mediana(self.muto), "p90_s": perc(self.muto, .9),
              "massimo_s": round(max(self.muto), 1) if self.muto else None}
        return {"rotazione": rot, "avanti": av, "rumore_laser_da_fermo": ru, "arduino_zitto_switch_acceso": mu}


def analizza(percorso, tar, foto, momenti, lops, tempi):
    nome = os.path.basename(percorso)
    m = re.match(r"run_(\d{4}-\d\d-\d\d)_(\d\d)-(\d\d)-(\d\d)(?:_(V[\d.]+))?\.jsonl", nome)
    data = m.group(1) if m else "?"
    intest, campioni, eventi = {}, [], []
    with open(percorso, encoding="utf-8", errors="ignore") as f:
        for riga in f:
            try:
                r = json.loads(riga)
            except ValueError:
                continue
            tipo = r.get("tipo")
            if tipo == "intestazione":
                intest = r
            elif tipo == "c":
                r.pop("img_a", None)
                if r.get("img_l"):
                    r["img_l"] = 1
                campioni.append(r)
            elif tipo == "evento":
                eventi.append(r)
    versione = intest.get("versione") or (("ClaudeRob " + m.group(5)) if m and m.group(5) else "?")
    g = {"file": nome, "data": data, "ora": f"{m.group(2)}:{m.group(3)}" if m else "?", "versione": versione,
         "impronta": intest.get("impronta", ""), "campioni": len(campioni)}
    g["durata_file_s"] = round(campioni[-1]["t"], 1) if campioni else 0

    attivi = [c for c in campioni if not str(c.get("stato", "")).startswith(ATTESA)]
    # tempo attivo e tempo per fase
    tempo_fase = Counter()
    tempo_attivo = 0.0
    for a, b in zip(campioni, campioni[1:]):
        if str(a.get("stato", "")).startswith(ATTESA):
            continue
        dt = min(max(b["t"] - a["t"], 0), 1.0)
        tempo_attivo += dt
        tempo_fase[fase(str(a.get("stato", "")))] += dt
    g["tempo_attivo_s"] = round(tempo_attivo, 1)
    for k, v in tempo_fase.items():
        tempi.append({"file": nome, "versione": versione, "fase": k, "secondi": round(v, 1)})

    # LoP: tratti con lo switch spento (almeno 1 s) seguiti da una ripartenza
    lop = []
    inizio_attesa = None
    prima = None
    for c in campioni:
        att = str(c.get("stato", "")).startswith(ATTESA)
        if att and inizio_attesa is None:
            inizio_attesa = c["t"]
        elif not att:
            if inizio_attesa is not None and prima is not None and c["t"] - inizio_attesa >= LOP_MIN_S:
                lop.append((inizio_attesa, prima, c["t"] - inizio_attesa))
            inizio_attesa = None
            prima = c
    primo_attivo = attivi[0]["t"] if attivi else 0
    # (V43+) "STOP n: ... durante "..."" + "LoP n: si riparte": la fase con tutti i dettagli e la ripartenza.
    # Alcune LoP non passano dallo stato "In attesa" (lo switch spento dentro una manovra): qui ci sono tutte.
    stop, riparte = {}, {}
    for e in eventi:
        testo = str(e.get("testo", ""))
        mm = RX_STOP.search(testo)
        if mm:
            stop[mm.group(1)] = (num(e.get("t"), 0), mm.group(2))
        mm = RX_RIPARTE.search(testo)
        if mm:
            riparte[mm.group(1)] = float(mm.group(2))
    if riparte:
        vicino = lambda te: min(campioni, key=lambda x: abs(x["t"] - te)) if campioni else {}
        lop = [(stop[k][0], dict(vicino(stop[k][0]), stato=stop[k][1]), riparte[k]) for k in riparte if k in stop]
        lop.sort(key=lambda x: x[0])
    for t0, c, durata in lop:
        stato = str(c.get("stato", ""))
        # cosa è successo nei 15 s prima: l'ultimo evento importante
        prima_ev = [e for e in eventi if t0 - 15 <= num(e.get("t"), -1) <= t0 + 0.5]
        causa, dt_causa = "", ""
        for e in reversed(prima_ev):
            testo = str(e.get("testo", ""))
            k = next((k for k in CAUSE if EVENTI_RE[k].search(testo)), None)
            if k and k.startswith("arduino") and t0 - num(e.get("t"), t0) < 2.5:
                continue      # la Nano alimentata dallo switch si stacca quando si spegne: è l'effetto, non la causa
            if k:
                causa, dt_causa = k, round(t0 - num(e.get("t"), t0), 1)
                break
        yolo5 = Counter((x.get("yolo") or [None])[0] for x in attivi if t0 - 5 <= x["t"] <= t0)
        lops.append({"file": nome, "versione": versione, "data": data, "vera": durata >= LOP_VERA_S,
                     "t_gara_s": round(t0 - primo_attivo, 1),
                     "fase": fase(stato), "stato": stato[:160], "spento_s": round(durata, 1),
                     "ultimo_evento_15s": causa, "secondi_prima": dt_causa,
                     "argomento": argomento(fase(stato), causa),
                     "yolo_5s": " ".join(f"{k}:{v}" for k, v in yolo5.most_common(3)),
                     "laser": c.get("d"), "imu": c.get("imu")})
    g["lop"] = sum(1 for x in lop if x[2] >= LOP_VERA_S)
    g["stop_finti"] = len(lop) - g["lop"]

    # eventi
    cont = Counter()
    for e in eventi:
        testo = str(e.get("testo", ""))
        for k, rx in EVENTI_RE.items():
            if rx.search(testo):
                cont[k] += 1
                if k in MOMENTI:
                    momenti.append({"file": nome, "versione": versione, "t": e.get("t"), "problema": k,
                                    "testo": testo[:200]})
    for k in EVENTI:
        g[k] = cont.get(k, 0)
    t_arrivo = next((num(e.get("t")) for e in eventi if EVENTI_RE["arrivo"].search(str(e.get("testo", "")))), None)
    g["arrivo"] = t_arrivo is not None
    g["arrivo_s"] = round(t_arrivo - primo_attivo, 1) if t_arrivo is not None else ""
    t_ent = next((num(e.get("t")) for e in eventi if EVENTI_RE["entrato_arena"].search(str(e.get("testo", "")))), None)
    t_usc = next((num(e.get("t")) for e in eventi if EVENTI_RE["uscito"].search(str(e.get("testo", "")))
                  and (t_ent is None or num(e.get("t"), 0) > t_ent)), None)
    g["entrata_arena_s"] = round(t_ent - primo_attivo, 1) if t_ent is not None else ""
    g["uscita_arena_s"] = round(t_usc - primo_attivo, 1) if t_usc is not None else ""
    g["tempo_in_arena_s"] = round(t_usc - t_ent, 1) if t_ent is not None and t_usc is not None else ""
    pal = [c.get("pal") for c in attivi if isinstance(c.get("pal"), list) and len(c["pal"]) == 2]
    g["palline_argento"] = max((p[0] for p in pal), default=0)
    g["palline_nere"] = max((p[1] for p in pal), default=0)

    # salute dei pezzi (solo con lo switch acceso)
    def frazione(cond):
        return round(100 * sum(1 for c in attivi if cond(c)) / len(attivi), 1) if attivi else ""
    con_ard = [c for c in attivi if c.get("ard", True)]
    for k, nomek in enumerate(["laser_sx_zero_pct", "laser_fr_zero_pct", "laser_dx_zero_pct"]):
        g[nomek] = (round(100 * sum(1 for c in con_ard if isinstance(c.get("d"), list) and c["d"][k] == 0)
                          / len(con_ard), 1) if con_ard else "")
    g["arduino_zitto_pct"] = frazione(lambda c: c.get("ard") is False)
    g["bussola_non_giroscopio_pct"] = frazione(lambda c: c.get("bus") not in (None, "giroscopio"))
    g["imu_zero_pct"] = (round(100 * sum(1 for c in con_ard if c.get("imu") == [0, 0, 0]) / len(con_ard), 1)
                         if con_ard else "")
    g["riconnessioni_arduino"] = max((c["ard_info"].get("riconnessioni", 0) for c in campioni
                                      if isinstance(c.get("ard_info"), dict)), default="")
    pis = [c["pi"] for c in campioni if isinstance(c.get("pi"), dict)]
    temp = [num(p.get("cpu_temp")) for p in pis if num(p.get("cpu_temp"))]
    v5 = [num(p.get("v5")) for p in pis if num(p.get("v5"))]
    bv = [num(p.get("batt_v")) for p in pis if num(p.get("batt_v"))]
    g["cpu_temp_max"] = max(temp) if temp else ""
    g["v5_min"] = min(v5) if v5 else ""
    g["v5_p01"] = perc(v5, .01) if v5 else ""
    g["sottotensione"] = any(p.get("sottotensione_avvenuta") or p.get("sottotensione") for p in pis)
    g["batteria_v_inizio"] = bv[0] if bv else ""
    g["batteria_v_fine"] = bv[-1] if bv else ""
    fps = [num(c.get("fps")) for c in attivi if num(c.get("fps"))]
    g["fps_mediana"] = mediana(fps) if fps else ""
    g["fps_p05"] = perc(fps, .05) if fps else ""
    esp = [num((c.get("cam_meta") or {}).get("linea", {}).get("exposure_us")) for c in attivi
           if isinstance(c.get("cam_meta"), dict)]
    esp = [x for x in esp if x]
    g["esposizione_linea_us"] = mediana(esp) if esp else ""
    lux = [num(c["lux"][1]) for c in attivi if isinstance(c.get("lux"), list) and len(c["lux"]) > 1 and num(c["lux"][1])]
    g["lux_arena"] = mediana(lux) if lux else ""
    g["impostazioni_bios"] = json.dumps(intest.get("impostazioni") or {}, ensure_ascii=False)

    # Arduino zitto con lo switch acceso: durate
    inizio = None
    for c in attivi:
        if c.get("ard") is False and inizio is None:
            inizio = c["t"]
        elif c.get("ard") is not False and inizio is not None:
            tar.muto.append(c["t"] - inizio)
            inizio = None
    tar.gara(attivi)

    # miniature della camera linea: per classe YOLO e periodo
    per = periodo(data)
    for c in attivi:
        if c.get("img_l"):
            cl = (c.get("yolo") or [None])[0] or "nessuna"
            foto[per][cl] += 1
    g["miniature_linea"] = sum(1 for c in attivi if c.get("img_l"))
    return g


def grafici(gare, lops, tempi, tar_ris):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib non c'è: niente grafici")
        return
    os.makedirs(os.path.join(USCITA, "grafici"), exist_ok=True)
    blu, aran, grigio, verde, rosso = "#2a6fdb", "#e8833a", "#9aa0a6", "#2e9d5b", "#d64545"
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

    vere = [g for g in gare if g["tempo_attivo_s"] >= 60]
    # 1. dove si perdono le LoP (dal 12/11, versioni con una scatola nera per gara)
    dal43 = [l for l in lops if l["data"] >= "2026-11-12" and l["vera"]]
    c = Counter(l["argomento"] for l in dal43)
    voci = c.most_common()
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.barh([v[0] for v in voci][::-1], [v[1] for v in voci][::-1], color=blu)
    for i, v in enumerate([v[1] for v in voci][::-1]):
        ax.text(v + 1, i, str(v), va="center")
    ax.set_title(f"Le LoP vere per argomento (12/11-18/12, {len(dal43)} LoP)")
    ax.set_xlabel("numero di LoP")
    fig.tight_layout(); fig.savefig(os.path.join(USCITA, "grafici", "lop_per_fase.png"), dpi=130); plt.close(fig)

    # 2. tempo per fase (gare vere), in percentuale
    tot = Counter()
    nomi_vere = {g["file"] for g in vere}
    for t in tempi:
        if t["file"] in nomi_vere:
            tot[t["fase"]] += t["secondi"]
    voci = tot.most_common()
    s = sum(tot.values()) or 1
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.barh([v[0] for v in voci][::-1], [100 * v[1] / s for v in voci][::-1], color=aran)
    for i, v in enumerate([100 * v[1] / s for v in voci][::-1]):
        ax.text(v + .3, i, f"{v:.0f}%", va="center")
    ax.set_title(f"Dove va il tempo con lo switch acceso ({len(vere)} gare, {s/3600:.1f} ore)")
    ax.set_xlabel("% del tempo")
    fig.tight_layout(); fig.savefig(os.path.join(USCITA, "grafici", "tempo_per_fase.png"), dpi=130); plt.close(fig)

    # 3. per giorno: LoP ogni 5 minuti e arrivi
    # prima del 12/11 (V43) ogni LoP apriva una scatola nera nuova: le LoP non si possono contare
    giorni = sorted({g["data"] for g in vere if g["data"] >= "2026-11-12"})
    lop5, arr, n = [], [], []
    for d in giorni:
        gg = [g for g in vere if g["data"] == d]
        t = sum(g["tempo_attivo_s"] for g in gg)
        lop5.append(300 * sum(g["lop"] for g in gg) / t if t else 0)
        arr.append(sum(1 for g in gg if g["arrivo"]))
        n.append(len(gg))
    fig, ax = plt.subplots(figsize=(9, 4))
    x = range(len(giorni))
    ax.bar(x, lop5, color=blu, label="LoP ogni 5 minuti di gara")
    ax.set_xticks(list(x)); ax.set_xticklabels([d[5:].replace("-", "/")[::-1][::-1] for d in giorni], rotation=60)
    for i in x:
        ax.text(i, lop5[i] + .05, f"{arr[i]}/{n[i]}", ha="center", fontsize=8, color=verde)
    ax.set_title("LoP vere ogni 5 minuti di gara, dal 12/11 (sopra: gare arrivate / gare)")
    fig.tight_layout(); fig.savefig(os.path.join(USCITA, "grafici", "lop_per_giorno.png"), dpi=130); plt.close(fig)

    # 4. salute dei pezzi per giorno
    giorni = sorted({g["data"] for g in vere})
    x = range(len(giorni))
    fig, ax = plt.subplots(figsize=(9, 4))
    def media(chiave):
        out = []
        for d in giorni:
            v = [g[chiave] for g in vere if g["data"] == d and g[chiave] != ""]
            out.append(statistics.mean(v) if v else 0)
        return out
    ax.plot(list(x), media("arduino_zitto_pct"), "o-", color=rosso, label="Arduino zitto (% del tempo)")
    ax.plot(list(x), media("laser_fr_zero_pct"), "D-", color=blu, label="laser DAVANTI a 0 (%)")
    ax.plot(list(x), media("laser_sx_zero_pct"), "s-", color=aran, label="laser sinistro a 0 (%)")
    ax.plot(list(x), media("bussola_non_giroscopio_pct"), "^-", color=grigio, label="bussola stimata, non giroscopio (%)")
    ax.set_xticks(list(x)); ax.set_xticklabels([d[5:].replace("-", "/") for d in giorni], rotation=60)
    ax.legend(frameon=False); ax.set_title("Salute dei sensori giorno per giorno (media delle gare)")
    fig.tight_layout(); fig.savefig(os.path.join(USCITA, "grafici", "salute_sensori.png"), dpi=130); plt.close(fig)

    # 5. problemi più frequenti ogni 10 minuti di gara: novembre contro dicembre
    chiavi = ["incrocio_senza_verde", "linea_ritrovata_girando", "argento_falso", "ingresso_non_avanzo",
              "ostacolo_tocco", "rotazione_bloccata", "pallina_mancata", "uscita_non_avanzo", "sul_muso",
              "arduino_staccato", "giroscopio_bloccato"]
    def tasso(gg, k):
        t = sum(g["tempo_attivo_s"] for g in gg)
        return 600 * sum(g[k] for g in gg) / t if t else 0
    nov = [g for g in vere if g["data"] < "2026-12-01"]
    dic = [g for g in vere if g["data"] >= "2026-12-01"]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    y = range(len(chiavi))
    ax.barh([i + .2 for i in y], [tasso(nov, k) for k in chiavi], .4, color=grigio, label=f"novembre ({len(nov)} gare)")
    ax.barh([i - .2 for i in y], [tasso(dic, k) for k in chiavi], .4, color=blu, label=f"dicembre ({len(dic)} gare)")
    ax.set_yticks(list(y)); ax.set_yticklabels([k.replace("_", " ") for k in chiavi])
    ax.invert_yaxis(); ax.legend(frameon=False); ax.set_xlabel("volte ogni 10 minuti di gara")
    ax.set_title("I problemi che tornano: quante volte ogni 10 minuti")
    fig.tight_layout(); fig.savefig(os.path.join(USCITA, "grafici", "problemi_nov_dic.png"), dpi=130); plt.close(fig)


def main():
    cartelle = [a for a in sys.argv[1:] if not a.startswith("-")] or [os.path.join(RADICE, "ScatoleNere")]
    file = {}
    for c in cartelle:
        for p in glob.glob(os.path.join(c, "run_*.jsonl")):
            n = os.path.basename(p)
            if n not in file or os.path.getsize(p) > os.path.getsize(file[n]):
                file[n] = p                 # se c'è due volte, vince la copia più lunga (l'altra è tagliata)
    os.makedirs(USCITA, exist_ok=True)
    tar = Taratura()
    foto = defaultdict(Counter)
    momenti, lops, tempi, gare = [], [], [], []
    for n in sorted(file):
        gare.append(analizza(file[n], tar, foto, momenti, lops, tempi))
        print(f"{n}: {gare[-1]['tempo_attivo_s']:.0f} s attivi, {gare[-1]['lop']} LoP", flush=True)

    def scrivi(nome, righe):
        if not righe:
            return
        campi = list(righe[0].keys())
        for r in righe:
            campi += [k for k in r if k not in campi]
        with open(os.path.join(USCITA, nome), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=campi, delimiter=";")
            w.writeheader()
            w.writerows(righe)
    scrivi("gare.csv", gare)
    scrivi("lop.csv", lops)
    scrivi("tempi_fasi.csv", tempi)
    scrivi("momenti.csv", momenti)
    tar_ris = tar.risultato()
    with open(os.path.join(USCITA, "taratura.json"), "w", encoding="utf-8") as f:
        json.dump(tar_ris, f, indent=1, ensure_ascii=False)
    with open(os.path.join(USCITA, "foto.json"), "w", encoding="utf-8") as f:
        json.dump({p: dict(c.most_common()) for p, c in foto.items()}, f, indent=1, ensure_ascii=False)

    vere = [g for g in gare if g["tempo_attivo_s"] >= 60]
    ris = {
        "scatole_nere": len(gare), "dal": gare[0]["data"], "al": gare[-1]["data"],
        "ore_switch_acceso": round(sum(g["tempo_attivo_s"] for g in gare) / 3600, 2),
        "gare_vere_oltre_60s": len(vere), "gare_arrivate": sum(1 for g in gare if g["arrivo"]),
        "lop_vere": sum(1 for l in lops if l["vera"]), "stop_finti": sum(1 for l in lops if not l["vera"]),
        "lop_vere_dal_12_11": sum(1 for l in lops if l["data"] >= "2026-11-12" and l["vera"]),
        "lop_per_fase_dal_12_11": Counter(l["fase"] for l in lops if l["data"] >= "2026-11-12" and l["vera"]).most_common(),
        "lop_per_argomento_dal_12_11": Counter(l["argomento"] for l in lops
                                               if l["data"] >= "2026-11-12" and l["vera"]).most_common(),
        "lop_ultimo_evento_dal_12_11": Counter(l["ultimo_evento_15s"] or "-" for l in lops
                                               if l["data"] >= "2026-11-12" and l["vera"]).most_common(),
        "eventi_totali": {k: sum(g[k] for g in gare) for k in EVENTI},
        "miniature_linea": sum(g["miniature_linea"] for g in gare),
    }
    with open(os.path.join(USCITA, "riassunto.json"), "w", encoding="utf-8") as f:
        json.dump(ris, f, indent=1, ensure_ascii=False)
    grafici(gare, lops, tempi, tar_ris)
    print(json.dumps(ris, ensure_ascii=False, indent=1)[:3000])


if __name__ == "__main__":
    main()
