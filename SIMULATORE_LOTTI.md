# Simulatore di lotti RoboCassano V33

Questo pacchetto avvia l'attuale simulatore sperimentale V33 contro una versione locale o aggiornata del controller. L'aggiornamento automatico riguarda esclusivamente le cartelle `ClaudeRob_V<number>`: il simulatore resta fissato al codice V33 incluso nel branch.

## Avvio

Su Windows, doppio clic su `AVVIA_SIMULAZIONI.bat`. Al primo avvio crea un ambiente Python locale e installa `requirements.txt`; serve Python 3.9 o superiore con Tk/Tcl. In alternativa:

```powershell
python avvia_simulazioni.py
```

La finestra consente di scegliere il numero di prove e mostra controller selezionato, stima, progresso totale e della run corrente. Pausa termina la run corrente e sospende il lotto; Stop interrompe e rimuove gli artefatti incompleti della run attiva.

## Struttura tecnica

`ClaudeRob_Simulatore_V33` contiene soltanto i file V33 aggiunti o modificati. Riutilizza i moduli non modificati di `ClaudeRob_Simulatore_V32` già presenti nel repository, evitando una seconda copia completa del simulatore. Il runner configura il percorso Python affinché il layer V33 venga caricato prima dei moduli V32 condivisi.

Prima del lotto, `aggiorna_controller.py` controlla il branch configurato, seleziona la cartella controller numericamente più recente e la verifica con gli hash Git. Se GitHub non è raggiungibile, usa la cache verificata o il controller incluso. Non scarica né sostituisce i simulatori.

## Mappe, riproducibilità e risultati

Ogni run ha seed per fisica, realismo e mappa. Il generatore crea mappe riproducibili e rifiuta geometrie duplicate nello stesso lotto. Gli identificativi e i nomi dei file includono versione controller, numero progressivo e seed.

Al termine viene creato un archivio `risultati_VNN.zip` con replay, scatole nere JSONL, PNG e JSON delle mappe, esiti per run, riepilogo statistico e manifest SHA-256. Le run non completate non vengono conteggiate come successi.

## Limiti

La geometria del generatore è configurata sul profilo internazionale RoboCupJunior Rescue Line 2027. Le eccezioni della competizione regionale vanno confermate con gli organizzatori. Il punteggio continua a usare la logica presente nel simulatore V32/2026 e non rappresenta una validazione ufficiale 2027. Questo pacchetto non esegue un modello linguistico locale: simula il controller Python indicato e salva gli artefatti per analisi successive.
