# Gli interruttori del robot (ClaudeRob_V72.2)

Tutti i `True` / `False` che si possono cambiare in `ClaudeRob_V72.2/ViennaDataConf.py`, 85 in tutto, divisi per argomento. Elenco creato da `Strumenti_prove_Claude/elenco_interruttori.py ClaudeRob_V72.2 INTERRUTTORI.md` (rifatelo a ogni versione nuova).

**Come si usano (dalla V69): dal BIOS del robot**, all'accensione: un tasto durante il conto alla rovescia, poi **2 Interruttori** (e **7 SuperTeam** per la comunicazione col compagno, dalla V70): frecce, Invio per acceso/spento, S per salvare. Il codice non cambia: le scelte vanno in `impostazioni.json` e la scatola nera le scrive ("BIOS: interruttori cambiati: ..."). Si può ancora cambiare `ViennaDataConf.py` a mano (Notepad++: Cerca il nome). Ogni idea nuova ha il suo interruttore: se in gara va peggio, si spegne in 10 secondi senza fare una versione nuova. Il numero di riga può cambiare da una versione all'altra; il nome no.

**Regola della squadra:** se un interruttore cambia per sempre, si scrive nel CHANGELOG (e la volta dopo diventa una versione nuova). Cambiato a mano nel codice, la scatola nera non lo sa: meglio il BIOS.

## Prove a squadre (SuperTeam)

| Interruttore | Ora | Cosa fa | FIX |
|---|---|---|---|
| `SQUADRA` (riga 615) | ⬜ False | True SOLO nelle prove a squadre (apre porte Wi-Fi e Bluetooth) ⚠️ **True SOLO nelle prove a squadre; nelle gare normali False** | 171 |
| `SQUADRA_SPIKE_AVVIA` (riga 629) | ✅ True | collegati allo SPIKE, fai partire il programma caricato sull'hub (spike_compagno.py) | 176 |
| `SQUADRA_PARTI_DOPO_MAX` (riga 635) | ✅ True | passato il tempo massimo senza parola: True = parte lo stesso | 171 |

## Ostacolo

| Interruttore | Ora | Cosa fa | FIX |
|---|---|---|---|
| `OST_RAMPA_VERIFICA` (riga 280) | ✅ True | muso che si alza davanti a qualcosa: rampa solo se sale davvero | 142 |
| `ARGENTO_OGGETTO` (riga 351) | ✅ True | "argento" con un oggetto colorato vicino davanti = è l'ostacolo, non l'ingresso | 147 |
| `OST_BORDO` (riga 535) | ✅ True | sul primo lato, se la camera linea vede il BORDO DELLA PISTA torna indietro e aggira l'ostacolo dall'altro lato | 148 |
| `OST_SEGUI_CONTORNO` (riga 593) | ⬜ False | True = aggira l'ostacolo seguendone il contorno col laser laterale (DA PROVARE sul robot: nel simulatore risultati misti); False = rettangolo della V64 ⚠️ **da provare sul robot prima di metterlo True in gara** | 157 |

## Rampe, altalena, robot sul muso

| Interruttore | Ora | Cosa fa | FIX |
|---|---|---|---|
| `VERDE_SALITA_AVANZA` (riga 193) | ✅ True | al verde in SALITA niente "1,3 s alla cieca", avanza sull'incrocio e poi gira (False = come la V50) | 118 |
| `IMPENNATA_RADDRIZZA` (riga 197) | ✅ True | robot sulle ruote davanti -> colpetti di retromarcia | 125 |
| `IMPENNATA_TOLLERANTE` (riga 213) | ✅ True | laser a 0 col muso giù = vicino; col muso giù oltre IMPENNATA_SOLO_GIRO_GRADI basta il giroscopio | 129 |
| `VERDE_SALITA_FINISCI` (riga 230) | ✅ True | verde visto in salita: prima finisce la salita, poi cerca l'incrocio | 135 |
| `IMPENNATA_PROVA_AVANTI` (riga 237) | ✅ True | dopo i colpetti indietro, colpetti IN AVANTI | 136 |
| `IMPENNATA_ANTERIORI` (riga 240) | ✅ True | sul muso prima SOLO LE RUOTE DAVANTI indietro al massimo (idea del prof, 26/11) | 146 |
| `FINE_SALITA_GUARDA` (riga 247) | ✅ True | verde in salita ricordato; a fine salita fermo e guardo | 138 |
| `FINE_SALITA_NO_ALTALENA` (riga 285) | ✅ True | se durante la sosta di fine salita la tavola si abbassa, niente sosta | 143 |
| `VERDE_DISCESA_AVANZA` (riga 298) | ✅ True | al verde in discesa niente retromarcia, avanza sull'incrocio e poi gira (False = come la V48) | 115 |
| `ALTALENA_ATTIVA` (riga 378) | ✅ True | riconoscere l'altalena dal salto del beccheggio | 102 |
| `ROLLIO_POSITIVO_A_DESTRA` (riga 394) | ⬜ False | verso del rollio: inclinate il robot a mano verso DESTRA e guardate la cabina; se scrive "verso sinistra", cambiatelo | - |

## Seguilinea, verdi, incroci, interruzioni

| Interruttore | Ora | Cosa fa | FIX |
|---|---|---|---|
| `OSCILLA_CONTROLLO` (riga 257) | ✅ True | destra-sinistra senza fine nel seguilinea | 141 |
| `CURVA_RECUPERO` (riga 267) | ✅ True | spinta da un solo lato e rotta quasi ferma | 180 |
| `CONTROLLO_VERDE` (riga 309) | ✅ True | False = decide solo YOLO, come prima | - |
| `DIETRO_CONFERMA` (riga 333) | ✅ True | DIETROFRONT SOLO SE SICURO: i colori devono dire "doppio verde" e da fermo deve riconfermarlo | 79 |
| `GAP_SEGUI_FINO_AL_VUOTO` (riga 546) | ✅ True | True = segue il nastro fino al vuoto e poi lo attraversa (AttraversaVuoto) False = si ferma appena YOLO vede "Di" (AttraversaInterruzione, V23) | 62 |
| `GAP_SEGUI_FILTRO_RIGHE` (riga 548) | ✅ True | alla fine del nastro ignora le righe sottili (fessure, scotch) e limita le rotazioni | 116 |
| `RECUPERO_SICURO` (riga 558) | ✅ True | False = vecchia ricerca (gira 25° e 50° e poi va avanti) | - |
| `INCROCI_DRITTI` (riga 564) | ✅ True | False = come prima (il PID segue il baricentro del nero) | - |
| `INCROCIO_MASCHERA_ROBOT` (riga 567) | ✅ True | nel controllo degli incroci si copre il bordo del robot visto in fondo alla camera | 188 |
| `GAP_ARGENTO_CONTROLLO` (riga 588) | ✅ True | a fine nastro riguardo da fermo; se vedo l'argento è l'ingresso | 156 |

## Uscita dall'arena e arrivo

| Interruttore | Ora | Cosa fa | FIX |
|---|---|---|---|
| `FERMO_DOPO_ARRIVO` (riga 102) | ✅ True | arena fatta + linea rossa: il robot resta fermo fino allo spegnimento dello switch | 95 |
| `ARRIVO_SULLA_ROSSA` (riga 206) | ✅ True | alla linea rossa ci va SOPRA, fermo ARRIVO_FERMO_S, poi la festa | 127 |
| `ARENA_RIENTRO_USCITA` (riga 253) | ✅ True | LoP mentre cercava l'uscita: rientrato cerca subito l'uscita (niente palline) | 139 |
| `USCITA_DIRETTA` (riga 274) | ✅ True | dopo l'ultima nera passa alla ricerca della porta | 182 |
| `USCITA_CONFERMA_RAPIDA` (riga 276) | ✅ True | due immagini concordi consentono di terminare la scansione | 182 |
| `FESTA` (riga 447) | ✅ True | Festeggiamento all'arrivo sulla linea rossa | 32 |
| `USCITA_DISCESA_FUORI` (riga 529) | ✅ True | uscendo dall'arena, muso giù (discesa) o laser davanti che si allunga = sono fuori, niente "non avanzo" | 150 |
| `USCITA_CORTA` (riga 579) | ✅ True | uscendo, fermo appena la striscia nera è passata e vedo la linea | 153 |
| `USCITA_CAMERA_ESCI_BENE` (riga 583) | ✅ True | dalla ricerca con la camera si esce guardando il pavimento | 154 |
| `USCITA_GUARDA_PRIMA` (riga 584) | ✅ True | prima del giro dei muri, giro sul posto e cerco l'uscita con la camera | 155 |
| `USCITA_IMMAGINE_FERMA` (riga 607) | ✅ True | passando la porta d'uscita, immagine della camera linea ferma = incastrato | 159 |

## Arena: ingresso, palline, triangoli, muri

| Interruttore | Ora | Cosa fa | FIX |
|---|---|---|---|
| `PARETE_STIMA` (riga 104) | ✅ True | stima la direzione VERA del muro da come cambia il laser laterale avanzando (se il giroscopio o la direzione d'ingresso sono sbagliati di qualche grado) | - |
| `RICERCA_A_SCATTI` (riga 142) | ✅ True | ricerca delle palline a scatti fermi con giro completo (False = come prima) | 76 |
| `ARENA_UNA_VOLTA` (riga 154) | ✅ True | True = dopo essere uscito dall'arena una striscia argento NON fa rientrare: vuol dire che il robot sta tornando indietro sulla linea, quindi fa dietrofront | - |
| `ARENA_CONFERMA_PRESA` (riga 215) | ✅ True | carica la pallina solo se la seconda foto la vede vicina e del colore giusto | 130 |
| `ARENA_LIBERA_DOPO_LOP` (riga 219) | ✅ True | dopo una LoP dentro l'arena: ricerca LIBERA (argento e nere, ognuna nel suo triangolo) | 131 |
| `ARENA_TEMPO_MAX` (riga 220) | ✅ True | dei tempi massimi in arena | 132 |
| `LOP_RIFAI_ARENA` (riga 223) | ✅ True | LoP dopo l'arena e robot rimesso prima dell'ingresso: rientra e rifà l'arena (ricerca libera) | 133 |
| `CAM_ARENA_RITARA_IN_ARENA` (riga 225) | ✅ True | all'inizio dell'arena la camera arena si ritara (automatica, poi blocco se ragionevole) | 134 |
| `PARETE_ANGOLO_STALLO` (riga 254) | ✅ True | muro davanti vicino ma non mi avvicino -> giro come in un angolo | 140 |
| `ARENA_TEMPO_DA_SCARICO` (riga 279) | ✅ True | il trasporto della prima argento non consuma il tempo di ricerca | 183 |
| `PALLINA_BORDO_RIPROVA` (riga 295) | ✅ True | pallina tagliata dal bordo dell'immagine -> mi giro e la riguardo prima di prenderla | 119 |
| `CAM_ARENA_AUTOESPOSIZIONE` (riga 433) | ✅ True | camera arena con l'esposizione automatica (False = esposizione fissa) | - |
| `CAM_ARENA_BLOCCA_ESPOSIZIONE` (riga 434) | ✅ True | all'avvio e all'ingresso nell'arena la camera arena misura la luce e poi BLOCCA esposizione e guadagno (se c'è abbastanza luce): le palline si vedono sempre uguali | - |
| `INGRESSO_LOP_ANNULLA` (riga 523) | ✅ True | switch spento (LoP) durante l'ingresso = l'ingresso non conta | 178 |
| `CAM_ARENA_TEMPO_MAX` (riga 610) | ✅ True | ogni foto della camera arena aspetta al massimo CAM_ARENA_TIMEOUT_S | 158 |

## Camere e luce

| Interruttore | Ora | Cosa fa | FIX |
|---|---|---|---|
| `LUCE_AVVISI` (riga 288) | ✅ True | avviso nella cabina e nella scatola nera se la luce è troppo alta o troppo bassa | 123 |
| `FINESTRE_CAMERE` (riga 401) | ⬜ False | le due camere ora sono DENTRO la finestra di stato e non si bloccano più. True = si aprono ANCHE le vecchie finestre 'Linea' e 'Arena' di OpenCV (quelle si aggiornano solo quando il programma se ne ricorda) | 51 |
| `CAM_VISTA_ABILITATA` (riga 435) | ✅ True | controlli dell'avvio delle camere (luce, nero visto, "VISTA OK / ATTENZIONE"): solo avvisi, non impediscono la partenza | - |
| `BLOCCA_ESPOSIZIONE` (riga 459) | ⬜ False | Taratura generica delle altre camere Per la camera linea V46 si usano i parametri dedicati qui sotto: l'esposizione viene bloccata dopo l'assestamento automatico con i LED accesi. | 5 |
| `CAM_LINEA_AUTOTARATURA` (riga 468) | ✅ True | dell'autotaratura (feature flag): True = V46 (LED accesi, esposizione bloccata, soglia Otsu all'avvio del programma); False = come V45/V47 (esposizione automatica, soglia da taratura_nero.json o SOGLIA_NERO). | 114 |
| `CAM_LINEA_RITARA_ALLO_SWITCH` (riga 471) | ✅ True | se la taratura all'avvio è venuta male, la rifà quando si accende lo switch | 120 |
| `LUCE_SOCCORSO` (riga 475) | ✅ True | in gara, camera linea bloccata e pavimento nero o bruciato -> luce automatica | 185 |
| `CAM_LINEA_RITARA_DOPO_SOCCORSO` (riga 479) | ✅ True | dopo un soccorso della luce, alla ripartenza (LoP) rifà la taratura sulla linea | 186 |
| `CAM_LINEA_FUOCO_MANUALE` (riga 480) | ✅ True | camera linea a fuoco FISSO a CAM_LINEA_FUOCO_CM (8,3 cm, la distanza dal pavimento); False = autofocus | - |
| `CAM_LINEA_BLOCCA_ESPOSIZIONE` (riga 485) | ✅ True | Prima si accendono i LED, si lascia assestare l'esposizione automatica, poi si blocca esposizione e guadagno prima di misurare la soglia Otsu. | - |

## Sensori, Arduino, bussola

| Interruttore | Ora | Cosa fa | FIX |
|---|---|---|---|
| `SCARICO_LASER_FILTRATO` (riga 168) | ✅ True | lo scarico usa il laser davanti filtrato (0 = niente davanti), non quello grezzo | 189 |
| `BUSSOLA_STIMATA` (riga 502) | ✅ True | False = come prima (rotta 0 se il giroscopio non risponde) | - |
| `ARDUINO_RICONNETTI` (riga 513) | ✅ True | errore di sistema ("Input/output error") o 3 errori in 2 s = Arduino staccato: dati a zero (motori fermi) e porta riaperta | 151 |
| `ARDUINO_AVVIO_SENZA_ATTESA` (riga 516) | ✅ True | se all'avvio la porta dell'Arduino non c'è (Nano ESP32 alimentata dallo switch), il programma e la cabina partono lo stesso e l'Arduino si cerca in sottofondo | 172 |
| `LASER_ASPETTA_ARDUINO` (riga 518) | ✅ True | con l'Arduino zitto o appena ripartito, LaserVeri aspetta dati veri | 173 |
| `LASER_ASPETTA_ARDUINO_ASSENTE` (riga 521) | ✅ True | con la porta dell'Arduino sparita LaserVeri aspetta che torni... | 179 |
| `ARDUINO_RIALLINEA_ROTTA` (riga 524) | ✅ True | dopo una riconnessione la rotta riparte dall'ultima conosciuta | 174 |
| `BUSSOLA_TOGLI_SALTI` (riga 525) | ✅ True | i salti impossibili della rotta del BNO055 (26/11: +52 gradi in un pacchetto) si tolgono e la rotta continua da dove era | 149 |

## Gara, switch e LoP

| Interruttore | Ora | Cosa fa | FIX |
|---|---|---|---|
| `SWITCH_CONFERMA` (riga 194) | ✅ True | si passa all'arena solo se il robot è entrato; uno switch "spento" per un attimo non ferma il seguilinea | 117 |
| `LOP_TIENE_LA_GARA` (riga 212) | ✅ True | dopo una LoP (switch spento meno di CRONO_NUOVA_GARA_S) arena e palline restano come erano | 128 |
| `UN_SOLO_PROGRAMMA` (riga 411) | ✅ True | un secondo programma del robot non parte se uno sta già girando | 110 |
| `AZZERA_CONTATORI_A_OGNI_AVVIO` (riga 576) | ✅ True | True  = a ogni nuova accensione dello switch si azzerano palline salvate e posizioni. False = i contatori restano (utile se dopo un "lack of progress" in arena il robot deve ricordarsi quante palline ha già portato). | - |

## Scatola nera, cabina, laboratorio

| Interruttore | Ora | Cosa fa | FIX |
|---|---|---|---|
| `CABINA_ALTO_CONTRASTO` (riga 287) | ✅ True | cabina con etichette quasi bianche, cornice chiara e colori accesi (False = colori di prima) | 144 |
| `PANNELLO` (riga 398) | ⬜ False | finestra "ClaudeRob - STATO" con tutti i sensori e l'operazione in corso dalla V44 spenta: la cabina del terminale (FIX 107) ha già tutto, camere comprese. True = si apre anche lei (per vedere le camere grandi) | 42, 107, 109 |
| `SCATOLA_NERA` (riga 417) | ✅ True | registra ogni run in CARTELLA_SCATOLA (permesso in gara: non comunica con niente) ⚠️ **lasciatela sempre True: ogni correzione nasce dalla scatola nera** | - |
| `SCATOLA_FOTO` (riga 419) | ✅ True | nella scatola nera anche le miniature delle camere (2 al secondo) | - |
| `CRUSCOTTO` (riga 420) | ✅ True | SOLO LABORATORIO: pagina web 3D su http://<ip-del-robot>:8000 IN GARA: CRUSCOTTO = False e WiFi spento (regolamento RCJ Rescue 3.2.4) ⚠️ **solo in laboratorio (in gara niente comunicazioni)** | - |
| `DEBUG` (riga 438) | ⬜ False | True = stampa a ogni ciclo (utile in laboratorio, lento in gara) ⚠️ **in gara deve restare False (stampa a ogni ciclo: il robot rallenta)** | - |
| `SALVA_FOTO` (riga 440) | ✅ True | True = salva le foto del percorso (le scrive un thread separato: il robot non rallenta) | - |

## Altro

| Interruttore | Ora | Cosa fa | FIX |
|---|---|---|---|
| `SCARICO_GRADUALE` (riga 272) | ✅ True | avvicinamento finale guidato dal laser | 181 |
| `BIOS_IMPOSTAZIONI` (riga 652) | ✅ True | False = impostazioni.json si ignora (non si cambia dal BIOS) | 175 |

