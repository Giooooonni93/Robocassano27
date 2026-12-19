# Il laboratorio YOLO della squadra

Obiettivo (prof, 18/12/2026): **migliorare i modelli YOLO del robot partendo dalle nostre foto**, senza Roboflow e senza
CUDA. Si comincia dal modello della **linea** (`Cross3`: verdi, incroci, argento, rosso, interruzioni).
**Com'è andata il 18/12: il modello nuovo è peggio di Cross3 (82% contro 96%), Cross3 resta sul robot.** Dettagli e cosa
serve per fare meglio in fondo, "Il lavoro del 18/12".

## Cosa c'è qui

| Cartella | Cosa c'è |
|---|---|
| `strumenti/ricostruisci_pt.py` | ricostruisce il `.pt` di un modello di gara dalla sua cartella NCNN (19/12: i 4 modelli in `Modelli_YOLO/pt_ricostruiti/`, uguali a quelli di gara sulle foto vere): da lì si riaddestra con foto nuove |
| `strumenti/leggi_pt.py` | legge data, classi, dataset e risultati scritti dentro un modello `.pt`, senza installare torch (19/12: i 38 modelli della cartella pi, in `risultati/modelli_del_raspberry.md`) |
| `strumenti/yolo_ncnn.py` | fa girare un modello del robot (cartella `best_ncnn_model_*`) su qualsiasi computer: `pip install ncnn opencv-python numpy pyyaml` |
| `strumenti/misura_dataset.py` | misura un modello della linea sul dataset degli incroci (Dx, Sx, Fr da seguire; FDx, FSx, FFr da ignorare) |
| `strumenti/verdi_nelle_scatole.py` | quante volte un modello vede i quadrati verdi nelle foto vere delle scatole nere |
| `dati/incroci_vecchi/` | 3.670 foto 224 x 224 di incroci con i verdi, divise per tipo (dalla cartella "RETEIA Robot", parti test e val). **Sono dei modelli VECCHI del 2025** con le classi Dx/FDx/FFr/Fr/FSx/Sx (best2-7, bestAltro, bestClas: vedi `risultati/modelli_del_raspberry.md`), scartati perché non andavano bene (D'Agostino, 18/12): non sono le foto di Cross3 (`crociinroaugm7`). Servono come foto di prova e di riserva per i verdi |
| `risultati/` | le immagini di questa pagina |

I modelli di gara sono in [`../Modelli_YOLO/`](../Modelli_YOLO/LEGGIMI.md).

## Le classi del dataset vecchio

![Le classi](risultati/classi_dataset_vecchio.png)

`Dx`, `Sx`, `Fr`: verde a destra, a sinistra, doppio verde **prima** dell'incrocio (il robot deve girare o fare dietrofront).
`FDx`, `FSx`, `FFr`: lo stesso verde **dopo** l'incrocio (da ignorare: il robot va dove va la linea).

## Primi risultati (18/12/2026): Cross3

**Sul dataset vecchio Cross3 è quasi perfetto:**
```
python3 YOLO/strumenti/misura_dataset.py Modelli_YOLO/best_ncnn_model_Cross3 YOLO/dati/incroci_vecchi
```
| classe | foto | come il robot | verde visto da YOLO |
|---|---|---|---|
| Dx | 625 | 77% | **98%** |
| Sx | 632 | 88% | **99%** |
| Fr | 628 | 89% | **100%** |
| FDx / FSx / FFr (da ignorare) | 1.785 | 97-100% | 92-98% |

"Come il robot" è più basso perché `VerificaVerde` trasforma in "Ln" un verde ancora in alto nell'immagine (y < 80):
il robot aspetta di essere più vicino. Non è un errore di YOLO.

**Prima misura sulla pista di adesso (18/12 mattina): SBAGLIATA, corretta nel pomeriggio.**
```
python3 -I YOLO/strumenti/verdi_nelle_scatole.py Modelli_YOLO/best_ncnn_model_Cross3 ScatoleNere/run_2026-11-2*.jsonl ScatoleNere/run_2026-12-*.jsonl
```
Questo strumento conta le foto con "del verde" nella metà bassa e diceva: Cross3 lo vede solo nel 42%. Ma tra quelle foto
ci sono i verdi DOPO l'incrocio (da ignorare: Cross3 fa bene a dire "Ln"), i verdi lontani o tagliati dal bordo, il
cartone dell'ostacolo e il nastro nero che in foto tende al verde. **Il 42% non misura gli errori di Cross3.**

**La misura giusta** è sulle foto etichettate una per una (vedi sotto, "Il lavoro del 18/12"): sulle 10 gare di dicembre
(lente grandangolare, 2.013 foto) Cross3 risponde giusto **nel 96%** delle foto e riconosce **33 verdi validi su 38**; i suoi
errori veri sono 3 verdi a sinistra visti tardi o mancati e 2 verdi inventati (un verde dopo l'incrocio preso per buono, al buio).

![Il verde del 18/12 a 180 s](risultati/verde_mancato_18dic_180s.png)

18/12 alle 09:13, a 180 s: il verde è netto e Cross3 dice "Ln", ma è un bivio a Y con il verde tra i due rami: anche a
guardarlo non è chiaro se sia prima o dopo l'incrocio (nella revisione l'ho scartato).

![Altri verdi "mancati" della prima misura](risultati/verdi_mancati_pista_dicembre.png)

## Come disegna i riquadri Cross3

![Riquadri di Cross3](risultati/riquadri_di_cross3.png)

Per la linea un riquadro grande quanto la foto; per i verdi 2-4 riquadri piccoli sugli angoli del quadrato verde. Il
programma del robot usa solo la classe del riquadro più sicuro, la sua altezza (regola y < 80) e il centro x.

## Il lavoro del 18/12: un modello nuovo addestrato qui

### Gli strumenti (nell'ordine)
| Strumento | Cosa fa |
|---|---|
| `prepara_foto_pista.py` | dalle scatole nere della pista nuova (dal 24/11): foto del seguilinea a 224 x 224, via quelle uguali, **etichette proposte da sole** (verdi: il controllo dei colori del robot `VerdiGeometria`, con la zona del robot tolta dal 03/12 e solo quadrati molto saturi; senza verde: Cross3 se i colori sono d'accordo) |
| `crea_dataset.py` | mette insieme pista nuova + incroci vecchi (riquadri calcolati coi colori); le gare in `--prova` non entrano mai nell'addestramento |
| `addestra.py` | YOLO11n 224 x 224 sul processore (niente CUDA), **senza specchio destra-sinistra** (Dx diventerebbe Sx) e senza mosaico; esporta in NCNN come i modelli del robot |
| `confronta_modelli.py` | due modelli "come il robot" (riquadro più sicuro sopra 0,7, regola y < 80) sulle foto di prova |
| `velocita_sul_robot.py` | **sul Raspberry**: millisecondi a foto di ogni modello (niente finestre, camere o motori: va bene via SSH, col programma di gara fermo). Serve a sapere se c'è spazio per un modello più grande (s, 320) o se serve l'AI HAT |

`dati/pista_nuova/proposte.json` ha le proposte, `dati/pista_nuova/revisioni.json` le correzioni fatte a mano (le foto si
rigenerano con `prepara_foto_pista.py`, non sono su GitHub). Per rifare tutto:
```
pip install torch torchvision ultralytics ncnn pnnx
python3 -I YOLO/strumenti/prepara_foto_pista.py ClaudeRob_V72.2 Modelli_YOLO/best_ncnn_model_Cross3 YOLO/dati/pista_nuova ScatoleNere/run_2026-11-2[4-9]*.jsonl ScatoleNere/run_2026-12-*.jsonl
python3 -I YOLO/strumenti/crea_dataset.py ClaudeRob_V72.2 YOLO/dati/pista_nuova YOLO/dati/incroci_vecchi YOLO/dataset --prova <le gare di dicembre>
python3 YOLO/strumenti/addestra.py YOLO/dataset/data.yaml YOLO/addestramenti/v2 60
python3 -I YOLO/strumenti/confronta_modelli.py YOLO/dataset/test Modelli_YOLO/best_ncnn_model_Cross3 YOLO/addestramenti/v2/best_ncnn_model_Linea
```
(ncnn con un thread solo, `NCNN_THREADS`: con più thread e un addestramento in corso diventava 50 volte più lento.)

### I numeri
- 5.233 foto della pista nuova (22 gare); 4.493 etichettate da sole, 740 "da controllare". Le 726 dubbie le ho guardate una
  per una (18/12): 346 tenute, 380 scartate perché non ero sicuro (bivi a Y, verdi tagliati, robot in mano, foto al buio).
- Addestramento v2: gare di novembre + incroci vecchi (3.279 foto), 60 epoche, ~2 ore. Prova sulle 10 gare di dicembre
  (2.013 foto, `risultati/prova_v2_dicembre.txt`):

| classe giusta | foto | Cross3 | nuovo (v2) |
|---|---|---|---|
| Dx | 16 | 100% | 88% |
| Sx | 20 | 85% | 75% |
| Fr | 2 | 0% | 0% |
| Ln | 1.519 | 96% | 94% |
| Bi / Di / In / Ro | 456 | 76-97% | 0-52% |
| **tutte** | 2.013 | **96%** | **82%** |
| verdi inventati | 1.975 | 2 | **0** |

**Il modello nuovo è peggio di Cross3 e NON va sul robot.** Unico punto buono: nessun verde inventato. Perché:
1. poche foto (3.300) e piccole: le miniature delle scatole nere sono 176 x 104, ingrandite a 224 x 224; Cross3 è stato
   addestrato su migliaia di foto a piena qualità;
2. si parte da zero (`yolo11n.pt`): il `best.pt` di Cross3, da cui si potrebbe ripartire, non ce l'abbiamo (abbiamo solo NCNN);
3. per Bi, Di, In e Ro le etichette "giuste" le ha date Cross3 stesso: su quelle classi il confronto lo favorisce, e il
   modello nuovo ne aveva poche (Ro 11 foto).
Le etichette automatiche avevano anche degli errori (falsi "Fr" sulla rotonda e sul bordo del nastro): corretti in
`prepara_foto_pista.py` (un quadrato che non è saturo manda la foto "da controllare").

### Cosa serve per battere Cross3
- Il dataset vecchio "RETEIA Robot" **non** è quello di Cross3 (è dei modelli del 2025 con le classi FDx/FFr/FSx, scartati): il dataset giusto
  sarebbe `crociinroaugm7` sul PC di D'Agostino.
- **Le foto vere a 224 x 224 che il robot salva già**: `SALVA_FOTO = True`, cartella `/home/pi/OneDrive/Incroci/`, nomi
  `<classe>Cross<data>.jpg` (es. `SxCross20261215_084912_123456.jpg`). Sono esattamente quello che vede YOLO, a piena qualità.
  Sul robot: `cd ~/OneDrive/Incroci && ls | wc -l && zip -q ~/incroci_dicembre.zip *Cross202611[23]* *Cross202612*` e mandare lo zip.
- **Il `best.pt` di Cross3** (D'Agostino, `runs/detect/train10/weights/best.pt`): ripartendo da lì bastano poche foto nuove.
- Il resto del dataset vecchio (`train` di `dataset_cls`, ~600 MB, su Google Drive: da qui non si scarica).

### Trovato per caso: un errore del robot
`VerdiGeometria` (ViennaClsWebCam.py) si ferma con `ValueError` se la riga più piena della linea di traverso ha
esattamente `0,9 x VERDE_NERO_RIGA` = 72 pixel neri (`conta.max() == soglia`: il confronto dopo è `>`, l'elenco resta vuoto).
Capita di rado (1 foto su 5.233); da correggere in una versione nuova (`>=`).
