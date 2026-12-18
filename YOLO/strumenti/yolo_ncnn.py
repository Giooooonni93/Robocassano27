"""Fa girare un modello YOLO del robot (formato NCNN, cartella best_ncnn_model_*) su un computer qualsiasi, senza il robot
e senza Ultralytics/torch: serve solo `pip install ncnn opencv-python numpy`.

Prepara l'immagine come il robot (224 x 224, colori RGB, valori 0-1) e restituisce i riquadri come Ultralytics:
[(classe, sicurezza, (x1, y1, x2, y2)), ...] dal più sicuro, coordinate in pixel sull'immagine 224 x 224.

    from yolo_ncnn import Modello
    m = Modello("Modelli_YOLO/best_ncnn_model_Cross3")
    m.riquadri(immagine_bgr)          # tutti i riquadri sopra 0,25
    m.come_il_robot(immagine_bgr)     # la risposta che usa VerificaVerde (sicurezza 0,7, regola dei verdi in alto)
"""
import os

import cv2
import ncnn
import numpy as np
import yaml


class Modello:
    def __init__(self, cartella):
        self.net = ncnn.Net()
        # un thread solo: con più thread, se il computer è occupato (per esempio da un addestramento) ncnn rallenta
        # moltissimo; per una foto 224 x 224 un thread basta
        self.net.opt.num_threads = int(os.environ.get("NCNN_THREADS", "1"))
        self.net.load_param(os.path.join(cartella, "model.ncnn.param"))
        self.net.load_model(os.path.join(cartella, "model.ncnn.bin"))
        with open(os.path.join(cartella, "metadata.yaml"), encoding="utf-8") as f:
            nomi = yaml.safe_load(f)["names"]
        self.nomi = [nomi[k] for k in sorted(nomi)]

    def uscita(self, bgr):
        """L'uscita grezza del modello: (4 + numero di classi) x 1029."""
        x = cv2.resize(bgr, (224, 224), interpolation=cv2.INTER_AREA)
        m = ncnn.Mat.from_pixels(np.ascontiguousarray(x), ncnn.Mat.PixelType.PIXEL_BGR2RGB, 224, 224)
        m.substract_mean_normalize([], [1 / 255.0] * 3)      # NON ncnn.Mat(numpy): dà risposte sbagliate
        ex = self.net.create_extractor()
        ex.input("in0", m)
        _, o = ex.extract("out0")
        return np.array(o)

    def riquadri(self, bgr, soglia=0.25, nms=0.5):
        o = self.uscita(bgr)
        sc = o[4:]
        conf, cls = sc.max(0), sc.argmax(0)
        idx = np.where(conf >= soglia)[0]
        if not len(idx):
            return []
        b = [(o[0, i] - o[2, i] / 2, o[1, i] - o[3, i] / 2, o[0, i] + o[2, i] / 2, o[1, i] + o[3, i] / 2) for i in idx]
        tieni = cv2.dnn.NMSBoxes([[x1, y1, x2 - x1, y2 - y1] for x1, y1, x2, y2 in b],
                                 [float(conf[i]) for i in idx], soglia, nms)
        out = [(self.nomi[int(cls[idx[j]])], float(conf[idx[j]]), tuple(float(v) for v in b[j]))
               for j in np.array(tieni).flatten()]
        return sorted(out, key=lambda r: -r[1])

    def come_il_robot(self, bgr):
        """Come ViennaClsWebCam.VerificaVerde: il riquadro più sicuro sopra 0,7; un verde (o "Di") tutto nella parte alta
        dell'immagine (y < 80) conta come "Ln". Restituisce (classe, sicurezza) oppure ("No", 0)."""
        r = self.riquadri(bgr, soglia=0.7)
        if not r:
            return "No", 0.0
        cls, conf, (x1, y1, x2, y2) = r[0]
        if y1 < 80 and y2 < 80 and cls in ("Dx", "Fr", "Sx", "Di"):
            cls = "Ln"
        return cls, conf
