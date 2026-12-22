"""Esporta il ninja atletico negli sprite del gioco (NinjaGuard/assets/sprites).

Produce, con le stesse dimensioni degli sprite originali (vedi scripts/sprites.gd, RES=6, PAD=6):
  ninja_idle.png  4 x (288x348)    ninja_run.png  6 x (288x348)    ninja_death.png 4 x (408x468)
  fast_run.png    6 x (288x348)    fast_death.png 4 x (408x468)     (variante viola/arancio)

Uso:  python export_game.py            (scrive nel gioco)
      python export_game.py --dry      (scrive solo in ../export_prova)
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

import render_atleta as ra
rc = ra.rc

GAME_SPRITES = rc.GAME_ASSETS / "sprites"
FW, FH = rc.FW, rc.FH
RES, PAD = 6, 6
FEET_ROW = (PAD + 46) * RES                 # 312: piedi sul fondo del riquadro logico 36x46
DW, DH = (56 + 2 * PAD) * RES, (66 + 2 * PAD) * RES   # 408x468: fotogramma della morte
DEATH_FEET = (PAD + 66) * RES               # 432

BASE_COL = {k: v.copy() for k, v in rc.COL.items()}
FAST_COL = {
    "hood": rc.lin((60, 44, 108)), "cloth": rc.lin((104, 58, 160)), "cloth_light": rc.lin((150, 110, 210)),
    "red": rc.lin((248, 138, 34)), "red_dark": rc.lin((214, 100, 20)), "eye": rc.lin((120, 230, 160)),
}


def setup_camera():
    """Sistema scala e inquadratura perche' i piedi cadano sulla riga FEET_ROW."""
    rc.PX_PER_UNIT = 74
    fwd, right, up = rc.camera()
    foot = ra.V(0.0, -0.28, 0.1)
    want = (FH / 2 - FEET_ROW) / rc.PX_PER_UNIT
    rc.TARGET_Y = (foot @ up - want) / up[1]


def use_colors(fast):
    rc.COL.clear()
    rc.COL.update({k: v.copy() for k, v in BASE_COL.items()})
    if fast:
        rc.COL.update(FAST_COL)


def strip(frames, w, h):
    s = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        s.paste(f, (i * w, 0))
    return s


def death_frames(body):
    """Taglio: lampo con la scia, poi due meta' che scivolano lungo il taglio e svaniscono."""
    canvas = Image.new("RGBA", (DW, DH), (0, 0, 0, 0))
    canvas.alpha_composite(body, ((DW - FW) // 2, DEATH_FEET - FEET_ROW))
    arr = np.array(canvas)
    H, W = arr.shape[:2]
    cx, cy = DW / 2, DEATH_FEET - 160
    d = np.array([0.62, 0.78])                # direzione del taglio (alto-sinistra -> basso-destra)
    nrm = np.array([d[1], -d[0]])
    yy, xx = np.mgrid[0:H, 0:W]
    side = (xx - cx) * nrm[0] + (yy - cy) * nrm[1] > 0
    halves = []
    for m in (side, ~side):
        a = arr.copy()
        a[~m, 3] = 0
        halves.append(Image.fromarray(a))

    def slash(img, alpha):
        dr = ImageDraw.Draw(img)
        p0 = (cx - d[0] * 230, cy - d[1] * 230)
        p1 = (cx + d[0] * 230, cy + d[1] * 230)
        dr.line([p0, p1], fill=(190, 228, 255, int(200 * alpha)), width=14)
        dr.line([p0, p1], fill=(255, 255, 255, int(255 * alpha)), width=6)

    frames = []
    f0 = canvas.copy()
    slash(f0, 1.0)
    frames.append(f0)
    for off, alpha in ((12, 1.0), (28, 0.85), (46, 0.4)):
        f = Image.new("RGBA", (DW, DH), (0, 0, 0, 0))
        for k, h in enumerate(halves):
            s = 1 if k == 0 else -1
            shift = (int(round(-s * d[0] * off + s * nrm[0] * off * 0.35)),
                     int(round(-s * d[1] * off + s * nrm[1] * off * 0.35)))
            h2 = h.copy()
            if alpha < 1:
                a = np.array(h2)
                a[..., 3] = (a[..., 3] * alpha).astype(np.uint8)
                h2 = Image.fromarray(a)
            layer = Image.new("RGBA", (DW, DH), (0, 0, 0, 0))
            layer.paste(h2, shift, h2)
            f.alpha_composite(layer)
        frames.append(f)
    return frames


def render_set(fast):
    use_colors(fast)
    rc.build = ra.build
    run = [rc.render(ra.run_pose(i)) for i in range(6)]
    idle = None if fast else [rc.render(ra.idle_pose(i)) for i in range(4)]
    body = rc.render(ra.idle_pose(0)) if fast else idle[0]
    return idle, run, death_frames(body)


def main():
    setup_camera()
    out = GAME_SPRITES if "--dry" not in sys.argv else ra.OUT_DIR / "export_prova"
    out.mkdir(exist_ok=True)
    idle, run, death = render_set(fast=False)
    strip(idle, FW, FH).save(out / "ninja_idle.png")
    strip(run, FW, FH).save(out / "ninja_run.png")
    strip(death, DW, DH).save(out / "ninja_death.png")
    print("ninja ok")
    _, frun, fdeath = render_set(fast=True)
    strip(frun, FW, FH).save(out / "fast_run.png")
    strip(fdeath, DW, DH).save(out / "fast_death.png")
    print("fast ok ->", out)


if __name__ == "__main__":
    main()
