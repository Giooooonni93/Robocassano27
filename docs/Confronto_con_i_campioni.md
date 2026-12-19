# Stiamo lavorando nel modo giusto? Confronto con i campioni del mondo (18/12/2026)

Domanda del prof: *"scandaglia internet e vedi se stiamo lavorando nel modo giusto per migliorare questo robot"*.

La fonte migliore trovata è il materiale pubblico di **Overengineering²** (Germania), **campioni del mondo 2024** a Eindhoven
nella Rescue Line individuale, 3° all'europeo 2023. Hanno pubblicato su GitHub codice, TDP, Engineering Journal, Poster e
i punteggi del mondiale ([repository](https://github.com/Overengineering-squared/Overengineering-squared-RoboCup)).
Nel 2025 a Salvador ha vinto **Danesh** (2° nel 2024): di loro non si trova niente di pubblico sul robot
([premi 2025](https://rescue-community-website.pages.dev/events/2025/RoboCup2025/award)).

Le regole 2026 e 2027 non le ho potute leggere: `junior.robocup.org` e il forum non sono raggiungibili da qui. I pesi dei
punteggi qui sotto sono quelli del **2024**: vanno ricontrollati sul regolamento in vigore.

---

## 1. La scoperta più importante: i punti persi fuori dalla pista

Nei punteggi del mondiale 2024 c'è anche **ErodotoTeam** (la nostra scuola):

| | Overengineering² (1°) | ErodotoTeam |
|---|---|---|
| media delle 8 gare in pista | 0,77 | 0,31 (**8° su 32** nelle gare) |
| Engineering Journal / Poster / TDP | 1,00 / 1,00 / 1,00 | **0 / 0 / 0** |
| Technical Challenge | 0,87 | 0,08 |
| **punteggio finale** | **82,4%** | **22,6% (15° su 32)** |

Ricavato dai numeri della classifica: nel 2024 il finale era **70% gare + 20% documenti + 10% Technical Challenge**
(i tre conti tornano al centesimo). Con documenti nella media degli altri (0,7) ErodotoTeam avrebbe fatto circa il
**36,6%**: tra l'8° e il 9° posto invece del 15°, **senza cambiare una riga del robot**.

**Da fare**: Engineering Journal, Poster e TDP vanno preparati presto e bene: Giuseppe ("le carte") con tutta la squadra.
Il materiale c'è già: `CHANGELOG.md` (189 FIX con data, scatola nera e prova prima/dopo), le scatole nere,
`SCHEMA_DEL_SISTEMA.md`, il simulatore, i grafici del laboratorio YOLO. È proprio quello che le griglie di valutazione
chiedono (pianificazione, prove, miglioramenti misurati). Il loro Engineering Journal e le griglie ufficiali 2024 sono nel
loro repository (`documents/`), da usare come modello.

## 2. Il nostro metodo di lavoro è già più rigoroso del loro

| | Overengineering² | Noi |
|---|---|---|
| capire un errore | print sul terminale + registrazione dello schermo durante le gare | **scatola nera** di ogni gara (10 righe al secondo, eventi, foto) + moviola |
| provare una correzione | si riprova quel pezzo di pista finché va | **simulatore** + prova prima/dopo + controllo automatico su GitHub |
| storia delle modifiche | Git | una versione per modifica, `[FIX n]` con il motivo, CHANGELOG |
| interruttori per tornare indietro | no | sì, dal BIOS |

Su questo **stiamo lavorando nel modo giusto**: è il metodo di un'azienda. Va raccontato nei documenti (punto 1).

## 3. La linea: YOLO o no?

Loro seguono la linea e riconoscono i verdi **senza intelligenza artificiale** (OpenCV a 35-40 foto al secondo): per ogni
quadrato verde guardano se c'è nero sopra, sotto e ai lati. L'IA la usano solo per le palline (YOLOv8 + acceleratore Coral,
~21 foto/s) e per la striscia argento (YOLOv8 di classificazione, ~10.000 foto raccolte alle gare).

**L'ho provato sulle nostre foto** (`Strumenti_prove_Claude/prova_verdi_quattro_zone.py`, 263 foto col verde della pista
nuova): il loro metodo riconosce 76 verdi validi su 185, **Cross3 170**. Gli errori veri di Cross3 (dopo la regola
dell'altezza del robot) sono **3 su 263**. Per noi la scelta giusta resta **YOLO che propone + i colori che controllano**.

Il modello della linea non è dove perdiamo di più: i miglioramenti di YOLO vanno fatti con le foto vere (`SALVA_FOTO`),
ma senza aspettarsi miracoli lì.

## 4. Dove possiamo guadagnare di più (in ordine)

1. **Documenti** (punto 1): 20% del punteggio, oggi 0.
2. **Alimentazione del Raspberry 5.** Loro avevano riavvii a caso: il Pi 5 arriva a **7,5 A** e il buck non ce la faceva
   (tensione sotto i 5 V). Risolto con un buck da 12 A solo per il Raspberry, a 5,1 V, raffreddato. Da noi ci sono
   disconnessioni dell'Arduino, "Camera frontend has timed out", camera arena ferma per 53 minuti: **da controllare**.
   Sul robot, durante una prova: `vcgencmd get_throttled` (0x0 = tutto bene) e `vcgencmd pmic_read_adc` (correnti e
   tensioni). È una prova gratuita.
3. **Affidabilità prima della velocità.** Loro: *"moltiplicare pochi punti della linea salvando le vittime non serve"*.
   Prima la linea senza LoP, poi le palline, poi l'uscita. È quello che facciamo con le scatole nere: va mantenuto.
4. **Tempo nell'arena.** Loro fanno l'arena in 1:40 (52 s nella versione "veloce"): **prendono tutte le palline prima** e
   le scaricano insieme, con un magazzino a due scomparti (argento a sinistra, nere a destra). Noi una alla volta, e
   l'uscita ci costa fino a 143 s. Idea per la meccanica (Gabriel, Antonio): un magazzino per 2-3 palline.
5. **Luce.** Strisce LED in alto, sopra la linea, per un'immagine senza ombre; spente nell'arena. Da noi il sole ha
   accecato la camera (15/12): la "gonna" paraluce va in questa direzione.
6. **Ostacolo.** Tre sensori di distanza davanti, i due esterni girati verso l'interno: dicono come il robot è messo
   davanti all'ostacolo. Noi ne abbiamo uno davanti e due ai lati.
7. **Velocità del programma.** Un processo per camera, uno per i sensori, uno che decide: la linea a 35-40 foto/s. Noi 20.
   Da guardare dopo, quando il resto è a posto.
8. **Due BNO055** per correggere la deriva della rotta: utile se il nostro giroscopio continua a bloccarsi.

## 5. Cosa NON cambia

- La strada YOLO + controlli coi colori + scatola nera + simulatore + versioni con interruttori.
- Le prove in pista dopo ogni versione, con la scatola nera caricata su GitHub.
- Il laboratorio YOLO: serve, ma il guadagno grosso è nei punti 1, 2 e 4.

## Fonti
- [Overengineering², repository con codice, TDP, Engineering Journal, Poster e punteggi del mondiale 2024](https://github.com/Overengineering-squared/Overengineering-squared-RoboCup)
- [Premi RoboCupJunior Rescue 2025 (Salvador)](https://rescue-community-website.pages.dev/events/2025/RoboCup2025/award)
- [Regole RCJ Rescue Line 2026 (bozza, non letta: sito non raggiungibile)](https://junior.robocup.org/wp-content/uploads/2026/01/RCJRescueLine2026-draft.pdf)
- [Forum: cambiamenti delle regole 2026 (non letto)](https://junior.forum.robocup.org/t/2026-rcj-rescue-line-rule-changes/5011)
