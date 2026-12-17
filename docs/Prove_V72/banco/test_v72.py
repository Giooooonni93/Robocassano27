"""Prove isolate della V72. Nessun accesso all'hardware e nessun avvio di RwdFoto."""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from confronta_lotti import confronta

BASE = Path(__file__).resolve().parents[3] / "ClaudeRob_V72"


def funzioni():
    # RwdFoto avvia la gara al caricamento. Compiliamo soltanto le funzioni provate.
    nomi = {"ConfermaUscitaVisibile", "UscitaConLaCamera", "ControllaOscillazione",
            "AccostaTriangolo", "SwitchSpento"}
    modulo = ast.parse((BASE / "RwdFoto.py").read_text(encoding="utf-8"))
    modulo.body = [f for f in modulo.body if isinstance(f, ast.FunctionDef) and f.name in nomi]
    return compile(modulo, "RwdFoto.py", "exec")


FUNZIONI = funzioni()
PORTA = (0, 0.9, 112, 122, 2000)
INGRESSO = (1, 0.9, 114, 122, 2100)


class Controllore(unittest.TestCase):
    def setUp(self):
        self.robot = Mock()
        self.robot.GetGyro.return_value = (0, 0, 0)
        self.robot.GetSwitch.return_value = {"sw_sof": True}
        self.robot.GetSensori.return_value = {"switch": (False, True)}
        self.robot.FrontaleFiltrato.return_value = 150
        self.robot.RuotaVerso.return_value = True
        self.cam = Mock()
        self.cam.CameraArenaFerma = [0]
        self.cam.PorteViste.return_value = [PORTA]
        self.conf = SimpleNamespace(GradiPerPixelArena=0.3, CURVA_RECUPERO=True, USCITA_CONFERMA_RAPIDA=True,
                                    USCITA_GUARDA_PASSO=45, SCARICO_CM=3, SCARICO_GRADUALE=True,
                                    RETRO_SCARICO_S=0)
        self.env = dict(RwdConf=self.conf, Rwd=self.robot, WebCam=self.cam, print=Mock(),
                        time=Mock(), PorteScartate=[], StoriaOscilla=[], OscillaPausaFino=[0.0],
                        angle_difference=lambda a, b: (a-b+180) % 360-180, FotogrammaNuovo=Mock(),
                        VelCross=47, VelSl=57, VelArena=68, VaiAllUscitaVista=Mock(return_value="uscito"))
        self.env["time"].time.return_value = 5.0
        exec(FUNZIONI, self.env)

    def test_porta_a_zero_gradi(self):
        self.assertTrue(self.env["UscitaConLaCamera"]())
        self.env["VaiAllUscitaVista"].assert_called_once_with(0.0)
        self.assertEqual(self.cam.PorteViste.call_count, 2)

    def test_ingresso_adiacente_in_una_foto(self):
        self.cam.PorteViste.return_value = [PORTA, INGRESSO]
        self.assertFalse(self.env["UscitaConLaCamera"]())
        self.env["VaiAllUscitaVista"].assert_not_called()

    def test_porta_scartata(self):
        self.env["PorteScartate"].append(359)
        self.assertFalse(self.env["UscitaConLaCamera"]())
        self.env["VaiAllUscitaVista"].assert_not_called()

    def test_vista_isolata_nessuna_conferma_rapida(self):
        self.cam.PorteViste.return_value = []
        self.assertIsNone(self.env["ConfermaUscitaVisibile"]([PORTA], 0, []))

    def test_uscita_rifiutata_sull_argento(self):
        self.env["VaiAllUscitaVista"].return_value = "argento"
        self.assertFalse(self.env["UscitaConLaCamera"]())

    def test_camera_ferma(self):
        self.cam.CameraArenaFerma = [1]
        self.assertFalse(self.env["UscitaConLaCamera"]())
        self.robot.RuotaVerso.assert_not_called()

    def test_scansione_originale(self):
        self.conf.USCITA_CONFERMA_RAPIDA = False
        self.assertTrue(self.env["UscitaConLaCamera"]())
        self.assertEqual(self.cam.PorteViste.call_count, 8)

    def curva(self, angolo=359):
        self.env["StoriaOscilla"] = [(i/2, angolo, -2 if i%2 else 0) for i in range(10)]
        return self.env["ControllaOscillazione"](-2)

    def test_stallo_e_passaggio_da_359_a_zero(self):
        self.assertTrue(self.curva())
        self.robot.Dritto.assert_called_once_with(57, 0.65, heading_ref=348, ruota=False)
        self.assertFalse(self.env["StoriaOscilla"])

    def test_curva_in_corso(self):
        self.assertFalse(self.curva(315))
        self.robot.RuotaVerso.assert_not_called()

    def test_nessun_avanzamento_se_bloccato(self):
        self.robot.RuotaVerso.return_value = "bloccato"
        self.assertTrue(self.curva())
        self.robot.Dritto.assert_not_called()

    def test_nessun_avanzamento_con_ostacolo(self):
        self.robot.FrontaleFiltrato.return_value = 10
        self.assertTrue(self.curva())
        self.robot.Dritto.assert_not_called()

    def test_nessun_avanzamento_a_switch_spento(self):
        self.robot.GetSwitch.return_value = {"sw_sof": False}
        self.assertTrue(self.curva())
        self.robot.Dritto.assert_not_called()

    def test_arresto_al_margine(self):
        self.env["LaserVeri"] = Mock(return_value=(18, 4, 17))
        self.env["AccostaTriangolo"]()
        self.robot.Dritto.assert_not_called()
        self.robot.Stop.assert_called()

    def test_interruttore_recupero_spento(self):
        self.conf.CURVA_RECUPERO = False
        self.assertFalse(self.curva())
        self.robot.RuotaVerso.assert_not_called()


class Appaiamento(unittest.TestCase):
    def test_rifiuta_mappe_diverse(self):
        a = dict(realismo=1, seme_mappa=1, percorso="contorto", geometria="a")
        with self.assertRaisesRegex(ValueError, "geometria"):
            confronta({1: a}, {1: dict(a, geometria="b")})

    def test_rifiuta_semi_mancanti(self):
        with self.assertRaisesRegex(ValueError, "Semi diversi"):
            confronta({1: {}}, {})


if __name__ == "__main__":
    unittest.main()
