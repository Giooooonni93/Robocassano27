# Archivio delle versioni vecchie

Dal 18/12/2026 qui ci sono le versioni del robot già consegnate **ClaudeRob_V39 … ClaudeRob_V71** e il simulatore
**ClaudeRob_Simulatore_V31**. Sono state **spostate senza cambiare niente** (stessa impronta del codice): nella radice
del repository restano solo le ultime (`ClaudeRob_V72`, `ClaudeRob_V72.1`, `ClaudeRob_V72.2`) e il simulatore V32,
così la pagina principale è più pulita.

- Le regole non cambiano: **queste cartelle non si modificano mai**. Il controllo automatico delle pull request
  (`Strumenti_prove_Claude/controlla_versione.py`) accetta solo lo spostamento qui dentro senza cambiamenti; ogni altra
  modifica è un errore.
- I FIX delle versioni qui dentro contano lo stesso: ogni versione nuova deve contenerli tutti.
- Per provarne una nel simulatore: `python3 gira.py ../archivio/ClaudeRob_V45 prova scuola 480 seme=1`
  (da `Strumenti_prove_Claude/`), oppure `python3 batteria.py ../archivio/ClaudeRob_V45 --forza` (da `Laboratorio Shuri/`).
  `confronta_simulatore.py` e gli strumenti di Shuri le trovano anche solo col nome (`ClaudeRob_V45`).
- Sul Mac, `Aggiorna da GitHub.command` sposta le stesse cartelle in `02_Robotica/archivio/` (spostare, mai cancellare).
  Le versioni V25-V38 e gli zip restano dove sono. `_archivio/` (col trattino basso) è un'altra cartella del prof.
- La storia di tutte le versioni è nel `CHANGELOG.md` dell'ultima versione.
