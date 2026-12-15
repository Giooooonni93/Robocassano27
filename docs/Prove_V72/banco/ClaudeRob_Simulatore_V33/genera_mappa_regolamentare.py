"""Generazione riproducibile di mappe Rescue Line, profilo internazionale RCJ 2027.

V33 riusa due tracciati modulari del V32 e varia con un seed la topologia esterna
scelta e la disposizione dell'arena. `semi_mappe_uniche` evita duplicati geometrici
all'interno di un lotto. Il punteggio resta quello del motore V32.
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

REGOLAMENTO = "RoboCupJunior Rescue Line Rules 2027 final (2026-11-12)"
TEMPLATE = ("rcj2026", "contorto")
ANGOLI = {
    "alto_sx": ((0, 0), 1, 1),
    "alto_dx": (None, -1, 1),
    "basso_sx": (None, 1, -1),
    "basso_dx": (None, -1, -1),
}


def _triangolo(colore: str, angolo: str, ax: float, ay: float,
               larghezza: float, altezza: float) -> dict[str, Any]:
    vertice, sx, sy = ANGOLI[angolo]
    if vertice is None:
        vertice = {
            "alto_dx": (ax + larghezza, ay),
            "basso_sx": (ax, ay + altezza),
            "basso_dx": (ax + larghezza, ay + altezza),
        }[angolo]
    else:
        vertice = (ax, ay)
    vx, vy = vertice
    lato = 30.0
    return {
        "colore": colore,
        "classe": 2 if colore == "rosso" else 3,
        "poli": [(vx, vy), (vx + sx * lato, vy), (vx, vy + sy * lato)],
    }


def _distanza_portali(arena: dict, x: float, y: float) -> bool:
    ax, ay = float(arena["x"]), float(arena["y"])
    w, h = float(arena["w"]), float(arena["h"])
    ingresso = arena["ingresso"]
    uscita = arena["uscita"]
    if arena.get("uscita_muro") == "sinistro":
        # Entrata e uscita stanno sul muro sinistro, in righe separate.
        if x - ax < 15 and any(lo - 15 <= y <= hi + 15 for lo, hi in (ingresso, uscita)):
            return False
    else:
        # Entrata a sinistra e uscita sul muro inferiore.
        if x - ax < 15 and ingresso[0] - 15 <= y <= ingresso[1] + 15:
            return False
        if ay + h - y < 15 and uscita[0] - 15 <= x <= uscita[1] + 15:
            return False
    return True


def _palline_casuali(rng: random.Random, arena: dict,
                      angoli: dict[str, str]) -> list[dict[str, Any]]:
    ax, ay = float(arena["x"]), float(arena["y"])
    w, h = float(arena["w"]), float(arena["h"])
    triangoli = set(angoli.values())
    palline: list[dict[str, Any]] = []
    tipi = [("A1", "argento"), ("A2", "argento"), ("N1", "nera")]
    for ident, tipo in tipi:
        for _ in range(500):
            x = round(rng.uniform(ax + 6, ax + w - 6), 2)
            y = round(rng.uniform(ay + 6, ay + h - 6), 2)
            # Lascia liberi gli ingressi e il quadrato di deposito nell'angolo.
            dentro_triangolo = False
            for angolo in triangoli:
                if angolo == "alto_sx":
                    dentro_triangolo |= ax - 2 <= x <= ax + 32 and ay - 2 <= y <= ay + 32
                elif angolo == "alto_dx":
                    dentro_triangolo |= ax + w - 32 <= x <= ax + w + 2 and ay - 2 <= y <= ay + 32
                elif angolo == "basso_sx":
                    dentro_triangolo |= ax - 2 <= x <= ax + 32 and ay + h - 32 <= y <= ay + h + 2
                else:
                    dentro_triangolo |= ax + w - 32 <= x <= ax + w + 2 and ay + h - 32 <= y <= ay + h + 2
            if dentro_triangolo or not _distanza_portali(arena, x, y):
                continue
            if any((x - p["x"]) ** 2 + (y - p["y"]) ** 2 < 10.0 ** 2 for p in palline):
                continue
            palline.append({"id": ident, "tipo": tipo, "x": x, "y": y})
            break
        else:
            raise RuntimeError("Impossibile collocare 3 vittime senza sovrapposizioni")
    return palline


def _varia_ostacoli_esterni(C: dict, rng: random.Random) -> None:
    """Varia di poco l'ostacolo nella stessa piastrella e lontano dai bordi."""
    nuove = []
    scarti = (-1.5, -1.0, -0.5, 0.5, 1.0, 1.5)
    W, H = float(C["larghezza"]), float(C["altezza"])
    for x0, y0, x1, y1 in C.get("ostacoli", []):
        w, h = x1 - x0, y1 - y0
        tile_x, tile_y = int(x0 // 30) * 30, int(y0 // 30) * 30
        candidati = []
        for dx in scarti:
            for dy in scarti:
                nx0, ny0, nx1, ny1 = x0 + dx, y0 + dy, x0 + dx + w, y0 + dy + h
                dentro_piastrella = tile_x <= nx0 and nx1 <= tile_x + 30 and tile_y <= ny0 and ny1 <= tile_y + 30
                lontano_bordi = min(nx0, ny0, W - nx1, H - ny1) >= 25
                if dentro_piastrella and lontano_bordi:
                    candidati.append((nx0, ny0, nx1, ny1))
        nuove.append(rng.choice(candidati) if candidati else (x0, y0, x1, y1))
    C["ostacoli"] = nuove


def crea_campo_random(seme_mappa: int) -> tuple[dict, dict]:
    """Restituisce il campo V32/V33 e i metadati riproducibili della mappa."""
    import campo

    seed = int(seme_mappa)
    rng = random.Random(seed)
    template = rng.choice(TEMPLATE)
    C = campo.crea_campo(template)
    _varia_ostacoli_esterni(C, rng)
    arena = C.get("arena")
    if not arena or round(float(arena["w"])) != 120 or round(float(arena["h"])) != 90:
        raise ValueError(f"Il template {template!r} non ha arena regolamentare 120x90 cm")

    # Nei template entrata e uscita sono porte a metà parete, non occupano angoli.
    # L'arbitro può quindi usare due qualunque angoli distinti e non sovrapposti.
    angoli = rng.sample(("alto_sx", "alto_dx", "basso_sx", "basso_dx"), 2)
    ax, ay = float(arena["x"]), float(arena["y"])
    C["triangoli"] = [
        _triangolo("rosso", angoli[0], ax, ay, float(arena["w"]), float(arena["h"])),
        _triangolo("verde", angoli[1], ax, ay, float(arena["w"]), float(arena["h"])),
    ]
    C["palline"] = _palline_casuali(rng, arena, {"rosso": angoli[0], "verde": angoli[1]})
    meta = {
        "id_mappa": f"RCJ27-{seed:010d}",
        "seme_mappa": seed,
        "regolamento": REGOLAMENTO,
        "template_percorso": template,
        "dimensioni_arena_cm": [120, 90],
        "arena_cm": {k: arena[k] for k in ("x", "y", "w", "h", "ingresso", "uscita")},
        "angoli_deposito": {"rosso": angoli[0], "verde": angoli[1]},
        "vittime": C["palline"],
        "ostacoli_esterni_cm": C.get("ostacoli", []),
        "quantita_vittime": {"vive_argento": 2, "morta_nera": 1},
        "regole_locali": None,
        "nota_punteggio": "La geometria usa il profilo RCJ 2027; il punteggio è quello V32/2026.",
    }
    if "uscita_muro" in arena:
        meta["arena_cm"]["uscita_muro"] = arena["uscita_muro"]
    return C, meta


def _firma_geometria_mappa(meta: dict[str, Any]) -> str:
    """Firma la geometria senza includere ID e seed, che cambiano per definizione."""
    campi_geometrici = (
        "template_percorso",
        "dimensioni_arena_cm",
        "arena_cm",
        "angoli_deposito",
        "vittime",
        "ostacoli_esterni_cm",
    )
    geometria = {chiave: meta.get(chiave) for chiave in campi_geometrici}
    return json.dumps(geometria, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def semi_mappe_uniche(seme_iniziale: int, numero_mappe: int,
                      max_tentativi: int | None = None) -> list[int]:
    """Seleziona seed riproducibili con geometria distinta nell'intero lotto.

    Se due seed producono la stessa mappa, prova il seed successivo e accetta
    solo una geometria mai vista nel lotto. Il seed restituito va usato come
    `seme_mappa`; i seed di fisica e realismo possono restare indipendenti.
    """
    if numero_mappe < 0:
        raise ValueError("numero_mappe deve essere maggiore o uguale a zero")
    if numero_mappe == 0:
        return []
    limite = max_tentativi if max_tentativi is not None else max(1000, numero_mappe * 10)
    if limite < numero_mappe:
        raise ValueError("max_tentativi deve essere almeno numero_mappe")

    semi: list[int] = []
    firme: set[str] = set()
    candidato = int(seme_iniziale)
    tentativi = 0
    while len(semi) < numero_mappe and tentativi < limite:
        try:
            _, meta = crea_campo_random(candidato)
        except RuntimeError:
            candidato += 1
            tentativi += 1
            continue
        firma = _firma_geometria_mappa(meta)
        if firma not in firme:
            firme.add(firma)
            semi.append(candidato)
        candidato += 1
        tentativi += 1
    if len(semi) != numero_mappe:
        raise RuntimeError(
            f"Trovate solo {len(semi)} mappe distinte su {numero_mappe} "
            f"dopo {tentativi} tentativi"
        )
    return semi


def disegna_png(C: dict, meta: dict, percorso: str | Path) -> None:
    """Disegna una pianta PNG leggibile del campo generato con OpenCV."""
    import cv2
    import numpy as np

    scala = 2
    margine = 44
    larghezza = int(C["larghezza"] * scala + margine * 2)
    altezza = int(C["altezza"] * scala + margine * 2 + 44)
    img = np.full((altezza, larghezza, 3), 250, dtype=np.uint8)
    origin_y = margine + 44

    def pt(x: float, y: float) -> tuple[int, int]:
        return int(margine + x * scala), int(origin_y + y * scala)

    # Griglia delle piastrelle da 30 cm.
    passo = int(C.get("piastrella", 30) * scala)
    x0, y0 = pt(0, 0)
    x1, y1 = pt(C["larghezza"], C["altezza"])
    for x in range(x0, x1 + 1, passo):
        cv2.line(img, (x, y0), (x, y1), (222, 222, 222), 1, cv2.LINE_AA)
    for y in range(y0, y1 + 1, passo):
        cv2.line(img, (x0, y), (x1, y), (222, 222, 222), 1, cv2.LINE_AA)
    cv2.rectangle(img, (x0, y0), (x1, y1), (70, 70, 70), 2)

    for linea in C.get("linee", []):
        if len(linea) >= 2:
            punti = np.array([pt(x, y) for x, y in linea], dtype=np.int32)
            cv2.polylines(img, [punti], False, (25, 25, 25), 4, cv2.LINE_AA)
    for muro in C.get("muri", []):
        cv2.line(img, pt(*muro[0]), pt(*muro[1]), (90, 70, 55), 5, cv2.LINE_AA)
    for v in C.get("verdi", []):
        a = pt(v["x"], v["y"])
        b = pt(v["x"] + v["w"], v["y"] + v["h"])
        cv2.rectangle(img, a, b, (60, 175, 60), -1)
    for el in C.get("elementi", []):
        if el.get("tipo") in ("In", "Ro", "Di"):
            pts = np.array([pt(x, y) for x, y in el.get("poli", [])], dtype=np.int32)
            if len(pts) >= 3:
                color = {"In": (190, 190, 190), "Ro": (30, 30, 220), "Di": (40, 150, 220)}[el["tipo"]]
                cv2.fillPoly(img, [pts], color)
    for tri in C.get("triangoli", []):
        pts = np.array([pt(x, y) for x, y in tri["poli"]], dtype=np.int32)
        color = (25, 25, 230) if tri["colore"] == "rosso" else (40, 170, 45)
        cv2.polylines(img, [pts], True, color, 3, cv2.LINE_AA)
    for ball in C.get("palline", []):
        color = (40, 40, 40) if ball["tipo"] == "nera" else (205, 205, 205)
        cv2.circle(img, pt(ball["x"], ball["y"]), max(4, int(C.get("raggio_pallina", 2.25) * scala)),
                   color, -1, cv2.LINE_AA)
        cv2.circle(img, pt(ball["x"], ball["y"]), max(4, int(C.get("raggio_pallina", 2.25) * scala)),
                   (55, 55, 55), 1, cv2.LINE_AA)
    for rect in C.get("ostacoli", []):
        x0r, y0r, x1r, y1r = rect
        cv2.rectangle(img, pt(x0r, y0r), pt(x1r, y1r), (40, 110, 190), -1)
    titolo = f"{meta['id_mappa']} | template {meta['template_percorso']} | arena RCJ 2027 120x90 cm"
    cv2.putText(img, titolo, (margine, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (30, 30, 30), 2, cv2.LINE_AA)
    cv2.putText(img, "Linea nera  |  Verde: indicatore  |  Argento: ingresso  |  Nero: uscita",
                (margine, altezza - 13), cv2.FONT_HERSHEY_SIMPLEX, 0.46, (50, 50, 50), 1, cv2.LINE_AA)
    out = Path(percorso)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(out), img):
        raise OSError(f"OpenCV non ha salvato {out}")


def salva_mappa(C: dict, meta: dict, directory: str | Path, id_run: str) -> dict:
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    png = folder / f"{id_run}.png"
    json_path = folder / f"{id_run}.json"
    disegna_png(C, meta, png)
    payload = dict(meta, id_run=id_run, png=png.name)
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"png": str(png), "json": str(json_path), "metadati": payload}
