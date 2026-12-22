# Tutte le scatole nere insieme (21/10 – 18/12/2026)

**173 scatole nere**, **6,9 ore** con lo switch acceso, **69 gare** più lunghe di un minuto, 704.198 campioni,
46.364 miniature della camera linea e 25.000 della camera arena. Rifare tutto: dalla cartella del repository
`python3 -I Strumenti_prove_Claude/analizza_tutte_le_scatole.py` (21 secondi). Scrive le tabelle e i grafici di questa cartella.

| File | Cosa c'è |
|---|---|
| `gare.csv` | una riga per scatola nera: versione, tempo attivo, LoP vere, STOP finti, arrivo, palline, problemi contati, salute dei pezzi |
| `lop.csv` | ogni LoP: secondo della gara, fase, argomento, ultimo evento dei 15 s prima, YOLO, laser |
| `tempi_fasi.csv` | secondi passati in ogni fase, gara per gara |
| `momenti.csv` | 1.410 momenti di problemi (file, secondo, testo): la banca per le prove future |
| `taratura.json` | misure vere per il simulatore (rotazione, velocità, rumore dei laser, Arduino zitto) |
| `foto.json` | quante miniature ci sono, per classe YOLO e per periodo |

Attenzione a come si leggono i numeri:
- Prima del 12/11 (V43) ogni LoP apriva una scatola nera nuova, quindi le LoP si contano solo dal 12/11.
- Una LoP voluta (il robot rimesso a posto per riprovare un pezzo) e una LoP "vera" nella scatola nera sono uguali.
- Gli "STOP" più corti di 2 secondi non sono LoP: sono i **663 STOP finti** dell'11-14/12, quando lo sketch V5 riavviava l'Arduino ogni 1,2 s. Con lo sketch V6 (15/12 e 18/12) non ce ne sono più.

---

## 1. Il laser DAVANTI legge 0 un quarto del tempo (dal 10/12)

![salute](grafici/salute_sensori.png)

| Periodo | Laser sinistro a 0 | Laser davanti a 0 | Laser destro a 0 |
|---|---|---|---|
| 21/10 – 04/12 (Nano classica) | 0% | 0% | 0-1% |
| 10/12 – 18/12 (Nano ESP32, sketch V3-V6) | 18-78% | **16-53%** | 2-13% |

Prima dello 0 il laser leggeva quasi sempre **25-100 cm**, quindi lo 0 non vuol dire "fuori portata".

La causa è nello sketch: dalla V4 (`leggiLaser`), quando il VL53L1X dice che la misura non è sicura
(`range_status` diverso da `RangeValid`), lo sketch manda **0**. Lo sketch della Nano classica mandava comunque la distanza.

Il programma del robot prende quello 0 per "muro a 0 cm" o per "niente davanti". È da qui che vengono:
- la pallina lasciata a 37 cm dal triangolo (FIX 189);
- il "muro a 0 cm";
- forse anche i "tocco l'ostacolo" di dicembre: 11,8 ogni 10 minuti, a novembre 0,8.

**Proposta: sketch V7.** Con una misura non sicura, si manda l'ultima distanza buona, per al massimo 0,3 s. Lo 0 resta
solo per il laser morto (`LASER_FERMO_MS`). Il codice del robot non cambia. Il laser sinistro va anche controllato
(cavo o morsetto: arriva fino al 78% di zeri).

**Ricontrollato il 22/12** (`Strumenti_prove_Claude/misura_zeri_laser.py`, gare del 15 e 18/12). Tenere l'ultima distanza buona nel
programma del Raspberry serve meno di quanto pensavamo:

| Distanza tenuta per | Zeri tolti, laser davanti | Zeri tolti, laser sinistro |
|---|---|---|
| 0,3 s | 29% | 40% |
| 0,5 s | 41% | 56% |
| 1 s | 55% | 73% |

Più a lungo si tiene, più si sbaglia, perché il robot intanto si muove. Il rimedio vero è nello sketch. Che la causa sia
`range_status` è molto probabile ma non provato: lo sketch V7 dovrebbe mandare anche il codice di stato, così la scatola nera lo dice.

## 2. Il robot gira più piano verso destra (in tutte le gare)

Rotazione sul posto misurata col giroscopio, mediana di centinaia di rotazioni:

| Comando | Verso destra | Verso sinistra |
|---|---|---|
| velocità 47, sterzo 100 | **34 gradi/s** | **42 gradi/s** |
| velocità 68, sterzo 100 | **44 gradi/s** | **58 gradi/s** |

È così in ogni gara dal 3/11 al 18/12: verso destra gira circa il 25% più piano. Non è la batteria, perché non
peggiora verso la fine della gara. Sono i servo DS04-NFC che non sono uguali tra loro, o il loro "neutro" che è spostato.

Le rotazioni col giroscopio (anello chiuso) arrivano lo stesso, ma più lente a destra. Le manovre a tempo e i limiti
di tempo, invece, vanno storti.

**La causa più probabile è nel codice, non nei servo** (trovata il 19/12 guardando i programmi del Raspberry).
In `Sterzo` (`ViennaClsRobot.py`) i coefficienti 1,17 / 0,83 servono ad andare dritto: le ruote di destra sono
montate a specchio e gli impulsi "indietro" vanno più lontano dal neutro (fino a 200) di quelli "avanti" (fino a 410).
Gli stessi coefficienti però si usano anche nella rotazione sul posto. Calcolo con la tabella dei servo
(`motor_range`, a velocità 47):

| Rotazione | Ruote di sinistra | Ruote di destra |
|---|---|---|
| verso destra | 54 tick dal neutro | **41 tick** (impulso "avanti" e in più x 0,83) |
| verso sinistra | 70 tick | 54 tick |

Verso destra le ruote di destra spingono meno: il verso è quello misurato.

**Proposta:**
- Nella prossima versione, sul posto, lo stesso numero di tick su tutte e 4 le ruote (circa 54 tick sia a destra sia a sinistra), con un interruttore. La scatola nera dopo dirà se le due rotazioni sono diventate uguali: lo script misura da solo i gradi al secondo nei due versi.
- Se resta una differenza: Gabriel e Antonio provano le 4 ruote una per una (prova dei pezzi nel BIOS).
- Il simulatore oggi gira uguale nei due versi (35 gradi/s): da correggere.

Altre misure vere, utili per il simulatore (`taratura.json`):
- **zona morta dello sterzo**: a velocità 68, sterzo 45 = 0 gradi/s, sterzo 50 = 11 gradi/s;
- **velocità in avanti**: velocità 47 ≈ 10 cm/s, velocità 68 ≈ 13 cm/s;
- **rumore dei laser da fermo**: 0,5-0,6 cm;
- **Arduino zitto con lo switch acceso**: 916 volte, di solito 0,1 s, ma 1 volta su 10 oltre 10 s.

## 3. Dove va il tempo

![tempo](grafici/tempo_per_fase.png)

| Fase | Quota del tempo | Cosa dicono gli episodi |
|---|---|---|
| Palline | 28% | Dentro l'arena (dall'entrata all'uscita) il robot passa in mediana **241 s**. Nelle 62 gare entrate nell'arena, 42 volte tutte e 3 le palline. Prese 138, mancate 27. |
| Seguilinea | 28% | |
| **Uscita dall'arena** | **17%** | 48 ricerche, 40 riuscite: in mediana **84 s**, a novembre 65 s, a dicembre **146 s**. 7 finite con una LoP. In media 2,6 aperture controllate, 2,8 angoli, 1,8 "rotazione bloccata". |
| Ingresso | 9% | 101 ingressi riusciti, mediana 16 s. I falsi argento sono 285, ma costano poco (0,2 s l'uno). |
| Ostacolo | 6% | 93 incontri, 45 superati (mediana 19 s). |
| Linea persa | 4% | 262 volte, mediana 1 s, 9 volte su 10 sotto 9 s. |

L'uscita è il pezzo che fa perdere più tempo ed è peggiorata a dicembre.

Le miniature della camera arena del 15/12 mostrano due cose:
- la camera spesso guarda un muro bianco da vicino e si "brucia" (immagine tutta bianca a 401-406 s e 440-445 s);
- le aperture si vedono solo alla fine.

![uscita](grafici/uscita_15_12_camera_arena.png)

## 4. Dove si perdono le LoP (233 LoP vere dal 12/11)

![lop](grafici/lop_per_fase.png)

Per ogni LoP ho guardato la fase e l'ultimo evento importante nei 15 s prima.

| Argomento | LoP | Cosa succede |
|---|---|---|
| **Incroci e verdi** | 76 (33%) | 57 volte la LoP arriva circa 5 s dopo una svolta al verde: la svolta finisce fuori linea. 17 volte 2 s dopo un "incrocio senza verde". |
| **Linea persa / interruzioni** | 52 (22%) | Circa 1 s dopo "linea ritrovata girando" o dopo un'interruzione: il robot riparte nella direzione sbagliata. |
| **Ingresso dell'arena** | 41 (18%) | "Non avanzo" contro lo stipite (14), falso argento (13). |
| Ostacolo | 20 (9%) | |
| Palline | 15 (6%) | |
| Altalena / sul muso | 13 (6%) | |
| Arduino, bussola, uscita, senza un evento chiaro | 16 | |

![lop giorno](grafici/lop_per_giorno.png)

Dal 14/12 gli **"incrocio senza verde"** sono saliti a **14,8 ogni 10 minuti**: prima erano 3-5. È proprio quello che
corregge la V72.2 (FIX 188, il bordo del robot preso per un braccio dell'incrocio).

Con la lente Wide (dal 03/12) YOLO dice "verde" 3 volte meno spesso: Dx/Sx sono il 3,5-3,7% delle foto prima e l'1,2% dopo.
**Controllato il 19/12** sulle foto 224 x 224 di `SALVA_FOTO` (`YOLO/risultati/foto_di_salva_foto.md`): dal 03/12 nessun verde
visibile che YOLO non abbia detto. Nelle prove di dicembre c'erano meno incroci; il "verde" in basso nelle foto è il bordo del robot.

![problemi](grafici/problemi_nov_dic.png)

## 5. Linea rossa vista dove non c'è

Su 31 "Linea ROSSA: arrivo!", 3 sono false:

| Quando | Dove era il robot |
|---|---|
| 16/11 11:45, a 290 s | prima dell'arena |
| 14/12 12:47, a 409 s | nell'arena, senza essere uscito |
| 15/12 08:48, a 149 s | prima dell'arena ("YOLO Ro"; tu l'hai fatto ripartire) |

**Proposta:** la linea rossa conta solo dopo l'uscita dall'arena, con un interruttore (versione nuova).

## 6. Raspberry e Arduino

- **Raspberry**: temperatura massima 61,7 °C; 5 V minimo 4,79 V; sottotensione solo 2 volte (5/11 e 26/11). L'alimentazione del Raspberry va bene.
- **Batteria**: la scatola nera ha il campo `batt_v`, ma è sempre vuoto: la tensione della LiPo non viene misurata.
- **Arduino**: con lo sketch V6 bussola e STOP sono tornati normali. Resta lo stacco a ogni LoP (Nano alimentata attraverso lo switch).
- **FPS**: 10 fino alla V45, 19 dalla V46.

## 7. Come usare questi dati al meglio

**Correzioni che i dati indicano (in ordine di guadagno):**
1. **Sketch V7 dei laser** (punto 1): niente zeri finti. È il cambiamento più piccolo con l'effetto più largo: ingresso, scarico, ostacolo, uscita.
2. **Uscita dall'arena** (17% del tempo, peggiorata a dicembre): versione a parte. Ci sono 48 ricerche da usare come prova, e le foto della camera arena.
3. **Svolte al verde che finiscono fuori linea** (33% delle LoP): rivedere le 57 svolte con `momenti.csv` e le miniature.
4. **Servo destra/sinistra** (punto 2): regolare il neutro, poi rimisurare con lo script.
5. **Linea rossa solo dopo l'uscita** (punto 5).

**Strumenti per lavorare meglio:**
- **Simulatore tarato** (Simulatore V33): asimmetria destra/sinistra, zona morta, laser che dà 0 come quello vero, Arduino che tace come nelle scatole nere. Così le prove nel simulatore assomigliano di più al robot.
- **Prove sulle foto vere**: per ogni problema ricorrente, una prova come `prova_incroci_bordo.py` che fa girare le funzioni vere sulle miniature di `momenti.csv`. Ogni versione nuova si confronta su centinaia di casi veri, non su uno.
- **YOLO**: le miniature (176 x 104) sono troppo piccole per addestrare, ma vanno bene per controllare i modelli e trovare gli errori: 285 falsi argento, 3 false rosse. Per addestrare servono le foto grandi (`SALVA_FOTO`): vedi `YOLO/risultati/foto_di_salva_foto.md`.
- **Dopo ogni giornata di prove**: scatole nere in `ScatoleNere/`, poi lo script, così il confronto con le giornate prima è pronto. Anche Shuri potrebbe lanciarlo la sera (le sue istruzioni le decidi tu).
- **Documenti di gara**: questi numeri sono la parte "prove e controllo di qualità" del TDP e dell'Engineering Journal (173 prove, 6,9 ore).

**Per avere dati migliori dalle prossime prove:**
- un partitore per leggere la **tensione della batteria** (un ingresso analogico dell'Arduino);
- un modo per dire "prova di un pezzo" o "gara intera" (una voce del BIOS), per separare le LoP volute da quelle vere;
- una nota dei ragazzi accanto alla scatola nera (`run_....txt`, lo strumento di Shuri la legge già);
- con lo switch spento la scatola nera scrive 10 campioni al secondo con le foto: è il **69% dei dati** (la scatola nera del 26/11 era di 83 MB). Un campione al secondo in attesa farebbe file circa 3 volte più piccoli (versione nuova).
