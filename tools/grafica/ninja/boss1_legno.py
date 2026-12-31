"""Sostituzione col tronco (kawarimi) del boss del capitolo 1 dal disegno dell'utente
(originale_boss_livello1_legno.png, 914x307 su nero, 4 pose in fila):
  0 il boss fa il segno con le mani, 1 sparisce nel vortice (semitrasparente),
  2 al suo posto il tronco preso dallo shuriken (schegge), 3 tronco con gli shuriken piantati.
Pose 0, 2, 3: sfondo = nero collegato al bordo (dopo binary_closing), poi fill_holes.
Posa 1 (vortice): trasparenza dalla luminosita' (tolto il nero), cosi' il vortice resta velato.
Posa 2: il tronco e' pieno, tutto il resto (fumo blu scuro, schegge, shuriken) velato come la posa 1,
altrimenti il fumo scuro diventa una macchia nera.
Tutte con la base (piedi / fondo del tronco) sulla stessa riga e centrate sul corpo.
Scrive assets/capitolo1_castello/boss_legno.png (4 fotogrammi) e stampa la scala da usare nel gioco
perche' il boss della posa 0 sia alto come in boss_idle.
Uso: python boss1_legno.py
"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[2] / "assets" / "capitolo1_castello"
COLS = [(0, 222), (222, 484), (484, 735), (735, 914)]
T = 14
BOSS_SCREEN = 503 * 92 * 8.0 / 624     # altezza a schermo del boss in boss_idle (BOSS_SCALE 8)


def solid(rgb):
    dark = rgb.max(axis=2) < T
    core = ndimage.binary_closing(~dark, iterations=3)
    lab, _ = ndimage.label(~core)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    fig = ndimage.binary_fill_holes(~np.isin(lab, list(border)))
    a = np.clip(ndimage.gaussian_filter(fig.astype(np.float32), 0.6) * 1.2, 0, 1)
    return rgb.astype(np.float32), a


def veiled(rgb):
    f = rgb.astype(np.float32)
    a = np.clip(f.max(axis=2) / 90.0, 0, 1)
    a[f.max(axis=2) < T] = 0
    col = np.where(a[..., None] > 0, np.clip(f / np.maximum(a[..., None], 1e-3), 0, 255), 0)
    return col, a


def main():
    rgb = np.asarray(Image.open(HERE / "originale_boss_livello1_legno.png").convert("RGB"))
    H = rgb.shape[0]
    parts = []
    for i, (x0, x1) in enumerate(COLS):
        cut = np.zeros_like(rgb)
        cut[:, x0:x1] = rgb[:, x0:x1]
        col, a = veiled(cut) if i == 1 else solid(cut)
        if i == 2:
            f = cut.astype(int)
            brown = (f[..., 0] > f[..., 2] + 8) & (f.max(axis=2) > 40)      # legno: rosso > blu (il fumo e' bluastro)
            lab, k = ndimage.label(ndimage.binary_opening(ndimage.binary_closing(brown, iterations=2), iterations=6))
            trunk = lab == (1 + int(np.argmax(ndimage.sum(lab > 0, lab, range(1, k + 1)))))
            trunk = ndimage.binary_fill_holes(ndimage.binary_dilation(trunk, iterations=5)) & (a > 0.5)
            vc, va = veiled(cut)
            col = np.where(trunk[..., None], col, vc)
            a = np.where(trunk, a, va)
        ys, xs = np.nonzero(a > 0.15)
        g = ys.max()
        body = a[:, x0:x1] > 0.5
        mid = np.nonzero(body[int(g - (g - ys.min()) * 0.6):g - 20].any(0))[0]
        cx = x0 + (mid.min() + mid.max()) / 2
        parts.append(dict(col=col, a=a, g=g, top=ys.min(), cx=cx, l=xs.min(), r=xs.max()))
    up = max(p["g"] - p["top"] for p in parts) + 8
    half = int(max(max(p["cx"] - p["l"], p["r"] - p["cx"]) for p in parts)) + 6
    W = 2 * half
    strip = np.zeros((up, W * 4, 4), np.float32)
    for i, p in enumerate(parts):
        for y in range(p["top"], p["g"] + 1):
            ty = up - 4 - (p["g"] - y)
            xs = np.arange(int(p["cx"]) - half, int(p["cx"]) + half)
            ok = (xs >= 0) & (xs < rgb.shape[1])
            strip[ty, i * W + np.nonzero(ok)[0], :3] = p["col"][y, xs[ok]]
            strip[ty, i * W + np.nonzero(ok)[0], 3] = p["a"][y, xs[ok]] * 255
    Image.fromarray(strip.astype(np.uint8), "RGBA").save(ASSETS / "boss_legno.png")
    boss_h = parts[0]["g"] - parts[0]["top"]
    print("scritto boss_legno.png", (W * 4, up), "fotogramma", (W, up), "scala nel gioco = %.2f" % (BOSS_SCREEN / boss_h))


if __name__ == "__main__":
    main()
