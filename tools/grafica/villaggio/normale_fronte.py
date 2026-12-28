"""Corsa FRONTALE dello scagnozzo normale dal disegno dell'utente
(originale_normale_corsa_fronte.jpeg: stessa impaginazione del veloce, una riga da 8 su nero).

Usa il ritaglio di veloce_fronte.py; in piu', siccome il vestito e' quasi nero, gli spazi neri
chiusi (tra braccio e fianco) che il riempimento aveva tenuto tornano trasparenti: si tolgono le
macchie nere piu' grosse di una riga di contorno.
Scrive assets/capitolo3_villaggio/scagnozzo_fronte.png (8 fotogrammi).
Uso: python normale_fronte.py
"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
import veloce_fronte as vf

HERE = Path(__file__).resolve().parent
vf.SRC = HERE / "originale_normale_corsa_fronte.jpeg"
OUT = HERE.parents[2] / "assets" / "capitolo3_villaggio" / "scagnozzo_fronte.png"
GAP_T = 18        # nero vero (lo sfondo che si vede tra braccio e fianco)


def open_gaps(img):
    a = np.asarray(img).copy()
    dark = a[..., :3].max(axis=2) < GAP_T
    blobs = ndimage.binary_opening(dark, iterations=2)      # le righe di contorno spariscono
    lab, k = ndimage.label(blobs)
    sz = ndimage.sum(blobs, lab, range(1, k + 1))
    gaps = ndimage.binary_dilation(np.isin(lab, [i + 1 for i, v in enumerate(sz) if v >= 20]), iterations=1) & dark
    a[..., 3] = np.where(gaps, 0, a[..., 3])
    return Image.fromarray(a, "RGBA")


def main():
    figs = vf.figures()
    assert len(figs) == 8, len(figs)
    for f in figs:
        f["img"] = open_gaps(f["img"])
    tall = max(f["ground"] - f["y0"] for f in figs) + 3
    H = round(tall / vf.FILL)
    W = max(f["img"].width for f in figs) + 30
    strip = Image.new("RGBA", (W * 8, H), (0, 0, 0, 0))
    for i, f in enumerate(figs):
        strip.alpha_composite(f["img"], (i * W + round(W / 2 - (f["cx"] - f["x0"])),
                                         round(H - 3 - (f["ground"] - f["y0"]))))
    strip.save(OUT)
    print("scritto", OUT, strip.size)


if __name__ == "__main__":
    main()
