"""Attacco FRONTALE dello scagnozzo normale dal disegno dell'utente
(originale_normale_attacco_fronte.png: riga da 6 su nero in alto a sinistra, resto bianco):
  1 guardia, 2 estrae la katana, 3 katana alzata (tenuta durante la carica), 4 fendente con la scia,
  5 affondo, 6 torna in guardia. Fatto sullo stampo di normale_attacco_laterale.py.
Toglie l'icona "condividi" del telefono, il nero attaccato al bordo e le zone nere chiuse grandi
(tra braccio, katana e testa), allinea piedi a terra e centro sul busto.
Scrive assets/capitolo3_villaggio/scagnozzo_attacco_fronte.png (6 fotogrammi, alla risoluzione del disegno)
e stampa l'altezza a cui disegnarla nel gioco perche' il corpo sia grande come nella corsa frontale (scagnozzo_fronte.png).
Uso: python normale_attacco_laterale.py
"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
SRC = HERE / "originale_normale_attacco_fronte.png"
OUT = HERE.parents[2] / "assets" / "capitolo3_villaggio" / "scagnozzo_attacco_fronte.png"
T = 22


def main():
    rgb = np.asarray(Image.open(SRC).convert("RGB"))[:168, :833].copy()
    rgb[108:145, 768:808] = 0                 # icona "condividi" in basso a destra
    dark = rgb.max(axis=2) < T
    core = ndimage.binary_closing(~dark, iterations=1)
    lab, _ = ndimage.label(~core)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    fig = ~np.isin(lab, list(border))
    sizes0 = ndimage.sum(np.ones_like(dark), lab, range(1, lab.max() + 1))
    for j, n in enumerate(sizes0, 1):
        if j not in border and n >= 10:       # zona nera chiusa grande = sfondo
            fig[lab == j] = False
    lab2, k2 = ndimage.label(fig)
    sizes = ndimage.sum(fig, lab2, range(1, k2 + 1))
    big = [int(i) + 1 for i in np.argsort(sizes)[::-1][:6]]
    cms = {b: ndimage.center_of_mass(fig, lab2, b) for b in big}
    owner = np.zeros_like(lab2)
    for j in range(1, k2 + 1):
        if sizes[j - 1] < 6:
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
        a = np.clip(ndimage.gaussian_filter(m[sl].astype(np.float32), 0.5) * 1.2, 0, 1)
        hh = ys.max() - ys.min()
        torso = (ys > ys.max() - hh * 0.75) & (ys < ys.max() - hh * 0.35)
        figs.append(dict(img=Image.fromarray(np.dstack([rgb[sl], (a * 255).astype(np.uint8)]), "RGBA"),
                         x0=sl[1].start, y0=sl[0].start, bottom=ys.max(), h=hh, cx=float(np.median(xs[torso]))))
    figs.sort(key=lambda f: f["x0"])
    assert len(figs) == 6
    up = max(f["bottom"] - f["y0"] for f in figs) + 4
    W = 2 * int(max(max(f["cx"] - f["x0"], f["x0"] + f["img"].width - f["cx"]) for f in figs)) + 6
    strip = Image.new("RGBA", (W * 6, up), (0, 0, 0, 0))
    for i, f in enumerate(figs):
        strip.alpha_composite(f["img"], (i * W + round(W / 2 - (f["cx"] - f["x0"])), up - 2 - (f["bottom"] - f["y0"])))
    strip.save(OUT)
    run = np.asarray(Image.open(OUT.parent / "scagnozzo_fronte.png"))[:, :, 3] > 40
    rows = np.nonzero(run.any(axis=1))[0]
    BODY_GAME = 120 * (rows.max() - rows.min()) / run.shape[0]    # corpo nella corsa frontale (ENEMY_H 120)
    print("scritto", OUT, strip.size, "altezza nel gioco =", round(up * BODY_GAME / figs[0]["h"], 1))


if __name__ == "__main__":
    main()
