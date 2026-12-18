#!/usr/bin/env python3
"""IL CONTROLLO AUTOMATICO di una versione nuova (lo fa GitHub a ogni pull request, si può lanciare anche a mano).

Come nelle aziende: le regole della squadra le controlla la macchina, non la memoria delle persone.

  python3 Strumenti_prove_Claude/controlla_versione.py                  (controlla l'ultima ClaudeRob_V<n>)
  python3 Strumenti_prove_Claude/controlla_versione.py ClaudeRob_V48
  python3 Strumenti_prove_Claude/controlla_versione.py --base origin/main   (anche: niente versioni vecchie toccate)

Controlli (le regole di CLAUDE.md e COME_LAVORARE.md):
  1. i file .py si compilano;
  2. VERSIONE in ViennaDataConf.py = nome della cartella;
  3. la versione contiene TUTTI i [FIX n] delle altre versioni nel repository ("ogni versione nuova contiene tutte
     le precedenti": il 12/11 la V47 non aveva il FIX 112 della V46 e nessuno se n'era accorto);
  4. ci sono CHANGELOG.md e LEGGIMI_MODIFICHE.md, con fine riga CRLF, e parlano dell'ultimo FIX;
     (avviso, non errore) il README.md del repository nomina la versione;
  5. con --base: la pull request non modifica le cartelle delle versioni già unite.
Stampa anche l'impronta (la stessa della scatola nera). Esce con 1 se qualcosa non va.
"""
import glob
import hashlib
import os
import re
import subprocess
import sys

RADICE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def numero(cartella):
    """Il numero della versione come tupla, per metterle in ordine: V71 = (71, 0), V72.1 = (72, 1). (-1,) se non è una
    versione. Dal 15/12 le versioni possono avere il punto (V72.1, scelta del prof)."""
    m = re.search(r"ClaudeRob_V(\d+)(?:\.(\d+))?$", cartella.rstrip("/"))
    return (int(m.group(1)), int(m.group(2) or 0)) if m else (-1,)


def nome_numero(n):
    """(72, 1) -> "72.1", (71, 0) -> "71"."""
    return f"{n[0]}.{n[1]}" if len(n) > 1 and n[1] else f"{n[0]}"


def versioni():
    # (18/12) le versioni vecchie sono in archivio/ (senza cambiamenti): contano lo stesso per i FIX
    c = glob.glob(os.path.join(RADICE, "ClaudeRob_V*")) + glob.glob(os.path.join(RADICE, "archivio", "ClaudeRob_V*"))
    c = [p for p in c if os.path.isdir(p) and numero(p) >= (0,)]
    return sorted(c, key=numero)


def cartella_versione(nome):
    """ClaudeRob_V45 -> la cartella in radice oppure in archivio/."""
    nome = os.path.basename(nome.rstrip("/"))
    for base in (RADICE, os.path.join(RADICE, "archivio")):
        if os.path.isdir(os.path.join(base, nome)):
            return os.path.join(base, nome)
    return os.path.join(RADICE, nome)


def git(*args):
    return subprocess.run(["git", *args], cwd=RADICE, capture_output=True, text=True, check=True).stdout


def albero(rev, percorso):
    """Impronta git di una cartella in una revisione (None se non c'è)."""
    try:
        return git("rev-parse", f"{rev}:{percorso}").strip()
    except subprocess.CalledProcessError:
        return None


def fix_di(cartella):
    trovati = set()
    for f in glob.glob(os.path.join(cartella, "*.py")):
        with open(f, encoding="utf-8", errors="replace") as fh:
            trovati.update(int(n) for n in re.findall(r"\[FIX (\d+)\]", fh.read()))
    return trovati


def impronta(cartella):
    """Lo stesso calcolo di ViennaMonitor (FIX 86): nome + contenuto dei .py in ordine."""
    h = hashlib.sha256()
    for f in sorted(glob.glob(os.path.join(cartella, "*.py"))):
        h.update(os.path.basename(f).encode())
        with open(f, "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()[:16]


def main():
    a = sys.argv[1:]
    base = a[a.index("--base") + 1] if "--base" in a else None
    nomi = [x for x in a if x.startswith("ClaudeRob_V") or "/ClaudeRob_V" in x]
    tutte = versioni()
    nuova = cartella_versione(nomi[0]) if nomi else tutte[-1]
    n = numero(nuova)
    nome = os.path.basename(nuova)
    errori, avvisi = [], []
    print(f"== Controllo di {nome}")

    # 1. compilazione
    for f in sorted(glob.glob(os.path.join(nuova, "*.py"))):
        try:
            compile(open(f, encoding="utf-8").read(), f, "exec")      # solo la sintassi, senza scrivere niente
        except (SyntaxError, ValueError, UnicodeDecodeError) as e:
            errori.append(f"{os.path.basename(f)} non si compila: {str(e)[:200]}")

    # 2. VERSIONE
    try:
        conf = open(os.path.join(nuova, "ViennaDataConf.py"), encoding="utf-8").read()
        m = re.search(r'^VERSIONE\s*=\s*"ClaudeRob V(\d+(?:\.\d+)?)"', conf, re.M)
        if not m:
            errori.append("in ViennaDataConf.py manca VERSIONE = \"ClaudeRob V<n>\"")
        elif m.group(1) != nome_numero(n):
            errori.append(f"VERSIONE dice V{m.group(1)} ma la cartella è {nome}")
    except FileNotFoundError:
        errori.append("manca ViennaDataConf.py")

    # 3. tutti i FIX delle altre versioni
    miei = fix_di(nuova)
    for altra in tutte:
        if altra == nuova or numero(altra) > n:
            continue
        mancano = sorted(fix_di(altra) - miei)
        if mancano:
            errori.append(f"mancano i FIX {mancano} che ci sono in {os.path.basename(altra)}: "
                          f"la versione nuova deve partire da TUTTE quelle già unite")
    ultimo = max(miei) if miei else None

    # 4. CHANGELOG e LEGGIMI_MODIFICHE
    for doc in ("CHANGELOG.md", "LEGGIMI_MODIFICHE.md"):
        p = os.path.join(nuova, doc)
        if not os.path.exists(p):
            errori.append(f"manca {doc}")
            continue
        dati = open(p, "rb").read()
        lf_soli = dati.count(b"\n") - dati.count(b"\r\n")
        if lf_soli:
            errori.append(f"{doc}: {lf_soli} righe senza CRLF (Windows): vanno salvate con fine riga CRLF")
        if ultimo is not None and f"{ultimo}".encode() not in dati:
            avvisi.append(f"{doc} non nomina il FIX {ultimo}")

    # 4bis. il README della pagina del repository (dal 02/12: era fermo alla V45 dal 12/11 e nessuno se n'era accorto).
    # Solo un avviso: il README non deve bloccare una versione del robot.
    readme = os.path.join(RADICE, "README.md")
    if os.path.exists(readme):
        testo = open(readme, encoding="utf-8").read()
        nn = nome_numero(n)
        if f"ClaudeRob V{nn}" not in testo and f"ClaudeRob_V{nn}" not in testo:
            avvisi.append(f"README.md non nomina la ClaudeRob V{nn}: aggiorna intestazione, \"Sul campo\" e \"Cosa c'è qui\"")

    # 5. versioni vecchie non toccate
    if base:
        try:
            out = git("diff", "--name-only", "--no-renames", f"{base}...HEAD").splitlines()
            mb = git("merge-base", base, "HEAD").strip()
            esistenti = set(git("ls-tree", "-d", "--name-only", mb).split())
            in_archivio = {os.path.basename(x) for x in git("ls-tree", "-d", "--name-only", mb, "archivio/").split()}
            # (18/12) spostare una versione in archivio/ SENZA cambiarla va bene: stessa impronta git della cartella
            spostata = lambda v: (albero(mb, v) is not None and albero(mb, v) == albero("HEAD", f"archivio/{v}")
                                  and albero("HEAD", v) is None)
            toccate, spostate = set(), set()
            for f in out:
                parti = f.split("/")
                if "__pycache__" in f:
                    continue
                if parti[0].startswith("ClaudeRob_V") and parti[0] in esistenti and numero(parti[0]) >= (0,):
                    v = parti[0]
                elif parti[0] == "archivio" and len(parti) > 2 and parti[1].startswith("ClaudeRob_V") and numero(parti[1]) >= (0,):
                    v = parti[1]
                    if v in in_archivio:
                        toccate.add(f"archivio/{v}")
                        continue
                    if v not in esistenti:
                        avvisi.append(f"archivio/{v} è nuova: le versioni nuove vanno nella radice")
                        continue
                else:
                    continue
                (spostate if spostata(v) else toccate).add(v)
            toccate = sorted(toccate)
            if spostate:
                print(f"   spostate in archivio/ senza cambiamenti: {len(spostate)} versioni "
                      f"({min(spostate, key=numero)} ... {max(spostate, key=numero)})")
            if toccate:
                errori.append(f"la pull request modifica versioni già unite: {toccate} "
                              f"(si copia l'ultima in una cartella nuova e si lavora lì)")
        except Exception as e:
            avvisi.append(f"controllo delle versioni vecchie non riuscito: {e}")

    print(f"   impronta: {impronta(nuova)}   ultimo FIX: {ultimo}   FIX trovati: {len(miei)}")
    for x in avvisi:
        print("   AVVISO:", x)
    for x in errori:
        print("   ERRORE:", x)
    print("== RISULTATO:", "OK" if not errori else f"{len(errori)} ERRORI")
    riga = (f"| {nome} | `{impronta(nuova)}` | FIX {ultimo} | " +
            ("✅ OK" if not errori else "❌ " + "<br>".join(errori)) + " |")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("### Controllo della versione\n\n| Versione | Impronta | Ultimo | Esito |\n|---|---|---|---|\n"
                    + riga + "\n\n" + "".join(f"- avviso: {x}\n" for x in avvisi))
    sys.exit(1 if errori else 0)


if __name__ == "__main__":
    main()
