"""Boss del capitolo 1 dal disegno dell'utente (originale_boss_livello1_v3.png: 5 pose di fronte su una
striscia nera in alto a sinistra di un PNG bianco; seconda versione 31/12, 1364x386; v3 = v2 con le righe del movimento cancellate dall'utente):
  0 guardia col mantello, 1 shuriken stretto al petto, 2 carica il lancio, 3 mano avanti dopo il lancio,
  4 scarto di lato (con le righe del movimento).
Sfondo = nero collegato al bordo (dopo binary_closing), poi fill_holes; i pezzi staccati (righe, shuriken)
vanno alla figura piu' vicina. Piedi sulla stessa riga, centro sul busto, tutte alte uguali (le pose accovacciate ingrandite).
Scrive anteprime/boss1_striscia.png (5 fotogrammi).
Con --install scrive i fogli del gioco in assets/capitolo1_castello (fotogrammi 552x624 = 80x92 logici,
piedi a y 590, figura alta come il boss di prima):
  boss_idle  = guardia + guardia che respira (un po' piu' bassa), boss_throw = carica, lancio, scarto di lato,
  boss_hurt  = scarto di lato (il gioco lo tinge di rosso e lo fa tremare).
Stampa dove sta lo shuriken nella carica (per hand_pos in boss_duello.gd).
Uso: python boss1_utente.py [cartella_uscita] | --install
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
T = 14


def figures():
    rgb = np.asarray(Image.open(HERE / "originale_boss_livello1_v3.png").convert("RGB")).copy()
    white = rgb.min(axis=2) > 235
    ys, xs = np.nonzero(~white)                     # la striscia nera (il resto del PNG e' bianco)
    rgb, white = rgb[:ys.max() + 1, :xs.max() + 1], white[:ys.max() + 1, :xs.max() + 1]
    rgb[white] = 0                                  # il bianco fuori dalla striscia nera conta come sfondo
    dark = rgb.max(axis=2) < T
    core = ndimage.binary_closing(~dark, iterations=3)
    lab, _ = ndimage.label(~core)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    fig = ndimage.binary_fill_holes(~np.isin(lab, list(border)))
    # zone nere CHIUSE larghe dentro la figura (es. tra la mano e lo shuriken) -> trasparenti; i contorni sottili restano
    holes = ndimage.binary_opening(dark & fig, iterations=4)
    fig &= ~ndimage.binary_dilation(holes, iterations=3) | ~dark
    lab2, k = ndimage.label(fig)
    sizes = ndimage.sum(fig, lab2, range(1, k + 1))
    big = [j + 1 for j in np.argsort(sizes)[::-1][:5]]
    big.sort(key=lambda j: np.nonzero(lab2 == j)[1].mean())
    centers = [np.nonzero(lab2 == j)[1].mean() for j in big]
    masks = [lab2 == j for j in big]
    right3 = np.nonzero(masks[3])[1].max()          # bordo destro della quarta posa
    for j in range(1, k + 1):
        if j in big or sizes[j - 1] < 6:
            continue
        cx = np.nonzero(lab2 == j)[1].mean()
        # le righe del movimento stanno tra la quarta e la quinta posa: sono dello scarto (quinta)
        i = 4 if cx > right3 else int(np.argmin([abs(cx - c) for c in centers[:4]]))
        masks[i] |= lab2 == j
    return rgb, masks


def build(out):
    rgb, masks = figures()
    parts = []
    for m in masks:
        ys, xs = np.nonzero(m)
        g = ys.max()
        sl = (slice(ys.min(), g + 1), slice(xs.min(), xs.max() + 1))
        a = np.clip(ndimage.gaussian_filter(m[sl].astype(np.float32), 0.6) * 1.2, 0, 1)
        h = g - ys.min()
        torso = (ys > g - h * 0.7) & (ys < g - h * 0.4)
        parts.append(dict(img=Image.fromarray(np.dstack([rgb[sl], (a * 255).astype(np.uint8)]), "RGBA"),
                          x0=sl[1].start, y0=sl[0].start, g=g, cx=float(np.median(xs[torso]))))
    # tutte alte uguali: le pose accovacciate (0-2) sono piu' basse delle altre, le ingrandisco in proporzione
    target = max(p["g"] - p["y0"] for p in parts)
    for p in parts:
        k = target / (p["g"] - p["y0"])
        if k > 1.0:
            dx, dy = p["cx"] - p["x0"], p["g"] - p["y0"]
            p["img"] = p["img"].resize((round(p["img"].width * k), round(p["img"].height * k)), Image.LANCZOS)
            p["x0"], p["y0"] = p["cx"] - dx * k, p["g"] - dy * k
    up = int(round(max(p["g"] - p["y0"] for p in parts))) + 8
    W = 2 * int(max(max(p["cx"] - p["x0"], p["x0"] + p["img"].width - p["cx"]) for p in parts)) + 8
    strip = Image.new("RGBA", (W * len(parts), up), (0, 0, 0, 0))
    for i, p in enumerate(parts):
        strip.alpha_composite(p["img"], (i * W + round(W / 2 - (p["cx"] - p["x0"])), round(up - 4 - (p["g"] - p["y0"]))))
    strip.save(out)
    print("scritto", out, strip.size)
    return strip, W


FW, FH, FEET, BODY = 552, 624, 590, 503


def install():
    import tempfile
    strip, W = build(Path(tempfile.gettempdir()) / "boss1_striscia.png")
    a = np.asarray(strip)[..., 3]
    ys = np.nonzero((a[:, :W] > 40).any(1))[0]
    k = BODY / (ys.max() - ys.min())
    H = strip.height
    bottom = H - 4                                   # riga dei piedi nella striscia
    def frame(i, sy=1.0):
        f = strip.crop((i * W, 0, (i + 1) * W, H))
        f = f.resize((round(W * k), round(H * k * sy)), Image.LANCZOS)
        out = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        out.alpha_composite(f, (FW // 2 - f.width // 2 - 3, FEET - round(bottom * k * sy)))
        return out
    def sheet(name, frames):
        im = Image.new("RGBA", (FW * len(frames), FH), (0, 0, 0, 0))
        for j, f in enumerate(frames):
            im.alpha_composite(f, (j * FW, 0))
        im.save(ASSETS / f"{name}.png")
        print("scritto", name, im.size)
    sheet("boss_idle", [frame(0), frame(0, 0.985)])
    sheet("boss_throw", [frame(2), frame(3), frame(4)])
    sheet("boss_hurt", [frame(4)])
    # shuriken nella carica: il punto piu' in alto a sinistra della figura, in unita' logiche dai piedi al centro
    t = np.asarray(frame(2))[..., 3] > 40
    ys2, xs2 = np.nonzero(t[:FH // 3])
    sel = xs2 < xs2.min() + 40
    hx, hy = xs2[sel].mean(), ys2[sel].mean()
    # unita' logiche: x dal centro, y dal fondo del fotogramma (come body_point in boss_duello.gd)
    print("hand_pos logico = Vector2(%.0f, %.0f)" % ((hx - FW / 2) / (FW / 80), (FH - hy) / (FH / 92)))


ASSETS = HERE.parents[2] / "assets" / "capitolo1_castello"

if __name__ == "__main__" and "--install" in sys.argv:
    install()
elif __name__ == "__main__":
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[2] / "anteprime"
    d.mkdir(exist_ok=True)
    build(d / "boss1_striscia.png")
