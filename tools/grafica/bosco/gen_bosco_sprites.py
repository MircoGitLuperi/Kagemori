"""Sprite del bosco per il capitolo 2 (versione di prova nel gioco).

Riusa il disegno di render_bosco.py (stessa cartella) (alberi, felci, sassi, carretto
del mercante, cavallo, fronde in alto, sfondo) ma disegna ogni elemento da solo su sfondo
trasparente, con l'origine in basso al centro. Per ogni PNG scrive anche *_sil.png
(sagoma bianca) che il gioco usa per la foschia in lontananza.

Uso: python gen_bosco_sprites.py   -> assets/bosco/*.png del gioco
"""
import math
import random
import sys
from pathlib import Path

import cairo
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_bosco as rb  # noqa: E402

OUT = HERE.parents[2] / "assets" / "bosco"
OUT.mkdir(parents=True, exist_ok=True)

IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=0
mipmaps/generate=true
mipmaps/limit=-1
process/fix_alpha_border=true
"""


def place(x, y, s):
    """Fa disegnare le funzioni di render_bosco in (x, y) a scala s, senza foschia."""
    rb.proj = lambda lat, z: (x, y)
    rb.proj_s = lambda z: s
    rb.fog = lambda z, *a, **k: 0.0


def save(surf, name, sil=True):
    w, h = surf.get_width(), surf.get_height()
    a = np.frombuffer(bytes(surf.get_data()), np.uint8).reshape(h, surf.get_stride() // 4, 4)[:, :w]
    a = a[..., [2, 1, 0, 3]].astype(np.float32)          # BGRA -> RGBA
    al = a[..., 3:4]
    # cairo usa alfa premoltiplicato: lo si toglie
    a[..., :3] = np.where(al > 0, np.minimum(a[..., :3] * 255.0 / np.maximum(al, 1), 255), 0)
    out = Image.fromarray(a.astype(np.uint8), "RGBA")
    out.save(OUT / f"{name}.png")
    (OUT / f"{name}.png.import").write_text(IMPORT)
    if sil:
        white = Image.new("RGBA", (w, h), (255, 255, 255, 0))
        white.putalpha(out.getchannel("A"))
        white.save(OUT / f"{name}_sil.png")
        (OUT / f"{name}_sil.png.import").write_text(IMPORT)
    print(name, out.size)


# ---------------------------------------------------------------- alberi
# 1 px = 1/TREE_R unita' del mondo. Altezza di riferimento 1600, larghezza 0.36 corsie.
TREE_R = 0.55
TW, TH = 560, 1760


def gen_trees():
    specs = [("cedar", k) for k in range(4)] + [("broad", k) for k in range(3)] + [("maple", 0)]
    for kind, k in specs:
        rnd = random.Random(100 + k * 7 + len(kind))
        w = int(TW * TREE_R)
        h = int(TH * TREE_R)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(surf)
        place(w / 2, h - 2, TREE_R)
        it = dict(lat=-2.5, z=0, kind=kind, w=rnd.uniform(0.32, 0.42), h=1600 * rnd.uniform(0.95, 1.05),
                  seed=rnd.random())
        rb.tree(c, it)
        save(surf, f"tree_{kind}_{k}")


# ---------------------------------------------------------------- felci e sassi
FERN_R = 1.6


def gen_ferns():
    for k in range(4):
        w, h = int(420 * FERN_R), int(150 * FERN_R)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(surf)
        rb.fern(c, w / 2, h - 6, FERN_R, 0.0, 500 + k, 1.25)
        save(surf, f"fern_{k}")
    w, h = int(120 * FERN_R), int(70 * FERN_R)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(surf)
    place(w / 2, h - 6, FERN_R)
    rb.side_stuff(c, dict(kind="rock", lat=0, z=0))
    save(surf, "rock")


# ---------------------------------------------------------------- carretto e cavallo
# 1 px = 1/CART_R unita' del disegno (il carro e' largo ~210, alto ~460)
CART_R = 1.0
CART_FRAMES = 4      # sobbalzo: 3*sin(t*14), periodo 2pi/14
HORSE_FRAMES = 8     # trotto: ph = t*9, periodo 2pi/9


def gen_cart():
    w, h = int(300 * CART_R), int(480 * CART_R)
    for f in range(CART_FRAMES):
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(surf)
        place(w / 2, h - 10, CART_R / rb.CART_K)
        rb.shadow = lambda *a, **k: None          # l'ombra la fa il gioco
        rb.cart_body(c, 0, f / CART_FRAMES * math.tau / 14, 1.0)
        save(surf, f"cart_{f}")
    w, h = int(240 * CART_R), int(420 * CART_R)
    for f in range(HORSE_FRAMES):
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(surf)
        place(w / 2, h - 10, CART_R / rb.CART_K)
        rb.horse(c, 0, f / HORSE_FRAMES * math.tau / 9, 1.0)
        save(surf, f"horse_{f}")


# ---------------------------------------------------------------- fronde in alto e sfondo
def gen_canopy():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 720, 420)
    c = cairo.Context(surf)
    c.translate(0, -40)
    rb.canopy(c, 0.0)
    save(surf, "canopy", sil=False)


def gen_background():
    """Cielo verde del sottobosco con la luce in fondo al sentiero e file di cedri nella foschia.
    Orizzonte a y = 500 come in samurai.gd (HY)."""
    HY = 500
    rb.HY = HY
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 720, HY + 60)
    c = cairo.Context(surf)
    rb.background(c)
    rnd = random.Random(42)
    # file di alberi lontani: piu' sono lontane piu' sono chiare e basse
    for row, (fogk, hh, step) in enumerate(((0.62, 130, 22), (0.5, 190, 30), (0.38, 260, 40))):
        x = -40 + rnd.uniform(0, step)
        while x < 760:
            gap = abs(x - 360)
            if gap > 60 + row * 25:                 # varco in fondo al sentiero
                kind = "cedar" if rnd.random() < 0.75 else "broad"
                hgt = hh * rnd.uniform(0.75, 1.15)
                rb.proj = lambda lat, z, _x=x: (_x, HY + 6)
                rb.proj_s = lambda z: 1.0
                rb.fog = lambda z, *a, _f=fogk, **k: _f
                rb.tree(c, dict(lat=-1 if x < 360 else 1, z=0, kind=kind, w=hgt * 0.045 / rb.LANE_W,
                                h=hgt, seed=rnd.random()))
            x += step * rnd.uniform(0.7, 1.3)
    # velo di foschia sull'orizzonte
    g = cairo.LinearGradient(0, HY - 140, 0, HY + 60)
    g.add_color_stop_rgba(0, *rb.HAZE, 0.0)
    g.add_color_stop_rgba(0.7, *rb.HAZE, 0.75)
    g.add_color_stop_rgba(1, *rb.HAZE, 1.0)
    c.set_source(g)
    c.rectangle(0, HY - 140, 720, 200)
    c.fill()
    save(surf, "background", sil=False)


if __name__ == "__main__":
    gen_trees()
    gen_ferns()
    gen_cart()
    gen_canopy()
    gen_background()
