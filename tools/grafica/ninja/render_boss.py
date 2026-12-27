"""Boss del capitolo 1: il Jonin dell'Ombra Rossa, visto di FRONTE (duello in prima persona).

Stesso modello atletico e stesso renderer cel-shading dei ninja (render_atleta.py), ma:
  - colori diversi: nero carbone e cremisi, occhi rossi, fregi d'oro;
  - spallacci laccati di rosso, piu' grosso (stesso corpo, inquadratura piu' vicina);
  - pose: guardia (2 fotogrammi), lancio di shuriken (3), colpito (1).
Uscita: boss_idle.png (2), boss_throw.png (3), boss_hurt.png (1), fotogrammi 80x92 logici
(RES 6, PAD 6 -> 552x624 px), piedi sul fondo del riquadro logico come gli altri sprite.

Uso:  python render_boss.py               (scrive in anteprime/boss/)
      python render_boss.py --install     (scrive in assets/capitolo1_castello del gioco)
      --test   un solo fotogramma a bassa risoluzione
      --rifai  rifa' i fotogrammi grezzi (lenti) invece di riusarli da anteprime/boss/grezzo
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

import render_atleta as ra
rc = ra.rc
V, Part = ra.V, ra.Part

RES, PAD = 6, 6
LW, LH = 80, 92
FW_B, FH_B = (LW + 2 * PAD) * RES, (LH + 2 * PAD) * RES     # 552 x 624
FEET_B = (PAD + LH) * RES
OUT = ra.OUT_DIR / "boss"
RAW = OUT / "grezzo"

BOSS_COL = {
    "hood": rc.lin((40, 36, 48)), "cloth": rc.lin((44, 40, 54)), "cloth_light": rc.lin((168, 26, 40)),
    "mask": rc.lin((16, 12, 20)), "eye": rc.lin((255, 70, 50)),
    "red": rc.lin((190, 22, 38)), "red_dark": rc.lin((120, 12, 26)),
    "silver": rc.lin((240, 196, 80)),             # piastra della fascia d'oro
    "cream": rc.lin((70, 64, 82)),                # fasce di polsi e stinchi scure
    "shoe": rc.lin((20, 16, 26)), "scabbard": rc.lin((120, 14, 30)),
}
rc.MAT["lacquer"] = (0.7, 60)
rc.MAT["gold"] = (0.9, 70)


def setup():
    rc.FW, rc.FH = FW_B, FH_B
    rc.YAW, rc.PITCH = np.radians(0.0), np.radians(6.0)     # di fronte: ci guarda dritto
    rc.PX_PER_UNIT = 128
    rc.SHADOW_ALPHA = 0.0
    fwd, right, up = rc.camera()
    foot = V(0.0, -0.28, 0.1)
    want = (FH_B / 2 - FEET_B) / rc.PX_PER_UNIT
    rc.TARGET_Y = (foot @ up - want) / up[1]
    rc.COL.update(BOSS_COL)
    rc.build = ra.build


def star_parts(c, size, spin):
    """Shuriken a 4 punte rivolto verso di noi (due losanghe incrociate + mozzo)."""
    parts = []
    for k in range(2):
        a = spin + k * np.pi / 2
        d = V(np.cos(a), np.sin(a), 0.0)

        def sdf(p, d=d):
            q = p - c
            u = q @ d
            w = q @ V(-d[1], d[0], 0.0)
            # losanga: larga al centro, appuntita alle estremita'
            return np.maximum(np.abs(w) - 0.11 * size * np.clip(1 - np.abs(u) / size, 0, 1) - 0.006,
                              np.maximum(np.abs(u) - size, np.abs(q[:, 2]) - 0.018))
        parts.append(Part("star", sdf, "metal", rc.COL["metal"]))
    parts.append(Part("star_hub", lambda p: ra.sd_ellipsoid(p, c + V(0, 0, 0.012), V(0.05, 0.05, 0.03)),
                      "hilt", rc.COL["hilt"]))
    return parts


def extra(parts, W, b, f):
    # spallacci laccati: due gusci sopra le spalle
    for side, sh in f["_shoulders"].items():
        c = sh + V(side * 0.07, 0.07, 0.0)
        parts.append(Part("pad", (lambda c: lambda p: ra.sd_ellipsoid(p, c, V(0.24, 0.10, 0.23)))(c),
                          "lacquer", rc.COL["red"]))
        parts.append(Part("pad_rim", (lambda c: lambda p: np.maximum(
            ra.sd_ellipsoid(p, c + V(0, -0.05, 0), V(0.255, 0.085, 0.245)), (p[:, 1] - (c[1] - 0.04)))
        )(c), "gold", rc.COL["silver"]))
    # sciarpa lunga davanti al petto (cremisi)
    # shuriken in mano
    if f.get("star_in") is not None:
        h = f["_hands"][f["star_in"]]
        parts.extend(star_parts(h + V(0.0, 0.10, 0.16), 0.27, f.get("star_spin", 0.3)))


def base(**kw):
    d = dict(run=False, bob=0.0, head_bob=0.0, lean=0.06, breathe=0.0, spread=0.30,
             leg_l=(0.10, 0.45), leg_r=(-0.10, 0.40), arm_l=(0.3, 0.9), arm_r=(0.3, 0.9), abd=0.25,
             tail=0.5, sash=0.0, blink=False, extra=extra)
    d.update(kw)
    return d


def idle_pose(i):
    br = [0.0, 1.0][i]
    return base(bob=-0.025 * br, breathe=br, tail=0.5 + i,
                ik={1: (0.30, 1.02 - 0.02 * br, 0.55), -1: (-0.42, 1.20 - 0.02 * br, 0.62)},
                pole={1: (1.0, -0.9, -0.2), -1: (-1.0, -0.9, -0.2)}, star_in=1, star_spin=0.3)


def throw_pose(k):
    """0 carica (mano destra sopra la spalla sinistra), 1 rilascio (braccio teso verso di noi),
    2 fine del gesto (braccio basso, incrociato)."""
    rh = [(-0.38, 1.70, 0.10), (0.95, 1.30, 0.55), (0.10, 0.55, 0.75)][k]
    lh = [(-0.62, 1.00, 0.55), (-0.70, 0.90, 0.15), (-0.66, 0.95, 0.10)][k]
    return base(lean=[0.0, 0.16, 0.22][k], bob=[0.02, -0.02, -0.05][k], tail=1.5 + k,
                leg_l=(0.20, 0.50), leg_r=(-0.25, 0.35),
                ik={1: rh, -1: lh}, pole={1: (1.0, -0.4, -0.5), -1: (-1.0, -0.8, -0.2)},
                star_in=1 if k == 0 else None)


def hurt_pose():
    return base(lean=-0.20, bob=-0.04, spread=0.34, tail=3.0,
                ik={1: (0.85, 0.75, -0.15), -1: (-0.85, 0.80, -0.15)},
                pole={1: (1.0, -0.6, -0.3), -1: (-1.0, -0.6, -0.3)}, blink=True)


def frame(name, pose):
    RAW.mkdir(parents=True, exist_ok=True)
    f = RAW / f"{name}.png"
    if f.exists() and "--rifai" not in sys.argv:
        return Image.open(f).convert("RGBA")
    im = rc.render(pose)
    im.save(f)
    print("  ", name)
    return im


def strip(frames):
    s = Image.new("RGBA", (FW_B * len(frames), FH_B), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        s.paste(fr, (i * FW_B, 0))
    return s


def main():
    setup()
    if "--test" in sys.argv:
        rc.SS = 1
        OUT.mkdir(parents=True, exist_ok=True)
        imgs = [rc.render(idle_pose(0)), rc.render(throw_pose(0)), rc.render(throw_pose(1)),
                rc.render(throw_pose(2)), rc.render(hurt_pose())]
        strip(imgs).save(OUT / "test.png")
        print("ok test")
        return
    sets = {
        "boss_idle": [frame(f"idle_{i}", idle_pose(i)) for i in range(2)],
        "boss_throw": [frame(f"throw_{k}", throw_pose(k)) for k in range(3)],
        "boss_hurt": [frame("hurt", hurt_pose())],
    }
    dest = rc.GAME_ASSETS / "capitolo1_castello" if "--install" in sys.argv else OUT
    dest.mkdir(parents=True, exist_ok=True)
    for name, frames in sets.items():
        strip(frames).save(dest / f"{name}.png")
        print(name, "->", dest)


if __name__ == "__main__":
    main()
