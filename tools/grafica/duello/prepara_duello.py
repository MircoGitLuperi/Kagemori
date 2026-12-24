"""Divide il disegno dell'utente "Duello di katane tra ninja volanti" in strati per il duello a terra.

1. rembg (birefnet-general) toglie lo sfondo (pagoda, cielo, muretto) -> rembg_birefnet-general.png
   (si rifa' con --rembg).
2. Strati (stessa tela, ridotti di K), in assets/capitolo2_bosco:
   - duello_katana.png    : la tua lama + tsuba + mano destra
   - duello_mano.png      : mano sinistra aperta, con la manica allungata fino al bordo basso
   - duello_ninja_sx.png  : ninja di sinistra (con le scintille dalla sua parte)
   - duello_ninja_dx.png  : ninja di destra
   Dove la tua lama e le mani coprivano i ninja, il buco si riempie col colore piu' vicino del ninja
   (cosi' quando i ninja si muovono non si vede il vuoto).
Stampa i punti utili (in px della tela ridotta) per samurai.gd.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = Path(__file__).resolve().parent
SPRITES = HERE.parents[2] / "assets" / "capitolo2_bosco"
K = 0.75          # riduzione finale
EXTRA = 420       # righe aggiunte sotto (manica che esce dal bordo)

if "--rembg" in sys.argv:
    from rembg import remove, new_session
    remove(Image.open(HERE / "originale_duello.png"),
           session=new_session("birefnet-general")).save(HERE / "rembg_birefnet-general.png")

src = np.asarray(Image.open(HERE / "rembg_birefnet-general.png").convert("RGBA")).astype(np.float32)
H, W = src.shape[:2]
# alfa piu' netto (via gli aloni dello sfondo)
src[..., 3] = np.clip((src[..., 3] - 25.0) / 200.0, 0.0, 1.0) * 255.0
# avanzo sfumato della pagoda dietro al ninja di destra
yy, xx = np.mgrid[0:H, 0:W]
haze = (xx > 690) & (xx < 980) & (yy > 210) & (yy < 360) & (src[..., 3] < 235)
src[haze, 3] = 0


def poly_mask(pts):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return np.asarray(m) > 0


# la tua lama (dal bordo sinistro fino alla tsuba), la tsuba e la mano destra
blade = poly_mask([(-5, 553), (1095, 668), (1095, 810), (-5, 656)])
tm = Image.new("L", (W, H), 0)
ImageDraw.Draw(tm).ellipse((1062, 598, 1262, 902), fill=255)
tsuba = np.asarray(tm) > 0
hand_r = poly_mask([(1190, 600), (1300, 575), (1376, 560), (1376, 905), (1190, 905)])
katana = blade | tsuba | hand_r
# mano sinistra con la manica
hand_l = poly_mask([(0, 1015), (95, 990), (205, 800), (300, 770), (445, 820), (450, 1010), (340, 1100),
                    (260, 1145), (0, 1145)])
mine = katana | hand_l


def layer(mask):
    out = np.zeros_like(src)
    out[mask] = src[mask]
    return out


def fill_holes(lay, holes):
    """Dietro la tua lama: continua solo il corpo del ninja (pixel scuri vicini), il resto resta vuoto.
    Cosi' quando i ninja si muovono non si vede un buco e non si "stirano" scintille e lame."""
    body = (lay[..., 3] > 200) & (lay[..., :3].max(-1) < 120) & ~holes
    dist, idx = ndimage.distance_transform_edt(~body, return_indices=True)
    out = lay.copy()
    near = holes & (dist < 80)
    out[near] = lay[idx[0], idx[1]][near]
    out[near, 3] = 255
    out[holes & ~near] = 0
    return out


# ninja: divisi da una linea verticale tra le due punte delle loro spade
split = 735
left_side = xx < split
nin_l = layer(left_side & ~mine)
nin_r = layer(~left_side & ~mine)
nin_l = fill_holes(nin_l, mine & left_side)
nin_l[~left_side] = 0
nin_r = fill_holes(nin_r, mine & ~left_side)
nin_r[left_side] = 0
# in alto e in basso i ninja escono dal disegno: sfumano invece di finire con un taglio netto
fade = np.ones(H, np.float32)
fade[:70] = np.linspace(0.0, 1.0, 70)
fade[-90:] = np.linspace(1.0, 0.0, 90)
for lay in (nin_l, nin_r):
    lay[..., 3] *= fade[:, None]

kat = layer(katana)
man = layer(hand_l)


def extend_sleeve(lay):
    """Allunga la manica oltre il bordo basso, nella direzione del braccio (in basso a sinistra)."""
    big = np.zeros((H + EXTRA, W, 4), np.float32)
    big[:H] = lay
    row = lay[H - 6].copy()
    for i in range(EXTRA + 6):
        shift = int(round(i * 0.55))
        r = np.zeros_like(row)
        r[: W - 0][:, :] = np.roll(row, -shift, axis=0)
        if shift:
            r[W - shift:] = 0
        big[H - 6 + i] = np.maximum(big[H - 6 + i], r) if i < 6 else r
    return big


def pad(lay):
    big = np.zeros((H + EXTRA, W, 4), np.float32)
    big[:H] = lay
    return big


out = {"duello_ninja_sx": pad(nin_l), "duello_ninja_dx": pad(nin_r), "duello_katana": pad(kat),
       "duello_mano": extend_sleeve(man)}
size = (round(W * K), round((H + EXTRA) * K))
for name, arr in out.items():
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").resize(size, Image.LANCZOS)
    im.save(SPRITES / f"{name}.png")
    print(name, size)

# anteprima: tutti gli strati sopra a un fondo
prev = Image.new("RGBA", size, (120, 160, 200, 255))
for name in ("duello_ninja_sx", "duello_ninja_dx", "duello_katana", "duello_mano"):
    prev.alpha_composite(Image.open(SPRITES / f"{name}.png"))
prev.convert("RGB").save(HERE / "anteprima_strati.png")

pts = {"impugnatura": (1290, 760), "contatto_sx": (565, 590), "contatto_dx": (815, 632),
       "ninja_sx": (330, 330), "ninja_dx": (1090, 330), "centro_lama": (600, 660)}
for k, (x, y) in pts.items():
    print(f"{k}: Vector2({x * K:.0f}, {y * K:.0f})")
