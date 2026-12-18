```text
  .-=================================================================================-.
  |                                                                                   |
  |      ____  ____  ____  ____  _________   __________ ___    _   ______ ___  _____  |
  |     / __ \/ __ \/ __ )/ __ \/ ____/   | / ___/ ___//   |  / | / / __ \__ \/__  /  |
  |    / /_/ / / / / __  / / / / /   / /| | \__ \\__ \/ /| | /  |/ / / / /_/ /  / /   |
  |   / _, _/ /_/ / /_/ / /_/ / /___/ ___ |___/ /__/ / ___ |/ /|  / /_/ / __/  / /    |
  |  /_/ |_|\____/_____/\____/\____/_/  |_/____/____/_/  |_/_/ |_/\____/____/ /_/     |
  |                                                                                   |
  |        -=[  RoboCup Junior  :::  Rescue Line  :::  Cassano allo Ionio  ]=-        |
  |                                                                                   |
  |      [ ClaudeRob V72.2 ]    [ 189 FIX ]     [ una scatola nera alla volta ]       |
  `-=================================================================================-'
```

<p align="center">
  <img src="immagini/banner.svg" alt="RoboCassano – RoboCup Junior Rescue Line" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/RoboCup%20Junior-Rescue%20Line-1f8a70" alt="RoboCup Junior Rescue Line">
  <img src="https://img.shields.io/badge/codice-ClaudeRob%20V72.2-0d1b2a" alt="Versione ClaudeRob V72.2">
  <img src="https://img.shields.io/badge/FIX-189-d64545" alt="189 correzioni">
  <img src="https://img.shields.io/badge/Raspberry%20Pi-5-c51a4a?logo=raspberrypi&logoColor=white" alt="Raspberry Pi 5">
  <img src="https://img.shields.io/badge/Python-3-3776ab?logo=python&logoColor=white" alt="Python 3">
  <img src="https://img.shields.io/badge/simulatore-V32-6b7280" alt="Simulatore V32">
</p>

<p align="center">
  <b>Un robot che segue la linea, supera ostacoli, rampe e altalena, entra nella zona di evacuazione,<br>
  porta in salvo le vittime e trova l'uscita. Da solo.</b>
</p>

---

## 🧪 V72 · 200 gare nel simulatore (Gioele)

Sulle stesse 100 mappe (una gara per mappa e per versione, 200 in tutto) la [V72](ClaudeRob_V72/) di Gioele arriva in fondo
**81 volte** contro le 55 della V71: tiene tutti i 55 arrivi di prima e gli urti scendono da 292 a 195 (simulatore V33). Il 15/12 sul robot vero:
palline 3 su 3, ostacolo e altalena superati, uscita subito dopo l'ultima pallina. È la base della **V72.1**.

[Rapporto completo](docs/Prove_V72/README.md) · [Le 200 run commentate](docs/Prove_V72/Tutte_le_run.md) · [Dati per seme](docs/Prove_V72/confronto.csv)

## 🤖 Il robot

<img src="immagini/robot_3d.png" alt="Il robot RoboCassano in 3D" width="360" align="right">

| | |
|---|---|
| **Cervello** | Raspberry Pi 5 |
| **Occhi** | 2 camere (linea + arena) con reti neurali **YOLO** |
| **Sensi** | Arduino Nano con 3 laser **VL53L1X**, giroscopio **BNO055**, switch |
| **Gambe** | 4 servo digitali DS04-NFC a rotazione continua (360°), uno per ruota |
| **Mani** | braccio con servo DM996 e pinza per le vittime (palline argento e nera) |
| **Misure** | 15,6 cm di larghezza, ~20 cm di lunghezza |
| **Memoria** | una **scatola nera** che registra tutto, 10 volte al secondo |
| **Corpo** | pezzi stampati in 3D su tre livelli ([`Meccanica_STL/`](Meccanica_STL/)) |
| **Energia** | LiPo 3S 11,1 V 2200 mAh e 3 convertitori buck |

<br clear="right">

<p align="center">
  <img src="immagini/foto_robot/fianco.jpg" alt="Il robot RoboCassano visto di fianco" width="45%">
  <img src="immagini/foto_robot/davanti_pinza.jpg" alt="Il robot RoboCassano visto da davanti, con la pinza" width="45%">
</p>

## 🏁 Una gara, dall'inizio alla fine

```mermaid
flowchart LR
    A([Partenza]) --> B[Seguilinea<br/>verdi, incroci,<br/>ostacolo, rampa]
    B --> C[Ingresso<br/>striscia argento]
    C --> D[Zona di evacuazione<br/>vittime nei triangoli]
    D --> E[Uscita<br/>striscia nera]
    E --> F[Altalena]
    F --> G([Linea rossa:<br/>arrivo!])
```

## 🔬 Il nostro metodo: la scatola nera

Ogni gara vera lascia una **scatola nera**: laser, giroscopio, motori, quello che vede YOLO, le foto delle camere.
Ogni correzione nasce da lì, mai da un'idea a caso:

```mermaid
flowchart LR
    R[🤖 Gara vera] --> S[📦 Scatola nera]
    S --> C[🔍 Causa fisica<br/>secondo per secondo]
    C --> M[🖥️ Riprodotta nel<br/>simulatore]
    M --> F[🛠️ Correzione<br/>FIX n]
    F --> P[✅ Prova prima/dopo]
    P --> R
```

Dal primo programma della squadra a oggi: **189 correzioni** (FIX), ognuna con il suo perché, raccontate nel
[`CHANGELOG`](ClaudeRob_V72.2/CHANGELOG.md).

## 👥 La squadra

| | Chi | Ruolo |
|---|---|---|
| 🧑‍🏫 | **Prof. Giovanni Vaccaro** | capo squadra: decide, controlla, approva |
| 👨‍🎓 | **Battista** | programmatore, ex modder in HEX, compositore musicale e DJ house. Gestisce la parte del seguilinea e altalena. P.s rimane sempre un tipo retro in tutto  |
| 👨‍🎓 | **Gioele** | zona di evacuazione: ingresso, vittime, uscita |
| 🛠️ | **Gabriel** | il tuttofare: disegno 3D, elettronica e meccanica del robot. Se un pezzo esiste, probabilmente l'ha disegnato, saldato o avvitato lui |
| 🚜 | **Antonio** | l'assemblatore: monta e smonta il robot con metodi da officina di campagna. Non conosce la parola "delicato", ma i pezzi alla fine stanno su. Il suo motto: *"se un pezzo non entra, non è il pezzo sbagliato: è che non hai spinto abbastanza"* |
| 📂 | **Giuseppe** | il custode delle "carte": iscrizioni, documenti di gara e tutto quello che va consegnato in ordine e in tempo |
| 🧠 | **Claude** | l'ingegnere del software: propone e prova le correzioni |
| 🔧 | **Shuri** | il collaudo: prova ogni versione e analizza le scatole nere ([chi è](Laboratorio%20Shuri/CHI_E_SHURI.md)) |

Lavoriamo con persone e agenti di intelligenza artificiale insieme, ma con una regola:
**il robot è nostro, e ogni modifica la deve saper spiegare chi la propone.**

## 📈 Sul campo

| Data | Versione | Com'è andata |
|---|---|---|
| 5 novembre 2026 | V36 | percorso completo, arrivo a 429 s |
| 6 novembre 2026 | V38 | percorso completo, arrivo a **376 s**, **3 vittime su 3**, altalena superata |
| 9 novembre 2026 | **V40** | percorso completo, arrivo a 388 s, **3 vittime su 3**, uscita in 64 s, altalena superata |
| 12 novembre 2026 | V43 | percorso completo, **3 vittime su 3**, uscita in 10 s, arrivo a 547 s (8 LoP nel seguilinea) |
| 12 novembre 2026 | V46 | arrivo a **519 s**, uscita in 49 s, 4 LoP (le due argento attaccate viste come una pallina sola) |
| 13 novembre 2026 | V48 | arrivo a 464 s, **3 vittime su 3**; il verde in fondo alla discesa diventa il FIX 115 |
| 16 novembre 2026 | V51–V52 | camera della linea tarata in modo sicuro: arrivo a 391 s e poi a **325 s**, **3 vittime su 3**, uscita in 13 s |
| 23 novembre 2026 | V56–V57 | arrivo a 526 s e 505 s fermo **sopra la linea rossa**, **3 vittime su 3**; rotonda in cima alla salita ancora da sistemare |
| 24 novembre 2026 | V58 | **pista nuova**: l'ostacolo veniva preso per una rampa (→ V59) |
| 26 novembre 2026 | V59–V62 | robot sul muso dopo l'altalena, scatola dell'ostacolo presa per l'ingresso, salti della bussola: corretti uno alla volta; con la V62 **3 vittime su 3** in tutte le run arrivate in arena |
| 1 dicembre 2026 | V63 | Arduino sempre collegato, ostacolo e altalena superati, **3 vittime su 3**; l'uscita dall'arena troppo lenta e la linea sbagliata subito fuori diventano la V64 |
| 3-4 dicembre 2026 | V64 | camera della linea nuova (lente Wide): stesso campo visivo; ostacolo superato 3 volte su 3, ma con un giro largo (16-23 s); il 3/12 la camera arena si è fermata e ha bloccato il programma |
| 10 dicembre 2026 | V64 | **Arduino Nano ESP32** al posto della Nano: funziona, ma è alimentata dallo switch: la cabina parte solo con lo switch acceso e a ogni LoP la scheda si riavvia; uscita dall'arena di 2 minuti per un riavvio sulla striscia nera |
| 10-11 dicembre 2026 | V70 | **BIOS del robot** all'accensione (versione, interruttori, F2 per tornarci); la Nano ESP32 si scollega ancora allo switch spento |
| 14 dicembre 2026 | V71, V72 | sketch V5 della Nano ESP32: bussola sempre a 0 e uno STOP ogni 1,2 s, ostacolo "super indeciso" (→ sketch V6) |
| 15 dicembre 2026 | **V72** | con lo sketch V6: ostacolo e altalena superati, **3 vittime su 3**, uscita subito dopo l'ultima pallina (Gioele); uscita dall'arena ancora lenta (2 minuti e mezzo); un raggio di sole durante la taratura ha accecato la camera della linea (→ V72.1) |
| 18 dicembre 2026 | V72.1 | palline 3 su 3 e altalena superata, ma 11 "incroci senza verde" finti (la camera grandangolare vede il bordo del robot) e la seconda argento lasciata 37 cm prima del verde (→ V72.2) |
| prossima prova | **V72.2** | 🔜 niente falsi incroci dal bordo del robot, pallina lasciata solo vicino al triangolo |
| prove a squadre | **V70** | 🔜 comunicazione con il robot compagno (SuperTeam, dalla V67): Wi-Fi, Bluetooth e **LEGO SPIKE** (Pybricks); dal BIOS: pagina SuperTeam e prova di collegamento; guida in inglese per l'altra squadra (`SQUADRA_LEGGIMI.md`) |

Nel simulatore V32 ogni versione nuova viene confrontata con quella prima dal **controllo automatico** a ogni pull request
(pista della scuola a piastrelle con ponte, tunnel e altalena, e i campi RoboCup di prova). La V64, nell'arena con ingresso
e uscita sullo stesso muro, esce prima della V63 e non si blocca più quando arriva all'ingresso di sbieco.

## 📁 Cosa c'è qui

| Cartella | Cosa c'è |
|---|---|
| [`docs/TDP_2027/`](docs/TDP_2027/LEGGIMI.md) | **il Team Description Paper 2027** (Word + PDF), compilato sul modello ufficiale; in giallo i dati da completare |
| [`docs/Confronto_con_i_campioni.md`](docs/Confronto_con_i_campioni.md) | **stiamo lavorando nel modo giusto?** Confronto con i campioni del mondo 2024 (Overengineering²): metodo, linea, arena, alimentazione, documenti |
| [`SCHEMA_DEL_SISTEMA.md`](SCHEMA_DEL_SISTEMA.md) | **il sistema tutto insieme, in 7 diagrammi**: pezzi e collegamenti, programma sul Raspberry, la gara fase per fase, i 4 YOLO, come si addestra YOLO, il giro della squadra |
| [`ClaudeRob_V72.2/`](ClaudeRob_V72.2/) | il codice del robot (ultima versione). Sul Raspberry parte da solo con l'ultima versione copiata |
| [`ClaudeRob_V72/`](ClaudeRob_V72/) · [`docs/Prove_V72/`](docs/Prove_V72/README.md) | la V72 di Gioele (FIX 180-183) e il suo rapporto delle 200 gare nel simulatore V33 |
| [`ISTRUZIONI_PROVE.md`](ISTRUZIONI_PROVE.md) | **come si fa una prova del robot**, in una pagina: BIOS, controllo dei pezzi, versione, LoP, scatole nere |
| [`INTERRUTTORI_SPIEGATI.md`](INTERRUTTORI_SPIEGATI.md) | **gli interruttori spiegati semplici**, con un esempio da ACCESO e uno da SPENTO e le regole delle LoP (le stesse del BIOS, tasto I) |
| [`INTERRUTTORI.md`](INTERRUTTORI.md) | tutti i `True` / `False` di `ViennaDataConf.py`, con cosa fanno (si cambiano dal BIOS); si rifà con `Strumenti_prove_Claude/elenco_interruttori.py` |
| `ClaudeRob_V39/` … [`ClaudeRob_V72.1/`](ClaudeRob_V72.1/) | le versioni precedenti, tenute per i confronti nel simulatore (la storia di tutte è nel [`CHANGELOG`](ClaudeRob_V72.2/CHANGELOG.md)) |
| [`ClaudeRob_Simulatore_V32/`](ClaudeRob_Simulatore_V32/) | il simulatore (Python 3 + `numpy` + `opencv-python`), con la pista della scuola **a piastrelle**: ponte sopra il tunnel, rampe di 21°, altalena, luci e ombre, cono vero del laser ([mappa](ClaudeRob_Simulatore_V32/mappa_scuola.png)) |
| [`ClaudeRob_Simulatore_V31/`](ClaudeRob_Simulatore_V31/) | il simulatore precedente, tenuto per i confronti |
| [`YOLO/`](YOLO/LEGGIMI.md) · [`Modelli_YOLO/`](Modelli_YOLO/LEGGIMI.md) | il laboratorio per migliorare YOLO (foto dalle scatole nere, etichette, addestramento, prova contro Cross3) e i 4 modelli di gara |
| [`Strumenti_prove_Claude/`](Strumenti_prove_Claude/) | prove automatiche di porte e altalena nel simulatore |
| [`Laboratorio Shuri/`](Laboratorio%20Shuri/) | gli strumenti di Shuri: batteria di prove, analisi delle scatole nere, ultimo rapporto |
| [`ScatoleNere/`](ScatoleNere/) | le scatole nere delle gare vere e la foto dell'arena dall'alto |
| [`Meccanica_STL/`](Meccanica_STL/) | i pezzi stampati in 3D del robot (millimetri), compreso il braccio, e **`esploso_robot.html`**: il robot in 3D che si smonta (doppio clic) |
| [`Meccanica_STL/componenti/`](Meccanica_STL/componenti/) | i componenti in 3D semplificato: servo DS04-NFC e DM996, LiPo, buck, Arduino Nano, PCA9685, Raspberry Pi 5, relè |
| [`immagini/`](immagini/) | il banner, il robot in 3D e le [foto del robot vero](immagini/foto_robot/) |
| [`.claude/skills/anatomia/`](.claude/skills/anatomia/) | la skill **anatomia**: chiedete a Claude *"smontami il sistema dei laser"* e vi spiega ogni pezzo, nel robot e nel codice |
| [`COME_LAVORARE.md`](COME_LAVORARE.md) | **per chi entra nella squadra**: GitHub, regole delle versioni, prove nel simulatore |
| [`CLAUDE.md`](CLAUDE.md) | regole del progetto, storia delle versioni e cose da fare (lo legge Claude Code) |
| [`Raspberry/`](Raspberry/) | l'avvio del robot: il **BIOS** (`bios.py`, schermata blu all'accensione: versione e interruttori) e gli script che fanno partire l'ultima versione copiata sul Raspberry |
| `Aggiorna da GitHub.command` | doppio clic sul Mac: aggiorna la cartella `02_Robotica` con l'ultima versione |

## 🚀 Provare il robot nel simulatore

```
pip3 install numpy opencv-python
cd Strumenti_prove_Claude
python3 gira.py ../ClaudeRob_V72.2 prova scuola_nuova 480 seme=1
```

E per vederlo muoversi nel browser:

```
cd ../ClaudeRob_Simulatore_V32
python3 crea_replay.py prova.html replay_prova.json:"Prova V72.2"
```

---

<p align="center">
  <sub>Fatto a Cassano allo Ionio, una scatola nera alla volta. 🖤🟩</sub>
</p>
