"""Attacco FRONTALE dello scagnozzo corazzato dal disegno dell'utente
(originale_corazzato_attacco_fronte.jpeg: una riga da 8 su nero, scritte a sinistra):
  1-2 pronto, 3 alza la mazza, 4 mazza in alto (tenuta durante la carica),
  5 colpo, 6 impatto a terra, 7-8 si rialza.
Le scie del colpo (pezzi chiari staccati) vanno alla figura piu' vicina.
Scrive assets/capitolo3_villaggio/scagnozzo_corazzato_attacco_fronte.png (8 fotogrammi, piedi in
basso al centro). Il corpo (cappello -> piedi) occupa BODY del fotogramma: nel gioco la striscia si
disegna alta ENEMY_H / BODY * BODY_RUN per avere il corpo grande come nella corsa.
Uso: python corazzato_attacco_fronte.py
"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
from normale_fronte import open_gaps

HERE = Path(__file__).resolve().parent
SRC = HERE / "originale_corazzato_attacco_fronte.jpeg"
OUT = HERE.parents[2] / "assets" / "capitolo3_villaggio" / "scagnozzo_corazzato_attacco_fronte.png"
T = 22
GROUND = 456     # riga dei piedi nel foglio (tutte le figure stanno sulla stessa linea)
HAT_TOP = 308    # punta del cappello del fotogramma 1


def figures():
    rgb = np.asarray(Image.open(SRC).convert("RGB")).copy()
    rgb[:, :165] = 0                 # riquadro "NINJA CORAZZATO"
    rgb[345:418, 170:262] = 0        # riquadro "Attacco Frontale" (sotto passa la mazza del fotogramma 1)
    dark = rgb.max(axis=2) < T
    core = ndimage.binary_closing(~dark, iterations=2)
    lab, _ = ndimage.label(~core)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    fig = ndimage.binary_fill_holes(~np.isin(lab, list(border)))
    fig = ndimage.binary_opening(fig, iterations=1)
    # le scie del colpo attaccano il fotogramma 5 al 6: taglio i pezzi troppo larghi nella colonna piu' stretta
    lab2, k2 = ndimage.label(fig)
    objs = ndimage.find_objects(lab2)
    widths = sorted(o[1].stop - o[1].start for o in objs if o is not None)
    for j, o in enumerate(objs):
        w = o[1].stop - o[1].start
        if w > 1.6 * widths[len(widths) // 2]:
            cols = (lab2[o] == j + 1).sum(axis=0)
            lo, hi = int(w * 0.35), int(w * 0.65)
            cut = o[1].start + lo + int(np.argmin(cols[lo:hi]))
            fig[:, cut] = False
    fig[GROUND + 1:] = False         # le scintille dell'impatto sotto i piedi non contano
    lab2, k2 = ndimage.label(fig)
    sizes = ndimage.sum(fig, lab2, range(1, k2 + 1))
    order = np.argsort(sizes)[::-1]
    big = [int(i) + 1 for i in order[:8]]
    cms = {b: ndimage.center_of_mass(fig, lab2, b) for b in big}
    owner = np.zeros_like(lab2)
    for i, s in enumerate(sizes):
        j = i + 1
        if s < 15:
            continue
        if j in big:
            owner[lab2 == j] = j
        else:
            cy, cx = ndimage.center_of_mass(fig, lab2, j)
            owner[lab2 == j] = min(big, key=lambda b: abs(cms[b][1] - cx))
    figs = []
    for b in big:
        m = owner == b
        ys, xs = np.nonzero(m)
        sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
        mm = m[sl]
        alpha = np.clip(ndimage.gaussian_filter(mm.astype(np.float32), 0.6) * 1.2, 0, 1)
        img = open_gaps(Image.fromarray(np.dstack([rgb[sl], (alpha * 255).astype(np.uint8)]), "RGBA"))
        # centro: le gambe (ultimo quarto in basso), cosi' la mazza non sposta la figura
        legs = ys > ys.max() - (ys.max() - ys.min()) * 0.12
        figs.append(dict(img=img, x0=sl[1].start, y0=sl[0].start, bottom=ys.max(),
                         cx=float(np.median(xs[legs]))))
    figs.sort(key=lambda f: f["x0"])
    return figs, rgb


def main():
    figs, rgb = figures()
    g = GROUND
    body_h = g - HAT_TOP
    top = min(f["y0"] for f in figs)
    H = g - top + 8
    W = max(max(f["img"].width for f in figs) + 40, 2 * max(max(abs(f["x0"] - f["cx"]), abs(f["x0"] + f["img"].width - f["cx"])) for f in figs) + 10)
    W = int(W)
    strip = Image.new("RGBA", (W * 8, H), (0, 0, 0, 0))
    for i, f in enumerate(figs):
        strip.alpha_composite(f["img"], (i * W + round(W / 2 - (f["cx"] - f["x0"])), H - 3 - (g - f["y0"])))
    strip.save(OUT)
    print("scritto", OUT, strip.size, "BODY", round(body_h / H, 3))


if __name__ == "__main__":
    main()
