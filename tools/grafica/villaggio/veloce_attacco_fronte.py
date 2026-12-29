"""Attacco FRONTALE dello scagnozzo veloce dal disegno dell'utente
(originale_veloce_attacco_fronte.png: 7 fotogrammi in due riquadri neri, il resto bianco):
  1 in piedi, 2-3 estrae la katana, 4 katana alzata (tenuta durante la carica),
  5 fendente con la scia, 6-7 si rialza in guardia.
Toglie il bianco fuori dai riquadri e il nero attaccato al bordo, mette i piedi a terra e il centro
sulle gambe. Riscala alla stessa scala della corsa frontale (scagnozzo_veloce_fronte.png, alta 167):
nel gioco la striscia si disegna alta ENEMY_H * altezza / 167 (lo stampa alla fine).
Scrive assets/capitolo3_villaggio/scagnozzo_veloce_attacco_fronte.png (7 fotogrammi).
Uso: python veloce_attacco_fronte.py
"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
SRC = HERE / "originale_veloce_attacco_fronte.png"
ASSETS = HERE.parents[2] / "assets" / "capitolo3_villaggio"
OUT = ASSETS / "scagnozzo_veloce_attacco_fronte.png"
CORSA = ASSETS / "scagnozzo_veloce_fronte.png"
T = 22


def figures():
    rgb = np.asarray(Image.open(SRC).convert("RGB")).copy()
    rgb[:, 826:] = 0; rgb[221:] = 0; rgb[197:, :313] = 0   # sfondo bianco fuori dai due riquadri neri
    dark = rgb.max(axis=2) < T
    core = ndimage.binary_closing(~dark, iterations=2)
    lab, _ = ndimage.label(~core)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    fig = ndimage.binary_fill_holes(~np.isin(lab, list(border)))
    fig = ndimage.binary_opening(fig, iterations=1)
    lab2, k2 = ndimage.label(ndimage.binary_dilation(fig, iterations=4))
    sizes = ndimage.sum(fig, lab2, range(1, k2 + 1))
    objs = ndimage.find_objects(lab2)
    figs = []
    for i, s in enumerate(sizes):
        if s < 1500:
            continue
        sl = objs[i]
        m = fig[sl] & (lab2[sl] == i + 1)
        a = np.clip(ndimage.gaussian_filter(m.astype(np.float32), 0.6) * 1.2, 0, 1)
        ys, xs = np.nonzero(m)
        legs = ys > ys.max() - (ys.max() - ys.min()) * 0.15
        figs.append(dict(img=Image.fromarray(np.dstack([rgb[sl], (a * 255).astype(np.uint8)]), "RGBA"),
                         x0=sl[1].start, y0=sl[0].start, bottom=sl[0].start + ys.max(),
                         cx=sl[1].start + np.median(xs[legs]), h=ys.max() - ys.min()))
    figs.sort(key=lambda f: f["x0"])
    return figs


def main():
    figs = figures()
    assert len(figs) == 7, len(figs)
    ca = np.asarray(Image.open(CORSA))[:, :, 3] > 40
    rows = np.nonzero(ca.any(axis=1))[0]
    k = (rows.max() - rows.min()) / figs[0]["h"]        # ninja in piedi grande come nella corsa
    up = max(f["bottom"] - f["y0"] for f in figs) + 6
    W = 2 * int(max(max(f["cx"] - f["x0"], f["x0"] + f["img"].width - f["cx"]) for f in figs)) + 10
    fw, fh = round(W * k), round(up * k)
    strip = Image.new("RGBA", (fw * 7, fh), (0, 0, 0, 0))
    for i, f in enumerate(figs):
        c = Image.new("RGBA", (W, up), (0, 0, 0, 0))
        c.alpha_composite(f["img"], (round(W / 2 - (f["cx"] - f["x0"])), up - 3 - (f["bottom"] - f["y0"])))
        strip.alpha_composite(c.resize((fw, fh), Image.LANCZOS), (i * fw, 0))
    strip.save(OUT)
    print("scritto", OUT, strip.size, "altezza nel gioco = ENEMY_H *", round(fh / 167, 3))


if __name__ == "__main__":
    main()
