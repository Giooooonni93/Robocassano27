"""Seleziona il controller robot più recente pubblicato su GitHub main.

Scarica solo la cartella ClaudeRob_V<number>; il simulatore locale non viene
aggiornato. Non richiede Git o dipendenze esterne.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path, PurePosixPath
from typing import Any

API_ROOT = "https://api.github.com/repos"
RAW_ROOT = "https://raw.githubusercontent.com"
USER_AGENT = "Robocassano27-Simulator-Updater/1.0"
CONTROLLER_RE = re.compile(r"^ClaudeRob_V(?P<version>\d+)$")
CACHE_ENTRY_RE = re.compile(r"^clauderob_v(?P<version>\d+)-(?P<commit>[0-9a-f]{40})(?:-\d+)?$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
REQUIRED_FILES = (
    "RwdFoto.py",
    "ViennaDataConf.py",
    "ViennaClsRobot.py",
    "ViennaClsWebCam.py",
    "ViennaMonitor.py",
)
MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_TOTAL_BYTES = 100 * 1024 * 1024


def _urlopen(url: str, timeout_s: float):
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    return urllib.request.urlopen(request, timeout=timeout_s)


def _get_json(url: str, timeout_s: float) -> dict[str, Any]:
    with _urlopen(url, timeout_s) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Risposta GitHub non valida da {url}")
    return payload


def _git_blob_sha(content: bytes) -> str:
    header = f"blob {len(content)}\0".encode("ascii")
    return hashlib.sha1(header + content).hexdigest()


def _safe_repo_path(path: str, controller_dir: str) -> tuple[str, ...]:
    parsed = PurePosixPath(path)
    if parsed.is_absolute() or not parsed.parts or any(part in {"", ".", ".."} for part in parsed.parts):
        raise ValueError(f"Percorso GitHub non sicuro: {path!r}")
    if parsed.parts[0] != controller_dir:
        raise ValueError(f"File fuori dalla cartella controller: {path!r}")
    if "\\" in path or ":" in path:
        raise ValueError(f"Percorso GitHub non sicuro: {path!r}")
    reserved = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
    for part in parsed.parts:
        if part.rstrip(" .") != part or any(char in '<>"|?*' or ord(char) < 32 for char in part):
            raise ValueError(f"Nome non portabile su Windows: {path!r}")
        if part.split(".", 1)[0].upper() in reserved:
            raise ValueError(f"Nome riservato su Windows: {path!r}")
    return parsed.parts


def _windows_path_key(parts: tuple[str, ...]) -> str:
    return "/".join(part.rstrip(" .").casefold() for part in parts)


def _is_link_or_reparse(path: Path) -> bool:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def _cache_root(root: Path) -> Path:
    return root / ".cache_robot" / "controllers"


def _read_cache_entry(
    entry: Path,
    repository: str | None = None,
    branch: str | None = None,
    published: bool = True,
) -> dict[str, Any] | None:
    manifest_path = entry / ".robocassano-update.json"
    try:
        if _is_link_or_reparse(entry) or _is_link_or_reparse(manifest_path):
            return None
        entry_name = CACHE_ENTRY_RE.fullmatch(entry.name) if published else None
        if published and not entry_name:
            return None
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        version = int(manifest["versione"])
        commit = str(manifest["commit"])
        controller_dir = str(manifest["cartella_controller"])
        source_repo = str(manifest["repository"])
        source_branch = str(manifest["branch"])
        files = manifest["file"]
        if not SHA_RE.fullmatch(commit) or not CONTROLLER_RE.fullmatch(controller_dir):
            return None
        if int(CONTROLLER_RE.fullmatch(controller_dir).group("version")) != version:
            return None
        if repository is not None and source_repo != repository:
            return None
        if branch is not None and source_branch != branch:
            return None
        if published and (int(entry_name.group("version")) != version or entry_name.group("commit") != commit):
            return None
        if not isinstance(files, dict) or not files:
            return None
        controller_path = entry / controller_dir
        if _is_link_or_reparse(controller_path) or not controller_path.is_dir():
            return None
        root_entries = {child.name for child in entry.iterdir()}
        if root_entries != {controller_dir, ".robocassano-update.json"}:
            return None
        seen: set[str] = set()
        seen_windows_paths: set[str] = set()
        for relative_path, expected_sha in files.items():
            parts = _safe_repo_path(relative_path, controller_dir)
            windows_key = _windows_path_key(parts)
            if windows_key in seen_windows_paths:
                return None
            seen_windows_paths.add(windows_key)
            if not isinstance(expected_sha, str) or not SHA_RE.fullmatch(expected_sha):
                return None
            local_file = entry.joinpath(*parts)
            if _is_link_or_reparse(local_file) or not local_file.is_file():
                return None
            try:
                local_file.resolve(strict=True).relative_to(controller_path.resolve(strict=True))
            except (OSError, ValueError):
                return None
            if _git_blob_sha(local_file.read_bytes()) != expected_sha:
                return None
            seen.add(PurePosixPath(*parts[1:]).as_posix())
        if not all(name in seen for name in REQUIRED_FILES):
            return None

        actual_files: set[str] = set()
        for current, directories, filenames in os.walk(controller_path, followlinks=False):
            current_path = Path(current)
            for name in directories:
                if _is_link_or_reparse(current_path / name):
                    return None
            for name in filenames:
                file_path = current_path / name
                if _is_link_or_reparse(file_path):
                    return None
                relative = file_path.relative_to(entry).as_posix()
                if relative not in files:
                    return None
                actual_files.add(relative)
        if actual_files != set(files):
            return None
        return {
            "path": str(entry / controller_dir),
            "versione": f"V{version}",
            "commit": commit,
            "fonte": "cache",
            "messaggio": "Controller valido recuperato dalla cache locale.",
            "repository": source_repo,
            "branch": source_branch,
        }
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
        return None


def _cached_entries(
    root: Path,
    repository: str | None = None,
    branch: str | None = None,
) -> list[tuple[int, dict[str, Any]]]:
    cache = _cache_root(root)
    try:
        if any(_is_link_or_reparse(path) for path in (cache.parent, cache)) or not cache.is_dir():
            return []
        found: list[tuple[int, dict[str, Any]]] = []
        for entry in cache.iterdir():
            if not CACHE_ENTRY_RE.fullmatch(entry.name) or _is_link_or_reparse(entry) or not entry.is_dir():
                continue
            info = _read_cache_entry(entry, repository, branch)
            if info:
                found.append((int(info["versione"][1:]), info))
        return sorted(found, key=lambda item: (item[0], item[1]["commit"]), reverse=True)
    except OSError:
        return []


def _bundled_info(root: Path, controller_name: str, message: str) -> dict[str, Any]:
    config_path = root / "config_rcj2027_random_100_run.json"
    commit = "sconosciuto"
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        commit = str(config.get("repository", {}).get("baseline_commit") or commit)
    except (OSError, ValueError, TypeError):
        pass
    return {
        "path": str(root / controller_name),
        "versione": controller_name.removeprefix("ClaudeRob_"),
        "commit": commit,
        "fonte": "bundle",
        "messaggio": message,
    }


def _cache_remote_controller(
    root: Path,
    repository: str,
    commit: str,
    branch: str,
    controller_dir: str,
    tree_files: list[dict[str, Any]],
    timeout_s: float,
) -> dict[str, Any]:
    owner, repo_name = repository.split("/", 1)
    cache = _cache_root(root)
    if _is_link_or_reparse(cache.parent) or _is_link_or_reparse(cache):
        raise ValueError("Cache controller configurata come collegamento non consentito")
    cache.mkdir(parents=True, exist_ok=True)
    base_name = f"{controller_dir.lower()}-{commit}"

    for _, cached in _cached_entries(root, repository, branch):
        if cached["versione"] == controller_dir.removeprefix("ClaudeRob_") and cached["commit"] == commit:
            return cached

    stage = Path(tempfile.mkdtemp(prefix=".staging-", dir=cache))
    file_hashes: dict[str, str] = {}
    windows_paths: set[str] = set()
    total_bytes = 0
    try:
        for item in tree_files:
            relative_path = str(item.get("path", ""))
            parts = _safe_repo_path(relative_path, controller_dir)
            windows_key = _windows_path_key(parts)
            if windows_key in windows_paths:
                raise ValueError(f"Collisione di percorso su Windows: {relative_path}")
            windows_paths.add(windows_key)
            blob_sha = str(item.get("sha", ""))
            if not SHA_RE.fullmatch(blob_sha):
                raise ValueError(f"SHA blob non valido per {relative_path}")
            raw_path = urllib.parse.quote(relative_path, safe="/")
            url = f"{RAW_ROOT}/{owner}/{repo_name}/{commit}/{raw_path}"
            with _urlopen(url, timeout_s) as response:
                content = response.read(MAX_FILE_BYTES + 1)
            if len(content) > MAX_FILE_BYTES:
                raise ValueError(f"File controller oltre il limite: {relative_path}")
            total_bytes += len(content)
            if total_bytes > MAX_TOTAL_BYTES:
                raise ValueError("Controller remoto oltre il limite complessivo di download")
            if _git_blob_sha(content) != blob_sha:
                raise ValueError(f"Hash Git non corrispondente per {relative_path}")
            target = stage.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            file_hashes[relative_path] = blob_sha

        relative_names = {
            PurePosixPath(path).relative_to(controller_dir).as_posix()
            for path in file_hashes
        }
        if not all(name in relative_names for name in REQUIRED_FILES):
            raise ValueError("Controller remoto incompleto: mancano i file di avvio richiesti")

        manifest = {
            "repository": repository,
            "branch": branch,
            "commit": commit,
            "versione": int(CONTROLLER_RE.fullmatch(controller_dir).group("version")),
            "cartella_controller": controller_dir,
            "file": file_hashes,
        }
        (stage / ".robocassano-update.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        if not _read_cache_entry(stage, repository, branch, published=False):
            raise ValueError("Verifica finale della cache controller non superata")

        destination = cache / base_name
        if destination.exists():
            suffix = 1
            while (cache / f"{base_name}-{suffix}").exists():
                suffix += 1
            destination = cache / f"{base_name}-{suffix}"
        os.replace(stage, destination)
        return {
            "path": str(destination / controller_dir),
            "versione": controller_dir.removeprefix("ClaudeRob_"),
            "commit": commit,
            "fonte": "github",
            "messaggio": f"Controller {controller_dir} scaricato e verificato da GitHub {branch}.",
        }
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def seleziona_controller(
    root: Path,
    repository: str,
    branch: str,
    timeout_s: float,
) -> dict[str, Any]:
    """Aggiorna o seleziona il controller; in caso di errore usa un fallback valido."""
    root = Path(root).resolve()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("repository deve avere formato owner/repo")
    bundled_name = "ClaudeRob_V62"
    config_path = root / "config_rcj2027_random_100_run.json"
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        bundled_name = str(config["repository"]["robot_controller"])
        update_settings = config.get("auto_update", {})
        if update_settings.get("enabled") is False:
            return _bundled_info(root, bundled_name, "Auto-update disabilitato dalla configurazione.")
    except (OSError, ValueError, KeyError, TypeError):
        update_settings = {}

    bundled_match = CONTROLLER_RE.fullmatch(bundled_name)
    if not bundled_match or not (root / bundled_name).is_dir():
        raise FileNotFoundError(f"Controller bundled mancante o non valido: {bundled_name}")
    bundled_version = int(bundled_match.group("version"))
    timeout = max(1.0, min(float(timeout_s), 60.0))
    branch_path = urllib.parse.quote(branch, safe="")
    api_repo = f"{API_ROOT}/{repository}"

    try:
        branch_info = _get_json(f"{api_repo}/branches/{branch_path}", timeout)
        commit = str(branch_info["commit"]["sha"])
        if not SHA_RE.fullmatch(commit):
            raise ValueError("GitHub ha restituito uno SHA commit non valido")
        tree = _get_json(f"{api_repo}/git/trees/{commit}?recursive=1", timeout)
        if tree.get("truncated"):
            raise ValueError("Albero GitHub troncato: aggiornamento annullato")
        entries = tree.get("tree")
        if not isinstance(entries, list):
            raise ValueError("Albero GitHub senza elenco file")

        versions: dict[int, str] = {}
        for item in entries:
            if item.get("type") != "blob":
                continue
            path = str(item.get("path", ""))
            first = path.split("/", 1)[0]
            match = CONTROLLER_RE.fullmatch(first)
            if match:
                versions[int(match.group("version"))] = first
        if not versions:
            raise ValueError("Nessun controller ClaudeRob_V<number> trovato nel repository")

        latest_version = max(versions)
        latest_dir = versions[latest_version]
        if latest_version <= bundled_version:
            return _bundled_info(
                root,
                bundled_name,
                f"Controller locale {bundled_name} già aggiornato; main è al commit {commit[:12]}.",
            )

        cached_version = next(
            (
                info for _, info in _cached_entries(root, repository, branch)
                if info["versione"] == f"V{latest_version}"
            ),
            None,
        )
        if cached_version:
            if cached_version["commit"] == commit:
                cached_version["messaggio"] = f"Controller {latest_dir} già presente nella cache del commit {commit[:12]}."
            else:
                cached_version["messaggio"] = (
                    f"Controller {latest_dir} già installato dal commit {cached_version['commit'][:12]}; "
                    "la versione viene mantenuta finché GitHub non pubblica una versione numerica nuova."
                )
            return cached_version

        files = [
            item for item in entries
            if item.get("type") == "blob" and str(item.get("path", "")).startswith(latest_dir + "/")
        ]
        if not files:
            raise ValueError(f"Nessun file trovato in {latest_dir}")
        return _cache_remote_controller(root, repository, commit, branch, latest_dir, files, timeout)
    except Exception as exc:
        cached = _cached_entries(root, repository, branch)
        if cached and cached[0][0] > bundled_version:
            fallback = cached[0][1]
            fallback["messaggio"] = f"GitHub non disponibile ({exc}); uso la cache {fallback['versione']}."
            return fallback
        return _bundled_info(
            root,
            bundled_name,
            f"Aggiornamento non disponibile ({exc}); uso il controller incluso {bundled_name}.",
        )

