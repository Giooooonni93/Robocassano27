# RoboCassano · V71 e V72 sulle stesse 100 mappe

13 dicembre 2026 · Simulatore locale V33 · 200 prove valide · 480 s simulati per gara

La **V72 sperimentale conclude 81 gare su 100**, contro le 55 della V71. Mantiene tutti i 55 arrivi precedenti e ne aggiunge 26. In 78 gare arriva con tutte e tre le vittime salvate correttamente, contro 52. Il guadagno si concentra sul percorso contorto, dove la V72 porta a termine 24 gare in più.

[Tutte le 200 run commentate](Tutte_le_run.md) · [Confronto CSV](confronto.csv) · [Statistiche](statistiche.json) · [Codice V72](../../ClaudeRob_V72/)

## Cosa ha mostrato la prima serie

Sulla V71 il robot ha completato 45 delle 48 gare sul tracciato rcj2026 e 10 delle 52 sul contorto. Sul contorto l'ingresso mediano in arena avviene dopo 254,6 s e il tratto dalla porta all'arrivo richiede circa 50,4 s nelle gare concluse. Su rcj2026 i tempi corrispondenti sono 182,1 e 30,2 s.

Delle 45 prove scadute, 32 sono terminate dopo la porta senza rientri, una dopo un rientro e 12 senza aver mai superato la porta corretta. In sei di queste ultime 12 prove il robot aveva già salvato le tre vittime. Delle 16 ripartenze per mancato avanzamento (LoP), 14 sono avvenute prima dell'arena, di cui nove nei primi 100 secondi. Tra primo ingresso e prima uscita si contano 289 dei 292 urti registrati.

## Modifiche al controller

- **FIX 180 · Curva stretta.** Nel seme 2014, tra 30 e 44 s, le spinte a sinistra si ripetono e il robot avanza di meno di un centimetro. La V72 riconosce le spinte persistenti con poca rotazione, corregge la rotta di 12° e avanza brevemente solo se la rotazione riesce, il laser è libero e lo switch è acceso. Il recupero deriva dalla V64 sperimentale locale.
- **FIX 181 · Deposito.** In prossimità del triangolo la V72 usa il laser anche nell'ultimo tratto, evita la spinta a tempo di 1,3 s e lascia un centimetro in più per fermarsi.
- **FIX 182 · Ricerca della porta.** Dopo la nera, se le due argento sono già conteggiate e la pinza è vuota, il robot arretra per 1,1 s e cerca la porta. Può interrompere la scansione dopo due immagini concordi. Restano il controllo della striscia sul pavimento e la ricerca lungo i muri. La conferma rapida è intervenuta in 74 gare.
- **FIX 183 · Seconda vittima argento.** Il tempo disponibile per cercarla riparte dal rilascio della prima. In V71 una parte di quel tempo serviva al trasporto fino al triangolo. Le consegne premature della nera scendono da quattro a due.

I quattro interventi sono stati valutati insieme. I dati misurano il loro effetto complessivo. Gli interruttori in `ViennaDataConf.py` permettono di provarli separatamente.

## Confronto

| Misura | V71 | V72 | Variazione |
|---|---:|---:|---:|
| Arrivi su 100 | 55 | 81 | +26 |
| Arrivi con tre salvataggi validi | 52 | 78 | +26 |
| Gare con tre salvataggi validi | 88 | 96 | +8 |
| Vittime valide su 300 | 284 | 295 | +11 |
| Gare con almeno un'uscita corretta | 88 | 99 | +11 |
| Tempo scaduto | 45 | 19 | −26 |
| Ripartenze per mancato avanzamento | 16 | 1 | −15 |
| Urti | 292 | 195 | −97 (−33,2%) |
| Punteggio medio V32/2026 | 1.520,17 | 1.667,27 | +147,10 (+9,7%) |
| Durata mediana, comprese le scadenze | 472,42 s | 455,17 s | −17,26 s |

| Tracciato | Mappe | Arrivi V71 | Arrivi V72 | Punti medi V71 | Punti medi V72 |
|---|---:|---:|---:|---:|---:|
| Contorto | 52 | 10 (19,2%) | 34 (65,4%) | 1.616,28 | 1.880,43 |
| rcj2026 | 48 | 45 (93,8%) | 47 (97,9%) | 1.416,07 | 1.436,36 |

Sulle 55 gare concluse da entrambe le versioni, la V72 è più veloce in 42 e più lenta in 13. Il guadagno mediano per coppia è **12,93 s**. Nelle 82 coppie con terzo salvataggio valido seguito dall'uscita in entrambe le versioni, il risparmio mediano per coppia fra questi due eventi è di **14,6 s**.

Il punteggio aumenta su 42 semi, resta uguale su 55 e diminuisce su tre, con differenza mediana di zero punti. Le perdite sono di 68,6 punti sul seme 2028, 27,4 sul 2056 e 54,9 sul 2069. Gli urti calano su 59 mappe e aumentano su 12, restando invariati su 29. I nuovi tentativi segnalati dal messaggio di arresto sullo stipite salgono da 12 a 15.

## Cosa resta da migliorare

La priorità sul contorto è uscire dall'arena con almeno 50 secondi disponibili. In 17 delle 18 gare non concluse su questo tracciato, il robot supera la porta ma gli restano da 9,9 a 48,9 s. Nel seme 2030, invece, salva la terza vittima a 415,9 s, rileva un blocco a 443,28 s e scade durante la ricerca lungo i muri. Sul percorso rcj2026 fallisce solo il seme 2096, dove a 172,83 s si verifica l'unica LoP della V72.

Il secondo problema è la verifica del deposito. Sul seme 2091 il robot conta una pallina argento che cade fuori dal triangolo. La pinza vuota conferma il rilascio, ma non garantisce che la pallina sia nel triangolo. Il robot porta la nera troppo presto, conclude la gara e ottiene un solo salvataggio valido. Prima di usare la V72 in gara vanno verificati sul campo questo caso, la distanza di accostamento e la conferma della porta con la camera reale.

## Cinque coppie di replay

> Nel repository della squadra i cinque replay compressi (2,8 MB) non ci sono: si rifanno con il banco, comando in fondo a questa pagina (`confronta_lotti.py ... --replay`). Sono nel fork di Gioele, ramo `codex/v72-rapporto-200-run`.

Seleziona un seme nella tabella, scarica il file compresso e decomprimilo. Apri il file HTML in un browser e seleziona la V71 o la V72 per rivedere la stessa mappa. I tempi del replay partono da un istante diverso rispetto al monitor di bordo. Le copie pubbliche omettono il percorso locale del computer.

| Seme | Cosa osservare |
|---|---|
| [2005](replay/seme-2005.html.gz) | La V72 esce a 414,82 s anziché a 457,70 s e arriva a 465,50 s. Gli urti scendono da quattro a uno. |
| [2014](replay/seme-2014.html.gz) | Ingresso a 261,77 s anziché a 350,82 s. Evita la LoP ma non arriva entro il limite. |
| [2028](replay/seme-2028.html.gz) | Entrambe salvano tre vittime. L'uscita passa da 461,63 a 470,11 s e la V72 perde 68,6 punti. |
| [2039](replay/seme-2039.html.gz) | Da tre ripartenze e nessuna vittima valida a zero ripartenze e tre vittime. Il traguardo resta fuori tempo. |
| [2091](replay/seme-2091.html.gz) | Arrivo con una sola vittima valida. Il primo rilascio è fuori bersaglio a 294,81 s. |

## Metodo e riproducibilità

- Base verificata su [main, commit 518a5c0](https://github.com/Giooooonni93/Robocassano27/commit/518a5c0a6e79aad14d214fd41ac63495c2ff2f51). Impronte riportate nelle scatole nere `60435c706f232b0c` per V71 e `6384d236472cf2eb` per V72. La V72 è sperimentale e separata dalla V71. Le impronte sono quelle delle copie Windows usate per i lotti e dipendono anche dai fine riga.
- Scenario `rcj2027_random`, semi 2000–2099, cinque processi. Verificati per coppia i semi di fisica, realismo e mappa, le geometrie, i PNG e la configurazione del mondo. Verificati i 408 file nel manifesto di ciascun lotto, gli archivi interni e le 200 intestazioni delle scatole nere. Nessuna prova esclusa.
- Le 100 geometrie derivano da due tracciati sintetici. Il simulatore sostituisce le reti YOLO con rilevamenti simulati. Il punteggio usa il motore V32/2026. La V72 è stata progettata dopo aver osservato la prima serie e verificata sulle medesime mappe. Il confronto descrive questi scenari. Servono nuovi semi e prove fisiche per valutare la generalizzazione.
- Per gli arrivi, intervalli descrittivi di Wilson al 95% del 45,2–64,4% per V71 e del 72,2–87,5% per V72. Il file [statistiche.json](statistiche.json) include anche il test esatto di McNemar sulle coppie. Non è una validazione indipendente del controller.

### File del confronto

Il [CSV appaiato](confronto.csv) riporta i risultati per seme e gli istanti di ingresso, terzo salvataggio e uscita. Le colonne prima e dopo corrispondono rispettivamente alla V71 e alla V72. Le celle vuote indicano eventi che non si sono verificati. Il [diff](V71_a_V72.diff) contiene le modifiche della V72. Gli esiti originali sono in [run_V71.csv](run_V71.csv) e [run_V72.csv](run_V72.csv). I percorsi di replay e scatole nere in quei CSV si riferiscono agli archivi locali.

Le scatole nere grezze e gli archivi dei lotti restano sul PC. Sono riportati gli identificatori dei due lotti e gli SHA-256 degli ZIP originali per consentire il riscontro.

| Lotto | SHA-256 |
|---|---|
| V71_rcj27_20261213_120029 | `871c93bf343a1ae5d101dd6521bcb97b9f8a9d2eca01c6e96138095973e4c79e` |
| V72_rcj27_20261213_121728 | `1f35208ae7004d9c1c43beafe2f2f0f091c4f6ba5581c6f9a11725b613c3bcb2` |

### Ripetere le prove

La cartella [banco](banco/) contiene il simulatore V33 usato nelle prove, gli strumenti di esecuzione e confronto e i [16 test mirati](banco/test_v72.py). Il percorso del controller è adattato alla disposizione delle cartelle nel fork. Le prove pubblicate sono state eseguite su Windows con Python 3.12, NumPy 2.5.5 e OpenCV 5.1.0.

Da PowerShell, nella radice di questo ramo, esegui i comandi seguenti. Ogni lotto genera una cartella nuova. Il confronto seleziona la cartella più recente di ciascuna versione.

```powershell
Set-Location docs/Prove_V72/banco
$env:OPENBLAS_NUM_THREADS='1'
$env:OPENCV_FOR_THREADS_NUM='1'
$env:PYTHONUTF8='1'
$env:PYTHONHASHSEED='0'
python -B -m unittest -v test_v72
if ($LASTEXITCODE -ne 0) { throw 'Controllare i test prima di avviare le gare' }
python -B esegui_lotto.py --runs 100 --seed-start 2000 --workers 5 --tmax 480 --controller ../../../ClaudeRob_V71
if ($LASTEXITCODE -ne 0) { throw 'Lotto V71 incompleto' }
$prima = Get-ChildItem risultati_lotti -Directory -Filter 'V71_rcj27_*' | Sort-Object Name -Descending | Select-Object -First 1
python -B esegui_lotto.py --runs 100 --seed-start 2000 --workers 5 --tmax 480 --controller ../../../ClaudeRob_V72
if ($LASTEXITCODE -ne 0) { throw 'Lotto V72 incompleto' }
$dopo = Get-ChildItem risultati_lotti -Directory -Filter 'V72_rcj27_*' | Sort-Object Name -Descending | Select-Object -First 1
python -B confronta_lotti.py $prima.FullName $dopo.FullName risultati_lotti/confronto --replay 2005 2014 2028 2039 2091
```
