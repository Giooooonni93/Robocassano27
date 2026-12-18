# Il laboratorio YOLO della squadra

Obiettivo (prof, 18/12/2026): **migliorare i modelli YOLO del robot partendo dalle nostre foto**, senza Roboflow e senza
CUDA. Si comincia dal modello della **linea** (`Cross3`: verdi, incroci, argento, rosso, interruzioni), quello che sbaglia
di più in gara.

## Cosa c'è qui

| Cartella | Cosa c'è |
|---|---|
| `strumenti/yolo_ncnn.py` | fa girare un modello del robot (cartella `best_ncnn_model_*`) su qualsiasi computer: `pip install ncnn opencv-python numpy pyyaml` |
| `strumenti/misura_dataset.py` | misura un modello della linea sul dataset degli incroci (Dx, Sx, Fr da seguire; FDx, FSx, FFr da ignorare) |
| `strumenti/verdi_nelle_scatole.py` | quante volte un modello vede i quadrati verdi nelle foto vere delle scatole nere |
| `dati/incroci_vecchi/` | 3.670 foto 224 x 224 di incroci con i verdi, divise per tipo (dalla cartella "RETEIA Robot", parti test e val) |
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

**Sulla pista di adesso invece vede il verde meno di una volta su due:**
```
python3 -I YOLO/strumenti/verdi_nelle_scatole.py Modelli_YOLO/best_ncnn_model_Cross3 ScatoleNere/run_2026-11-2*.jsonl ScatoleNere/run_2026-12-*.jsonl
```
Nelle 400 foto delle gare dal 23/11 al 18/12 con un quadrato verde ben visibile, Cross3 lo riconosce nel **42%** (dal 20%
al 78% secondo la gara). Non è colpa delle miniature delle scatole nere: le foto del dataset vecchio, rimpicciolite e
compresse allo stesso modo, restano al 98-100%.

![Il verde mancato del 18/12 a 180 s](risultati/verde_mancato_18dic_180s.png)

18/12 alle 09:13, a 180 s: il verde è netto, Cross3 dice "Ln" con sicurezza 1,0 e al verde non dà nemmeno 0,2.

![Altri verdi mancati](risultati/verdi_mancati_pista_dicembre.png)

Il motivo più probabile: Cross3 è stato addestrato a maggio con la pista e la camera di allora. Dal 24/11 la pista è nuova
e dal 03/12 la camera della linea ha la lente grandangolare: le foto che riceve sono diverse da quelle che conosce.

Attenzione a leggere i numeri: sono foto singole (in gara il robot guarda 20 foto al secondo e spesso prende il verde più
tardi); e il controllo del colore non sa se il verde è prima o dopo l'incrocio.

## Come disegna i riquadri Cross3

![Riquadri di Cross3](risultati/riquadri_di_cross3.png)

Per la linea un riquadro grande quanto la foto; per i verdi 2-4 riquadri piccoli sugli angoli del quadrato verde. Il
programma del robot usa solo la classe del riquadro più sicuro, la sua altezza (regola y < 80) e il centro x.

## Il piano
1. **Le foto**: nelle scatole nere ci sono ~55.000 foto della camera linea della pista di adesso. Si scelgono quelle utili
   (verdi, incroci, argento, rosso, interruzioni) togliendo quelle quasi uguali.
2. **Le etichette quasi automatiche**: i quadrati verdi si trovano col colore, la loro posizione rispetto alla linea dice se
   sono prima o dopo l'incrocio e da che lato. I ragazzi controllano in una pagina web e correggono solo i casi dubbi.
3. **L'addestramento**: YOLO11n 224 x 224, il dataset vecchio + le foto nuove, sul computer nel cloud (niente CUDA).
4. **La prova**: il modello nuovo deve restare al 98% sul dataset vecchio e salire sulle foto di dicembre (su gare che non
   ha visto in addestramento). Solo dopo va sul robot, in una versione nuova con un interruttore per tornare a Cross3.
