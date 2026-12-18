#!/bin/bash
# Aggiorna la cartella 02_Robotica del Mac con l'ultima versione su GitHub (ramo main).
# Doppio clic su questo file.
#
# Come funziona (dal 9/11): 02_Robotica sta in iCloud e iCloud la sincronizza tra i Mac. git dentro iCloud si
# rovina (file spostati nel cloud, due Mac che scrivono insieme), quindi la copia di GitHub sta FUORI da iCloud,
# nella cartella nascosta ~/.robocassano27_git (una per ogni Mac). Lo script:
#   1. aggiorna quella copia da GitHub;
#   2. (dal 18/12) le versioni che su GitHub sono in archivio/ le SPOSTA anche sul Mac in 02_Robotica/archivio/
#      (spostare, non cancellare: altrimenti avresti due copie di ogni versione vecchia);
#   3. copia in 02_Robotica i file nuovi o cambiati. Non cancella niente.
# I file che Shuri scrive sul Mac (rapporti, schede, storico, analisi) non vengono mai sovrascritti: si copiano
# solo se mancano. iCloud poi porta tutto anche sull'altro Mac: basta lanciarlo su uno dei due.
DEST="$(cd "$(dirname "$0")" && pwd)"
COPIA="$HOME/.robocassano27_git"
URL="${ROBOCASSANO_URL:-https://github.com/Giooooonni93/Robocassano27.git}"

# tutto dentro { }: bash legge lo script intero prima di cominciare, così può aggiornare anche sé stesso
{

echo "=== Aggiorno 02_Robotica da GitHub ==="
if [ -d "$DEST/.git" ]; then
    echo
    echo "ATTENZIONE: in questa cartella c'è ancora la cartella nascosta .git (git dentro iCloud)."
    echo "Prima va spostata fuori da iCloud: vedi le istruzioni che ti ha dato Claude. Non ho cambiato niente."
    read -r -p "Premi Invio per chiudere" _
    exit 1
fi
if [ ! -d "$COPIA/.git" ]; then
    echo "Prima volta su questo Mac: scarico la copia di GitHub in $COPIA ..."
    git clone --quiet "$URL" "$COPIA" || { echo "NON RIESCO A SCARICARE DA GITHUB (rete?). Non ho cambiato niente."; read -r -p "Premi Invio per chiudere" _; exit 1; }
fi
if ! git -C "$COPIA" fetch --quiet origin main; then
    echo
    echo "NON RIESCO A COLLEGARMI A GITHUB (rete?). Non ho cambiato niente."
    read -r -p "Premi Invio per chiudere" _
    exit 1
fi
# la copia nascosta è solo uno specchio di GitHub: nessuno ci lavora, quindi si allinea sempre a main.
# (26/11) -f: se nella copia ci sono file "estranei" con lo stesso nome di file nuovi di GitHub (successo con la
# ClaudeRob_V60), git si rifiutava e lo script diceva "Già aggiornata". Ora li sostituisce con quelli di GitHub
# (la copia nascosta non è la cartella di lavoro: 02_Robotica non si tocca) e, se qualcosa va storto, lo dice.
if ! { git -C "$COPIA" checkout --quiet -f -B main origin/main && git -C "$COPIA" reset --quiet --hard origin/main; }; then
    echo
    echo "NON RIESCO AD ALLINEARE LA COPIA DI GITHUB ($COPIA). Non ho copiato niente in 02_Robotica."
    echo "Manda a Claude le righe qui sopra."
    read -r -p "Premi Invio per chiudere" _
    exit 1
fi

python3 - "$COPIA" "$DEST" <<'EOF'
import os, sys, shutil, subprocess, filecmp
copia, dest = sys.argv[1], sys.argv[2]
# file scritti da Shuri sul Mac: si copiano da GitHub solo se mancano, mai sopra la versione del Mac
def di_shuri(f):
    return (f.startswith("Laboratorio Shuri/SHURI_") or f in ("Laboratorio Shuri/storico.csv", "Laboratorio Shuri/ultimo_stato.json")
            or f.startswith("ScatoleNere/analisi/") or f.startswith("ScatoleNere/schede/")
            or f in ("ScatoleNere/SHURI_scheda_reale.md", "ScatoleNere/storico_reale.csv"))
# (18/12) versioni vecchie spostate in archivio/ su GitHub: sul Mac si spostano le cartelle che ci sono già
# (con dentro anche i file che su GitHub non ci sono, es. i replay). Le cartelle V25-V38 e gli zip restano dove sono.
spostate, doppie = [], []
arch_git = os.path.join(copia, "archivio")
if os.path.isdir(arch_git):
    for nome in sorted(os.listdir(arch_git)):
        if not nome.startswith("ClaudeRob_") or not os.path.isdir(os.path.join(arch_git, nome)):
            continue
        vecchia, nuova = os.path.join(dest, nome), os.path.join(dest, "archivio", nome)
        if os.path.isdir(vecchia):
            if os.path.exists(nuova):
                doppie.append(nome)       # c'è già in archivio/: non tocco niente, lo dico
                continue
            os.makedirs(os.path.join(dest, "archivio"), exist_ok=True)
            shutil.move(vecchia, nuova)
            spostate.append(nome)
file = subprocess.run(["git", "-C", copia, "ls-files", "-z"], capture_output=True, check=True).stdout.decode().split("\0")
nuovi, cambiati, tenuti = [], [], []
for f in filter(None, file):
    a, b = os.path.join(copia, f), os.path.join(dest, f)
    if os.path.exists(b):
        if filecmp.cmp(a, b, shallow=False):
            continue
        if di_shuri(f):
            tenuti.append(f)
            continue
        cambiati.append(f)
    else:
        nuovi.append(f)
    os.makedirs(os.path.dirname(b) or dest, exist_ok=True)
    shutil.copy2(a, b)
ultimo = subprocess.run(["git", "-C", copia, "log", "--oneline", "-1"], capture_output=True, text=True).stdout.strip()
print()
if spostate:
    print(f"Spostate in 02_Robotica/archivio/: {len(spostate)} versioni vecchie ({spostate[0]} ... {spostate[-1]}).")
if doppie:
    print(f"ATTENZIONE: {len(doppie)} cartelle sono sia in 02_Robotica che in archivio/ ({', '.join(doppie[:5])}...):")
    print("    non ho toccato niente; quella fuori da archivio/ si può spostare a mano nel Cestino dopo un controllo.")
if not nuovi and not cambiati:
    print("Già aggiornata: niente di nuovo su GitHub.")
else:
    print(f"FATTO: {len(nuovi)} file nuovi, {len(cambiati)} aggiornati.")
    for f in (nuovi + cambiati)[:25]:
        print("   ", f)
    if len(nuovi) + len(cambiati) > 25:
        print("    ...")
if tenuti:
    print(f"Lasciati come sono sul Mac (scritti da Shuri): {len(tenuti)} file.")
print("Ultima modifica su GitHub:", ultimo)
EOF
echo
read -r -p "Premi Invio per chiudere" _
exit 0
}
