"""Confronto appaiato tra due lotti realizzati con esegui_lotto.py e V33.

python -B confronta_lotti.py PRIMA DOPO CARTELLA_CONFRONTO [--replay 2000 2001]
"""
import argparse
import csv
import hashlib
import json
import math
import statistics as st
import sys
from collections import Counter
from pathlib import Path

SIM = Path(__file__).resolve().parent / "ClaudeRob_Simulatore_V33"
sys.path.insert(0, str(SIM))
from genera_mappa_regolamentare import _firma_geometria_mappa


def leggi(percorso):
    return json.loads(percorso.read_text(encoding="utf-8"))


def richiedi(condizione, motivo):
    if not condizione:
        raise ValueError(motivo)


def impronta(dati):
    return hashlib.sha256(json.dumps(dati, sort_keys=True).encode()).hexdigest()


def analizza(file):
    r = leggi(file)
    richiedi(not r["errore"] and r["scenario"] == "rcj2027_random", file)
    p = r["punteggio"]
    eventi = r["eventi"]
    ingressi = [e["t"] for e in eventi if e["testo"].startswith("Entrato nella zona")]
    uscite = [e["t"] for e in eventi if e["testo"].startswith("Uscito dalla zona dalla porta giusta")]
    ingresso = ingressi[0] if ingressi else None
    uscita = uscite[0] if uscite else None
    pre = ingresso if ingresso is not None else math.inf
    post = uscita if uscita is not None else math.inf
    salve = [v for v in p["salvataggi"] if v["valido"]]
    terza = salve[2]["t"] if len(salve) >= 3 else None
    lop = [e for e in eventi if e["tipo"] == "lop"]
    urti = [e["t"] for e in eventi if e["tipo"] == "urto"]
    richiedi(len(lop) == p["lop"] and len(urti) == r["urti"], f"Contatori incoerenti in {file}")
    if p["arrivato"]:
        fase = "arrivo"
    elif not ingressi:
        fase = "prima dell'arena"
    elif len(ingressi) > 1:
        fase = "dopo un rientro"
    elif uscite:
        fase = "dopo la porta"
    elif terza is not None:
        fase = "tre valide, senza uscita"
    else:
        fase = "meno di tre valide, senza uscita"
    m = r["mappa"]
    return dict(
        seme=r["seme_fisica"], realismo=r["seme_realismo"], seme_mappa=r["seme_mappa"],
        percorso=m["template_percorso"], geometria=impronta(_firma_geometria_mappa(m)),
        configurazione=impronta(r["config"]), fine=r["fine"], fase=fase,
        arrivo=int(p["arrivato"]), vittime=len(salve), completo=int(p["arrivato"] and len(salve) == 3),
        nera_precoce=int(any(v["tipo"] == "nera" and not v["valido"] for v in p["salvataggi"])),
        ingresso_s=ingresso, terza_s=terza, uscita_s=uscita, durata_s=r["durata"],
        porta=int(bool(uscite)), rientri=max(0, len(ingressi)-1),
        punti=p["totale_2026"], lop=p["lop"], lop_pre=sum(e["t"] < pre for e in lop),
        lop_inizio=sum(e["t"] < min(100, pre) for e in lop),
        urti=r["urti"], urti_pre=sum(t < pre for t in urti),
        urti_arena=sum(pre <= t < post for t in urti),
        urti_post=sum(t >= post for t in urti),
        riprove_porta=sum("Uscita: non avanzo dopo" in s for _, s in r["log"]),
        file=file.name,
    )


def lotto(cartella):
    riepilogo = leggi(cartella/"riepilogo_statistico.json")
    elenco = riepilogo["run"]
    richiedi(len(elenco) == riepilogo["n_run_richieste"] == riepilogo["n_valid"], cartella)
    risultati = {}
    for run in elenco:
        richiedi(run["status"] == "ok", run["id_run"])
        for campo in ("scatola_nera_archivio", "mappa_json_archivio", "mappa_png_archivio", "replay_archivio"):
            richiedi((cartella/run[campo]).stat().st_size > 0, run["id_run"])
        x = analizza(cartella/run["replay_archivio"])
        seme = x["seme"]
        mappa = leggi(cartella/run["mappa_json_archivio"])
        richiedi(seme == run["seed"] and seme not in risultati, run["id_run"])
        richiedi(x["geometria"] == impronta(_firma_geometria_mappa(mappa)), run["id_run"])
        richiedi(x["seme_mappa"] == mappa["seme_mappa"] == run["seme_mappa"], run["id_run"])
        richiedi(x["arrivo"] == run["arrivato"] and x["punti"] == run["punteggio_2026"]
                 and x["vittime"] == run["vittime_valide"], run["id_run"])
        risultati[seme] = x
    richiedi(len({x["geometria"] for x in risultati.values()}) == len(elenco), "Mappe duplicate")
    return risultati


def mediana(numeri):
    presenti = [x for x in numeri if x is not None]
    return round(st.median(presenti), 3) if presenti else None


def riassumi(righe):
    righe = list(righe)
    totali = {k: sum(x[k] for x in righe) for k in (
        "arrivo", "completo", "vittime", "porta", "rientri", "nera_precoce", "lop", "lop_pre",
        "lop_inizio", "urti", "urti_pre", "urti_arena", "urti_post", "riprove_porta")}
    return dict(n=len(righe), **totali, esiti=Counter(x["fase"] for x in righe),
                tre_valide=sum(x["vittime"] == 3 for x in righe),
                punti_medi=round(st.mean(x["punti"] for x in righe), 3),
                ingresso_mediano=mediana(x["ingresso_s"] for x in righe),
                durata_mediana=mediana(x["durata_s"] for x in righe),
                finale_mediano=mediana(x["durata_s"]-x["uscita_s"] for x in righe
                                        if x["arrivo"] and x["uscita_s"] is not None))


def confronta(a, b):
    richiedi(a.keys() == b.keys(), "Semi diversi")
    for s in a:
        for k in ("realismo", "seme_mappa", "percorso", "geometria", "configurazione"):
            richiedi(a[s][k] == b[s][k], f"Discordanza sul seme {s} per {k}")
    delta = [round(b[s]["punti"]-a[s]["punti"], 2) for s in a]
    vinti = [s for s in a if b[s]["arrivo"] > a[s]["arrivo"]]
    persi = [s for s in a if b[s]["arrivo"] < a[s]["arrivo"]]
    comuni = [s for s in a if b[s]["arrivo"] and a[s]["arrivo"]]
    n = len(vinti) + len(persi)
    p = 2 * sum(math.comb(n, k) for k in range(min(len(vinti), len(persi))+1)) / 2**n
    return dict(prima=riassumi(a.values()), dopo=riassumi(b.values()),
                nuovi_arrivi=vinti, arrivi_persi=persi, arrivi_comuni=len(comuni),
                delta_tempo_mediano_arrivi_comuni=mediana(b[s]["durata_s"]-a[s]["durata_s"] for s in comuni),
                delta_punti_medio=round(st.mean(delta), 3), delta_punti_mediano=mediana(delta),
                punti_aumentati=sum(v > 0 for v in delta), punti_diminuiti=sum(v < 0 for v in delta),
                punti_invariati=delta.count(0), mcnemar_esatto_bilaterale=min(1., p))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for nome in ("prima", "dopo", "destinazione"):
        parser.add_argument(nome, type=Path)
    parser.add_argument("--replay", type=int, nargs="+")
    args = parser.parse_args()
    a, b = lotto(args.prima), lotto(args.dopo)
    stats = {"totale": confronta(a, b)}
    for percorso in sorted({x["percorso"] for x in a.values()}):
        stats[percorso] = confronta(*({s: x for s, x in lotto_.items() if x["percorso"] == percorso}
                                      for lotto_ in (a, b)))
    out = args.destinazione
    out.mkdir(exist_ok=True, parents=True)
    (out/"statistiche.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    comuni = ("seme", "percorso", "seme_mappa", "realismo")
    campi = [k for k in next(iter(a.values())) if k not in (*comuni, "geometria", "configurazione")]
    with (out/"confronto.csv").open("w", newline="", encoding="utf-8-sig") as f:
        csvout = csv.writer(f, delimiter=";")
        csvout.writerow([*comuni, "delta_arrivo", "delta_punti", "delta_vittime", "delta_urti",
                         *(f"{k}_{label}" for k in campi for label in ("prima", "dopo"))])
        for s in sorted(a):
            riga = [*(a[s][k] for k in comuni),
                    *(round(b[s][k]-a[s][k], 2) for k in ("arrivo", "punti", "vittime", "urti")),
                    *(r[s][k] for k in campi for r in (a, b))]
            csvout.writerow(str(v).replace(".", ",") if isinstance(v, float) else v for v in riga)
    if args.replay:
        from crea_replay import crea
        prove = [(str((d/"replay"/r[s]["file"]).resolve()), f"{s} · {d.name.split('_')[0]} · {r[s]['fine']}")
                 for s in args.replay for d, r in ((args.prima, a), (args.dopo, b))]
        crea(str(out/"replay_confronto.html"), prove)
    print(json.dumps(stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
