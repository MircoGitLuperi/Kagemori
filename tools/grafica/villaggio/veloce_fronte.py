"""Corsa FRONTALE dello scagnozzo veloce dal disegno dell'utente
(originale_veloce_corsa_fronte.jpeg: una riga di 8 fotogrammi su nero, scritte a sinistra).

Toglie le scritte e solo il nero attaccato al bordo (JPEG: soglia un po' piu' alta e via i puntini),
allinea le figure (piedi a terra, centro del busto) e scrive la striscia da 8 fotogrammi
assets/capitolo3_villaggio/scagnozzo_veloce_fronte.png. La figura occupa il 90% dell'altezza
del fotogramma (come uno scagnozzo in piedi); il disegno resta alla sua risoluzione.
Uso: python veloce_fronte.py
"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
SRC = HERE / "originale_veloce_corsa_fronte.jpeg"
OUT = HERE.parents[2] / "assets" / "capitolo3_villaggio" / "scagnozzo_veloce_fronte.png"
LABEL_W = 265     # a sinistra ci sono le scritte "NINJA VELOCE" / "Corsa Frontale"
T = 22            # sotto questo valore (canale piu' chiaro) il pixel e' nero
FILL = 0.90       # altezza della figura rispetto al fotogramma


def figures():
    rgb = np.asarray(Image.open(SRC).convert("RGB")).copy()
    rgb[:, :LABEL_W] = 0
    dark = rgb.max(axis=2) < T
    core = ndimage.binary_closing(~dark, iterations=2)
    lab, _ = ndimage.label(~core)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    fig = ndimage.binary_fill_holes(~np.isin(lab, list(border)))
    fig = ndimage.binary_opening(fig, iterations=1)
    lab2, k2 = ndimage.label(ndimage.binary_dilation(fig, iterations=3))
    sizes = ndimage.sum(fig, lab2, range(1, k2 + 1))
    objs = ndimage.find_objects(lab2)
    figs = []
    for i, s in enumerate(sizes):
        if s < 3000:
            continue
        sl = objs[i]
        m = fig[sl] & (lab2[sl] == i + 1)
        alpha = np.clip(ndimage.gaussian_filter(m.astype(np.float32), 0.6) * 1.2, 0, 1)
        rgba = np.dstack([rgb[sl], (alpha * 255).astype(np.uint8)])
        ys, xs = np.nonzero(m)
        up = ys < ys.min() + (ys.max() - ys.min()) * 0.55
        figs.append(dict(img=Image.fromarray(rgba, "RGBA"), x0=sl[1].start, y0=sl[0].start,
                         bottom=sl[0].start + ys.max(), cx=sl[1].start + np.median(xs[up])))
    figs.sort(key=lambda f: f["x0"])
    g = max(f["bottom"] for f in figs)
    for f in figs:
        f["ground"] = g
    return figs


def main():
    figs = figures()
    assert len(figs) == 8, len(figs)
    tall = max(f["ground"] - f["y0"] for f in figs) + 3
    H = round(tall / FILL)
    W = max(f["img"].width for f in figs) + 30
    strip = Image.new("RGBA", (W * 8, H), (0, 0, 0, 0))
    for i, f in enumerate(figs):
        strip.alpha_composite(f["img"], (i * W + round(W / 2 - (f["cx"] - f["x0"])),
                                         round(H - 3 - (f["ground"] - f["y0"]))))
    strip.save(OUT)
    print("scritto", OUT, strip.size)


if __name__ == "__main__":
    main()
