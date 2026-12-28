"""Corsa FRONTALE dello scagnozzo corazzato dal disegno dell'utente
(originale_corazzato_corsa_fronte.png: foglio 4x2 su sfondo nero, 8 fotogrammi di corsa).

Toglie solo il nero attaccato al bordo del foglio (le ombre quasi nere dei pantaloni restano),
allinea le figure (piedi a terra, centro del busto) e scrive la striscia da 8 fotogrammi
assets/capitolo3_villaggio/scagnozzo_corazzato_fronte.png, alta 450 come gli altri scagnozzi.
Uso: python corazzato_fronte.py
"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
SRC = HERE / "originale_corazzato_corsa_fronte.png"
OUT = HERE.parents[2] / "assets" / "capitolo3_villaggio" / "scagnozzo_corazzato_fronte.png"
FRAME_H = 450
T = 14            # sotto questo valore (canale piu' chiaro) il pixel e' nero


def figures():
    rgb = np.asarray(Image.open(SRC).convert("RGB")).astype(np.uint8)
    dark = rgb.max(axis=2) < T
    core = ndimage.binary_closing(~dark, iterations=3)   # chiude i varchi sottili nel contorno
    lab, _ = ndimage.label(~core)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    fig = ndimage.binary_fill_holes(~np.isin(lab, list(border)))
    lab2, k2 = ndimage.label(ndimage.binary_dilation(fig, iterations=4))
    sizes = ndimage.sum(fig, lab2, range(1, k2 + 1))
    objs = ndimage.find_objects(lab2)
    figs = []
    for i, s in enumerate(sizes):
        if s < 20000:
            continue
        sl = objs[i]
        m = fig[sl] & (lab2[sl] == i + 1)
        alpha = np.clip(ndimage.gaussian_filter(m.astype(np.float32), 0.6) * 1.2, 0, 1)
        rgba = np.dstack([rgb[sl], (alpha * 255).astype(np.uint8)])
        ys, xs = np.nonzero(m)
        up = ys < ys.min() + (ys.max() - ys.min()) * 0.55
        figs.append(dict(img=Image.fromarray(rgba, "RGBA"), x0=sl[1].start, y0=sl[0].start,
                         bottom=sl[0].start + ys.max(), cx=sl[1].start + xs[up].mean()))
    H0 = rgb.shape[0]
    figs.sort(key=lambda f: (f["y0"] > H0 * 0.45, f["x0"]))
    for row in (False, True):
        g = max(f["bottom"] for f in figs if (f["y0"] > H0 * 0.45) == row)
        for f in figs:
            if (f["y0"] > H0 * 0.45) == row:
                f["ground"] = g
    return figs


def main():
    figs = figures()
    assert len(figs) == 8, len(figs)
    H = max(f["ground"] - f["y0"] for f in figs) + 10
    W = max(f["img"].width for f in figs) + 60
    k = FRAME_H / H
    fw = round(W * k)
    strip = Image.new("RGBA", (fw * 8, FRAME_H), (0, 0, 0, 0))
    for i, f in enumerate(figs):
        o = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        o.alpha_composite(f["img"], (round(W / 2 - (f["cx"] - f["x0"])), round(H - 3 - (f["ground"] - f["y0"]))))
        strip.alpha_composite(o.resize((fw, FRAME_H), Image.LANCZOS), (i * fw, 0))
    strip.save(OUT)
    print("scritto", OUT, strip.size)


if __name__ == "__main__":
    main()
