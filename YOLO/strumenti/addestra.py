"""Addestra il modello della linea (YOLO11n, 224 x 224, le classi di Cross3) sul dataset di crea_dataset.py, senza
scheda grafica (CPU), e lo esporta in NCNN come i modelli del robot.

    pip install torch torchvision ultralytics ncnn
    python3 YOLO/strumenti/addestra.py <dataset>/data.yaml <cartella risultati> [epoche]

Attenzione alle "trasformazioni" che Ultralytics fa alle foto per allenare meglio:
  - niente SPECCHIO destra-sinistra (fliplr=0): specchiata, una foto col verde a destra diventerebbe una foto col verde
    a sinistra con scritto ancora "Dx";
  - niente MOSAICO (4 foto in una): il robot vede sempre una foto intera e i verdi diventerebbero minuscoli;
  - un po' di colore, luce, rotazione e spostamento sì: è quello che cambia davvero da una gara all'altra.
"""
import os
import shutil
import sys

from ultralytics import YOLO


def main():
    data, uscita = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    epoche = int(sys.argv[3]) if len(sys.argv) > 3 else 60
    modello = YOLO("yolo11n.pt")      # il punto di partenza di Ultralytics (lo scarica da GitHub)
    modello.train(data=data, imgsz=224, epochs=epoche, batch=64, device="cpu", workers=4, project=uscita, name="linea",
                  exist_ok=True, fliplr=0.0, mosaic=0.0, degrees=8.0, translate=0.1, scale=0.3, hsv_h=0.02, hsv_s=0.5,
                  hsv_v=0.4, patience=20, seed=1, plots=True, verbose=False)
    migliore = os.path.join(uscita, "linea", "weights", "best.pt")
    YOLO(migliore).export(format="ncnn", imgsz=224)
    ncnn = os.path.join(uscita, "linea", "weights", "best_ncnn_model")
    finale = os.path.join(uscita, "best_ncnn_model_Linea")
    if os.path.exists(finale):
        shutil.rmtree(finale)
    shutil.copytree(ncnn, finale)
    print("Modello NCNN pronto:", finale)


if __name__ == "__main__":
    main()
