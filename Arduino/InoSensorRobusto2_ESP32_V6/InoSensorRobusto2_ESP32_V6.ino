// =====================================================================================
//  InoSensorRobusto2 ESP32 V6 - Arduino Nano ESP32 (RoboCassano, RoboCup Junior Rescue Line)
//  V6 (14/12): scatole nere del 14/12 (V71 12:47, V72 12:14) con la V5: bussola SEMPRE a 0 e uno STOP ogni 1,2 s
//  (201 e 275 STOP), contatore dei riavvii a 80 e 213. Il controllo "il BNO055 risponde?" della V4/V5 lo dava per morto:
//  riavvio ogni 0,5 s, e durante il riavvio (~0,7 s) niente righe -> il Raspberry vede l'Arduino zitto -> STOP. All'ostacolo
//  il robot non vedeva girarsi la bussola ("non riesco a girarmi da questo lato") e gli STOP spezzavano ogni manovra.
//  [V6 1] BNO055 come nella V3 (che sul robot funzionava): modo NDOF, "morto" solo se rotta, rollio e beccheggio sono
//         tutti esattamente 0 per 0,5 s (niente prova dell'indirizzo, niente accelerometro).
//  [V6 2] un BNO055 che resta morto si riprova sempre più di rado: 5 s, 10 s, 20 s, poi ogni 30 s (non ogni 0,5 s).
//  [V6 3] durante un riavvio dei sensori le righe CONTINUANO a partire (con gli ultimi valori): niente più finti STOP.
//         Le righe si fermano solo se i sensori sono bloccati da più di 1,5 s (bus I2C inchiodato).
//  V5 (11/12): uguale alla V4, cambia solo il pin dell'XSHUT del laser SINISTRO: D8 invece di D7 ([V5 1]).
//  Partito dalla V3 (10/12, Claude, a sua volta dalla V2 di Gioele). Novità del 10/12 segnate con [V4 n].
//  Va con ClaudeRob V68 (FIX 172-174), ma anche con le versioni prima: la riga mandata è la stessa.
//
//  Riga mandata al Raspberry, ora 50 volte al secondo a 230400 baud (il programma del robot NON va cambiato):
//     laser SINISTRO, laser DAVANTI, laser DESTRO (cm), rotta, rollio, beccheggio, switch1, switch2, riavvii, urto
//
//  [V4 1] DUE NUCLEI. La Nano ESP32 ha due processori (core 0 e core 1); la Nano classica uno solo.
//         Core 0: un compito ("taskSensori") legge SOLO i sensori I2C (3 laser + BNO055), senza fermarsi.
//         Core 1: loop() manda la riga al Raspberry ogni 20 ms con gli ultimi valori.
//         Prima, mentre un laser veniva riacceso (fino a ~0,2 s), non partiva niente: il Raspberry dopo 0,3 s di
//         silenzio ferma i motori e scrive "STOP / LoP" (scatola nera 10/12 11:09: uno STOP ogni 10,3 s con la V2).
//         Ora le righe continuano a partire. Se però i sensori sono fermi da più di 0,3 s (bus I2C bloccato) la riga
//         NON parte: meglio il silenzio (il Raspberry si ferma) che valori vecchi (robot alla cieca, 26/11 16:39).
//  [V4 2] LASER PIÙ VELOCI: tempo di misura 33 ms ogni 35 ms (prima 50 ms ogni 60): circa 28 misure al secondo per
//         laser invece di 16, sempre in modalità Long (fino a ~4 m). Un po' più di rumore: lo filtra già il Raspberry
//         (FrontaleFiltrato, mediana). Per tornare come prima: LASER_BUDGET_US 50000, LASER_PERIODO_MS 60.
//  [V4 3] BNO055 SENZA MAGNETOMETRO (modo IMUPLUS: giroscopio + accelerometro). I "salti della bussola" (+52 gradi in un
//         pacchetto alla svolta dopo l'altalena, FIX 149; -120/-128 dopo i riavvii del 10/12) vengono dalla fusione col
//         magnetometro, disturbata da motori, ferro e magneti. Il programma del robot usa solo DIFFERENZE di rotta
//         (gira di 90, torna alla rotta di prima), mai il nord: la rotta senza magnetometro va benissimo e non salta.
//         Parte da 0 all'accensione. Per tornare come prima: BNO_MODO OPERATION_MODE_NDOF.
//  [V4 4] BNO055 letto 100 volte al secondo (la sua fusione esce a 100 Hz); prima una volta per riga (20 al secondo).
//  [V4 5] BNO055 "morto" solo se non risponde sul bus o se rotta, rollio, beccheggio E accelerometro sono tutti a zero:
//         in IMUPLUS, fermo e in piano, rotta 0 e beccheggio 0 sono normali (la V3 lo avrebbe riavviato ogni 0,5 s).
//  [V4 6] Il watchdog (3 s) controlla tutti e due i compiti: se uno si pianta la scheda si riavvia da sola e il
//         Raspberry (V63, FIX 151) riapre la porta; dalla V68 la rotta riparte da dove era (FIX 174).
//
//  Collegamenti (come V2/V3): SDA A4, SCL A5, sensori a 3,3 V; XSHUT laser sinistro D8 (V5; prima D7), davanti D6, destro D5;
//  switch D2, D3. ALIMENTAZIONE: la Nano ESP32 va alimentata SOLO dal cavo USB del Raspberry; il filo dai 5 V del robot
//  a VIN/VBUS va staccato (con lo switch spento la porta USB spariva e la scheda si riavviava a ogni LoP).
//  IDE: scheda "Arduino Nano ESP32", Pin Numbering "By Arduino pin (default)";
//  librerie VL53L1X (Pololu), Adafruit BNO055, Adafruit Unified Sensor.
// =====================================================================================
#include <Wire.h>
#include <VL53L1X.h>
#include <Adafruit_BNO055.h>
#include <Adafruit_Sensor.h>
#include <esp_task_wdt.h>

const uint8_t XSHUT[] = {D8, D6, D5};     // laser 1, 2, 3 = sinistro, davanti, destro
// [V5 1] 11/12: il morsetto di D7 è otturato, il filo XSHUT del laser SINISTRO è stato spostato su D8 (prima D7)
const uint8_t ADDR[] = {0x30, 0x31, 0x32};
const uint8_t SW1_PIN = D2;
const uint8_t SW2_PIN = D3;
const bool LEGGI_URTI = false;

const unsigned long INVIO_MS = 20;              // [V4 1] una riga ogni 20 ms = 50 al secondo (prima 50 ms)
const unsigned long SENSORI_FERMI_MS = 1500;    // [V6 3] sensori fermi da più di così = niente righe (V4/V5: 300,
                                                // ma un riavvio del BNO055 dura ~0,7 s: STOP finti ogni 1,2 s)
const uint32_t LASER_BUDGET_US = 33000;         // [V4 2] tempo di misura dei laser (minimo 33 ms in Long)
const uint32_t LASER_PERIODO_MS = 35;           // [V4 2] una misura ogni 35 ms
const unsigned long BNO_OGNI_MS = 10;           // [V4 4] BNO055 letto ogni 10 ms
const adafruit_bno055_opmode_t BNO_MODO = OPERATION_MODE_NDOF;      // [V6 1] come la V3 (IMUPLUS della V4/V5 da riprovare)

const unsigned long LASER_RIPROVA_MS = 30000;   // laser assente: si riprova ogni 30 s
const unsigned long LASER_FERMO_MS = 1000;      // laser che non dà misure nuove da 1 s = bloccato
const unsigned long BNO_RIPROVA_MS = 30000;     // BNO055 assente: begin() blocca a lungo, si riprova ogni 30 s
const unsigned long BNO_MORTO_MS = 500;         // BNO055 che non risponde (o tutto a zero) da 0,5 s = si riavvia
const uint32_t WATCHDOG_S = 3;                  // un compito fermo più di 3 s = la scheda si riavvia da sola

VL53L1X laser[3];
Adafruit_BNO055 bno(55);
bool laserOk[3] = {};
unsigned long ultimaMisura[3] = {};
unsigned long ultimoTentativo[3] = {};
bool bnoOk = false;
unsigned long ultimoTentativoBno = 0, bnoMortoDa = 0, ultimaLetturaBno = 0;

// [V4 1] valori condivisi tra i due nuclei: si scrivono e si leggono dentro la "sezione critica"
portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;
struct Valori {
  int distanza[3];
  int heading, roll, pitch;
  unsigned int riavvii;
  int urto;
  unsigned long giro;      // millis() dell'ultimo giro completo del compito dei sensori
  bool pronto;             // false finché i sensori non sono stati accesi la prima volta
};
volatile Valori condivisi = {};
Valori locali = {};        // copia di lavoro del compito dei sensori

void pubblica();                             // [V6 3] (definita più sotto)

void spegni(uint8_t pin) {
  digitalWrite(pin, LOW);
  pinMode(pin, OUTPUT);
}

bool presente(uint8_t addr) {
  Wire.beginTransmission(addr);
  return Wire.endTransmission() == 0;
}

void contaRiavvio() { if (locali.riavvii < 999) locali.riavvii++; }

// Accende SOLO il laser i e gli dà il suo indirizzo (gli altri restano ai loro indirizzi 0x30-0x32).
bool avviaLaser(int i) {
  esp_task_wdt_reset();
  spegni(XSHUT[i]);
  delay(10);
  pinMode(XSHUT[i], INPUT);                  // XSHUT rilasciato (resistenza della schedina verso 3,3 V)
  unsigned long t0 = millis();
  while (!presente(0x29) && millis() - t0 < 50) delay(2);
  laser[i] = VL53L1X();
  laser[i].setTimeout(100);
  ultimoTentativo[i] = millis();
  if (!presente(0x29) ||
      laser[i].readReg16Bit(VL53L1X::IDENTIFICATION__MODEL_ID) != 0xEACC ||
      !laser[i].init()) {
    spegni(XSHUT[i]);
    return false;
  }
  laser[i].setAddress(ADDR[i]);
  if (!presente(ADDR[i]) || presente(0x29) ||
      !laser[i].setDistanceMode(VL53L1X::Long) ||
      !laser[i].setMeasurementTimingBudget(LASER_BUDGET_US)) {     // [V4 2]
    spegni(XSHUT[i]);
    return false;
  }
  laser[i].startContinuous(LASER_PERIODO_MS);                      // [V4 2]
  ultimaMisura[i] = millis();
  return true;
}

void initVL53() {                            // solo all'accensione: tutti spenti, poi uno alla volta
  for (int i = 0; i < 3; i++) { spegni(XSHUT[i]); locali.distanza[i] = 0; laserOk[i] = false; }
  delay(20);
  for (int i = 0; i < 3; i++) laserOk[i] = avviaLaser(i);
}

void leggiLaser(int i) {
  if (!laserOk[i]) { locali.distanza[i] = 0; return; }
  if (laser[i].dataReady()) {
    uint16_t mm = laser[i].read(false);
    if (!laser[i].timeoutOccurred() && laser[i].last_status == 0) {
      ultimaMisura[i] = millis();
      locali.distanza[i] = laser[i].ranging_data.range_status == VL53L1X::RangeValid ? mm / 10 : 0;
    }
  }
  if (millis() - ultimaMisura[i] > LASER_FERMO_MS) locali.distanza[i] = 0;
}

void controllaLaser() {
  // al massimo UN laser riavviato per giro, così il giro resta corto
  for (int i = 0; i < 3; i++) {
    bool fermo = laserOk[i] && millis() - ultimaMisura[i] > LASER_FERMO_MS;
    bool assente = !laserOk[i];
    unsigned long attesa = assente ? LASER_RIPROVA_MS : 10000;
    if ((fermo || assente) && millis() - ultimoTentativo[i] >= attesa) {
      contaRiavvio();
      pubblica();                              // [V6 3] le righe continuano durante il riavvio del laser
      laserOk[i] = avviaLaser(i);
      return;
    }
  }
}

void initBNO() {
  esp_task_wdt_reset();
  bnoOk = bno.begin(BNO_MODO);               // [V4 3]
  ultimoTentativoBno = millis();
  bnoMortoDa = 0;
  if (bnoOk) {
    delay(100);
    bno.setExtCrystalUse(true);              // (rimette il modo scelto dopo aver impostato il quarzo)
  }
  esp_task_wdt_reset();
}

uint8_t readBNOInterrupt() {
  Wire.beginTransmission(0x28);
  Wire.write(0x37);
  if (Wire.endTransmission(false) != 0) return 0;
  if (Wire.requestFrom(0x28, 1) == 1) return Wire.read();
  return 0;
}

unsigned long bnoAttesa = 5000;                  // [V6 2] attesa prima del prossimo riavvio di un BNO055 "morto"

void leggiBNO() {
  if (!bnoOk) {
    locali.heading = locali.roll = locali.pitch = 0;
    if (millis() - ultimoTentativoBno >= BNO_RIPROVA_MS) { contaRiavvio(); pubblica(); initBNO(); }
    return;
  }
  if (millis() - ultimaLetturaBno < BNO_OGNI_MS) return;
  ultimaLetturaBno = millis();
  sensors_event_t ev = {};
  bno.getEvent(&ev, Adafruit_BNO055::VECTOR_EULER);
  // [V6 1] come la V3: "morto" solo se le tre letture sono tutte esattamente 0 per BNO_MORTO_MS
  if (ev.orientation.x == 0 && ev.orientation.y == 0 && ev.orientation.z == 0) {
    if (!bnoMortoDa) bnoMortoDa = millis();
    else if (millis() - bnoMortoDa >= BNO_MORTO_MS && millis() - ultimoTentativoBno >= bnoAttesa) {
      contaRiavvio();
      pubblica();                              // [V6 3] le righe continuano durante il riavvio
      initBNO();
      bnoAttesa = min(bnoAttesa * 2, BNO_RIPROVA_MS);   // [V6 2] 5, 10, 20, 30 s
    }
  } else {
    bnoMortoDa = 0;
    bnoAttesa = 5000;
  }
  locali.heading = int(ev.orientation.x);
  locali.roll = int(ev.orientation.z - 2);
  locali.pitch = int(ev.orientation.y - 2);
  locali.urto = LEGGI_URTI ? ((readBNOInterrupt() >> 4) & 1) : 0;
}

void pubblica() {
  locali.giro = millis();
  portENTER_CRITICAL(&mux);
  for (int i = 0; i < 3; i++) condivisi.distanza[i] = locali.distanza[i];
  condivisi.heading = locali.heading;
  condivisi.roll = locali.roll;
  condivisi.pitch = locali.pitch;
  condivisi.riavvii = locali.riavvii;
  condivisi.urto = locali.urto;
  condivisi.giro = locali.giro;
  condivisi.pronto = locali.pronto;
  portEXIT_CRITICAL(&mux);
}

// [V4 1] COMPITO DEI SENSORI, sul core 0: l'unico che usa il bus I2C
void taskSensori(void *) {
  esp_task_wdt_add(NULL);                    // [V4 6]
  for (int i = 0; i < 3; i++) spegni(XSHUT[i]);
  Wire.begin();                              // A4 = SDA, A5 = SCL
  Wire.setClock(100000);                     // 100 kHz: cavi lunghi vicino ai motori, meglio non correre
  Wire.setTimeOut(25);
  initVL53();
  initBNO();
  locali.pronto = true;
  for (;;) {
    esp_task_wdt_reset();
    for (int i = 0; i < 3; i++) leggiLaser(i);
    controllaLaser();
    leggiBNO();
    pubblica();
    delay(1);                                // lascia respirare il core 0 (e il suo watchdog)
  }
}

void setup() {
  Serial.begin(230400);
#if ESP_IDF_VERSION_MAJOR >= 5
  esp_task_wdt_config_t wdt = {.timeout_ms = WATCHDOG_S * 1000, .idle_core_mask = 0, .trigger_panic = true};
  esp_task_wdt_reconfigure(&wdt);
#else
  esp_task_wdt_init(WATCHDOG_S, true);
#endif
  esp_task_wdt_add(NULL);                    // loop() (core 1)
  pinMode(SW1_PIN, INPUT_PULLUP);
  pinMode(SW2_PIN, INPUT_PULLUP);
  xTaskCreatePinnedToCore(taskSensori, "sensori", 8192, NULL, 2, NULL, 0);
  Serial.println("READY V4");                // il Raspberry scarta questa riga (non ha 10 numeri)
}

void loop() {
  esp_task_wdt_reset();
  static unsigned long ultimoInvio = 0;
  if (millis() - ultimoInvio < INVIO_MS) { delay(1); return; }
  ultimoInvio = millis();
  Valori v;
  portENTER_CRITICAL(&mux);
  for (int i = 0; i < 3; i++) v.distanza[i] = condivisi.distanza[i];
  v.heading = condivisi.heading;
  v.roll = condivisi.roll;
  v.pitch = condivisi.pitch;
  v.riavvii = condivisi.riavvii;
  v.urto = condivisi.urto;
  v.giro = condivisi.giro;
  v.pronto = condivisi.pronto;
  portEXIT_CRITICAL(&mux);
  // [V4 1] sensori non ancora accesi o fermi: niente riga (il Raspberry lo vede come "Arduino zitto" e si ferma)
  if (!v.pronto || millis() - v.giro > SENSORI_FERMI_MS) return;
  int sw1 = digitalRead(SW1_PIN) == LOW;
  int sw2 = digitalRead(SW2_PIN) == LOW;
  Serial.printf("%d,%d,%d,%d,%d,%d,%d,%d,%u,%d\n",
                v.distanza[0], v.distanza[1], v.distanza[2], v.heading, v.roll, v.pitch,
                sw1, sw2, v.riavvii, v.urto);
}
