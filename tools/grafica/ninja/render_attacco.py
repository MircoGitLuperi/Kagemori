"""Fendente del ninja atletico (4 fotogrammi) per il gioco: ninja_attack.png e fast_attack.png.

Stesso modello e stesso renderer di export_game.py (corsa/idle), con la spada impugnata
(render_atleta.attack_pose). Il fotogramma e' piu' grande (60x62 unita' logiche invece di 36x46)
per la spada alzata; i piedi restano sul fondo del riquadro logico, come negli altri sprite.

Uso:  python render_attacco.py                  (scrive in assets/sprites del gioco)
      python render_attacco.py <cartella>         (scrive altrove, per provare)
      --rifai  rifa' i fotogrammi grezzi (lento, ~4 minuti) invece di riusare anteprime/attacco_grezzo
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import render_atleta as ra
import export_game as eg
rc = ra.rc

RES, PAD = 6, 6
LW, LH = 60, 62
FW_A, FH_A = (LW + 2 * PAD) * RES, (LH + 2 * PAD) * RES      # 432 x 444
FEET_A = (PAD + LH) * RES                                    # 408


def setup_camera_attack():
    rc.FW, rc.FH = FW_A, FH_A
    rc.PX_PER_UNIT = 74
    fwd, right, up = rc.camera()
    foot = ra.V(0.0, -0.28, 0.1)
    want = (FH_A / 2 - FEET_A) / rc.PX_PER_UNIT
    rc.TARGET_Y = (foot @ up - want) / up[1]


def smear(img, k):
    """Scia del fendente: falce bianca sfumata da in alto a destra a in basso a sinistra,
    curva verso l'esterno, larga al centro e appuntita alle estremita' (dietro la figura)."""
    if k not in (1, 2):
        return img
    al = np.asarray(img)[..., 3]
    ys, xs = np.nonzero(al > 40)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    P0 = np.array([x1 + 40.0, y0 - 5.0])
    P2 = np.array([x0 - 40.0, y0 + 0.88 * (y1 - y0)])
    C = np.array([x1 + 10.0, y0 + 0.75 * (y1 - y0)])     # controllo: arco che gira verso il basso a destra
    end = 0.55 if k == 1 else 1.0
    ts = np.linspace(0.0, end, 40)
    pts = np.array([(1 - t) ** 2 * P0 + 2 * (1 - t) * t * C + t * t * P2 for t in ts])
    tang = np.gradient(pts, axis=0)
    nrm = np.stack([-tang[:, 1], tang[:, 0]], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    big = 4
    layer = Image.new("RGBA", (img.width * big, img.height * big), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    prof = np.sin(np.linspace(0, np.pi, len(ts))) ** 0.8
    for wmax, a in ((40.0, 110), (20.0, 190), (6.0, 250)):
        w = wmax * prof
        poly = np.concatenate([pts + nrm * w[:, None], (pts - nrm * w[:, None] * 0.35)[::-1]]) * big
        d.polygon([tuple(q) for q in poly], fill=(255, 255, 255, a))
    layer = layer.resize(img.size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.0))
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(layer)
    out.alpha_composite(img)
    return out


def render_attack(fast):
    """I fotogrammi grezzi (senza scia) si salvano in ../attacco_grezzo e si riusano: il rendering e' lento."""
    raw_dir = ra.OUT_DIR / "attacco_grezzo"
    raw_dir.mkdir(exist_ok=True)
    frames = []
    for k in range(4):
        f = raw_dir / f"{'fast' if fast else 'ninja'}_{k}.png"
        if f.exists() and "--rifai" not in sys.argv:
            im = Image.open(f).convert("RGBA")
        else:
            eg.use_colors(fast)
            rc.build = ra.build
            im = rc.render(ra.attack_pose(k))
            im.save(f)
        frames.append(smear(im, k))
    return frames


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = Path(args[0]) if args else eg.GAME_SPRITES
    out.mkdir(exist_ok=True, parents=True)
    setup_camera_attack()
    for name, fast in (("ninja_attack", False), ("fast_attack", True)):
        frames = render_attack(fast)
        eg.strip(frames, FW_A, FH_A).save(out / f"{name}.png")
        print(name, "ok")
    # anteprima su sfondo chiaro
    sheet = Image.open(out / "ninja_attack.png")
    bg = Image.new("RGBA", sheet.size, (236, 232, 244, 255))
    bg.alpha_composite(sheet)
    bg.convert("RGB").save(ra.OUT_DIR / "anteprima_attacco.png")


if __name__ == "__main__":
    main()
