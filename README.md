<p align="center">
  <img src="immagini/banner_robot.jpg" alt="RoboCassano – RoboCup Junior Rescue Line" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/RoboCup%20Junior-Rescue%20Line-1f8a70" alt="RoboCup Junior Rescue Line">
  <img src="https://img.shields.io/badge/codice-ClaudeRob%20V72.2-0d1b2a" alt="Versione ClaudeRob V72.2">
  <img src="https://img.shields.io/badge/FIX-189-d64545" alt="189 correzioni">
  <img src="https://img.shields.io/badge/Raspberry%20Pi-5-c51a4a?logo=raspberrypi&logoColor=white" alt="Raspberry Pi 5">
  <img src="https://img.shields.io/badge/Python-3-3776ab?logo=python&logoColor=white" alt="Python 3">
  <img src="https://img.shields.io/badge/YOLO11n-NCNN-7e57c2" alt="YOLO11n in NCNN">
  <img src="https://img.shields.io/badge/simulatore-V32-6b7280" alt="Simulatore V32">
</p>

<p align="center">
  Questo è il repository di <b>RoboCassano</b>, la squadra dell'IISS "Erodoto di Thurii" di Cassano allo Ionio (indirizzo
  Elettronica e robotica) che partecipa alla <a href="https://junior.robocup.org/">RoboCup Junior</a>, categoria
  <a href="https://junior.robocup.org/rcj-rescue-line/">Rescue Line</a>.
</p>

<p align="center"><sub>🇬🇧 <i>Team RoboCassano (Italy), RoboCupJunior Rescue Line: a camera-based robot on a Raspberry Pi 5 with
four YOLO models, a black box for every run and a simulator. Documents in English: <a href="docs/TDP_2027/TDP_RoboCassano27_2027.pdf">Team Description Paper 2027</a>.</i></sub></p>

# 🏁 La gara

<p align="center"><i>
  "La zona del disastro è troppo pericolosa per i soccorritori. Il robot deve compiere la missione di salvataggio da solo,
  senza nessun aiuto umano: deve essere abbastanza robusto e intelligente da attraversare colline, terreno accidentato e
  macerie senza bloccarsi, raggiungere le vittime, portarle con delicatezza nel punto di evacuazione sicuro, uscire dalla
  zona e continuare la missione fino alla fine del percorso."
</i><br><sub>(dallo scenario del regolamento RoboCup Junior Rescue Line)</sub></p>

In pratica il robot deve seguire una **linea nera** con interruzioni, incroci (i **quadrati verdi** dicono da che parte
girare), dossi, **ostacoli**, rampe, tunnel e **altalene**. Alla **striscia argento** entra nella zona di evacuazione,
porta le vittime **argento** nel triangolo **verde** e quella **nera** nel triangolo **rosso**, trova l'**uscita** (striscia
nera) e si ferma sulla **linea rossa** di arrivo. Tutto in 8 minuti, senza telecomando: chi sbaglia di meno vince.

```mermaid
flowchart LR
    A([Partenza]) --> B[Seguilinea<br/>verdi, incroci,<br/>ostacolo, rampa]
    B --> C[Ingresso<br/>striscia argento]
    C --> D[Zona di evacuazione<br/>vittime nei triangoli]
    D --> E[Uscita<br/>striscia nera]
    E --> F[Altalena]
    F --> G([Linea rossa:<br/>arrivo!])
```

# 🤖 Il progetto

<img src="immagini/foto_robot/fianco.jpg" alt="Il robot visto di fianco" width="27%" align="right">
<img src="immagini/foto_robot/sotto.jpg" alt="Il robot visto da sotto, con i quattro servo" width="27%" align="left">

<p align="center">
  Il nostro robot vede tutto con <b>due camere</b>: una guarda la linea, l'altra la zona di evacuazione. Un
  <b>Raspberry Pi 5</b> decide, quattro reti neurali <b>YOLO</b> riconoscono verdi, argento, vittime, triangoli e uscita,
  e ogni risposta dell'IA viene <b>ricontrollata</b> con i colori o con i laser prima di muovere il robot.
</p>

<p align="center">
  Il telaio è nostro, disegnato in Fusion 360 e stampato in 3D. Da ottobre 2026 lavoriamo con un metodo da azienda:
  ogni gara lascia una <b>scatola nera</b>, ogni problema diventa una <b>correzione numerata</b> in una versione nuova,
  provata prima e dopo nel nostro <b>simulatore</b>. Così siamo arrivati alla miglior gara sul nostro campo:
  <b>325 s, 3 vittime su 3</b>.
</p>

<p align="center">
  📄 <a href="docs/TDP_2027/TDP_RoboCassano27_2027.pdf">Team Description Paper 2027</a> ·
  🗺️ <a href="SCHEMA_DEL_SISTEMA.md">Il sistema in 7 diagrammi</a> ·
  📒 <a href="ClaudeRob_V72.2/CHANGELOG.md">Il diario delle versioni</a> ·
  🏆 <a href="docs/Confronto_con_i_campioni.md">Confronto con i campioni del mondo</a>
</p>

<br clear="all">

## 🔩 Componenti

Tutta la struttura è stampata in 3D e disegnata da noi ([`Meccanica_STL/`](Meccanica_STL/), con il robot che si smonta in
3D: [`esploso_robot.html`](Meccanica_STL/esploso_robot.html)). Il resto:

- 1x [Raspberry Pi 5 8 GB](https://www.raspberrypi.com/products/raspberry-pi-5/): il cervello
- 2x [Raspberry Pi Camera Module 3 Wide](https://www.raspberrypi.com/products/camera-module-3/): camera della linea e camera della zona
- 1x [Arduino Nano ESP32](https://store.arduino.cc/products/nano-esp32): legge i sensori e li manda al Raspberry
- 3x laser VL53L1X ([Pololu](https://www.pololu.com/product/3415)): sinistra, davanti, destra
- 1x [BNO055](https://learn.adafruit.com/adafruit-bno055-absolute-orientation-sensor/overview): giroscopio e bussola (beccheggio, rollio, rotta)
- 2x PCA9685 a 16 canali: una per le ruote (0x41), una per braccio e pinza (0x40)
- 4x servo digitali DS04-NFC a rotazione continua, uno per ruota
- 1x servo DM996 per il braccio, 1 servo per la pinza, 1 finecorsa per sentire la pallina
- 3x convertitori XL4015: Raspberry e Arduino, ruote, braccio, ognuno per conto suo
- 1x LiPo Zeee 3S 2200 mAh 50C (11,1 V)
- LED sotto il muso comandati da un relè, e il nostro **Bi-Switch** per partire

<p align="center">
  <img src="immagini/foto_robot/davanti_pinza.jpg" alt="Il robot da davanti, con la pinza" width="32%">
  <img src="immagini/foto_robot/fianco_elettronica.jpg" alt="Il robot di fianco, con l'elettronica" width="32%">
</p>

## 💻 Software

### Il programma di gara
Scritto in **Python** con [OpenCV](https://opencv.org/), NumPy e [Ultralytics YOLO](https://docs.ultralytics.com/).
Il programma di gara è [`RwdFoto.py`](ClaudeRob_V72.2/RwdFoto.py) (circa 4500 righe): seguilinea, incroci, ostacolo,
altalena, ingresso, vittime, uscita, linea rossa. Intorno ci sono i suoi aiutanti: motori e sensori
(`ViennaClsRobot.py`), camere e YOLO (`ViennaClsWebCam.py`), parametri e interruttori (`ViennaDataConf.py`), scatola nera
(`ViennaMonitor.py`). Ogni fase è protetta: un errore nel codice viene scritto, ma non ferma mai la gara.

### Il BIOS e la cabina di pilotaggio
<img src="immagini/bios/2_menu.png" alt="Il BIOS del robot" width="42%" align="right">

All'accensione parte il **BIOS**, una schermata blu da cui si sceglie la versione, si accendono e spengono le
funzioni (ogni correzione ha il suo **interruttore**, spiegato in parole semplici) e si controllano i pezzi. Durante la
gara il terminale diventa una **cabina di pilotaggio**: laser visti dall'alto, assetto, cronometro, le due camere,
le fasi della gara. La stessa schermata riguarda le scatole nere come una moviola.

<br clear="right">

### L'intelligenza artificiale
Quattro modelli **YOLO11n** (224 x 224, formato NCNN per il Raspberry), in [`Modelli_YOLO/`](Modelli_YOLO/LEGGIMI.md):

| Modello | Camera | Cosa riconosce |
|---|---|---|
| Cross3 | linea | linea, bianco, interruzione, verdi (sinistra, destra, dietrofront), argento, rosso |
| PalCol3 | zona | vittime argento e nere |
| TrianFull3 | zona | triangolo verde, triangolo rosso, ingresso, uscita |
| Exit3 | zona | porta d'uscita e porta d'ingresso |

Ogni risposta ha un **secondo parere**: un verde vale solo se i colori dicono che è *prima* dell'incrocio, l'argento apre
la zona solo se il laser vede la zona, una pallina si prende solo se una seconda foto e il colore sono d'accordo. Nel
[laboratorio YOLO](YOLO/LEGGIMI.md) prepariamo le foto dalle scatole nere, le etichettiamo e misuriamo i modelli su gare
che non hanno mai visto: Cross3 risponde giusto nel **96%** delle foto di dicembre.

### Scatola nera, simulatore e Shuri
Ogni gara scrive una **scatola nera** (10 campioni al secondo: laser, giroscopio, motori, YOLO, eventi, foto). Il nostro
[simulatore](ClaudeRob_Simulatore_V32/) riproduce la pista della scuola a piastrelle con ponte, tunnel, altalena, luci e
ombre; **Shuri**, il collaudatore automatico, ogni sera ci fa girare l'ultima versione e scrive un rapporto.
Gioele ha costruito anche un suo simulatore e ha provato la sua [V72](ClaudeRob_V72/) su 200 gare in 100 mappe: arrivi da 55 a **81**, urti da 292 a 195 ([rapporto](docs/Prove_V72/README.md)).

```mermaid
flowchart LR
    R[🤖 Gara vera] --> S[📦 Scatola nera]
    S --> C[🔍 Causa fisica<br/>secondo per secondo]
    C --> M[🖥️ Riprodotta nel<br/>simulatore]
    M --> F[🛠️ Correzione<br/>FIX n]
    F --> P[✅ Prova prima/dopo]
    P --> R
```

## 📈 Sul campo

<p align="center">
  <img src="docs/TDP_2027/sorgenti/tempi.png" alt="Tempi di arrivo delle gare di novembre 2026" width="80%">
</p>

| Data | Versione | Com'è andata |
|---|---|---|
| 10 dicembre 2026 | V64 | **Arduino Nano ESP32** al posto della Nano: funziona, ma è alimentata dallo switch: la cabina parte solo con lo switch acceso e a ogni LoP la scheda si riavvia; uscita dall'arena di 2 minuti per un riavvio sulla striscia nera |
| 10-11 dicembre 2026 | V70 | **BIOS del robot** all'accensione (versione, interruttori, F2 per tornarci); la Nano ESP32 si scollega ancora allo switch spento |
| 14 dicembre 2026 | V71, V72 | sketch V5 della Nano ESP32: bussola sempre a 0 e uno STOP ogni 1,2 s, ostacolo "super indeciso" (→ sketch V6) |
| 15 dicembre 2026 | **V72** | con lo sketch V6: ostacolo e altalena superati, **3 vittime su 3**, uscita subito dopo l'ultima pallina (Gioele); uscita dall'arena ancora lenta (2 minuti e mezzo); un raggio di sole durante la taratura ha accecato la camera della linea (→ V72.1) |
| 18 dicembre 2026 | V72.1 | palline 3 su 3 e altalena superata, ma 11 "incroci senza verde" finti (la camera grandangolare vede il bordo del robot) e la seconda argento lasciata 37 cm prima del verde (→ V72.2) |
| prossima prova | **V72.2** | 🔜 niente falsi incroci dal bordo del robot, pallina lasciata solo vicino al triangolo |
| prove a squadre | **V70** | 🔜 comunicazione con il robot compagno (SuperTeam, dalla V67): Wi-Fi, Bluetooth e **LEGO SPIKE** (Pybricks); dal BIOS: pagina SuperTeam e prova di collegamento; guida in inglese per l'altra squadra (`SQUADRA_LEGGIMI.md`) |

<details>
<summary>Le prove di novembre e inizio dicembre</summary>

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

</details>

Nel simulatore V32 ogni versione nuova viene confrontata con quella prima dal **controllo automatico** a ogni pull request
(pista della scuola a piastrelle con ponte, tunnel e altalena, e i campi RoboCup di prova). La V64, nell'arena con ingresso
e uscita sullo stesso muro, esce prima della V63 e non si blocca più quando arriva all'ingresso di sbieco.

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

## 🏆 Risultati

- **Mondiale Eindhoven 2024** (squadra della scuola): 8° posto su 32 nelle gare in pista
- Nazionale Verbania 2024 · Nazionale Pescara 2025 · **Europeo Bari 2025** · Nazionale Catania 2026 · **Europeo Vienna 2026**
- Sul nostro campo, stagione 2026-27: miglior gara completa **325 s, 3 vittime su 3** (16 novembre 2026)

## 🌍 Perché è tutto pubblico

Come gli [Overengineering²](https://github.com/Overengineering-squared/Overengineering-squared-RoboCup), campioni del
mondo 2024, pensiamo che condividere faccia crescere tutti: codice, simulatore, scatole nere e documenti sono qui per chi
vuole imparare a costruire un robot a camera. Il robot e le idee sono della squadra: se usate qualcosa, citateci.

## 📁 Cosa c'è qui

| Cartella | Cosa c'è |
|---|---|
| [`docs/TDP_2027/`](docs/TDP_2027/LEGGIMI.md) | **il Team Description Paper 2027** (Word + PDF), compilato sul modello ufficiale; in giallo i dati da completare |
| [`docs/REVISIONE_PROGETTO.md`](docs/REVISIONE_PROGETTO.md) | **la revisione di tutto il progetto** (22/12): risultati veri, codice, simulatore, hardware, cosa cambiare |
| [`docs/Analisi_scatole_nere/`](docs/Analisi_scatole_nere/RAPPORTO.md) | **tutte le scatole nere insieme** (173, 21/10-18/12): dove va il tempo, dove si perdono le LoP, salute dei sensori, misure vere per il simulatore; si rifà con `Strumenti_prove_Claude/analizza_tutte_le_scatole.py` |
| [`docs/Confronto_con_i_campioni.md`](docs/Confronto_con_i_campioni.md) | **stiamo lavorando nel modo giusto?** Confronto con i campioni del mondo 2024 (Overengineering²): metodo, linea, arena, alimentazione, documenti |
| [`SCHEMA_DEL_SISTEMA.md`](SCHEMA_DEL_SISTEMA.md) | **il sistema tutto insieme, in 7 diagrammi**: pezzi e collegamenti, programma sul Raspberry, la gara fase per fase, i 4 YOLO, come si addestra YOLO, il giro della squadra |
| [`ClaudeRob_V72.2/`](ClaudeRob_V72.2/) | il codice del robot (ultima versione). Sul Raspberry parte da solo con l'ultima versione copiata |
| [`ClaudeRob_V72/`](ClaudeRob_V72/) · [`docs/Prove_V72/`](docs/Prove_V72/README.md) | la V72 di Gioele (FIX 180-183) e il suo rapporto delle 200 gare nel simulatore V33 |
| [`ISTRUZIONI_PROVE.md`](ISTRUZIONI_PROVE.md) | **come si fa una prova del robot**, in una pagina: BIOS, controllo dei pezzi, versione, LoP, scatole nere |
| [`INTERRUTTORI_SPIEGATI.md`](INTERRUTTORI_SPIEGATI.md) | **gli interruttori spiegati semplici**, con un esempio da ACCESO e uno da SPENTO e le regole delle LoP (le stesse del BIOS, tasto I) |
| [`INTERRUTTORI.md`](INTERRUTTORI.md) | tutti i `True` / `False` di `ViennaDataConf.py`, con cosa fanno (si cambiano dal BIOS); si rifà con `Strumenti_prove_Claude/elenco_interruttori.py` |
| [`ClaudeRob_V72.1/`](ClaudeRob_V72.1/) · [`archivio/`](archivio/LEGGIMI.md) | la versione precedente; le versioni vecchie (V39-V71) e il simulatore V31 sono in `archivio/`, **senza cambiamenti**, per i confronti (la storia di tutte è nel [`CHANGELOG`](ClaudeRob_V72.2/CHANGELOG.md)) |
| [`ClaudeRob_Simulatore_V32/`](ClaudeRob_Simulatore_V32/) | il simulatore (Python 3 + `numpy` + `opencv-python`), con la pista della scuola **a piastrelle**: ponte sopra il tunnel, rampe di 21°, altalena, luci e ombre, cono vero del laser ([mappa](ClaudeRob_Simulatore_V32/mappa_scuola.png)) |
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
| `Pulizia 02_Robotica.command` | doppio clic sul Mac: mette nel Cestino le scatole nere simulate e le batterie vecchie di Shuri (tiene le ultime 2); prima mostra l'elenco e chiede SI |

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

## 🔗 Link

- [Regolamento e documenti RoboCup Junior Rescue](https://junior.robocup.org/rcj-rescue-line/)
- [Team Description Paper 2027](docs/TDP_2027/TDP_RoboCassano27_2027.pdf) · [Il sistema in 7 diagrammi](SCHEMA_DEL_SISTEMA.md)
- [Come lavoriamo (per chi entra nella squadra)](COME_LAVORARE.md)

---

<p align="center">
  <sub>Fatto a Cassano allo Ionio, una scatola nera alla volta. 🖤🟩</sub>
</p>
