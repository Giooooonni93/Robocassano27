# Revisione di tutto il progetto (22/12/2026)

Dalle versioni di ottobre alla V72.2, controllata sui file: 173 scatole nere, la storia di GitHub, il codice, il TDP.
Come si contano le gare: "lunga" = almeno 250 s con lo switch acceso; "arrivo" = linea rossa vista dopo l'uscita dall'arena.

## In breve
1. **Dal 27 novembre il robot quasi non arriva più in fondo**: 1 gara lunga su 12. Prima: 17 su 22.
2. **Il simulatore non se n'è accorto**: per lui le ultime versioni arrivano sempre, con 0 o 1 LoP.
3. **Troppe versioni, poche prove**: ogni versione ha in genere una o due gare vere, spesso mentre cambiava anche l'hardware.
4. **Il TDP va corretto**: come è scritta adesso, la parte su chi ha fatto il codice non è esatta.

## 1. I risultati veri

| Periodo | Gare lunghe | Arrivi | Entro 8 minuti | 3 palline su 3 | LoP per gara | Cosa è cambiato |
|---|---|---|---|---|---|---|
| 12-19/11 (V43-V54) | 11 | **10** | 4 | 10 | 5,3 | pista vecchia |
| 23-26/11 (V56-V61/62) | 11 | **7** | 1 | 7 | 5,5 | pista nuova dal 24/11 |
| 27/11-04/12 (V62-V64) | 6 | **0** | 0 | 6 | 4,0 | lente Wide dal 03/12 |
| 10-18/12 (V64-V72.1) | 6 | **1** | 1 | 5 | 6,0 | Nano ESP32 dal 10/12 |

- **Funziona**: l'arena. 3 palline su 3 in 28 gare lunghe su 34.
- **Non funziona ancora**: nessuna gara lunga dal 12/11 è arrivata senza LoP; entro gli 8 minuti solo 6 su 34. Il tempo comprende le
  pause delle LoP, che in laboratorio possono essere più lunghe che in gara.
- **Dove finiscono le 11 gare non arrivate dopo il 27/11**: 7 dopo l'uscita dall'arena (linea persa, linea dell'ingresso con dietrofront,
  ostacolo, "incrocio senza verde"), 3 ancora cercando l'uscita, 1 in pista (il 14/12, con gli STOP finti dello sketch V5).
- **Cautela**: sono poche gare, alcune fermate da noi, e pista, lente, Nano e programma sono cambiati quasi insieme. I dati dicono *che* è
  peggiorato, non *per colpa di cosa*. Il punto è proprio questo: così non si può sapere.

## 2. Il codice
| | V39 | V60 | V72.2 |
|---|---|---|---|
| Righe di Python | 9.287 | 11.558 | **13.563** |
| Interruttori vero/falso | 22 | 55 | **85** |
| Parametri | 164 | 294 | **400** |

- **102 messaggi su 259 di `RwdFoto.py` non sono mai comparsi in una gara vera.** Alcuni sono casi rari o funzioni appena aggiunte, ma vuol
  dire che molto codice è stato provato solo nel simulatore.
- `InseguitoreIA` è una funzione sola di 554 righe: ogni correzione lì può rompere le altre.
- Da togliere: `TrovaUscita`, `LeggiCross`, `GiraPID`, `filtro_heading`, `compute_tilt` (mai usate) e la prima delle due
  `EsciDallaPorta` di `RwdFoto.py` (riga 322: la seconda, riga 3617, la cancella). Errore noto: `VerdiGeometria`, `>` da cambiare in `>=`.
- `CRUSCOTTO = True` è il valore di serie: in gara va spento, insieme al Wi-Fi. Oggi ci si affida alla memoria: serve una voce "GARA" nel BIOS.

## 3. Il simulatore
È utile per non rompere quello che già va e per riprodurre un guasto. **Non dice se il robot arriverà.** La V72.2 lì arriva 4 volte su 4;
sul robot la V72.1, quasi uguale, il 18/12 si è fermata a cercare l'uscita. Mancano i difetti veri: zeri dei laser, rotazione più lenta a destra, YOLO che sbaglia.

## 4. L'hardware
- **Nano ESP32** (dal 10/12): laser davanti a 0 nel 16-53% del tempo e USB che si stacca a ogni LoP. Con la Nano classica: zeri 0% e un solo
  distacco (26/11). Se il robot si apre, rimettere la classica è una scelta da prendere sul serio. Da sola però non basta: le 4 gare lunghe del
  27/11-01/12 con la Nano classica (e le 2 del 03-04/12) non sono arrivate.
- Ancora aperti: laser sinistro, BNO055 che ogni tanto si blocca, batteria mai misurata, paraluce della camera linea.

## 5. Chi ha fatto cosa, e il TDP
Nel repository la maggior parte delle versioni dalla V40 è scritta da Claude. Sono dei ragazzi la V46 (Battista), la V47 e la V72 (caricate
da Gioele) e diverse idee: ricerca libera, ruote davanti, regole delle LoP.

Il TDP (scritto da Claude, quindi errore di Claude) dice invece:
- robot "programmed by five students";
- Claude usato per "black box analysis, code review and simulator tests", senza dire che ha scritto codice;
- ogni modifica "tested on the robot": non è vero, la V72.2 non è ancora stata provata;
- programma di gara di "about 4,500 lines": oggi `RwdFoto.py` ne ha 6.228.

**Da correggere prima di consegnarlo.** Il repository è pubblico e un giudice può controllare. Nella RoboCup Junior il lavoro deve essere degli
studenti, che lo devono saper spiegare all'intervista. Il testo del 2027 su IA e mentor non l'abbiamo letto (sito non raggiungibile da qui):
**va letto adesso**, perché può cambiare il modo di lavorare.

## 6. Cosa va bene e resta
Scatola nera, una cartella per versione, controllo automatico, BIOS, i 4 modelli YOLO, documenti cominciati presto. Senza la scatola nera
questa revisione non si poteva fare.

## 7. Cosa cambiare
1. **Leggere il regolamento 2027** su IA, mentor, radio, tempi. Poi correggere il TDP con parole vostre.
2. **Fermare le versioni nuove.** A gennaio: V72.2, stessa pista, stesso hardware, **5 gare intere di fila** senza toccare niente. È il
   punto di partenza che oggi non c'è.
3. **Un numero solo da guardare**: quante gare su 5 arrivano entro 8 minuti, e con quante LoP.
4. **Una modifica alla volta**, poi altre 5 gare. Resta solo se il numero migliora. Mai hardware e programma insieme.
5. **Ordine dei lavori**, da confermare con le 5 gare: dall'uscita dell'arena alla linea rossa, laser, svolte al verde.
6. **Ai ragazzi un pezzo ciascuno da scrivere e spiegare**; Claude fa analisi, prove e revisione. Serve per l'intervista e per la gara, dove Claude non c'è.
7. **Pulizia**: una versione che toglie il codice morto, a comportamento identico; `CLAUDE.md` (76 KB, con cose da fare ferme alla V45) da accorciare;
   chiudere le issue delle versioni già unite.
