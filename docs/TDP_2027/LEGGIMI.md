# TDP 2027 (Team Description Paper)

- `TDP_RoboCassano27_2027.docx`: il TDP compilato, da correggere in Word. **In giallo** le cose che non sappiamo ancora
  (gare passate di Gioele, Antonio e Giuseppe, date della gara 2027, link ai video): vanno scritte prima di consegnarlo.
- `TDP_RoboCassano27_2027.pdf`: lo stesso in PDF (si consegna il PDF).

Fatto il 18/12/2026 sulla struttura e sulla grafica del modello ufficiale RoboCupJunior Rescue (Line & Maze) TDP Template
(2024; il TDP 2026 della squadra usa la stessa struttura): Letter, margini 0,75", Calibri 11, titoli Times New Roman,
5-10 pagine dall'Abstract alla Conclusione (qui 8), abstract di 150-250 parole (qui 234). Il modello 2027 non era
ancora raggiungibile da qui: quando esce, controllare se le sezioni sono cambiate.

Solo i nomi dei ragazzi (repository pubblico): i cognomi si aggiungono nella copia da consegnare.

Per rigenerarlo (dopo aver cambiato i testi in `sorgenti/crea_tdp.js`):

```
cd docs/TDP_2027/sorgenti
node crea_tdp.js ../TDP_RoboCassano27_2027.docx && python3 pulisci.py ../TDP_RoboCassano27_2027.docx
```

Le figure: foto da `immagini/foto_robot/`, CAD e schema elettrico dal TDP 2026, grafici dall'Engineering Journal,
diagrammi `hw.mmd` e `sw.mmd` (Mermaid, `mmdc -s 3 -b white`).
