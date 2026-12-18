# Come funziona il sistema RoboCassano (dicembre 2026)

Una pagina per vedere **tutto insieme**: il robot (pezzi e collegamenti), il programma in gara, l'intelligenza
artificiale (YOLO) e come la squadra lavora con Claude, Shuri, il simulatore e GitHub.

È aggiornata alla **ClaudeRob V72.2** (18/12/2026). Parte dal TDP 2026 della squadra di Vienna (schema elettrico e
diagramma dell'arena) e aggiunge tutto quello che è cambiato dopo. I diagrammi sono scritti in Mermaid: GitHub li
disegna da solo e per cambiarli basta modificare il testo.

1. [Il robot: i pezzi e i collegamenti](#1-il-robot-i-pezzi-e-i-collegamenti)
2. [Il programma sul Raspberry](#2-il-programma-sul-raspberry)
3. [La gara, fase per fase](#3-la-gara-fase-per-fase)
4. [I quattro modelli YOLO](#4-i-quattro-modelli-yolo)
5. [Come si addestra YOLO (prima e adesso)](#5-come-si-addestra-yolo-prima-e-adesso)
6. [Il giro della squadra: dalla gara alla versione nuova](#6-il-giro-della-squadra-dalla-gara-alla-versione-nuova)
7. [Tutto insieme](#7-tutto-insieme)

---

## 1. Il robot: i pezzi e i collegamenti

Tre piani: **1** batteria e buck, **2** le due PCA9685 e l'Arduino, **3** Raspberry e relè.

```mermaid
flowchart LR
    BAT["🔋 LiPo 3S 2200 mAh<br/>11,1 V"] --> SW1["interruttore<br/>generale"]
    SW1 --> B1["buck XL4015 n.1"] & B2["buck XL4015 n.2"] & B3["buck XL4015 n.3"]
    B1 --> RPI["🧠 Raspberry Pi 5<br/>8 GB"]
    B2 --> PCAM["PCA9685 0x41<br/>(ruote)"]
    B3 --> PCAB["PCA9685 0x40<br/>(braccio e pinza)"]

    subgraph OCCHI["Occhi"]
        CL["📷 camera LINEA<br/>PiCamera 3 Wide, guarda in basso<br/>440 x 260, 20 foto/s"]
        CA["📷 camera ARENA<br/>PiCamera 3 Wide, inclinata<br/>440 x 260"]
    end
    CL -- "cavo flat" --> RPI
    CA -- "cavo flat" --> RPI

    subgraph SENSORI["Sensori (Arduino)"]
        NANO["Arduino Nano ESP32<br/>sketch V6"]
        LS["laser VL53L1X<br/>sinistro"] --> NANO
        LF["laser VL53L1X<br/>davanti"] --> NANO
        LD["laser VL53L1X<br/>destro"] --> NANO
        IMU["giroscopio BNO055<br/>beccheggio, rollio, rotta"] --> NANO
    end
    NANO -- "USB seriale 230400<br/>laser, assetto, switch" --> RPI
    BISW["Bi-Switch<br/>(start / LoP)"] -. "5 V dell'USB: a ogni LoP<br/>la Nano riparte" .-> NANO

    RPI -- "I2C" --> PCAM
    RPI -- "I2C" --> PCAB
    PCAM --> R["4 servo digitali DS04-NFC<br/>a rotazione continua (360°)<br/>(uno per ruota)"]
    PCAB --> ARM["servo DM996<br/>braccio"]
    PCAB --> PINZA["servo della pinza"]
    FC["finecorsa<br/>pallina nella pinza"] --> RPI
    RPI -- "GPIO" --> RELE["relè"] --> LED["💡 LED sotto il muso<br/>(luce per la camera linea)"]
    RPI -- "schermo / VNC" --> CAB["🖥️ BIOS e cabina<br/>di pilotaggio"]
```

| Pezzo | A cosa serve | Dove si vede nel programma |
|---|---|---|
| Camera linea | la linea, i verdi, gli incroci, l'argento, il rosso | `ViennaClsWebCam.py` (`VerificaVerde`), `RwdFoto.py` (`InseguitoreIA`) |
| Camera arena | palline, triangoli, porte | `ViennaClsWebCam.py`, `RwdFoto.py` (`ArenaAI`, `TrovaUscitaArena`) |
| 3 laser | ostacolo, muri dell'arena, porte, triangolo allo scarico | `ViennaClsRobot.py` (`LaserVeri`, `FrontaleFiltrato`) |
| BNO055 | svolte in gradi, rampe, altalena, robot "sul muso" | `ViennaClsRobot.py` (`GetGyro`, `Gira`, `Pendenza`) |
| Bi-Switch | avvio e LoP (lo switch spento ferma i motori) | `RwdFoto.py` (`SwitchConfermatoSpento`), scatola nera "STOP n" |
| 2 PCA9685 | ruote (0x41) e braccio con pinza (0x40) | `ViennaClsRobot.py` |

---

## 2. Il programma sul Raspberry

All'accensione parte il **BIOS**, che fa partire la versione di gara. Il programma di gara è `RwdFoto.py`; gli altri
file sono i suoi "aiutanti" (i nomi non cambiano mai).

```mermaid
flowchart TB
    ACC["accensione del Raspberry"] --> AUTO["autostart di labwc<br/>(terminale 120 x 40, UTF-8)"]
    AUTO --> BIOS["bios.py<br/>schermata blu, 5 s per scegliere<br/>interruttori, versioni, controllo dei pezzi"]
    BIOS --> AVV["avvia_ultima_versione.sh<br/>sceglie la ClaudeRob_V più alta<br/>controlla i 4 modelli YOLO"]
    AVV --> GARA["~/ClaudeRob_GARA → ClaudeRob_V72.2<br/>avvia.sh → RwdFoto.py"]

    subgraph PROG["RwdFoto.py (il programma di gara)"]
        CICLO["ciclo principale<br/>protetto da Protetto(...):<br/>un errore non ferma la gara"]
    end
    GARA --> CICLO

    CONF["ViennaDataConf.py<br/>tutti i parametri e gli interruttori<br/>+ impostazioni.json (dal BIOS)"] --> CICLO
    ROBOT["ViennaClsRobot.py<br/>motori, laser, giroscopio<br/>thread dell'Arduino"] <--> CICLO
    WEB["ViennaClsWebCam.py<br/>2 camere + 4 modelli YOLO (NCNN)<br/>+ controlli coi colori (OpenCV)"] <--> CICLO
    CICLO --> MON["ViennaMonitor.py<br/>SCATOLA NERA: un file .jsonl per gara<br/>10 righe al secondo + eventi + foto piccole"]
    MON --> CABINA["ViennaCabina.py<br/>cabina di pilotaggio nel terminale"]
    MON --> FILE[("~/OneDrive/ScatolaNera/<br/>run_..._V72.2.jsonl")]
    WEB -. "SALVA_FOTO" .-> FOTO[("~/OneDrive/Incroci/<br/>foto 224 x 224 della linea")]
    SQ["ViennaSquadra.py<br/>compagno SuperTeam (spento di solito)"] <--> CICLO
```

**Una decisione alla volta**: il robot fa una foto con la camera della linea e la passa a YOLO (Cross3). La risposta
(per esempio "verde a sinistra") viene ricontrollata coi colori (`VerdiGeometria`: il verde è *prima* o *dopo*
l'incrocio?). Poi il programma comanda i motori e controlla con il giroscopio e i laser che la manovra sia riuscita.

---

## 3. La gara, fase per fase

Aggiornato rispetto al diagramma del TDP: ci sono l'ostacolo, l'altalena, le LoP, la ricerca libera e i controlli
aggiunti dalla V40 alla V72.2 (tra parentesi i FIX principali).

```mermaid
flowchart TB
    START(["switch acceso"]) --> TARA["taratura della camera linea<br/>(LED, esposizione, soglia del nero;<br/>col sole: scartata, FIX 120/184)"]
    TARA --> SEGUI

    subgraph LINEA["SEGUILINEA (InseguitoreIA)"]
        SEGUI["foto → YOLO Cross3"] --> CLS{"che cosa vedo?"}
        CLS -- "Ln linea" --> STERZO["sterzo verso la linea"] --> SEGUI
        CLS -- "Sx / Dx / Fr verde" --> GEO{"colori: verde PRIMA<br/>dell'incrocio?"}
        GEO -- "sì" --> SVOLTA["svolta col giroscopio<br/>(in salita/discesa: prima finisco la rampa)"] --> SEGUI
        GEO -- "no, è dopo" --> STERZO
        CLS -- "Di interruzione" --> VUOTO["vado dritto nel vuoto<br/>fino alla linea (FIX 116)"] --> SEGUI
        CLS -- "Bi niente linea" --> CERCO["cerco la linea<br/>a destra e a sinistra"] --> SEGUI
        SEGUI -- "laser davanti vicino" --> OST["OSTACOLO: lo aggiro<br/>(rampa? bordo? FIX 142/148/157)"] --> SEGUI
        SEGUI -- "beccheggio che salta" --> ALT["ALTALENA / rampa<br/>(sul muso: ruote davanti indietro, FIX 146)"] --> SEGUI
        CLS -- "In argento" --> ARG{"è davvero l'ingresso?<br/>laser vede l'arena, non è la scatola<br/>(FIX 111/147)"}
        ARG -- "no" --> SEGUI
        CLS -- "Ro rosso" --> ROSSA(["FINE: fermo sopra<br/>la linea rossa (FIX 127)"])
    end

    ARG -- "sì" --> INGR["INGRESSO: centro sulla porta<br/>e entro (laser + camera)"]

    subgraph ARENA["ARENA (ArenaAI)"]
        INGR --> CERCA["giro e guardo con la camera arena<br/>YOLO PalCol3: argento / nera"]
        CERCA -- "pallina" --> CONF2{"confermata?<br/>(seconda foto + colore, FIX 130)"}
        CONF2 -- "sì" --> PRESA["mi avvicino, braccio giù,<br/>pinza chiusa, finecorsa"]
        CONF2 -- "no" --> CERCA
        PRESA --> TRI["cerco il triangolo<br/>YOLO TrianFull3: verde (argento) / rosso (nera)"]
        TRI --> SCAR["accosto col laser filtrato<br/>e scarico (FIX 181/189)"]
        SCAR -- "mancano palline" --> CERCA
        CERCA -- "60 s senza palline / dopo una LoP" --> LIBERA["ricerca libera (FIX 131/132)"] --> CERCA
    end

    SCAR -- "palline finite" --> USC
    subgraph USCITA["USCITA (TrovaUscitaArena)"]
        USC["giro e guardo: YOLO Exit3<br/>nero = uscita, argento = ingresso"] -- "vista" --> VAI["vado alla porta nera"]
        USC -- "non vista" --> MURI["giro dei muri col laser<br/>finché trovo l'apertura"]
        MURI --> VAI
        VAI --> FUORI["passo la striscia nera<br/>e cerco la linea (FIX 153)"]
    end
    FUORI --> SEGUI

    LOP(["LoP: switch spento"]) -. "STOP: motori fermi,<br/>la gara NON ricomincia (FIX 128)" .-> SEGUI
```

---

## 4. I quattro modelli YOLO

Tutti e quattro sono **YOLO11n** in formato **NCNN** (veloce sul Raspberry), immagini 224 x 224. Sono stati addestrati
nel 2026 da D'Agostino e dalla squadra. Copia, classi e controlli in [`Modelli_YOLO/`](Modelli_YOLO/LEGGIMI.md).

```mermaid
flowchart LR
    CL["📷 camera linea"] --> C3["Cross3<br/>Bi · Di · Dx · Fr · In · Ln · Ro · Sx"]
    CA["📷 camera arena"] --> P3["PalCol3<br/>ArGBol (argento) · BlKBol (nera)"]
    CA --> T3["TrianFull3<br/>Ex · In · Ro · Ve"]
    CA --> E3["Exit3<br/>Ex (uscita) · In (ingresso)"]
    C3 --> D1["verdi, incroci, interruzioni,<br/>argento, linea rossa"]
    P3 --> D2["quale pallina prendere"]
    T3 --> D3["dove scaricare"]
    E3 --> D4["da che parte uscire"]
    C3 -. "secondo parere" .-> COL["controlli coi colori<br/>(OpenCV): VerdiGeometria,<br/>colore della pallina, bordo del robot"]
```

YOLO dà un'**ipotesi**; quasi sempre un controllo coi colori o coi laser la conferma prima di muovere il robot. Molti
FIX sono proprio questi controlli: falsi argenti, verdi dopo l'incrocio, pallina nera presa per argento, ecc.

---

## 5. Come si addestra YOLO (prima e adesso)

```mermaid
flowchart TB
    subgraph PRIMA["PRIMA (fino a maggio 2026: D'Agostino)"]
        direction LR
        A1["foto dal robot<br/>(SALVA_FOTO)"] --> A2["Roboflow: riquadri<br/>disegnati a mano + aumenti"]
        A2 --> A3["PC portatile con<br/>scheda grafica NVIDIA (CUDA)"]
        A3 --> A4["best.pt → NCNN"] --> A5["copiato sul robot"]
    end

    subgraph ADESSO["ADESSO (laboratorio YOLO/, dal 18/12/2026)"]
        direction TB
        B1[("scatole nere<br/>(foto piccole 176 x 104)")] --> B3
        B2[("~/OneDrive/Incroci/<br/>foto 224 x 224 di SALVA_FOTO")] -. "da usare" .-> B3
        B3["prepara_foto_pista.py<br/>toglie le foto uguali<br/>ETICHETTE AUTOMATICHE:<br/>verdi coi colori del robot,<br/>il resto con Cross3 se i colori sono d'accordo"]
        B3 --> B4{"sicura?"}
        B4 -- "sì" --> B6
        B4 -- "no" --> B5["controllo a mano<br/>(revisioni.json)"] --> B6
        B6["crea_dataset.py<br/>le gare di PROVA restano fuori"] --> B7["addestra.py<br/>YOLO11n sul computer nel cloud (CPU)<br/>senza specchio destra-sinistra"]
        B7 --> B8["NCNN"] --> B9{"confronta_modelli.py<br/>come il robot, su gare mai viste:<br/>meglio di Cross3?"}
        B9 -- "sì" --> B10["versione nuova del robot<br/>con un interruttore per tornare a Cross3"]
        B9 -- "no" --> B11["più foto / foto migliori<br/>e si riprova"] --> B3
    end
    PRIMA ~~~ ADESSO
```

**Com'è andata il 18/12**: il primo modello fatto così fa l'**82%** delle risposte giuste, contro il **96%** di Cross3.
Quindi resta Cross3. Servono le foto a piena qualità di `SALVA_FOTO` oppure il `best.pt` di Cross3 per ripartire da lì.
Tutti i numeri sono in [`YOLO/LEGGIMI.md`](YOLO/LEGGIMI.md).

---

## 6. Il giro della squadra: dalla gara alla versione nuova

```mermaid
flowchart TB
    G["🏁 prova sulla pista<br/>della scuola"] --> SN["scatola nera<br/>(+ foto, video, appunti del prof)"]
    SN --> GH[("GitHub<br/>ScatoleNere/")]
    GH --> AN["analisi<br/>Claude e i ragazzi:<br/>secondo per secondo"]
    GH --> SH["Shuri (sul Mac, ogni sera)<br/>batteria nel simulatore<br/>+ analisi delle scatole nere"]
    SH --> RAP["SHURI_rapporto.md"] --> AN
    AN --> ISS["issue: V&lt;n&gt; – nome – argomento"]
    ISS --> VER["versione nuova<br/>ClaudeRob_V&lt;n&gt;<br/>[FIX n] + interruttore"]
    VER --> SIM["simulatore V32<br/>prima / dopo"]
    SIM --> PR["pull request"]
    PR --> CK["controllo automatico<br/>controlla_versione.py<br/>confronta_simulatore.py"]
    CK --> PROF{"il prof<br/>controlla e unisce"}
    PROF --> MAC["Mac: Aggiorna da GitHub<br/>(iCloud sui due Mac)"]
    MAC --> RASP["Raspberry: cartella nuova<br/>+ modelli + impronta"]
    RASP --> G
```

Le regole del giro (una versione per modifica, mai toccare quelle consegnate, chi arriva secondo si aggiorna) sono in
[`COME_LAVORARE.md`](COME_LAVORARE.md) e in [`CLAUDE.md`](CLAUDE.md).

---

## 7. Tutto insieme

Il quadro generale: in alto il robot in gara, in basso il laboratorio che lo migliora.

```mermaid
flowchart TB
    subgraph CAMPO["IN GARA (sul robot)"]
        direction LR
        SENS["sensori<br/>2 camere · 3 laser · BNO055 · switch"] --> CERV["Raspberry Pi 5<br/>RwdFoto.py + 4 YOLO + controlli coi colori"]
        CERV --> ATT["attuatori<br/>4 ruote · braccio · pinza · LED"]
        ATT -. "il robot si muove,<br/>i sensori vedono altro" .-> SENS
        CERV --> BB[("scatola nera")]
    end

    subgraph LAB["IN LABORATORIO"]
        direction LR
        ANALISI["analisi delle scatole nere<br/>(Claude, ragazzi, Shuri)"] --> CODICE["versione nuova<br/>ClaudeRob_V..."]
        CODICE --> SIMUL["simulatore"] --> GIT["GitHub<br/>controllo + prof"]
        ANALISI --> IA["laboratorio YOLO<br/>foto → etichette → addestramento → prova"]
        IA --> GIT
    end

    BB --> ANALISI
    GIT --> CERV
```

---

*Fonti: TDP RoboCassano 2026 (squadra dell'europeo di Vienna), `CLAUDE.md`, il codice della ClaudeRob V72.2,
`Modelli_YOLO/LEGGIMI.md`, `YOLO/LEGGIMI.md`. Se cambia un pezzo del robot o una fase della gara, aggiornare anche
questa pagina.*
