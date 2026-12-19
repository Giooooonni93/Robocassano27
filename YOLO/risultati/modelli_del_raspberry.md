# I modelli YOLO trovati nella cartella pi del Raspberry (19/12)

Il prof ha una copia (non completa) della cartella `/home/pi` del robot sul Mac. Ci sono 38 modelli `.pt` (i file da cui si
addestra di nuovo). Letti con `YOLO/strumenti/leggi_pt.py` (senza torch). I file non sono su GitHub (200 MB): restano sul Mac in `~/Desktop/pi`.

## Da dove vengono i 4 modelli di gara

| Modello di gara (NCNN) | Addestrato | Dataset | Antenati trovati nella cartella pi |
|---|---|---|---|
| Cross3 (linea, 8 classi) | 17/05/2026 | `crociinroaugm7` | bestCros (02/12/2025), best (22/12), bestCross19 (13/12, YOLO11**s**), best108 (09/01/2026), bestLine e **bestLine2** (27-28/01/2026, le stesse 8 classi di Cross3) |
| PalCol3 (palline) | 10/03/2026 | `PalleColFakeAugm3` | bestPalle, Pallinelast1700full, bestPalleEuro1 (maggio-giugno 2025, YOLOv8n a 640) |
| Exit3 (porte) | 17/05/2026 | `ArenaInOut5` | beststriscia, bestUscita1300, bestStrisceEuro2 (classi Argento/Black, 2025) |
| TrianFull3 (triangoli e porte) | 04/06/2026 | `triinexaugx5` | bestUscita, bestUsciteEuro2 (TriGreen/TriRead/Uscita, 2025) |

Il `.pt` di Cross3 **non c'è**: la cartella è più vecchia (l'ultimo modello è del 28/01/2026). Va ancora chiesto a D'Agostino
(`C:/Users/gbdag/ResNet50/runs/detect/.../weights/best.pt` del 17/05/2026).

Correzione: il commento accanto a `bestLine2.pt` in `VerificaVerde` (classi Dx/FDx/FFr/Fr/FSx/Sx) è vecchio. Quelle 6 classi sono
dei modelli dell'autunno 2025 (best2-7, bestAltro, bestClas) e del dataset "ReteIA Robot" (`YOLO/dati/incroci_vecchi`).

## Provati sulle foto vere di dicembre

Stesse 2.013 foto etichettate e stessa regola del robot (`confronta_modelli.py`):

| Modello | Foto giuste | Verdi giusti | Verdi inventati |
|---|---|---|---|
| **Cross3** (in gara) | **96%** | **33/38** | 2 |
| bestLine2.pt | 81% | 4/38 | 0 |
| bestLine.pt | 81% | 5/38 | 1 |
| bestCross19.pt | 12% (non ha la classe Ln) | 20/38 | 6 |
| best108.pt, best.pt, bestCros.pt | 7-9% (non hanno Ln) | 0-7/38 | 0-14 |

Nessuno si avvicina a Cross3: sono modelli di prima, addestrati sulla pista vecchia. **Cross3 resta in gara.**

## Tutti i 38 modelli

| File | Data | Tipo | Foto | Classi | Partito da | Dataset | Risultato |
|---|---|---|---|---|---|---|---|
| bestPalle.pt | 2025-05-22 | riquadri (yolov8n) | 640 | ArGBol BlKBol | yolov8n.pt | dataset/data.yaml | mAP50 0.99 |
| bestUscita.pt | 2025-05-22 | riquadri (yolov8n) | 640 | TriGreen TriRead Uscita | yolov8n.pt | dataset/data.yaml | mAP50 0.99 |
| beststriscia.pt | 2025-05-23 | riquadri (yolov8n) | 640 | Argento Black | yolov8n.pt | dataset/data.yaml | mAP50 0.96 |
| bestUscita1300.pt | 2025-05-23 | riquadri (yolov8n) | 640 | Argento Black | last.pt | dataset/data.yaml | mAP50 0.94 |
| Pallinelast1700full.pt | 2025-05-26 | riquadri (yolov8n) | 640 | ArGBol BlKBol | lastParziale.pt | dataset/data.yaml | mAP50 0.99 |
| bestPalleEuro1.pt | 2025-06-05 | riquadri (yolov8n) | 640 | ArGBol BlKBol | bestPalle.pt | dataset/data.yaml | mAP50 0.99 |
| bestStrisceEuro1.pt | 2025-06-05 | riquadri (yolov8n) | 640 | TriGreen TriRead Uscita | bestUsciteEuro1.pt | dataset/data.yaml | mAP50 0.99 |
| bestUsciteEuro2.pt | 2025-06-05 | riquadri (yolov8n) | 640 | TriGreen TriRead Uscita | bestUsciteEuro1.pt | dataset/data.yaml | mAP50 0.99 |
| bestStrisceEuro2.pt | 2025-06-06 | riquadri (yolov8n) | 640 | Argento Black | best.pt | dataset/data.yaml | mAP50 0.94 |
| best2.pt | 2025-10-27 | riquadri (yolov8n) | 224 | Dx FDx FFr FSx Fr Sx | best.pt | dataset/data.yaml | mAP50 0.94 |
| best3.pt | 2025-11-01 | riquadri (yolov8n) | 224 | Dx FDx FFr FSx Fr Sx | yolov8n.pt | dataset/data.yaml | mAP50 0.94 |
| best4.pt | 2025-11-02 | riquadri (yolov8n) | 224 | Dx FDx FFr FSx Fr Sx | best3.pt | dataset/data.yaml | mAP50 0.90 |
| best5.pt | 2025-11-03 | riquadri (yolov8n) | 224 | Dx FDx FFr FSx Fr Sx | best4.pt | dataset/data.yaml | mAP50 0.95 |
| best6.pt | 2025-11-03 | riquadri (yolov8n) | 224 | Dx FDx FFr FSx Fr Sx | yolov8n.pt | dataset/data.yaml | mAP50 0.94 |
| best7.pt | 2025-11-03 | riquadri (yolov8n) | 224 | Dx FDx FFr FSx Fr Sx | yolov8n.pt | dataset/data.yaml | mAP50 0.94 |
| bestAltro.pt | 2025-11-03 | riquadri (yolov8n) | 224 | Dx FDx FFr FSx Fr Sx | yolov8n.pt | dataset/data.yaml | mAP50 0.94 |
| bestAltro1.pt | 2025-11-03 | riquadri (yolov8n) | 224 | Dx FDx FFr FSx Fr Sx | yolov8n.pt | dataset/data.yaml | mAP50 0.94 |
| bestAltro3.pt | 2025-11-04 | riquadri (yolov8n) | 224 | Dx FDx FFr FSx Fr Sx | bestAltro2.pt | dataset/data.yaml | mAP50 0.99 |
| bestAltro4.pt | 2025-11-07 | riquadri (yolov8n) | 224 | Dx FDx FFr FSx Fr Sx | bestAltro3.pt | dataset/data.yaml | mAP50 0.99 |
| best56x56-2.pt | 2025-11-10 | riquadri (yolov8n) | 64 | Dx FDx FFr FSx Fr Sx | best56x56.pt | dataset/data.yaml | mAP50 0.99 |
| bestClas.pt | 2025-11-11 | classifica (yolov8n-cls) | 224 | Dx FDx FFr FSx Fr Sx | yolov8n-cls.pt | content | top1 0.951 |
| bestClas2.pt | 2025-11-11 | classifica (yolov8n-cls) | 224 | Dx FDx FFr FSx Fr Sx | yolov8n-cls.pt | content | top1 0.982 |
| bestClas3.pt | 2025-11-12 | classifica (yolov8n-cls) | 224 | Dx FDx FFr FSx Fr Sx | yolov8n-cls.pt | dataset_cls (1).zip | top1 0.974 |
| bestClas4.pt | 2025-11-13 | classifica (yolov8n-cls) | 224 | Dx FDx FFr FSx Fr Sx | yolov8n-cls.pt | dataset_cls2.zip | top1 0.976 |
| bestClas5.pt | 2025-11-13 | classifica (yolov8n-cls) | 224 | Dx FDx FFr FSx Fr Sx | yolov8n-cls.pt | dataset_cls.zip | top1 0.977 |
| bestClas6.pt | 2025-11-13 | classifica (yolov8n-cls) | 224 | Dx FDx FFr FSx Fr Sx | yolov8n-cls.pt | dataset_cls.zip | top1 0.977 |
| bestClas9.pt | 2025-11-15 | classifica (yolov8n-cls) | 224 | Dx FDx FFr FSx Fr Sx | bestClas8.pt | dataset_cls9.zip | top1 0.989 |
| bestClas11.pt | 2025-11-18 | classifica (yolov8n-cls) | 224 | Dx FDx FFr FSx Fr Sx | yolov8n-cls.pt | dataset_cls11.zip | top1 0.988 |
| bestClasFull2.pt | 2025-11-19 | classifica (yolov8n-cls) | 224 | Bi Di Dx FDx FFr FSx Fr In Ln Sx | yolov8n-cls.pt | dataset_cla_Full2.zip | top1 0.992 |
| bestV8.pt | 2025-11-25 | classifica (yolov8n-cls) | 224 | Bi Di Dx FDx FFr FSx Fr In Ln Sx | yolov8n-cls.pt | Incroci | top1 0.995 |
| best10.pt | 2025-11-26 | classifica (yolov8n-cls) | 224 | Bi Di Dx FDx FFr FSx Fr In Ln Sx | yolov8n-cls.pt | Incroci | top1 0.998 |
| bestLast.pt | 2025-11-28 | classifica (yolov8n-cls) | 224 | Bi Di Dx FDx FFr FSx Fr In Ln Ro Sx | yolov8n-cls.pt | dataset_cls_Full | top1 0.999 |
| bestCros.pt | 2025-12-02 | riquadri (yolo11n) | 224 | Bi Di Dx Fr In Ro Sx | yolo11n.pt | Crociyolov12/data.yaml | mAP50 0.99 |
| bestCross19.pt | 2025-12-13 | riquadri (yolo11s) | 224 | Bi Di Dx Fr In Ro Sx | best.pt | Crociyolov19/data.yaml | mAP50 0.94 |
| best.pt | 2025-12-22 | riquadri (yolo11n) | 224 | Bi Di Dx Fr In Ro Sx | best.pt | Crociyolov20/data.yaml | mAP50 0.94 |
| best108.pt | 2026-01-09 | riquadri (yolo11n) | 224 | Bi Di Dx Fr In Ro Sx | last.pt | Crociyolov30x2Augm/data.yaml | mAP50 0.89 |
| bestLine.pt | 2026-01-27 | riquadri (yolo11n) | 224 | Bi Di Dx Fr In Ln Ro Sx | best108.pt | Crociyolov1Ln/data.yaml | mAP50 0.90 |
| bestLine2.pt | 2026-01-28 | riquadri (yolo11n) | 224 | Bi Di Dx Fr In Ln Ro Sx | last.pt | Crociyolov2Ln/data.yaml | mAP50 0.89 |
