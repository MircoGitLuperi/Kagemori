"""Boss del capitolo 2: Kaze, Lama del Vento (ninja bianco con la katana sguainata).

Corre accanto al samurai lungo il sentiero (visto di tre quarti da dietro), si volta per
attaccare (visto di tre quarti davanti), para i colpi con la lama orizzontale, barcolla quando
e' ferito. Stesso modello e renderer dei ninja atletici (render_atleta.py) e stesso riquadro
dello sprite d'attacco (60x62 unita' logiche, RES 6, PAD 6 -> 432x444 px), cosi' nel gioco
si disegna con la stessa scala dei ninja (K_EN in samurai.gd).

Uscita: kaze_run.png (6), kaze_attack.png (4), kaze_block.png (1), kaze_hurt.png (1)
Sprite "di base" pensati per il boss alla DESTRA del samurai: nel gioco si specchiano a sinistra.

Uso:  python render_boss2.py               (scrive in anteprime/boss2/)
      python render_boss2.py --install     (scrive in assets/capitolo2_bosco del gioco)
      --test   un fotogramma per posa a bassa risoluzione
      --rifai  rifa' i fotogrammi grezzi invece di riusarli da anteprime/boss2/grezzo
"""
import sys
import numpy as np
from PIL import Image

import render_atleta as ra
import render_attacco as rat
rc = ra.rc
V = ra.V

OUT = ra.OUT_DIR / "boss2"
RAW = OUT / "grezzo"
FW_A, FH_A = rat.FW_A, rat.FH_A

KAZE_COL = {
    "hood": rc.lin((226, 230, 238)), "cloth": rc.lin((214, 220, 230)), "cloth_light": rc.lin((40, 150, 150)),
    "mask": rc.lin((52, 62, 84)), "eye": rc.lin((120, 220, 255)),
    "red": rc.lin((30, 140, 140)), "red_dark": rc.lin((18, 100, 104)),
    "cream": rc.lin((150, 160, 182)), "shoe": rc.lin((52, 62, 84)), "scabbard": rc.lin((40, 52, 72)),
    "silver": rc.lin((236, 242, 252)),
}

YAW_RUN = 145.0      # di tre quarti da dietro: corre in avanti accanto a noi
YAW_FACE = -55.0     # si volta verso di noi (e' alla nostra destra)


def setup(yaw):
    rc.YAW = np.radians(yaw)
    rc.PITCH = np.radians(8.0)
    rc.SHADOW_ALPHA = 0.0
    # la luce gira con la telecamera: anche visto da dietro e' illuminato come gli altri
    a = np.radians(yaw)
    lx, ly, lz = -0.50, 0.85, 0.75
    rc.LIGHT = (lx * np.cos(a) + lz * np.sin(a), ly, -lx * np.sin(a) + lz * np.cos(a))
    rat.setup_camera_attack()
    rc.COL.update(KAZE_COL)
    rc.build = ra.build


def run_pose(i, n=6):
    """Corsa con la katana nella destra, lama all'indietro; la sinistra pompa."""
    p = ra.run_pose(i, n)
    ph = 2 * np.pi * i / n
    s = np.sin(ph)
    p["grip"] = ((0.50, 0.92 + 0.05 * s, -0.10 - 0.15 * s), (0.75, -0.55, -0.45))
    p["ik"] = {-1: (-0.48, 1.05 + 0.10 * max(0.0, -s), 0.30 * s)}
    p["pole"] = {-1: (-1.0, -0.6, -0.6)}
    return p


def block_pose():
    """Parata: lama orizzontale davanti al viso, la sinistra spinge sul dorso."""
    return dict(run=False, bob=-0.03, head_bob=0.0, lean=0.04, breathe=0.0, spread=0.22,
                leg_l=(0.30, 0.55), leg_r=(-0.25, 0.35), arm_l=(0.2, 0.5), arm_r=(0.2, 0.5), abd=0.2,
                tail=1.0, sash=0.02, blink=False,
                grip=((0.40, 1.55, 0.55), (-1.0, 0.12, 0.05)), lh=(-0.35, 1.62, 0.55))


def hurt_pose():
    return dict(run=False, bob=-0.05, head_bob=0.0, lean=-0.22, breathe=0.0, spread=0.30,
                leg_l=(0.25, 0.60), leg_r=(-0.35, 0.30), arm_l=(0.2, 0.5), arm_r=(0.2, 0.5), abd=0.25,
                tail=2.5, sash=0.04, blink=True,
                grip=((0.80, 0.80, -0.05), (0.6, -0.5, -0.4)),
                ik={-1: (-0.75, 1.35, -0.05)}, pole={-1: (-1.0, -0.6, -0.3)})


POSES = {
    "kaze_run": (YAW_RUN, [lambda i=i: run_pose(i) for i in range(6)]),
    "kaze_attack": (YAW_FACE, [lambda k=k: ra.attack_pose(k) for k in range(4)]),
    "kaze_block": (YAW_FACE, [block_pose]),
    "kaze_hurt": (YAW_FACE, [hurt_pose]),
}


def frame(name, i, yaw, pose_fn):
    RAW.mkdir(parents=True, exist_ok=True)
    f = RAW / f"{name}_{i}.png"
    if f.exists() and "--rifai" not in sys.argv:
        return Image.open(f).convert("RGBA")
    setup(yaw)
    im = rc.render(pose_fn())
    im.save(f)
    print("  ", f.name)
    return im


def strip(frames):
    s = Image.new("RGBA", (FW_A * len(frames), FH_A), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        s.paste(fr, (i * FW_A, 0))
    return s


def main():
    if "--test" in sys.argv:
        OUT.mkdir(parents=True, exist_ok=True)
        imgs = []
        for name, (yaw, fns) in POSES.items():
            setup(yaw)
            rc.SS = 1
            idx = [0, 2] if name == "kaze_run" else [0, 1] if name == "kaze_attack" else [0]
            imgs += [rc.render(fns[i]()) for i in idx]
        strip(imgs).save(OUT / "test.png")
        print("ok test")
        return
    dest = rc.GAME_ASSETS / "capitolo2_bosco" if "--install" in sys.argv else OUT
    dest.mkdir(parents=True, exist_ok=True)
    for name, (yaw, fns) in POSES.items():
        frames = [frame(name, i, yaw, fn) for i, fn in enumerate(fns)]
        if name == "kaze_attack":
            frames = [rat.smear(f, k) for k, f in enumerate(frames)]
        strip(frames).save(dest / f"{name}.png")
        print(name, "->", dest)


if __name__ == "__main__":
    main()
