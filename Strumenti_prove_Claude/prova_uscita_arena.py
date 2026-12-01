"""Prova dell'USCITA DALL'ARENA con ingresso e uscita sullo STESSO muro (FIX 153-156, scatole nere V63 del 01/12).

Scenario arena_parete del simulatore (arena della scuola: ingresso argento, un pezzo di muro, uscita nera). Modi:
  normale     : com'è nel simulatore;
  gira_subito : fuori dall'uscita la linea gira SUBITO verso il basso (come nella pista della scuola il 01/12);
  confusa     : il modello Exit3 della camera arena chiama "uscita" anche l'ingresso (il caso peggiore);
  di_sbieco   : arrivando all'ingresso, finché la striscia argento è lontana nell'immagine YOLO dice "Di"
                (interruzione) invece di "In" (11:18, 11:19, 11:35: 4 LoP).
Si guarda: quanto ci mette a uscire dopo l'ultima pallina, dove parte il seguilinea dopo l'uscita (cm oltre la
striscia), se esce dall'ingresso, se arriva alla linea rossa, quante LoP.
Il simulatore non si tocca: tutto dentro questo script.

Uso: python3 prova_uscita_arena.py <cartella versione> [modi, es. normale,gira_subito] [semi, es. 1,2]
"""
import json
import os
import subprocess
import sys

QUI = os.path.dirname(os.path.abspath(__file__))
SIM = max((os.path.join(QUI, "..", d) for d in os.listdir(os.path.join(QUI, ".."))
           if d.startswith("ClaudeRob_Simulatore_V")), key=lambda d: int(d.rsplit("_V", 1)[1]))

GARA = r'''
import sys, json, math, re
sys.path.insert(0, sys.argv[1])
import mondo, esegui, campo
modo = sys.argv[5]
if modo == "gira_subito":
    vero = campo.stessa_parete
    def stessa(C, AX, YL):
        vero(C, AX, YL)
        yu = sum(C["arena"]["uscita"]) / 2
        xr = AX - 27
        C["linee"][-1] = [(AX, yu), (AX - 10, yu)] + campo.arco(AX - 10, yu + 17, 17, 270, 180)[1:] + [(xr, 215)]
        C["rosso"] = {"x": xr - 12.5, "y": 215.0, "w": 25.0, "h": 2.5}
        C["elementi"] = [e for e in C["elementi"] if e["tipo"] != "Ro"] + [
            {"tipo": "Ro", "poli": [(xr - 12.5, 215.0), (xr + 12.5, 215.0), (xr + 12.5, 217.5), (xr - 12.5, 217.5)]}]
    campo.stessa_parete = stessa
if modo == "confusa":
    ap = mondo.Mondo._aperture
    mondo.Mondo._aperture = lambda self, pose: [(0, b) for c, b in ap(self, pose)]
if modo == "di_sbieco":
    yc = mondo.Mondo.yolo_cross_linea
    def yolo(self, img):
        out = yc(self, img)
        if out and out[0][0] == mondo.CLASSI_CROSS["In"] and out[0][2][3] < 150:
            out[0] = (mondo.CLASSI_CROSS["Di"], 0.86, out[0][2])     # striscia lontana nell'immagine: "interruzione"
        return out
    mondo.Mondo.yolo_cross_linea = yolo
st = {"fuori": None}
sens = mondo.Mondo.aggiorna_sensori_robot
def aggiorna(self):
    sens(self)
    if st["fuori"] is None and any(re.search(r"Uscita confermata|Uscito, ma la linea", m) for _, m in self.log[-3:]):
        A = self.C["arena"]
        st["fuori"] = round(A["x"] - self.x, 1)      # cm del centro del robot oltre il muro dell'uscita
mondo.Mondo.aggiorna_sensori_robot = aggiorna
r = esegui.esegui(sys.argv[2], sys.argv[3], 480, {"seme": int(sys.argv[6])}, sys.argv[4])
ev = r["eventi"]
salv = [e["t"] for e in ev if e["tipo"] == "salvata"]
def primo(p):
    x = [e["t"] for e in ev if re.search(p, e["testo"])]
    return x[0] if x else None
p = r.get("punteggio") if isinstance(r.get("punteggio"), dict) else {}
righe = [f"{t:6.1f} {m[:110]}" for t, m in r["log"] if re.search(r"^Uscita: con la camera|^Ingresso: a fine nastro|"
         r"^Uscita: la striscia nera è passata|INGRESSO, torno|dietrofront", m)][:6]
print("RISULTATO " + json.dumps({"fine": r["fine"], "durata": r["durata"], "lop": p.get("lop"), "palline": len(salv),
      "ultima": salv[-1] if salv else None, "uscita": primo("porta giusta"), "dall_ingresso": primo("dall'INGRESSO"),
      "entrato": primo("Entrato nell'arena"), "fuori_cm": st["fuori"], "righe": righe}))
'''


def main():
    cartella = os.path.abspath(sys.argv[1])
    modi = (sys.argv[2] if len(sys.argv) > 2 else "normale").split(",")
    semi = [int(s) for s in (sys.argv[3] if len(sys.argv) > 3 else "1").split(",")]
    nome_v = os.path.basename(cartella)
    for modo in modi:
        for seme in semi:
            nome = f"uscita_arena_{nome_v}_{modo}_{seme}"
            out = subprocess.run([sys.executable, "-c", GARA, SIM, cartella, nome, "arena_parete", modo, str(seme)],
                                 capture_output=True, text=True, cwd=QUI, timeout=1500)
            f = os.path.join(SIM, f"replay_{nome}.json")
            if os.path.exists(f):
                os.remove(f)
            r = [x for x in out.stdout.splitlines() if x.startswith("RISULTATO ")]
            if not r:
                print(f"{nome_v} {modo} seme {seme}: il simulatore non è partito\n{out.stderr[-1500:]}")
                continue
            r = json.loads(r[-1][10:])
            dopo = f"{r['uscita'] - r['ultima']:.0f} s dopo l'ultima pallina" if r["uscita"] and r["ultima"] else "NON USCITO"
            print(f"{nome_v} {modo} seme {seme}: {r['fine']} a {r['durata']:.0f} s, LoP {r['lop']}, palline {r['palline']}, "
                  f"entrato a {r['entrato']}, uscita {dopo}"
                  + (f", USCITO DALL'INGRESSO a {r['dall_ingresso']:.0f} s" if r["dall_ingresso"] else "")
                  + (f", seguilinea partito {r['fuori_cm']} cm oltre il muro" if r["fuori_cm"] is not None else ""))
            for x in r["righe"]:
                print("     ", x)


if __name__ == "__main__":
    main()
