"""Finestra Windows per avviare e seguire un lotto di simulazioni RoboCassano."""
from __future__ import annotations

import json
import os
import queue
import re
import subprocess
import sys
import threading
import tkinter as tk
import webbrowser
import codecs
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk
import statistics
import time

ROOT = Path(__file__).resolve().parent
RUNNER = ROOT / "esegui_lotto.py"
CONFIG = ROOT / "config_rcj2027_random_100_run.json"
DEFAULT_RUNS = 100
DEFAULT_SEED_START = 1000
DEFAULT_TMAX = 480
MAX_RUNS = 10000
TIMING_HISTORY = ROOT / "risultati_lotti" / ".cronologia_tempi.json"

COLORS = {
    "background": "#0b1020",
    "panel": "#121a2b",
    "panel_alt": "#18243a",
    "border": "#25334c",
    "text": "#edf3ff",
    "muted": "#9aabc4",
    "accent": "#62a8ff",
    "green": "#54d6a0",
    "orange": "#f5bd68",
}


def format_duration(seconds: float | None) -> str:
    """Restituisce una durata leggibile, senza fingere precisione al secondo."""
    if seconds is None or seconds < 0:
        return "In calibrazione"
    total = max(0, int(round(seconds)))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"circa {hours} h {minutes:02d} min"
    if minutes:
        return f"circa {minutes} min {secs:02d} s"
    return f"circa {secs} secondi"


def load_timing_samples() -> list[dict[str, object]]:
    """Carica cronologia GUI e riepiloghi dei lotti già eseguiti."""
    samples: list[dict[str, object]] = []
    seen: set[str] = set()
    try:
        saved = json.loads(TIMING_HISTORY.read_text(encoding="utf-8"))
        for sample in saved.get("lotti", []):
            batch_id = str(sample.get("batch_id", ""))
            runs = int(sample.get("runs", 0))
            elapsed = float(sample.get("elapsed_s", 0))
            if batch_id and batch_id not in seen and runs > 0 and elapsed > 0:
                samples.append({"batch_id": batch_id, "runs": runs, "elapsed_s": elapsed})
                seen.add(batch_id)
    except (OSError, ValueError, TypeError, AttributeError):
        pass

    results_root = ROOT / "risultati_lotti"
    try:
        summaries = sorted(
            results_root.glob("*/riepilogo_statistico.json"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )[:30]
    except OSError:
        summaries = []
    for path in reversed(summaries):
        try:
            summary = json.loads(path.read_text(encoding="utf-8"))
            batch_id = str(summary.get("batch_id", path.parent.name))
            runs = int(summary.get("n_run", 0))
            elapsed = float(summary.get("tempo_batch_reale_s", 0))
            if batch_id and batch_id not in seen and runs > 0 and elapsed > 0:
                samples.append({"batch_id": batch_id, "runs": runs, "elapsed_s": elapsed})
                seen.add(batch_id)
        except (OSError, ValueError, TypeError, AttributeError):
            continue
    return samples[-20:]


def read_defaults() -> tuple[str, int, bool]:
    """Legge il controller bundled e il numero di run configurato, se presenti."""
    try:
        data = json.loads(CONFIG.read_text(encoding="utf-8"))
        repository = data.get("repository", {})
        experiment = data.get("experiment", {})
        controller = str(repository.get("robot_controller", "ClaudeRob_V62"))
        runs = int(experiment.get("runs", DEFAULT_RUNS))
        update_enabled = bool(data.get("auto_update", {}).get("enabled", True))
        return controller, max(1, runs), update_enabled
    except (OSError, ValueError, TypeError, AttributeError):
        return "ClaudeRob_V62", DEFAULT_RUNS, True


class SimulationWindow:
    def __init__(self, window: tk.Tk) -> None:
        self.window = window
        self.window.title("Simulazioni RoboCassano")
        self.window.geometry("940x760")
        self.window.minsize(780, 640)
        self.window.configure(bg=COLORS["background"])

        bundled, configured_runs, update_enabled = read_defaults()
        self.run_count = tk.StringVar(value=str(configured_runs or DEFAULT_RUNS))
        self.controller = tk.StringVar(value=f"Nel bundle: {bundled}")
        self.status = tk.StringVar(value="Pronto. Scegli il numero di run e premi Avvia lotto.")
        self.progress_text = tk.StringVar(value="Run: 0 / 0")
        self.progress_value = tk.IntVar(value=0)
        self.current_run_text = tk.StringVar(value="In attesa della prima run")
        self.current_run_value = tk.IntVar(value=0)
        self.estimate_text = tk.StringVar(value="In calibrazione")
        self.elapsed_text = tk.StringVar(value="0 secondi")
        self.remaining_text = tk.StringVar(value="—")
        self.rate_text = tk.StringVar(value="In attesa")
        self.update_note = (
            "Il controller viene verificato su GitHub prima del lotto."
            if update_enabled
            else "Auto-update disattivato: verrà usato il controller nel bundle."
        )
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.process: subprocess.Popen[bytes] | None = None
        self.running = False
        self.batch_paused = False
        self.user_stopped = False
        self.cancelled_run_id: str | None = None
        self.control_file: Path | None = None
        self.last_zip: Path | None = None
        self.run_log_path: Path | None = None
        self.log_offset = 0
        self.log_pending = ""
        self.log_decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        self.timing_samples = load_timing_samples()
        self.progress_done = 0
        self.progress_total = configured_runs
        self.started_at: float | None = None
        self.active_run_id: str | None = None
        self.active_run_started: float | None = None
        self.active_run_completed = False
        self.recent_run_seconds: list[float] = []
        self.paused_at: float | None = None
        self.paused_seconds = 0.0

        self._build_widgets()
        self.run_count.trace_add("write", self._on_run_count_changed)
        self.window.protocol("WM_DELETE_WINDOW", self._close_window)
        self.window.after(100, self._poll_events)

    def _build_widgets(self) -> None:
        style = ttk.Style(self.window)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background=COLORS["background"])
        style.configure("Card.TFrame", background=COLORS["panel"])
        style.configure("CardAlt.TFrame", background=COLORS["panel_alt"])
        style.configure("TLabel", background=COLORS["background"], foreground=COLORS["text"], font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 23, "bold"), foreground=COLORS["text"])
        style.configure("Subtitle.TLabel", foreground=COLORS["muted"], font=("Segoe UI", 10))
        style.configure("CardTitle.TLabel", background=COLORS["panel"], foreground=COLORS["muted"], font=("Segoe UI", 9, "bold"))
        style.configure("Metric.TLabel", background=COLORS["panel"], foreground=COLORS["text"], font=("Segoe UI", 16, "bold"))
        style.configure("Accent.TLabel", background=COLORS["panel"], foreground=COLORS["accent"], font=("Segoe UI", 10, "bold"))
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=(13, 9))
        style.configure("Accent.TButton", background=COLORS["accent"], foreground="#07111f", borderwidth=0)
        style.map("Accent.TButton", background=[("active", "#86bcff"), ("disabled", "#52647d")])
        style.configure("TSpinbox", fieldbackground=COLORS["panel_alt"], background=COLORS["panel_alt"], foreground=COLORS["text"], arrowcolor=COLORS["text"], padding=8)
        style.configure("Horizontal.TProgressbar", troughcolor=COLORS["panel_alt"], background=COLORS["green"], bordercolor=COLORS["panel_alt"], lightcolor=COLORS["green"], darkcolor=COLORS["green"], thickness=12)
        style.configure("Run.Horizontal.TProgressbar", troughcolor=COLORS["panel_alt"], background=COLORS["accent"], bordercolor=COLORS["panel_alt"], lightcolor=COLORS["accent"], darkcolor=COLORS["accent"], thickness=8)

        outer = ttk.Frame(self.window, padding=22)
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(5, weight=1)

        header = ttk.Frame(outer)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 18))
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="RoboCassano", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(header, text="CENTRO SIMULAZIONI  ·  V33", style="Accent.TLabel").grid(row=0, column=1, sticky="e", padx=(8, 0))
        ttk.Label(outer, text="Avvia un lotto, osserva ogni run e raccogli replay, mappe e scatole nere.", style="Subtitle.TLabel").grid(
            row=1, column=0, sticky="w", pady=(0, 16)
        )

        settings = ttk.Frame(outer, style="Card.TFrame", padding=16)
        settings.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        settings.columnconfigure(1, weight=1)
        ttk.Label(settings, text="DIMENSIONE LOTTO", style="CardTitle.TLabel").grid(row=0, column=0, sticky="w", columnspan=2)
        ttk.Label(settings, text="Numero di run", style="TLabel").grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.run_entry = ttk.Spinbox(settings, textvariable=self.run_count, from_=1, to=MAX_RUNS, width=10)
        self.run_entry.grid(row=1, column=1, sticky="w", padx=(12, 0), pady=(8, 0))
        actions = ttk.Frame(settings, style="Card.TFrame")
        actions.grid(row=1, column=2, sticky="e", padx=(16, 0), pady=(8, 0))
        self.start_button = ttk.Button(actions, text="▶  Avvia lotto", style="Accent.TButton", command=self.start_batch)
        self.start_button.pack(side="left")
        self.pause_button = ttk.Button(actions, text="Pausa", command=self.toggle_pause, state="disabled")
        self.pause_button.pack(side="left", padx=(8, 0))
        self.stop_button = ttk.Button(actions, text="Stop", command=self.stop_batch, state="disabled")
        self.stop_button.pack(side="left", padx=(8, 0))
        self.open_button = ttk.Button(actions, text="Apri risultati", command=self.open_results, state="disabled")
        self.open_button.pack(side="left", padx=(8, 0))

        metrics = ttk.Frame(outer)
        metrics.grid(row=3, column=0, sticky="ew", pady=(0, 12))
        for col in range(4):
            metrics.columnconfigure(col, weight=1, uniform="metric")
        self._metric_card(metrics, 0, "DURATA PREVISTA", self.estimate_text)
        self._metric_card(metrics, 1, "TEMPO TRASCORSO", self.elapsed_text)
        self._metric_card(metrics, 2, "TEMPO RIMANENTE", self.remaining_text)
        self._metric_card(metrics, 3, "VELOCITÀ MEDIA", self.rate_text)

        controller_card = ttk.Frame(outer, style="Card.TFrame", padding=14)
        controller_card.grid(row=4, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(controller_card, text="CONTROLLER ROBOT", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(controller_card, textvariable=self.controller, style="Accent.TLabel").pack(anchor="w", pady=(5, 2))
        ttk.Label(controller_card, text=self.update_note, style="Subtitle.TLabel").pack(anchor="w")

        progress_frame = ttk.Frame(outer, style="Card.TFrame", padding=16)
        progress_frame.grid(row=5, column=0, sticky="nsew", pady=(0, 12))
        progress_frame.columnconfigure(0, weight=1)
        progress_frame.rowconfigure(5, weight=1)
        progress_head = ttk.Frame(progress_frame, style="Card.TFrame")
        progress_head.grid(row=0, column=0, sticky="ew")
        progress_head.columnconfigure(0, weight=1)
        ttk.Label(progress_head, text="AVANZAMENTO", style="CardTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(progress_head, textvariable=self.progress_text, style="Accent.TLabel").grid(row=0, column=1, sticky="e")
        self.progress_bar = ttk.Progressbar(progress_frame, mode="determinate", maximum=DEFAULT_RUNS, variable=self.progress_value)
        self.progress_bar.grid(row=1, column=0, sticky="ew", pady=(10, 12))
        ttk.Label(progress_frame, textvariable=self.current_run_text, style="Accent.TLabel").grid(row=2, column=0, sticky="w")
        self.current_run_bar = ttk.Progressbar(
            progress_frame, mode="determinate", maximum=100, variable=self.current_run_value,
            style="Run.Horizontal.TProgressbar",
        )
        self.current_run_bar.grid(row=3, column=0, sticky="ew", pady=(5, 10))
        ttk.Label(progress_frame, textvariable=self.status, style="Subtitle.TLabel").grid(row=4, column=0, sticky="w", pady=(0, 8))

        log_frame = ttk.Frame(progress_frame, style="Card.TFrame")
        log_frame.grid(row=5, column=0, sticky="nsew")
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self.log = tk.Text(
            log_frame, wrap="word", height=10, state="disabled", font=("Consolas", 9),
            bg="#0e1626", fg="#cfdaeb", insertbackground=COLORS["accent"],
            selectbackground="#29466c", relief="flat", padx=12, pady=10,
        )
        scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=scroll.set)
        self.log.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        self._append_log("Pronto · le run possono avere esiti diversi. Timeout e LoP restano nei risultati.")
        self._refresh_estimate()

    @staticmethod
    def _metric_card(parent: ttk.Frame, column: int, title: str, value: tk.StringVar) -> None:
        card = ttk.Frame(parent, style="Card.TFrame", padding=(12, 13))
        card.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 6, 6 if column < 3 else 0))
        ttk.Label(card, text=title, style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(card, textvariable=value, style="Metric.TLabel").pack(anchor="w", pady=(7, 0))

    def _on_run_count_changed(self, *_: object) -> None:
        self._refresh_estimate()

    def _selected_runs(self) -> int | None:
        try:
            value = int(self.run_count.get().strip())
            return value if 1 <= value <= MAX_RUNS else None
        except (ValueError, tk.TclError):
            return None

    def _historical_seconds_per_run(self) -> float | None:
        rates = []
        for sample in self.timing_samples:
            try:
                runs = int(sample["runs"])
                elapsed = float(sample["elapsed_s"])
                if runs > 0 and elapsed > 0:
                    rates.append(elapsed / runs)
            except (KeyError, TypeError, ValueError):
                continue
        return statistics.median(rates[-10:]) if rates else None

    def _current_run_seconds_estimate(self) -> float | None:
        if self.recent_run_seconds:
            return statistics.median(self.recent_run_seconds[-10:])
        return self._historical_seconds_per_run()

    def _elapsed_active(self) -> float:
        if self.started_at is None:
            return 0.0
        now = self.paused_at if self.paused_at is not None else time.monotonic()
        return max(0.0, now - self.started_at - self.paused_seconds)

    def _refresh_current_run(self) -> None:
        if not self.running or self.active_run_started is None or self.active_run_completed:
            return
        typical_seconds = self._current_run_seconds_estimate()
        run_number = min(self.progress_done + 1, self.progress_total)
        label = f"Run {run_number} / {self.progress_total}"
        if self.active_run_id:
            label += f"  ·  {self.active_run_id}"
        if typical_seconds is None:
            if str(self.current_run_bar.cget("mode")) != "indeterminate":
                self.current_run_bar.stop()
                self.current_run_bar.configure(mode="indeterminate")
                self.current_run_bar.start(12)
            self.current_run_text.set(label + "  ·  calibrazione")
            return
        if str(self.current_run_bar.cget("mode")) != "determinate":
            self.current_run_bar.stop()
            self.current_run_bar.configure(mode="determinate")
        elapsed = max(0.0, time.monotonic() - self.active_run_started)
        percent = min(99, int(100 * elapsed / max(0.1, typical_seconds)))
        self.current_run_value.set(percent)
        self.current_run_text.set(label + f"  ·  stima {percent}%")

    def _start_current_run(self, run_id: str) -> None:
        self.active_run_id = run_id
        self.active_run_started = time.monotonic()
        self.active_run_completed = False
        self.current_run_value.set(0)
        self.current_run_bar.stop()
        self.current_run_bar.configure(mode="determinate")
        self._refresh_current_run()

    def _complete_current_run(self, run_id: str, done: int, total: int) -> None:
        if self.active_run_started is not None and not self.active_run_completed:
            measured = max(0.01, time.monotonic() - self.active_run_started)
            self.recent_run_seconds.append(measured)
            self.recent_run_seconds = self.recent_run_seconds[-20:]
        self.active_run_id = run_id or self.active_run_id
        self.active_run_completed = True
        self.current_run_value.set(100)
        self.current_run_text.set(f"Run {done} / {total}  ·  {self.active_run_id or 'completata'}  ·  completata")
        self.current_run_bar.stop()
        self.current_run_bar.configure(mode="determinate")

    def _refresh_estimate(self) -> None:
        runs = self.progress_total if self.running else self._selected_runs()
        if not runs:
            self.estimate_text.set("Inserisci le run")
            return
        elapsed = self._elapsed_active() if self.running else 0.0
        if self.running and self.progress_done > 0:
            seconds_per_run = elapsed / self.progress_done
            projected_total = seconds_per_run * runs
            remaining = max(0.0, projected_total - elapsed)
            self.estimate_text.set(format_duration(projected_total))
            if self.progress_done >= runs:
                self.remaining_text.set("In pausa" if self.batch_paused else "Creazione ZIP…")
                if self.batch_paused:
                    self.pause_button.configure(state="normal")
                    self.stop_button.configure(state="normal")
                    self.status.set("Lotto in pausa prima della preparazione dei risultati.")
                else:
                    self.pause_button.configure(state="disabled")
                    self.stop_button.configure(state="disabled")
                if self.user_stopped:
                    self.status.set("Stop richiesto · preparo l'archivio delle run conservate…")
                elif not self.batch_paused:
                    self.status.set("Run completate · preparazione dell'archivio risultati…")
            else:
                self.remaining_text.set(format_duration(remaining))
            self.rate_text.set(f"{seconds_per_run:.1f} s / run")
        else:
            seconds_per_run = self._historical_seconds_per_run()
            if seconds_per_run is None:
                self.estimate_text.set("In calibrazione")
                self.remaining_text.set("—" if not self.running else "Calibrazione")
                self.rate_text.set("Prime run")
            else:
                self.estimate_text.set(format_duration(seconds_per_run * runs))
                if self.running:
                    self.remaining_text.set(format_duration(seconds_per_run * runs - elapsed))
                    self.rate_text.set(f"{seconds_per_run:.1f} s / run")
                else:
                    self.remaining_text.set("—")
                    self.rate_text.set(f"{seconds_per_run:.1f} s / run")
        if self.running:
            self.elapsed_text.set(format_duration(elapsed))

    def _write_control(self, command: str) -> bool:
        if self.control_file is None:
            return False
        temporary = self.control_file.with_suffix(self.control_file.suffix + ".tmp")
        try:
            temporary.write_text(json.dumps({"comando": command}), encoding="utf-8")
            os.replace(temporary, self.control_file)
            return True
        except OSError as exc:
            self._append_log(f"Comando {command} non scritto: {exc}")
            return False

    def toggle_pause(self) -> None:
        if not self.running or self.user_stopped:
            return
        if self.batch_paused:
            if self._write_control("run"):
                self.batch_paused = False
                self.pause_button.configure(text="Pausa")
                self.status.set("Ripresa del lotto…")
                self._append_log("Ripresa richiesta.")
        elif self._write_control("pause"):
            self.batch_paused = True
            self.pause_button.configure(text="Riprendi")
            self.status.set("Pausa richiesta: la run attiva terminerà prima della pausa.")
            self._append_log("Pausa richiesta; il lotto si fermerà al confine tra due run.")

    def stop_batch(self) -> None:
        if not self.running or self.user_stopped:
            return
        if not self._write_control("stop"):
            messagebox.showerror("Stop non riuscito", "Non riesco a inviare il comando di stop al runner.", parent=self.window)
            return
        self.user_stopped = True
        self.batch_paused = False
        self.pause_button.configure(state="disabled")
        self.stop_button.configure(state="disabled")
        self.status.set("Stop richiesto: interrompo la run attiva e rimuovo i suoi file parziali…")
        self._append_log("Stop richiesto; le run già completate vengono conservate.")

    def start_batch(self) -> None:
        if self.running:
            return
        raw_count = self.run_count.get().strip()
        try:
            runs = int(raw_count)
        except ValueError:
            messagebox.showerror("Numero non valido", "Inserisci un numero intero di run, per esempio 100.", parent=self.window)
            return
        if runs < 1:
            messagebox.showerror("Numero non valido", "Il numero di run deve essere almeno 1.", parent=self.window)
            return
        if runs > MAX_RUNS:
            messagebox.showerror(
                "Numero troppo alto",
                f"Il limite di questa interfaccia è {MAX_RUNS} run per lotto.",
                parent=self.window,
            )
            return
        if not RUNNER.is_file():
            messagebox.showerror("Runner mancante", f"Non trovo il file:\n{RUNNER}", parent=self.window)
            return

        log_dir = ROOT / "risultati_lotti" / "log_gui"
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
            self.control_file = log_dir / f"controllo_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.json"
            if not self._write_control("run"):
                raise OSError("impossibile scrivere il file di controllo")
        except OSError as exc:
            self.control_file = None
            messagebox.showerror("Avvio non riuscito", f"Non riesco a creare il controllo lotto:\n{exc}", parent=self.window)
            return

        self.running = True
        self.batch_paused = False
        self.user_stopped = False
        self.cancelled_run_id = None
        self.paused_at = None
        self.paused_seconds = 0.0
        self.last_zip = None
        self.start_button.configure(state="disabled")
        self.pause_button.configure(state="normal", text="Pausa")
        self.stop_button.configure(state="normal")
        self.open_button.configure(state="disabled")
        self.run_entry.configure(state="disabled")
        self.progress_value.set(0)
        self.log_offset = 0
        self.log_pending = ""
        self.log_decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        self.run_log_path = None
        self.progress_done = 0
        self.progress_total = runs
        self.started_at = time.monotonic()
        self.active_run_id = None
        self.active_run_started = None
        self.active_run_completed = False
        self.recent_run_seconds = []
        self.current_run_value.set(0)
        self.current_run_text.set("In attesa della prima run")
        self.current_run_bar.stop()
        self.current_run_bar.configure(mode="determinate")
        self.progress_bar.configure(maximum=runs)
        self.progress_text.set(f"Run: 0 / {runs}")
        self.controller.set("Controller selezionato: controllo in corso…")
        self.status.set("Controllo versione e avvio del lotto…")
        self.elapsed_text.set("0 secondi")
        self.remaining_text.set("Calibrazione" if self._historical_seconds_per_run() is None else self.estimate_text.get())
        self.rate_text.set("Prime run" if self._historical_seconds_per_run() is None else self.rate_text.get())
        self._refresh_estimate()
        self._append_log(f"Avvio richiesto: {runs} run.")

        thread = threading.Thread(target=self._run_worker, args=(runs,), daemon=True)
        thread.start()

    def _run_worker(self, runs: int) -> None:
        command = [
            sys.executable,
            str(RUNNER),
            "--runs",
            str(runs),
            "--seed-start",
            str(DEFAULT_SEED_START),
            "--tmax",
            str(DEFAULT_TMAX),
            "--workers",
            "1",
            "--output",
            str(ROOT / "risultati_lotti"),
            "--control-file",
            str(self.control_file),
        ]
        try:
            log_dir = ROOT / "risultati_lotti" / "log_gui"
            log_dir.mkdir(parents=True, exist_ok=True)
            log_path = log_dir / f"avvio_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.log"
            environment = os.environ.copy()
            environment["PYTHONUTF8"] = "1"
            environment["PYTHONIOENCODING"] = "utf-8"
            environment["PYTHONUNBUFFERED"] = "1"
            with log_path.open("wb") as log_stream:
                self.events.put(("log_path", str(log_path)))
                self.process = subprocess.Popen(
                    command,
                    cwd=ROOT,
                    stdin=subprocess.DEVNULL,
                    stdout=log_stream,
                    stderr=subprocess.STDOUT,
                    env=environment,
                )
                return_code = self.process.wait()
            self.events.put(("done", return_code))
        except Exception as exc:
            self.events.put(("error", str(exc)))
        finally:
            self.process = None

    def _poll_events(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "log_path":
                    self.run_log_path = Path(str(payload))
                elif kind == "done":
                    self._tail_log(final=True)
                    self._finish_batch(int(payload))
                elif kind == "error":
                    self._append_log(f"Errore di avvio: {payload}")
                    self._tail_log(final=True)
                    self._finish_batch(1)
        except queue.Empty:
            pass
        self._tail_log()
        if self.window.winfo_exists():
            self._refresh_estimate()
            self._refresh_current_run()
            self.window.after(100, self._poll_events)

    def _tail_log(self, final: bool = False) -> None:
        if not self.run_log_path or not self.run_log_path.is_file():
            return
        try:
            with self.run_log_path.open("rb") as log_stream:
                log_stream.seek(self.log_offset)
                chunk = log_stream.read()
                self.log_offset += len(chunk)
        except OSError:
            return
        decoded = self.log_decoder.decode(chunk, final=final)
        combined = self.log_pending + decoded
        lines = combined.split("\n")
        self.log_pending = "" if final else lines.pop()
        if final and self.log_pending:
            lines.append(self.log_pending)
            self.log_pending = ""
        for line in lines:
            self._handle_output(line.rstrip("\r"))

    def _handle_output(self, line: str) -> None:
        if not line:
            return
        match = re.search(r"Controller selezionato:\s*(V\d+)", line)
        if match:
            self.controller.set(line.strip())
            self._append_log(line)
            return
        try:
            progress = json.loads(line)
        except json.JSONDecodeError:
            progress = None
        if isinstance(progress, dict) and progress.get("evento") == "maps_preparing":
            self.status.set("Controllo che tutte le mappe del lotto siano diverse…")
            self._append_log(f"Preparazione di {progress.get('totali', '?')} mappe distinte.")
            return
        if isinstance(progress, dict) and progress.get("evento") == "maps_ready":
            self.status.set(f"Verificate {progress.get('mappe_distinte', '?')} mappe uniche. Avvio del lotto…")
            return
        if isinstance(progress, dict) and progress.get("evento") == "paused":
            self.batch_paused = True
            if self.paused_at is None:
                self.paused_at = time.monotonic()
            self.pause_button.configure(text="Riprendi", state="normal")
            self.status.set("Lotto in pausa tra le run. Premi Riprendi per continuare.")
            self._append_log("Lotto in pausa.")
            return
        if isinstance(progress, dict) and progress.get("evento") == "resumed":
            self.batch_paused = False
            if self.paused_at is not None:
                self.paused_seconds += time.monotonic() - self.paused_at
                self.paused_at = None
            self.pause_button.configure(text="Pausa", state="normal")
            self.status.set("Lotto ripreso.")
            self._append_log("Lotto ripreso.")
            return
        if isinstance(progress, dict) and progress.get("evento") == "batch_stopped":
            self.user_stopped = True
            self.cancelled_run_id = progress.get("id_run_annullata") or None
            completed = int(progress.get("completate", self.progress_done))
            total = max(1, int(progress.get("totali", self.progress_total)))
            self.progress_done = completed
            self.progress_total = total
            self.progress_value.set(min(completed, total))
            self.progress_text.set(f"Run: {completed} / {total}")
            self.current_run_bar.stop()
            if self.cancelled_run_id:
                self.current_run_text.set("Run attiva annullata e rimossa")
                self.active_run_completed = True
            self.pause_button.configure(state="disabled")
            self.stop_button.configure(state="disabled")
            self.status.set("Stop ricevuto · preparo i risultati delle sole run completate…")
            self._append_log("Lotto interrotto su richiesta.")
            for error in progress.get("errori_pulizia", []):
                self._append_log(f"Attenzione: file parziale non rimosso: {error}")
            return
        if isinstance(progress, dict) and progress.get("evento") == "run_started":
            self._start_current_run(str(progress.get("id_run", "")))
            self._append_log(f"Avvio run: {progress.get('id_run', '?')}")
            return
        if isinstance(progress, dict) and "completate" in progress and "totali" in progress:
            done = int(progress["completate"])
            total = max(1, int(progress["totali"]))
            self._complete_current_run(str(progress.get("id_run", "")), done, total)
            self.progress_bar.configure(maximum=total)
            self.progress_value.set(min(done, total))
            self.progress_done = done
            self.progress_total = total
            self.progress_text.set(f"Run: {done} / {total}")
            self.status.set(
                f"Ultima run: {progress.get('id_run', '?')} · "
                f"{progress.get('stato', '?')} · {progress.get('fine', '?')}"
            )
            self._append_log(
                f"{done}/{total} — {progress.get('id_run', '?')} — "
                f"{progress.get('stato', '?')} — {progress.get('fine', '?')}"
            )
            self._refresh_estimate()
            return
        zip_prefix = "Creato archivio:"
        if line.startswith(zip_prefix):
            archive_path = line[len(zip_prefix):].strip()
            if archive_path:
                self.last_zip = Path(archive_path)
                self.open_button.configure(state="normal")
        self._append_log(line)

    def _finish_batch(self, return_code: int) -> None:
        elapsed = self._elapsed_active()
        if self.active_run_started is not None and not self.active_run_completed:
            self.current_run_bar.stop()
            self.active_run_completed = True
            self.current_run_text.set(f"Run interrotta  ·  {self.active_run_id or 'in corso'}")
        if self.progress_done > 0 and elapsed > 0 and not self.user_stopped:
            sample = {
                "batch_id": (
                    self.last_zip.parent.name
                    if self.last_zip
                    else datetime.now().strftime("gui_%Y%m%d_%H%M%S_%f")
                ),
                "runs": self.progress_done,
                "elapsed_s": round(elapsed, 2),
            }
            self.timing_samples.append(sample)
            self.timing_samples = self.timing_samples[-20:]
            try:
                TIMING_HISTORY.parent.mkdir(parents=True, exist_ok=True)
                TIMING_HISTORY.write_text(
                    json.dumps({"lotti": self.timing_samples}, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
            except OSError as exc:
                self._append_log(f"Non ho salvato lo storico dei tempi: {exc}")
        self.running = False
        self.started_at = None
        self.start_button.configure(state="normal")
        self.run_entry.configure(state="normal")
        self.pause_button.configure(state="disabled", text="Pausa")
        self.stop_button.configure(state="disabled")
        self._refresh_estimate()
        if self.user_stopped:
            self.status.set(
                "Lotto fermato; run attiva eliminata."
                if self.cancelled_run_id
                else "Lotto fermato dopo le run concluse."
            )
            self._append_log("Archivio finale creato con le sole run completate.")
        elif return_code == 0:
            self.status.set("Lotto completato.")
            self._append_log("Lotto completato senza errori di esecuzione.")
        else:
            self.status.set(f"Lotto terminato con avvisi o errori (codice {return_code}).")
            self._append_log(f"Processo terminato con codice {return_code}.")
        self.elapsed_text.set(format_duration(elapsed))
        self.remaining_text.set("Interrotto" if self.user_stopped else ("Completato" if return_code == 0 else "Interrotto"))
        if self.progress_done > 0:
            self.rate_text.set(f"{elapsed / self.progress_done:.1f} s / run")
        if self.last_zip and self.last_zip.is_file():
            self.open_button.configure(state="normal")
            self._append_log(f"Archivio risultati: {self.last_zip}")
        if self.control_file:
            try:
                self.control_file.unlink(missing_ok=True)
            except OSError:
                pass

    def open_results(self) -> None:
        if not self.last_zip:
            return
        folder = self.last_zip.parent
        try:
            if os.name == "nt":
                os.startfile(str(folder))  # type: ignore[attr-defined]
            else:
                webbrowser.open(folder.as_uri())
        except OSError as exc:
            messagebox.showerror("Impossibile aprire la cartella", str(exc), parent=self.window)

    def _append_log(self, message: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", message + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _close_window(self) -> None:
        if self.running:
            if self.batch_paused:
                should_resume = messagebox.askyesno(
                    "Lotto in pausa",
                    "Il lotto resta in pausa in background se chiudi questa finestra. Vuoi riprenderlo prima di chiudere?",
                    parent=self.window,
                )
                if not should_resume:
                    return
                if not self._write_control("run"):
                    return
                self.batch_paused = False
                self._append_log("Lotto ripreso prima della chiusura della finestra.")
            should_close = messagebox.askyesno(
                "Lotto in corso",
                "Il lotto continuerà in background se chiudi la finestra. Vuoi chiuderla?",
                parent=self.window,
            )
            if not should_close:
                return
        self.window.destroy()


def main() -> None:
    window = tk.Tk()
    SimulationWindow(window)
    window.mainloop()


if __name__ == "__main__":
    main()

