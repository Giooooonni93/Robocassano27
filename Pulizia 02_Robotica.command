#!/bin/bash
# Pulizia di 02_Robotica (19/12): toglie i file pesanti che si rifanno da soli. Doppio clic su questo file.
#
# Cosa toglie:
#   1. ClaudeRob_Simulatore_V*/scatole_simulate/run_*   le scatole nere delle gare SIMULATE (si rifanno col simulatore)
#   2. Laboratorio Shuri/Prove/*                        le batterie di Shuri, tranne le ultime TIENI (i risultati restano
#                                                       in storico.csv, nei rapporti e in Confronti/)
#   3. Strumenti_prove_Claude/copie_di_prova/            copie temporanee delle prove di Claude
# Non tocca: le scatole nere VERE (ScatoleNere/), il codice, gli strumenti, i file di Shuri, YOLO.
#
# Non cancella niente: prima mostra l'elenco e chiede conferma; poi mette tutto in UNA cartella nel Cestino
# ("Pulizia 02_Robotica <data>"), da cui si può ancora riprendere. Lo spazio torna quando svuoti il Cestino.
TIENI=2   # quante batterie di Shuri tenere (le più recenti)

# --- la cartella 02_Robotica: quella dello script, oppure quella solita ---
QUI="$(cd "$(dirname "$0")" && pwd)"
if [ -d "$QUI/Laboratorio Shuri" ] && [ -d "$QUI/ScatoleNere" ]; then
    DEST="$QUI"
elif [ -d "$HOME/Documents/Claude/02_Robotica/Laboratorio Shuri" ]; then
    DEST="$HOME/Documents/Claude/02_Robotica"
else
    echo "Non trovo la cartella 02_Robotica. Metti questo file dentro 02_Robotica e riprova."
    read -r -p "Premi Invio per chiudere" _
    exit 1
fi
cd "$DEST" || exit 1
echo "=== Pulizia di $DEST ==="
echo

# --- Shuri al lavoro? allora non si tocca niente ---
if [ -f "Laboratorio Shuri/in_corso.json" ] || pgrep -f "batteria.py" >/dev/null 2>&1; then
    echo "Shuri sta facendo una batteria (c'è 'Laboratorio Shuri/in_corso.json' o batteria.py è acceso)."
    echo "Riprova quando ha finito. Non ho toccato niente."
    read -r -p "Premi Invio per chiudere" _
    exit 1
fi

# --- elenco di quello che si toglie ---
ELENCO="$(mktemp)"
for d in ClaudeRob_Simulatore_V*/scatole_simulate archivio/ClaudeRob_Simulatore_V*/scatole_simulate; do
    [ -d "$d" ] || continue
    for f in "$d"/run_*; do [ -e "$f" ] && echo "$f" >> "$ELENCO"; done
done
if [ -d "Laboratorio Shuri/Prove" ]; then
    # le batterie hanno il nome che comincia con la data: le ultime TIENI restano, tutto il resto va
    TENUTE="$(ls -1 "Laboratorio Shuri/Prove" | grep '^20' | sort | tail -n "$TIENI")"
    ls -1 "Laboratorio Shuri/Prove" | while IFS= read -r n; do
        [ -d "Laboratorio Shuri/Prove/$n" ] || continue
        echo "$TENUTE" | grep -qxF "$n" && continue
        echo "Laboratorio Shuri/Prove/$n" >> "$ELENCO"
    done
fi
[ -d "Strumenti_prove_Claude/copie_di_prova" ] && echo "Strumenti_prove_Claude/copie_di_prova" >> "$ELENCO"

if [ ! -s "$ELENCO" ]; then
    echo "Niente da togliere: è già pulita."
    rm -f "$ELENCO"
    read -r -p "Premi Invio per chiudere" _
    exit 0
fi

kb() { du -sk "$1" 2>/dev/null | cut -f1; }
TOT=0; N_SIM=0; KB_SIM=0
while IFS= read -r f; do
    k=$(kb "$f"); k=${k:-0}; TOT=$((TOT + k))
    case "$f" in
        *scatole_simulate/*) N_SIM=$((N_SIM + 1)); KB_SIM=$((KB_SIM + k)) ;;
        *) printf "  %6d MB  %s\n" $((k / 1024)) "$f" ;;
    esac
done < "$ELENCO"
[ "$N_SIM" -gt 0 ] && printf "  %6d MB  scatole nere SIMULATE (%d file in scatole_simulate/)\n" $((KB_SIM / 1024)) "$N_SIM"
echo
echo "Restano le batterie di Shuri più recenti:"
echo "$TENUTE" | sed 's/^/    /'
echo
printf "In tutto: %d MB\n\n" $((TOT / 1024))
read -r -p "Scrivi SI (maiuscolo) per metterli nel Cestino, o premi solo Invio per uscire: " R
if [ "$R" != "SI" ]; then
    echo "Non ho toccato niente."
    rm -f "$ELENCO"
    read -r -p "Premi Invio per chiudere" _
    exit 0
fi

# --- tutto in una cartella sola (spostare è immediato), poi la cartella nel Cestino ---
RACCOLTA="Pulizia 02_Robotica $(date +%Y-%m-%d_%H%M)"
mkdir -p "$RACCOLTA"
while IFS= read -r f; do
    mkdir -p "$RACCOLTA/$(dirname "$f")"
    mv "$f" "$RACCOLTA/$f"
done < "$ELENCO"
rm -f "$ELENCO"
if osascript -e 'on run argv' -e 'tell application "Finder" to delete (POSIX file (item 1 of argv) as alias)' \
        -e 'end run' "$DEST/$RACCOLTA" >/dev/null 2>&1; then
    echo
    echo "FATTO: nel Cestino c'è la cartella \"$RACCOLTA\"."
    echo "Per recuperare lo spazio svuota il Cestino (se ti serve qualcosa, prima riprendilo da lì)."
elif mv "$DEST/$RACCOLTA" "$HOME/.Trash/" 2>/dev/null; then
    echo
    echo "FATTO: nel Cestino c'è la cartella \"$RACCOLTA\". Svuota il Cestino per recuperare lo spazio."
else
    echo
    echo "Ho messo tutto nella cartella \"$RACCOLTA\" dentro 02_Robotica, ma non riesco a spostarla nel Cestino."
    echo "Trascinala tu nel Cestino dal Finder."
fi
echo
read -r -p "Premi Invio per chiudere" _
exit 0
