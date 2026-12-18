"""Prova della PALLINA LASCIATA LONTANO DAL TRIANGOLO (FIX 189, scatola nera 18/12 09:13, V72.1, 535-545 s).

Niente simulatore: si prendono dal codice vero (con ast) ScaricaPalla, AccostaTriangolo e (dalla V72.2) FrontaleScarico e
le si fa girare in un mondo finto: il triangolo è dritto davanti, a 67 cm; il robot avanza di 0,35 cm al secondo per ogni
punto di velocità (a 34: 12 cm/s, come il 18/12: da 67 a 37 cm in 2,5 s). Il laser davanti GREZZO, oltre 50 cm, legge 0
una volta su due ("niente entro la portata", come il 18/12); quello filtrato legge la distanza vera.
Stampa a che distanza dal bordo del triangolo il robot apre la pinza (SCARICO_CM = 3: giusto sotto ~10 cm).

Uso: python3 -I prova_scarico_laser_zero.py <cartella versione>
"""
import ast
import os
import sys
import time
import types

V = os.path.abspath(sys.argv[1])
MONDO = {"D": 67.0, "vel": 0.0, "t": time.time(), "letture": 0, "aperta_a": None}
K = 0.35


def muovi():
    adesso = time.time()
    MONDO["D"] = max(0.0, MONDO["D"] - MONDO["vel"] * K * (adesso - MONDO["t"]))
    MONDO["t"] = adesso


def grezzo():
    MONDO["letture"] += 1
    return 0 if MONDO["D"] > 50 and MONDO["letture"] % 2 else int(MONDO["D"])


class RobotFinto:
    def Sterzo(self, v, s):
        muovi(); MONDO["vel"] = v

    def Stop(self):
        muovi(); MONDO["vel"] = 0

    def Dritto(self, v, t, heading_ref=None, ruota=False):
        muovi(); MONDO["vel"] = v; time.sleep(t); muovi(); MONDO["vel"] = 0

    def GetSensori(self):
        muovi()
        return {"switch": (False, True), "distanze": (84, grezzo(), 25), "imu": (0, 0, 0)}

    def Distanze(self):
        muovi(); return (84, grezzo(), 25)

    def FrontaleFiltrato(self, finestra=None):
        muovi(); return int(MONDO["D"])

    def GetGyro(self):
        return (0, 0, 0)

    def RuotaVerso(self, *a, **k):
        return True

    def Gira(self, *a, **k):
        pass


def main():
    sorgente = open(os.path.join(V, "RwdFoto.py"), encoding="utf-8").read()
    albero = ast.parse(sorgente)
    nomi = {"ScaricaPalla", "AccostaTriangolo", "FrontaleScarico"}
    fn = [n for n in albero.body if isinstance(n, ast.FunctionDef) and n.name in nomi]
    spec = os.path.join(V, "ViennaDataConf.py")
    conf = types.ModuleType("ViennaDataConf")
    conf.__file__ = spec
    exec(compile(open(spec, encoding="utf-8").read(), spec, "exec"), conf.__dict__)
    rob = RobotFinto()
    cv2f = types.SimpleNamespace(imshow=lambda *a: None, waitKey=lambda *a: -1, destroyAllWindows=lambda: None,
                                 resize=lambda a, *x, **k: a, INTER_AREA=0)

    def cerca(array, tipo):
        muovi()
        return True, 5000, 112, 112, tipo, None

    def svuota():
        MONDO["aperta_a"] = MONDO["D"]
    ns = {"Rwd": rob, "RwdConf": conf, "cv2": cv2f, "time": time, "print": lambda *a, **k: print("     ", *a),
          "WebCam": types.SimpleNamespace(CamAr=types.SimpleNamespace(capture_array=lambda: None), CercaPortaTri=cerca),
          "GiraVersoMemoria": lambda *a: None, "MemorizzaPosizione": lambda *a: None, "SvuotaPinza": svuota,
          "LaserVeri": lambda: (84, int(MONDO["D"]) or 150, 25), "PosMem": {}, "VelArena": conf.VelArena}
    exec(compile(ast.Module(body=fn, type_ignores=[]), "RwdFoto.py", "exec"), ns)
    print(f"== {os.path.basename(V)}: triangolo a 67 cm, laser grezzo a 0 una volta su due oltre 50 cm")
    ns["ScaricaPalla"](1)
    d = MONDO["aperta_a"]
    print(f"== pinza aperta a {d:.0f} cm dal bordo del triangolo: "
          f"{'DENTRO (giusto)' if d is not None and d <= 12 else 'FUORI (sbagliato)'}")


if __name__ == "__main__":
    main()
