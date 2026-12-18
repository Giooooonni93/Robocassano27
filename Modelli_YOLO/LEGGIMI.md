# I modelli YOLO del robot

I quattro modelli che il robot usa in gara, in formato **NCNN** (quello che gira sul Raspberry). Prima stavano solo sul Raspberry:
il 26/11 si sono svuotati durante una copia e il robot non vedeva più niente. Qui su GitHub non si perdono più.
Mandati dal prof il 18/12/2026, presi dal Raspberry.

| Cartella | Cosa riconosce | Classi | Addestrato il | Dataset (sul PC di D'Agostino) | Addestramento |
|---|---|---|---|---|---|
| `best_ncnn_model_Cross3` | la linea (camera linea) | Bi bianco, Di interruzione, Dx verde a destra, Fr doppio verde, In argento, Ln linea, Ro rosso, Sx verde a sinistra | 17/05/2026 | `crociinroaugm7` | `runs/detect/train10` |
| `best_ncnn_model_PalCol3` | le palline (camera arena) | ArGBol argento, BlKBol nera | 10/03/2026 | `PalleColFakeAugm3` | `runs/detect/train` |
| `best_ncnn_model_TrianFull3` | triangoli e porte (camera arena) | Ex uscita, In ingresso, Ro triangolo rosso, Ve triangolo verde | 04/06/2026 | `triinexaugx5` | `runs/detect/train15` |
| `best_ncnn_model_Exit3` | uscita e ingresso (camera arena) | Ex uscita, In ingresso | 17/05/2026 | `ArenaInOut5` | `runs/detect/train11` |

Tutti: **YOLO11n**, immagini **224 x 224**, Ultralytics 8.3.233 (licenza AGPL-3.0, scritta in `metadata.yaml`).

## Sul robot
Ogni versione `ClaudeRob_V<n>` vuole le 4 cartelle dentro di sé (`avvia_ultima_versione.sh` le ricopia da `/home/pi` se mancano o
sono vuote). Per ricopiarle da qui, dentro la cartella della versione:
```
for m in Cross3 PalCol3 TrianFull3 Exit3; do
  mkdir -p best_ncnn_model_$m
  for f in model.ncnn.param model.ncnn.bin metadata.yaml model_ncnn.py; do
    curl -L -o best_ncnn_model_$m/$f https://raw.githubusercontent.com/Giooooonni93/Robocassano27/main/Modelli_YOLO/best_ncnn_model_$m/$f
  done
done
md5sum best_ncnn_model_*/model.ncnn.bin
```
I numeri giusti (se uno è diverso, il file è rovinato):
```
401f1bcf62081308b997a280b9e2e880  best_ncnn_model_Cross3/model.ncnn.bin
f08e5e9cd3d857f6dc75084fd1b91fab  best_ncnn_model_PalCol3/model.ncnn.bin
d6f51e24af38390c254116ca582765e3  best_ncnn_model_TrianFull3/model.ncnn.bin
90276a70210d9ed745bbaaace4d98bac  best_ncnn_model_Exit3/model.ncnn.bin
```

## Per migliorarli
Il formato NCNN serve solo a **usare** i modelli, non a **riaddestrarli**. Per riaddestrarli servono, dal PC di D'Agostino
(`C:\Users\gbdag\`): i pesi `ResNet50\runs\detect\train10`, `train`, `train15`, `train11` (cartella `weights\best.pt`) e i dataset
`yolo_IA\datasets\crociinroaugm7`, `PalleColFakeAugm3`, `triinexaugx5`, `ArenaInOut5` (immagini, etichette e `data.yaml`).
In alternativa si parte da foto nuove della nostra pista (`SALVA_FOTO` acceso dal BIOS: il robot salva le immagini 224 x 224 che dà a YOLO).
