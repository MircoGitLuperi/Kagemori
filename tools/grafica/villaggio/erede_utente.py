"""Erede dai disegni dell'utente (originale_Erede_*.png qui accanto, fogli 4x2 su sfondo nero).

Ritaglia ogni figura, toglie lo sfondo nero tenendo il contorno, allinea tutte le figure
sullo stesso punto (piedi a terra, centro del busto) e scrive le strisce da 3 fotogrammi:
  erede_idle      guardia (Wing Chun 8) che respira
  erede_punch_dx  Wing Chun 5 -> 6 (pugno destro) -> 8
  erede_punch_sx  Wing Chun 1 -> 2 (pugno sinistro) -> 8
  erede_kick      calcio da terra 3 -> 4 -> 6
  erede_kick_volante  calcio volante 3 -> 4 -> 8
  erede_hurt      guardia spinta all'indietro (non c'e' un disegno "colpita")
Uso: python erede_utente.py
"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
SRC = HERE                               # originale_Erede_*.png
OUT = HERE.parents[2] / "assets" / "capitolo3_villaggio"
CUT = HERE / "anteprime" / "erede_ritagli"   # figure ritagliate, per controllo

SHEETS = {
    "kick": "originale_Erede_calcio.png",
    "fly": "originale_Erede_calcio_volante.png",
    "wc": "originale_Erede_Wing_Chun.png",
}
THR = 45          # sopra questo valore il pixel e' disegno, sotto e' sfondo nero
OUTLINE = 5       # spessore del contorno nero da tenere attorno al colore (px)


def figures(path, erase_rows=()):
    rgb = np.asarray(Image.open(path).convert("RGB")).copy()
    for y0, y1 in erase_rows:
        rgb[y0:y1] = 0
    content = rgb.max(axis=2) > THR
    joined = ndimage.binary_dilation(content, iterations=10)
    lab, k = ndimage.label(joined)
    sizes = ndimage.sum(joined, lab, range(1, k + 1))
    objs = ndimage.find_objects(lab)
    figs = []
    for i, s in enumerate(sizes):
        if s < 40000:
            continue
        sl = objs[i]
        own = (lab[sl] == i + 1)
        c = content[sl] & own
        # sagoma: colore + contorno attorno, buchi piccoli riempiti (occhi, linee interne)
        sil = ndimage.binary_dilation(c, iterations=OUTLINE)
        holes = ndimage.binary_fill_holes(sil) & ~sil
        hl, hk = ndimage.label(holes)
        if hk:
            hs = ndimage.sum(holes, hl, range(1, hk + 1))
            small = np.isin(hl, [j + 1 for j, v in enumerate(hs) if v < 900])
            sil |= small
        sil = ndimage.binary_erosion(sil, iterations=1)
        alpha = ndimage.gaussian_filter(sil.astype(np.float32), 0.7)
        alpha = np.clip(alpha * 1.15, 0, 1)
        rgba = np.dstack([rgb[sl], (alpha * 255).astype(np.uint8)])
        ys, xs = np.nonzero(sil)
        top = ys.min()
        bottom = ys.max()
        upper = ys < top + (bottom - top) * 0.55
        figs.append(dict(img=Image.fromarray(rgba, "RGBA"), x0=sl[1].start, y0=sl[0].start,
                         bottom=sl[0].start + bottom, cx=sl[1].start + xs[upper].mean()))
    # ordine di lettura: riga (alto/basso), poi da sinistra a destra
    H = rgb.shape[0]
    figs.sort(key=lambda f: (f["y0"] > H * 0.45, f["x0"]))
    # terra di ogni riga = piedi piu' in basso della riga
    for row in (False, True):
        g = max(f["bottom"] for f in figs if (f["y0"] > H * 0.45) == row)
        for f in figs:
            if (f["y0"] > H * 0.45) == row:
                f["ground"] = g
    return figs


def place(f, fw, fh, dx=0, dy=0, rot=0.0, sy=1.0):
    """Mette la figura nel fotogramma: centro del busto a meta' larghezza, terra sul fondo."""
    im = f["img"]
    ax = f["cx"] - f["x0"]
    ay = f["ground"] - f["y0"]
    if sy != 1.0:
        im = im.resize((im.width, round(im.height * sy)), Image.LANCZOS)
        ay *= sy
    if rot:
        # ruota attorno ai piedi
        big = Image.new("RGBA", (im.width * 3, im.height * 3), (0, 0, 0, 0))
        big.alpha_composite(im, (im.width, im.height))
        big = big.rotate(rot, resample=Image.BICUBIC, center=(im.width + ax, im.height + ay))
        im, ax, ay = big, ax + im.width, ay + im.height
    out = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    out.alpha_composite(im, (round(fw / 2 - ax + dx), round(fh - 3 - ay + dy)))
    return out


def strip(frames):
    w, h = frames[0].size
    s = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        s.alpha_composite(f, (i * w, 0))
    return s


def main():
    kick = figures(SRC / SHEETS["kick"])
    fly = figures(SRC / SHEETS["fly"])
    wc = figures(SRC / SHEETS["wc"], erase_rows=((440, 512), (945, 1024)))
    for nm, fs in (("calcio", kick), ("volante", fly), ("wingchun", wc)):
        assert len(fs) == 8, (nm, len(fs))
    CUT.mkdir(parents=True, exist_ok=True)
    for nm, fs in (("calcio", kick), ("volante", fly), ("wingchun", wc)):
        for i, f in enumerate(fs):
            f["img"].save(CUT / f"{nm}_{i + 1}.png")

    # stesso fotogramma per tutte le strisce: abbastanza largo per il calcio
    allf = kick + fly + wc
    ext = max(max(f["cx"] - f["x0"], f["x0"] + f["img"].width - f["cx"]) for f in allf)
    FW = int(2 * ext + 40)
    FH = int(max(f["ground"] - f["y0"] for f in allf) + 30)
    print("fotogramma", FW, FH)
    k = lambda i: kick[i - 1]
    v = lambda i: fly[i - 1]
    w = lambda i: wc[i - 1]
    strips = {
        "erede_idle": [place(w(8), FW, FH), place(w(8), FW, FH, sy=0.985), place(w(8), FW, FH, sy=0.993)],
        "erede_punch_dx": [place(w(5), FW, FH), place(w(6), FW, FH), place(w(8), FW, FH)],
        "erede_punch_sx": [place(w(1), FW, FH), place(w(2), FW, FH), place(w(8), FW, FH)],
        "erede_kick": [place(k(3), FW, FH), place(k(4), FW, FH), place(k(6), FW, FH)],
        "erede_kick_volante": [place(v(3), FW, FH), place(v(4), FW, FH), place(v(8), FW, FH)],
        "erede_hurt": [place(w(8), FW, FH, dx=-10, rot=12), place(w(8), FW, FH, dx=-14, rot=16),
                       place(w(8), FW, FH, dx=-4, rot=5)],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    for nm, fr in strips.items():
        strip(fr).save(OUT / f"{nm}.png")
        print(nm)


if __name__ == "__main__":
    main()
