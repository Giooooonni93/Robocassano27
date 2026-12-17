# Come si fa una prova del robot (una pagina)

Da seguire **ogni volta**, nell'ordine. Se un punto non va, **ci si ferma lì** e si chiede (al prof o a Claude), con una foto
dello schermo.

## 1. Prima di accendere
- Batteria carica, cavi flat delle camere infilati dritti, cavo USB della Nano attaccato bene.
- Robot **fermo e in piano**. Lo switch: **spento**.

## 2. Accensione: il BIOS (schermata blu)
- Parte da solo. **Premi un tasto** durante il conto alla rovescia per entrare nel menu.
- In alto a destra deve esserci la versione del BIOS (oggi **v1.7**).

## 3. Controllo dei pezzi (menu **4**) — con lo switch ACCESO
Con il nostro cablaggio la Nano si accende solo con lo switch: accendi lo switch, aspetta 3 secondi, poi **4**.

| Riga | Deve dire | Se no |
|---|---|---|
| ARDUINO | `[ OK ]` e circa **50 righe al secondo** | sketch non caricato o cavo USB |
| laser sinistro / davanti / destro | una **distanza in cm** (non 0) | il laser che dice 0: fili XSHUT (sinistro **D8**, davanti D6, destro D5), SDA/SCL |
| rotta / rollio / beccheggio | **cambiano** se giri o inclini il robot con le mani | BNO055: fili, oppure sketch vecchio |
| riavvii dei sensori | **0**, o un numero che non sale | un sensore che si spegne: fili |
| CAMERE | `[ OK ]` **2 camere viste** | cavo flat della camera che manca (a Raspberry **spento**) |

Il **R** rifà il controllo. Solo quando è tutto a posto si va avanti.

## 4. La versione
- Menu **1 Avvia una versione** → la versione da provare (quella del prof). Controlla l'**impronta** con quella scritta su GitHub.
- Se una funzione nuova va peggio: menu **2 Interruttori**, la spegni, **S** per salvare. Il codice non si tocca.

## 5. Durante la prova
- Il robot parte quando accendi lo switch. **LoP**: spegni lo switch, rimetti il robot, **posalo fermo**, riaccendi.
- Per fermare il programma e tornare al BIOS: **Ctrl+B** (oppure F2; dal Mac **fn+F2**).
- Non toccare cavi o sensori mentre il robot è acceso.

## 6. Dopo la prova
- Le scatole nere sono in `~/OneDrive/ScatolaNera/` (`run_data_ora_V<n>.jsonl`). Mandale **zippate** al prof, scrivendo
  **cosa avete visto** (es. "all'ostacolo gira avanti e indietro", "all'uscita sbatte").
- Una run di 1 secondo non serve: è stata un'accensione senza partenza.

## Quale sketch sulla Nano ESP32
L'ultimo è in `Arduino/` (la cartella con il numero più alto, oggi **InoSensorRobusto2_ESP32_V6**). Si apre nell'IDE
(scheda "Arduino Nano ESP32"), **Verifica**, **Carica**, poi di nuovo il punto 3.
