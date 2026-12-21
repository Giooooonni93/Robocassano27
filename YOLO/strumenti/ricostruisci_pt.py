"""Ricostruisce il .pt (PyTorch, Ultralytics) di un modello di gara partendo dalla sua cartella NCNN (19/12).

    python3 YOLO/strumenti/ricostruisci_pt.py Modelli_YOLO/best_ncnn_model_Cross3 Cross3_ricostruito.pt

Il NCNN contiene tutti i pesi (fp32) ma con la BatchNorm "fusa" dentro le convoluzioni. Lo script crea uno YOLO11n vuoto con
le classi scritte in metadata.yaml, ci copia i pesi nello stesso ordine in cui pnnx li ha esportati (la testa Detect va livello
per livello: cv2[0], cv3[0], cv2[1], ...) e rimette le BatchNorm "neutre" (scala 1, media 0, varianza 1, spostamento = bias).
Il risultato si usa come un best.pt qualsiasi: si prova (YOLO("...pt").predict) e si riaddestra con foto nuove.
Provato il 19/12: Cross3 = stessa classe del NCNN su 2.013 foto su 2.013 (sicurezza +-0,0004 in media); PalCol3, TrianFull3,
Exit3 su 1.722 foto della camera arena: 1.721 uguali (l'altra è un pareggio tra due riquadri).
Serve: pip install torch ultralytics (il NCNN si legge senza ncnn).
"""
import struct
# Legge model.ncnn.param + model.ncnn.bin: elenco dei livelli con i loro pesi (in ordine)
import numpy as np
def leggi(cartella):
    righe = open(f"{cartella}/model.ncnn.param").read().split("\n")[2:]
    b = open(f"{cartella}/model.ncnn.bin", "rb").read(); pos = 0
    out = []
    def pesi_con_flag(n):
        nonlocal pos
        flag = struct.unpack_from("<I", b, pos)[0]; pos += 4
        if flag == 0:
            a = np.frombuffer(b, np.float32, n, pos); pos += 4 * n
        elif flag == 0x01306B47:
            a = np.frombuffer(b, np.float16, n, pos).astype(np.float32); pos += 2 * n
            pos = (pos + 3) // 4 * 4
        else:
            raise ValueError(f"flag {flag:x}")
        return a
    def raw(n):
        nonlocal pos
        a = np.frombuffer(b, np.float32, n, pos); pos += 4 * n
        return a
    for r in righe:
        p = r.split()
        if not p: continue
        tipo, nome, ni, no = p[0], p[1], int(p[2]), int(p[3])
        par = {}
        for kv in p[4 + ni + no:]:
            k, v = kv.split("=", 1); par[k] = v
        if tipo in ("Convolution", "ConvolutionDepthWise"):
            nout, nw = int(par["0"]), int(par["6"])
            w = pesi_con_flag(nw)
            bias = raw(nout) if par.get("5", "0") == "1" else None
            out.append(dict(tipo=tipo, nome=nome, nout=nout, k=int(par.get("1", 1)), s=int(par.get("3", 1)),
                            g=int(par.get("7", 1)), w=w, b=bias))
        elif tipo == "MemoryData":
            w, h, c = int(par.get("0", 0)), int(par.get("1", 0)), int(par.get("2", 0))
            n = max(w, 1) * max(h, 1) * max(c, 1)
            out.append(dict(tipo=tipo, nome=nome, dati=raw(n), forma=(c, h, w)))
    return out, pos, len(b)


import sys, torch, yaml, datetime
import torch.nn as nn
from ultralytics.nn.tasks import DetectionModel
from ultralytics.nn.modules import Conv, DWConv

cartella, uscita, arch = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "yolo11n.yaml")
meta = yaml.safe_load(open(f"{cartella}/metadata.yaml"))
names = meta["names"]
m = DetectionModel(arch, nc=len(names), verbose=False)
m.names = names
m.eval()

# ordine in cui le Conv2d vengono eseguite (come le vede pnnx)
ordine = []
hooks = [mod.register_forward_hook(lambda mod, i, o: ordine.append(mod)) for mod in m.modules() if isinstance(mod, nn.Conv2d)]
with torch.no_grad():
    m(torch.zeros(1, 3, 224, 224))
for h in hooks: h.remove()
visti = []
for c in ordine:
    if all(c is not v for v in visti): visti.append(c)
# la testa (Detect) in NCNN va livello per livello: cv2[0], cv3[0], cv2[1], cv3[1], ... poi la DFL
nomi = {id(mod): n for n, mod in m.named_modules()}
testa = str(len(m.model) - 1)
corpo = [c for c in visti if not nomi[id(c)].startswith(f"model.{testa}.")]
def ramo(pref): return [c for c in visti if nomi[id(c)].startswith(pref)]
visti = corpo + [c for i in range(3) for c in ramo(f"model.{testa}.cv2.{i}.") + ramo(f"model.{testa}.cv3.{i}.")] + ramo(f"model.{testa}.dfl")
ncnn, _, _ = leggi(cartella)
conv_ncnn = [l for l in ncnn if l["tipo"] != "MemoryData"]
print("Conv2d in PyTorch:", len(visti), " convoluzioni NCNN:", len(conv_ncnn))
assert len(visti) == len(conv_ncnn)

# la BatchNorm che segue ogni Conv2d (Conv e DWConv di Ultralytics: conv -> bn -> act)
bn_di = {}
for mod in m.modules():
    if isinstance(mod, (Conv, DWConv)) and hasattr(mod, "bn"):
        bn_di[id(mod.conv)] = mod.bn

for c, l in zip(visti, conv_ncnn):
    W = torch.from_numpy(l["w"].copy()).reshape(c.weight.shape)
    assert c.out_channels == l["nout"] and c.kernel_size[0] == l["k"] and c.groups == l["g"], (c, l["nome"])
    b = torch.from_numpy(l["b"].copy()) if l["b"] is not None else torch.zeros(l["nout"])
    with torch.no_grad():
        c.weight.copy_(W)
        bn = bn_di.get(id(c))
        if bn is not None:
            # il NCNN ha la BatchNorm "fusa" dentro la convoluzione: la rimetto neutra (scala 1, media 0, varianza 1)
            bn.weight.fill_(1.0); bn.bias.copy_(b); bn.running_mean.zero_(); bn.running_var.fill_(1.0 - bn.eps)
        elif c.bias is not None:
            c.bias.copy_(b)
        else:
            assert l["b"] is None or float(np.abs(l["b"]).max()) == 0, l["nome"]

ck = {"date": datetime.datetime.now().isoformat(), "version": meta.get("version"), "license": meta.get("license"),
      "docs": "ricostruito dal modello NCNN di gara (Claude, 19/12/2026): " + meta.get("description", ""),
      "epoch": -1, "best_fitness": None, "optimizer": None, "ema": None, "updates": None, "train_metrics": {},
      "train_args": {"task": "detect", "imgsz": 224, "model": arch, "data": meta.get("description", "").split(" on ")[-1],
                     "fliplr": 0.0},
      "model": m.half()}
torch.save(ck, uscita)
print("scritto", uscita)
