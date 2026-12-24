"""Ritaglia Katana_corsa.png in due sprite per la prima persona nel bosco.

1. rembg (modello birefnet-general) separa mani e katana dallo sfondo -> rembg_birefnet-general.png
   (la prima volta serve --rembg: pip install rembg, scarica il modello ~900 MB).
2. Divide la figura in due:
   - katana_corsa_dx.png : braccio destro + katana
   - mano_sx.png         : mano e braccio sinistro (si anima su e giu' nella corsa)
3. Allunga le maniche oltre il bordo dell'immagine lungo la direzione del braccio,
   cosi' quando le braccia si muovono non si vede il taglio.
Stampa le coordinate utili (riquadri e perni) per samurai.gd.
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
SPRITES = HERE.parents[2] / "assets" / "capitolo2_bosco"     # dove finiscono i due sprite nel gioco

if "--rembg" in sys.argv:
    from rembg import remove, new_session
    remove(Image.open(HERE / "originale_Katana_corsa.png"),
           session=new_session("birefnet-general")).save(HERE / "rembg_birefnet-general.png")

im = Image.open(HERE / "rembg_birefnet-general.png").convert("RGBA")
a = np.asarray(im).astype(np.float32)
H, W = a.shape[:2]
# alpha piu' netto (toglie aloni leggeri dello sfondo)
a[:, :, 3] = np.clip((a[:, :, 3] - 20.0) / 200.0, 0.0, 1.0) * 255.0

yy, xx = np.mgrid[0:H, 0:W]
# mano sinistra: tutto cio' che sta a sinistra dell'impugnatura nella parte bassa
left_mask = (xx < 400) & (yy > 1150)
right = a.copy()
right[left_mask, 3] = 0
left = a.copy()
left[~left_mask, 3] = 0

# lama: via i bordini di sfondo (verde/arancio/marrone) rimasti fuori dal contorno nero.
# La lama e' grigio-azzurra poco satura: tolgo i pixel saturi che non sono azzurri.
rgb = right[:, :, :3] / 255.0
mx = rgb.max(axis=2)
mn = rgb.min(axis=2)
sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0.0)
bluish = (rgb[:, :, 2] >= rgb[:, :, 0]) & (rgb[:, :, 2] >= rgb[:, :, 1] - 0.02)
blade_zone = yy < 990
fringe = blade_zone & (sat > 0.22) & ~bluish & (mx > 0.35)   # il contorno nero resta
right[fringe, 3] = 0


def extend(arr, d, ext):
    """Allunga oltre i bordi destro/inferiore (o sinistro/inferiore) copiando la sezione
    della manica sul bordo lungo la direzione d del braccio."""
    d = np.array(d, np.float32)
    d /= np.linalg.norm(d)
    h, w = arr.shape[:2]
    ox = ext if d[0] < 0 else 0          # se il braccio va a sinistra, spazio a sinistra
    big = np.zeros((h + ext, w + ext, 4), np.float32)
    big[:h, ox:ox + w] = arr
    by, bx = np.mgrid[0:h + ext, 0:w + ext]
    sx0 = bx - ox                          # coordinate nell'immagine originale
    outside = (sx0 < 0) | (sx0 >= w) | (by >= h)
    # passi lungo -d fino a rientrare nell'immagine
    t_list = []
    if d[1] > 0:
        t_list.append((by - (h - 1)) / d[1])
    if d[0] > 0:
        t_list.append((sx0 - (w - 1)) / d[0])
    if d[0] < 0:
        t_list.append((sx0 - 0) / d[0])
    t = np.maximum.reduce(t_list)
    t = np.where(outside, np.maximum(t, 0.0), 0.0)
    sx = np.rint(sx0 - t * d[0]).astype(int)
    sy = np.rint(by - t * d[1]).astype(int)
    ok = outside & (sx >= 0) & (sy >= 0) & (sx < w) & (sy < h)
    src = arr[np.clip(sy, 0, h - 1), np.clip(sx, 0, w - 1)]
    ok &= src[..., 3] > 128
    big[ok] = src[ok]
    return big, ox


EXT = 600
r_big, r_ox = extend(right, (0.53, 0.85), EXT)
l_big, l_ox = extend(left, (-0.62, 0.78), EXT)

for name, arr, ox in (("katana_corsa_dx", r_big, r_ox), ("mano_sx", l_big, l_ox)):
    out = Image.fromarray(arr.astype(np.uint8), "RGBA")
    box = out.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    out = out.crop(box)
    out.save(SPRITES / (name + ".png"))
    # origine dell'immagine originale (0,0) dentro lo sprite ritagliato
    print(name, "dimensioni", out.size, "origine originale nello sprite:", (ox - box[0], -box[1]))
