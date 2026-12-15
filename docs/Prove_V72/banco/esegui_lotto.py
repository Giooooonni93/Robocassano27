#!/usr/bin/env python3
"""Esegue un lotto V33 e crea il pacchetto finale con tutte le prove.

Esempio:
  python esegui_lotto.py --runs 100 --seed-start 1000
"""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from pathlib import Path

from aggiorna_controller import seleziona_controller

ROOT = Path(__file__).resolve().parent
SIM = ROOT / "ClaudeRob_Simulatore_V33"
CONFIG_PATH = ROOT / "config_rcj2027_random_100_run.json"
sys.path.insert(0, str(SIM))
from genera_mappa_regolamentare import semi_mappe_uniche


def emetti_evento(evento: str, **campi) -> None:
    print(json.dumps({"evento": evento, **campi}, ensure_ascii=False), flush=True)


class BatchClock:
    """Cronometro lotto che esclude gli intervalli messi in pausa."""
    def __init__(self) -> None:
        self.started = time.monotonic()
        self.paused_at: float | None = None
        self.paused_total = 0.0
        self.lock = threading.Lock()

    def pause(self) -> None:
        with self.lock:
            if self.paused_at is None:
                self.paused_at = time.monotonic()

    def resume(self) -> None:
        with self.lock:
            if self.paused_at is not None:
                self.paused_total += time.monotonic() - self.paused_at
                self.paused_at = None

    def elapsed(self) -> float:
        with self.lock:
            now = self.paused_at if self.paused_at is not None else time.monotonic()
            return max(0.0, now - self.started - self.paused_total)


def comando_lotto(control_file: Path | None) -> str:
    if control_file is None:
        return "run"
    try:
        data = json.loads(control_file.read_text(encoding="utf-8"))
        command = str(data.get("comando", "run"))
        return command if command in {"run", "pause", "stop"} else "run"
    except (OSError, ValueError, TypeError, AttributeError):
        return "run"


def attendi_ripresa(control_file: Path | None, clock: BatchClock | None = None) -> bool:
    annunciata_pausa = False
    while True:
        command = comando_lotto(control_file)
        if command == "stop":
            return False
        if command != "pause":
            if annunciata_pausa:
                if clock:
                    clock.resume()
                emetti_evento("resumed")
            return True
        if not annunciata_pausa:
            if clock:
                clock.pause()
            emetti_evento("paused")
            annunciata_pausa = True
        time.sleep(0.1)


def elimina_artifacts_run(run_id: str) -> list[str]:
    """Elimina replay, mappa e scatola parziali per una run annullata."""
    errori = []
    paths = [
        SIM / f"replay_{run_id}.json",
        SIM / "mappe" / f"{run_id}.png",
        SIM / "mappe" / f"{run_id}.json",
        SIM / "scatole_simulate" / run_id,
    ]
    for path in paths:
        try:
            if path.is_dir():
                shutil.rmtree(path)
            elif path.exists():
                path.unlink()
        except OSError as exc:
            errori.append(f"{path.name}: {exc}")
    return errori


def quantile(values: list[float], q: float):
    ordered = sorted(values)
    if not ordered:
        return None
    pos = (len(ordered) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return ordered[lo] if lo == hi else ordered[lo] * (hi - pos) + ordered[hi] * (pos - lo)


def wilson(k: int, n: int, z: float = 1.96):
    if not n:
        return None
    p = k / n
    den = 1 + z * z / n
    center = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [max(0.0, center - half), min(1.0, center + half)]


def zip_dir(source: Path, destination: Path):
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for path in sorted(source.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(source).as_posix())


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def do_run(
    run_number: int,
    seed: int,
    map_seed: int,
    batch_id: str,
    tmax: int,
    scenario: str,
    robot_dir: Path,
    controller_info: dict,
    control_file: Path | None = None,
    batch_clock: BatchClock | None = None,
) -> dict:
    run_id = f"{batch_id}_run{run_number:05d}_seed{seed:010d}"
    controller_fields = {
        "controller_version": controller_info["versione"],
        "controller_commit": controller_info["commit"],
        "controller_source": controller_info["fonte"],
    }
    if not attendi_ripresa(control_file, batch_clock):
        return {
            "id_run": run_id, "seed": seed, "seme_mappa": map_seed,
            "status": "annullata", "annullata": True, "avviata": False, **controller_fields,
        }
    emetti_evento(
        "run_started", run_number=run_number, id_run=run_id,
        seed=seed, seme_mappa=map_seed,
    )
    call = (
        "import esegui; "
        f"esegui.esegui({str(robot_dir)!r}, {run_id!r}, {tmax}, "
        f"{{'seme': {seed}, 'seme_realismo': {seed}, 'seme_mappa': {map_seed}}}, {scenario!r})"
    )
    run_env = os.environ.copy()
    run_env["PYTHONDONTWRITEBYTECODE"] = "1"
    run_annullata = False
    with tempfile.TemporaryFile() as capture:
        proc = subprocess.Popen(
            [sys.executable, "-c", call], cwd=SIM, stdout=capture,
            stderr=subprocess.STDOUT, env=run_env,
        )
        while proc.poll() is None:
            if comando_lotto(control_file) == "stop":
                run_annullata = True
                try:
                    proc.terminate()
                except OSError:
                    if proc.poll() is None:
                        raise
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                break
            time.sleep(0.1)
        return_code = proc.wait()
        capture.seek(0)
        stdout = capture.read().decode("utf-8", errors="replace")
    if run_annullata or comando_lotto(control_file) == "stop":
        errori_pulizia = elimina_artifacts_run(run_id)
        return {
            "id_run": run_id, "seed": seed, "seme_mappa": map_seed,
            "status": "annullata", "annullata": True, "avviata": True,
            "errore": "Run interrotta su richiesta; output parziali eliminati.",
            "errori_pulizia": errori_pulizia,
            **controller_fields,
        }
    replay_path = SIM / f"replay_{run_id}.json"
    if not replay_path.exists():
        return {
            "id_run": run_id, "seed": seed, "seme_mappa": map_seed, "status": "errore_esecuzione",
            "errore": stdout[-4000:] or f"Processo simulatore terminato con codice {return_code}.",
            **controller_fields,
        }
    try:
        replay = json.loads(replay_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {
            "id_run": run_id, "seed": seed, "seme_mappa": map_seed, "status": "errore_replay",
            "errore": str(exc), "replay_sorgente": str(replay_path),
            **controller_fields,
        }
    points = replay.get("punteggio") or {}
    status = "errore_robot" if replay.get("errore") else "ok"
    return {
        "id_run": run_id,
        "seed": seed,
        "status": status,
        "scenario": replay.get("scenario"),
        "fine": replay.get("fine"),
        "arrivato": points.get("arrivato"),
        "durata_simulata_s": replay.get("durata"),
        "punteggio_2026": points.get("totale_2026"),
        "lop": points.get("lop"),
        "urti": replay.get("urti"),
        "vittime_valide": sum(1 for v in points.get("salvataggi", []) if v.get("valido")),
        "seme_fisica": replay.get("seme_fisica"),
        "seme_realismo": replay.get("seme_realismo"),
        "seme_mappa": replay.get("seme_mappa"),
        "id_mappa": (replay.get("mappa") or {}).get("id_mappa"),
        "template_percorso": (replay.get("mappa") or {}).get("template_percorso"),
        **controller_fields,
        "errore": replay.get("errore"),
        "replay_sorgente": str(replay_path),
        "map_png_sorgente": str(SIM / replay["mappa_png"]) if replay.get("mappa_png") else None,
        "map_json_sorgente": str(SIM / replay["mappa_json"]) if replay.get("mappa_json") else None,
        "blackbox_sorgente": str(SIM / replay["scatola_nera"]) if replay.get("scatola_nera") else None,
        "stdout": stdout.strip(),
        "stderr": "",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=100, help="numero di prove")
    parser.add_argument("--seed-start", type=int, default=1000, help="primo seed, incluso")
    parser.add_argument("--tmax", type=int, default=480, help="secondi massimi simulati")
    parser.add_argument("--scenario", default="rcj2027_random", choices=["rcj2027_random"])
    parser.add_argument("--workers", type=int, default=1, help="processi paralleli; 1 è più riproducibile")
    parser.add_argument("--controller", type=Path, help="cartella locale del controller da provare")
    parser.add_argument("--output", type=Path, default=ROOT / "risultati_lotti")
    parser.add_argument("--control-file", type=Path, help="file JSON per pausa/ripresa/stop dalla GUI")
    args = parser.parse_args()
    if args.runs < 1 or args.workers < 1 or args.tmax < 1:
        parser.error("runs, workers e tmax devono essere positivi")
    if not SIM.is_dir() or not CONFIG_PATH.is_file():
        parser.error("servono ClaudeRob_Simulatore_V33 e config_rcj2027_random_100_run.json accanto allo script")

    try:
        config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        repo_config = config["repository"]
        update_config = config.get("auto_update", {})
        bundled_robot = str(repo_config["robot_controller"])
        repository = str(repo_config["full_name"])
        branch = str(update_config.get("branch", "main"))
        timeout_s = float(update_config.get("timeout_s", 10))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(f"config di aggiornamento non valida: {exc}")

    if args.controller is not None:
        local_dir = args.controller.resolve()
        if not (local_dir / "RwdFoto.py").is_file() or not (local_dir / "ViennaDataConf.py").is_file():
            parser.error(f"controller locale non valido (servono RwdFoto.py e ViennaDataConf.py): {local_dir}")
        local_hash = hashlib.sha256()
        for path in sorted(local_dir.glob("*.py")):
            local_hash.update(path.name.encode("utf-8") + b"\0" + bytes.fromhex(sha256(path)))
        controller_info = {
            "path": str(local_dir),
            "versione": local_dir.name.removeprefix("ClaudeRob_"),
            "commit": local_hash.hexdigest(),
            "fonte": "locale (SHA-256 dei sorgenti Python)",
            "messaggio": f"Controller fissato per il lotto: {local_dir}",
        }
    elif update_config.get("enabled", True):
        controller_info = seleziona_controller(ROOT, repository, branch, timeout_s)
    else:
        controller_info = {
            "path": str(ROOT / bundled_robot),
            "versione": bundled_robot.removeprefix("ClaudeRob_"),
            "commit": str(repo_config.get("baseline_commit", "sconosciuto")),
            "fonte": str(repo_config.get("controller_source", "bundle")),
            "messaggio": "Auto-update disabilitato dalla configurazione.",
        }
    robot_dir = Path(controller_info["path"]).resolve()
    if not robot_dir.is_dir():
        parser.error(f"cartella controller selezionata non trovata: {robot_dir}")
    print(
        f"Controller selezionato: {controller_info['versione']} "
        f"({controller_info['fonte']}, commit {controller_info['commit'][:12]})",
        flush=True,
    )
    print(controller_info["messaggio"], flush=True)
    print("Simulatore selezionato: ClaudeRob_Simulatore_V33 (non aggiornato da GitHub).", flush=True)

    version_tag = re.sub(r"[^A-Za-z0-9_-]+", "_", str(controller_info["versione"]).upper())
    batch_id = f"{version_tag}_rcj27_{time.strftime('%Y%m%d_%H%M%S')}"
    out = args.output.resolve() / batch_id
    replay_dir, blackbox_dir, maps_dir = out / "replay", out / "scatole_nere", out / "mappe"
    for folder in (replay_dir, blackbox_dir, maps_dir):
        folder.mkdir(parents=True, exist_ok=True)

    control_file = args.control_file.resolve() if args.control_file else None
    batch_clock = BatchClock()
    emetti_evento("maps_preparing", totali=args.runs)
    map_seeds = semi_mappe_uniche(args.seed_start, args.runs)
    run_specs = [
        (index, seed, map_seed)
        for index, (seed, map_seed) in enumerate(
            zip(range(args.seed_start, args.seed_start + args.runs), map_seeds), 1
        )
    ]
    emetti_evento("maps_ready", totali=args.runs, mappe_distinte=len(set(map_seeds)))
    rows = []
    stopped_by_user = False
    cancelled_run_id = None
    cleanup_errors = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {
            pool.submit(
                do_run, run_number, seed, map_seed, batch_id, args.tmax, args.scenario,
                robot_dir, controller_info, control_file, batch_clock,
            ): seed
            for run_number, seed, map_seed in run_specs
        }
        for future in concurrent.futures.as_completed(futures):
            row = future.result()
            if row.get("annullata") or comando_lotto(control_file) == "stop":
                if not row.get("annullata"):
                    cleanup_errors = elimina_artifacts_run(row["id_run"])
                else:
                    cleanup_errors = row.get("errori_pulizia", [])
                stopped_by_user = True
                cancelled_run_id = row.get("id_run") if (not row.get("annullata") or row.get("avviata")) else None
                for pending in futures:
                    if pending is not future:
                        pending.cancel()
                break
            for key, source_key, folder, suffix in (
                ("replay_archivio", "replay_sorgente", replay_dir, ".json"),
                ("mappa_png_archivio", "map_png_sorgente", maps_dir, ".png"),
                ("mappa_json_archivio", "map_json_sorgente", maps_dir, ".json"),
                ("scatola_nera_archivio", "blackbox_sorgente", blackbox_dir, ".jsonl"),
            ):
                source = Path(row[source_key]) if row.get(source_key) else None
                if source and source.is_file():
                    target = folder / f"{row['id_run']}{suffix}"
                    shutil.copy2(source, target)
                    row[key] = target.relative_to(out).as_posix()
                else:
                    row[key] = None
            rows.append(row)
            print(json.dumps({
                "completate": len(rows), "totali": args.runs, "id_run": row["id_run"],
                "stato": row["status"], "fine": row.get("fine"),
                "arrivato": row.get("arrivato"), "punteggio": row.get("punteggio_2026"),
                "mappa": row.get("id_mappa"),
            }, ensure_ascii=False), flush=True)
    if not stopped_by_user:
        if comando_lotto(control_file) == "stop":
            stopped_by_user = True
        elif not attendi_ripresa(control_file, batch_clock):
            stopped_by_user = True
    if stopped_by_user:
        emetti_evento(
            "batch_stopped", completate=len(rows), totali=args.runs,
            id_run_annullata=cancelled_run_id, errori_pulizia=cleanup_errors,
        )
    rows.sort(key=lambda r: r["seed"])
    elapsed = round(batch_clock.elapsed(), 2)

    fields = [
        "id_run", "seed", "status", "scenario", "id_mappa", "seme_mappa",
        "template_percorso", "arrivato", "fine", "durata_simulata_s",
        "punteggio_2026", "lop", "urti", "vittime_valide", "errore",
        "controller_version", "controller_commit", "controller_source",
        "replay_archivio", "scatola_nera_archivio", "mappa_png_archivio",
        "mappa_json_archivio",
    ]
    with (out / "per_run.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    with (out / "per_run.jsonl").open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps({k: row.get(k) for k in fields}, ensure_ascii=False) + "\n")

    valid = [r for r in rows if r.get("status") == "ok"]
    arrived = sum(bool(r.get("arrivato")) for r in valid)
    scores = [float(r["punteggio_2026"]) for r in valid if r.get("punteggio_2026") is not None]
    durations = [float(r["durata_simulata_s"]) for r in valid if r.get("durata_simulata_s") is not None]
    ci = wilson(arrived, len(valid))
    mappe_distinte_eseguite = len({r.get("seme_mappa") for r in rows if r.get("seme_mappa") is not None})
    stats = {
        "batch_id": batch_id,
        "repository_commit": controller_info["commit"],
        "controller": controller_info["versione"],
        "controller_source": controller_info["fonte"],
        "controller_update_message": controller_info["messaggio"],
        "simulator": "ClaudeRob_Simulatore_V33",
        "scenario": args.scenario,
        "rules_profile": "RCJ Rescue Line 2027 final",
        "scoring_profile": "V32/2026",
        "n_run": len(rows),
        "n_run_richieste": args.runs,
        "interrotto_dall_utente": stopped_by_user,
        "mappe_distinte_pianificate": len(map_seeds),
        "mappe_distinte_eseguite": mappe_distinte_eseguite,
        "n_valid": len(valid),
        "n_arrivati": arrived,
        "n_non_arrivati": len(valid) - arrived,
        "n_errori_esecuzione": sum(r.get("status") != "ok" for r in rows),
        "success_rate": arrived / len(valid) if valid else None,
        "success_rate_ic95_wilson": ci,
        "punteggio_2026": {
            "media": sum(scores) / len(scores) if scores else None,
            "mediana": quantile(scores, 0.5), "p90": quantile(scores, 0.9),
            "p95": quantile(scores, 0.95), "min": min(scores) if scores else None,
            "max": max(scores) if scores else None,
        },
        "durata_simulata_s": {
            "mediana": quantile(durations, 0.5), "p90": quantile(durations, 0.9),
            "p95": quantile(durations, 0.95),
        },
        "lop_totali": sum(r.get("lop") or 0 for r in valid),
        "urti_totali": sum(r.get("urti") or 0 for r in valid),
        "scatole_nere_presenti": sum(bool(r.get("scatola_nera_archivio")) for r in rows),
        "mappe_png_presenti": sum(bool(r.get("mappa_png_archivio")) for r in rows),
        "tempo_batch_reale_s": elapsed,
        "note": f"Controller {controller_info['versione']} ({controller_info['fonte']}); "
                "simulatore locale V33; la politica Inkling non è attiva in questo bundle.",
        "run": [{k: r.get(k) for k in fields} for r in rows],
    }
    (out / "riepilogo_statistico.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    percentuale = f"{stats['success_rate']:.1%}" if stats["success_rate"] is not None else "n/d"
    ci_text = f"{ci[0]:.1%}–{ci[1]:.1%}" if ci else "n/d"
    media = f"{stats['punteggio_2026']['media']:.1f}" if scores else "n/d"
    summary_md = (
        f"# Riepilogo lotto {batch_id}\n\n"
        f"- Profilo: RCJ Rescue Line 2027 per la geometria; punteggio V32/2026.\n"
        f"- Controller: {controller_info['versione']} ({controller_info['fonte']}, commit {controller_info['commit'][:12]}); "
        f"scenario: {args.scenario}; seed: {args.seed_start}–{args.seed_start + args.runs - 1}.\n"
        "- Simulatore: ClaudeRob_Simulatore_V33 (locale, non aggiornato automaticamente).\n"
        f"- Run: {len(rows)}/{args.runs} richieste; valide: {len(valid)}; arrivi: {arrived}; tasso: {percentuale}; IC95% Wilson: {ci_text}.\n"
        f"- Lotto interrotto dall'utente: {'sì' if stopped_by_user else 'no'}.\n"
        f"- Mappe distinte: {mappe_distinte_eseguite} eseguite; {len(map_seeds)} pianificate senza duplicati.\n"
        f"- Punteggio medio disponibile: {media}; LoP totali: {stats['lop_totali']}; urti totali: {stats['urti_totali']}.\n"
        f"- Scatole nere: {stats['scatole_nere_presenti']}/{len(rows)}; mappe PNG: {stats['mappe_png_presenti']}/{len(rows)}.\n"
        "- Il motore di punteggio è ancora quello 2026 e il modello locale non è collegato.\n"
    )
    (out / "riepilogo_statistico.md").write_text(summary_md, encoding="utf-8")

    # HTML comparativo leggero con al massimo le prime cinque mappe, tutte ricostruite dal seed.
    examples = [r for r in rows if r.get("replay_archivio")][:5]
    if examples:
        args_replay = [str(SIM / "crea_replay.py"), str(out / "confronto_replay.html")]
        for r in examples:
            label = f"{r['id_run']} - {r.get('fine', r['status'])}"
            args_replay.append(f"{Path(r['replay_sorgente']).name}:{label}")
        subprocess.run([sys.executable, *args_replay], cwd=SIM, check=True, capture_output=True, text=True)
        shutil.copy2(out / "confronto_replay.html", replay_dir / "confronto_replay.html")

    # Archivi interni separati e archivio finale con mappe, esiti e riepilogo.
    zip_dir(replay_dir, out / f"replay_{version_tag}.zip")
    zip_dir(blackbox_dir, out / f"scatole_nere_{version_tag}.zip")
    final_zip = out / f"risultati_{version_tag}.zip"
    files = [p for p in out.rglob("*") if p.is_file() and p.name not in {"MANIFEST.json", final_zip.name}]
    manifest = {
        "batch_id": batch_id,
        "controller": {
            "versione": controller_info["versione"],
            "commit": controller_info["commit"],
            "fonte": controller_info["fonte"],
            "messaggio": controller_info["messaggio"],
        },
        "regolamento_geometria": stats["rules_profile"],
        "punteggio": stats["scoring_profile"],
        "n_run": len(rows),
        "n_run_richieste": args.runs,
        "interrotto_dall_utente": stopped_by_user,
        "mappe_distinte_pianificate": len(map_seeds),
        "mappe_distinte_eseguite": mappe_distinte_eseguite,
        "run": [{"id_run": r["id_run"], "seed": r["seed"], "mappa": r.get("id_mappa"),
                 "arrivato": r.get("arrivato"), "fine": r.get("fine"),
                 "replay": r.get("replay_archivio"), "scatola_nera": r.get("scatola_nera_archivio"),
                 "mappa_png": r.get("mappa_png_archivio"), "mappa_json": r.get("mappa_json_archivio")}
                for r in rows],
        "file": [{"percorso": p.relative_to(out).as_posix(), "sha256": sha256(p), "byte": p.stat().st_size}
                 for p in sorted(files)],
        "limiti": stats["note"],
    }
    (out / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    with zipfile.ZipFile(final_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for path in sorted(out.rglob("*")):
            if path.is_file() and path != final_zip:
                zf.write(path, path.relative_to(out).as_posix())
    print(f"Creato archivio: {final_zip}")
    print(summary_md)
    if stopped_by_user:
        return 0
    return 0 if len(valid) == len(rows) and stats["scatole_nere_presenti"] == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
