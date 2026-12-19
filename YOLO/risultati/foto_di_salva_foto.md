# Le foto 224 x 224 di SALVA_FOTO (cartella `OneDrive/Incroci`, 19/12)

Il prof ha mandato la cartella `OneDrive/Incroci` presa dalla copia della cartella `pi` sul Mac. È **incompleta**: 21.611 file, di cui
278 vuoti e 2 rotti (non scaricati del tutto), e niente dopo il 15/12. Sono le foto esatte che il robot dà a YOLO (224 x 224),
non le miniature 176 x 104 delle scatole nere. Nel nome c'è cosa diceva YOLO in quel momento (`SalvaFoto`, `ViennaClsWebCam.py`):

| Prefisso | Da dove | Foto |
|---|---|---|
| `Ln`, `Bi`, `In`, `Sx`, `Dx`, `Di`, `Ro`, `Fr` | camera linea, Cross3 (`VerificaVerde`) | 9.784 |
| `ARENA`, `TRI` | camera arena, TrianFull3 (`CercaPortaTri`) | 7.516 |
| `PALLE`, `PAL`, `VIT-0`, `VIT-1` | camera arena, PalCol3 (`PallinaNuova`) | 3.977 |
| `EXIT` | camera arena, Exit3 (`VerificaUscita`, `TipoPorta`, `PorteViste`) | 56 |

Quasi tutte sono di maggio-giugno 2026 (pista vecchia; Cross3 è del 17/05, TrianFull3 del 04/06). Dal 08/10 al 15/12 sono circa
3.300, con nomi nuovi (`...Cross20261210_100919_165185.jpg`); dal 03/12 (lente Wide) circa 380. `SalvaFoto` ne salva una ogni 0,5 s
per classe: le gare di dicembre ne avrebbero date molte di più, quindi sul robot (o su OneDrive) ce ne sono altre.

## I verdi con la lente Wide

Il rapporto delle scatole nere diceva: con la lente Wide YOLO vede i verdi 3 volte meno spesso. Controllato su queste foto
(verde cercato coi colori, HSV, nella parte bassa dell'immagine): dal 03/12, su 211 foto della linea, i verdi veri che YOLO non
dice sono **0**. Il "verde" trovato nelle altre è il **bordo del robot in basso**, che con la lente Wide appare verdastro (lo stesso
"sorriso" del FIX 188). Quindi a dicembre i verdi erano meno perché nelle prove c'erano meno incroci, non perché YOLO li perde.

![verdi](verdi_lente_wide_foto224.jpg)

## La camera arena e l'uscita

Le 10 foto `EXIT` da novembre a dicembre: quando l'uscita è davanti alla camera Exit3 la riconosce (12/11 `Ex` 0,89; 26/11 `In`
0,68). A dicembre la camera guardava muri e triangoli: l'uscita non era nell'immagine. Il problema dell'uscita lenta è più
dove guarda il robot (e le immagini bruciate davanti ai muri bianchi) che il modello.

![exit](exit3_foto224_nov_dic.jpg)

## A cosa servono

- **Riaddestrare Cross3 per la pista nuova**: sono foto vere a piena risoluzione, già con un'etichetta (quella di YOLO, da
  controllare). Servono quelle di dicembre complete: copiarle dal robot (`/home/pi/OneDrive/Incroci/`, solo i nomi `*Cross202612*`).
- **Arena**: le foto `ARENA`, `TRI`, `PALLE` dicono cosa vede davvero la camera arena; utili per PalCol3 e TrianFull3.
- Il riaddestramento di Cross3 partendo dai modelli della cartella pi (`modelli_del_raspberry.md`) con le 3.279 foto di dicembre
  delle scatole nere non è stato finito (8 ore sul computer di Claude, senza scheda grafica): meglio con più foto vere.
