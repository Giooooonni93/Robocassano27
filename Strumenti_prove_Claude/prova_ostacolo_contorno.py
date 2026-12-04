"""Prova dell'AGGIRAMENTO DELL'OSTACOLO (FIX 157, il prof il 04/12: "quando aggira l'ostacolo fa un giro troppo largo,
sfruttiamo meglio i sensori laser"; scatola nera V64 04/12 10:16: aggiramenti da 16,6, 23 e 22,5 s).

Per ogni ostacolo aggirato si misura, dal simulatore:
  - quanto dura (da "OSTACOLO: lo aggiro" a "FINE OSTACOLO");
  - quanto si allontana il centro del robot dall'ostacolo (distanza massima dal bordo dell'ostacolo);
  - gli urti contro l'ostacolo durante l'aggiramento.
E alla fine com'è finita la gara.
Opzione "grande": l'ostacolo della pista `gara` diventa 20 x 20 cm (la scatola di cartone vera è più grande di quella
del simulatore, 10 x 10). Il simulatore non si tocca: tutto dentro questo script.

Uso: python3 prova_ostacolo_contorno.py <cartella versione> [scenario, es. gara] [semi, es. 1,2] [grande]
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
if sys.argv[6] == "grande":
    crea = campo.crea_campo
    def crea_grande(nome):
        C = crea(nome)
        o = C.get("ostacolo")
        if o:
            cx, cy = o["x"] + o["w"] / 2, o["y"] + o["h"] / 2
            C["ostacolo"] = {"x": cx - 10, "y": cy - 10, "w": 20, "h": 20}
        return C
    campo.crea_campo = crea_grande
st = {"in": None, "giri": [], "max": 0.0, "urti": 0, "n_log": 0, "n_ev": 0}
def dist_rett(x, y, r):
    x0, y0, x1, y1 = r
    dx = max(x0 - x, 0, x - x1)
    dy = max(y0 - y, 0, y - y1)
    return math.hypot(dx, dy)
sens = mondo.Mondo.aggiorna_sensori_robot
def aggiorna(self):
    sens(self)
    nuovi = self.log[st["n_log"]:]
    st["n_log"] = len(self.log)
    ev = self.eventi[st["n_ev"]:]
    st["n_ev"] = len(self.eventi)
    for _, m in nuovi:
        if (m.strip() == "OSTACOLO" or m.startswith("OSTACOLO: lo aggiro")) and st["in"] is None:
            st["in"], st["max"], st["urti"] = self.t, 0.0, 0
        elif st["in"] is not None and (m.startswith("FINE OSTACOLO") or m.startswith("Ostacolo interrotto")
                                       or "non riesco ad aggirarlo da nessun lato" in m):
            st["giri"].append({"da": round(st["in"], 1), "durata": round(self.t - st["in"], 1),
                               "lontano_cm": round(st["max"], 1), "urti": st["urti"], "fine": m[:40]})
            st["in"] = None
    if st["in"] is not None and self._rett_ost:
        d = min(dist_rett(self.x, self.y, r) for r in self._rett_ost)
        st["max"] = max(st["max"], d)
        st["urti"] += sum(1 for e in ev if e["tipo"] == "urto")
mondo.Mondo.aggiorna_sensori_robot = aggiorna
r = esegui.esegui(sys.argv[2], sys.argv[3], 480, {"seme": int(sys.argv[5])}, sys.argv[4])
p = r.get("punteggio") if isinstance(r.get("punteggio"), dict) else {}
print("RISULTATO " + json.dumps({"fine": r["fine"], "durata": r["durata"], "lop": p.get("lop"), "giri": st["giri"]}))
'''


def main():
    cartella = os.path.abspath(sys.argv[1])
    scenario = sys.argv[2] if len(sys.argv) > 2 else "gara"
    semi = [int(s) for s in (sys.argv[3] if len(sys.argv) > 3 else "1").split(",")]
    grande = "grande" if len(sys.argv) > 4 and sys.argv[4] == "grande" else "normale"
    nome_v = os.path.basename(cartella)
    for seme in semi:
        nome = f"ostacolo_contorno_{nome_v}_{scenario}_{grande}_{seme}"
        out = subprocess.run([sys.executable, "-c", GARA, SIM, cartella, nome, scenario, str(seme), grande],
                             capture_output=True, text=True, cwd=QUI, timeout=1500)
        f = os.path.join(SIM, f"replay_{nome}.json")
        if os.path.exists(f):
            os.remove(f)
        r = [x for x in out.stdout.splitlines() if x.startswith("RISULTATO ")]
        if not r:
            print(f"{nome_v} {scenario} seme {seme}: il simulatore non è partito\n{out.stderr[-1500:]}")
            continue
        r = json.loads(r[-1][10:])
        print(f"{nome_v} ({scenario}, ostacolo {grande}, seme {seme}): {r['fine']} a {r['durata']:.0f} s, LoP {r['lop']}")
        for g in r["giri"]:
            print(f"      ostacolo a {g['da']} s: {g['durata']} s, al massimo {g['lontano_cm']} cm dall'ostacolo, "
                  f"urti {g['urti']} ({g['fine']})")
        if not r["giri"]:
            print("      nessun aggiramento")


if __name__ == "__main__":
    main()
