"""Anteprime del capitolo 3: foglio dei fotogrammi, scena nel gioco, GIF animata.
Uso: python anteprima.py   (dopo piazza.py e personaggi.py)"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
CH3 = HERE.parents[2] / "assets" / "capitolo3_villaggio"
OUT = HERE / "anteprime"
BG = (226, 208, 166, 255)

try:
    FONT = ImageFont.truetype("arialbd.ttf", 26)
    SMALL = ImageFont.truetype("arial.ttf", 18)
except OSError:
    FONT = SMALL = ImageFont.load_default()

NAMES = [
    ("erede_idle", "Erede - ferma (respiro)"), ("erede_punch_dx", "Erede - pugno destro"),
    ("erede_punch_sx", "Erede - pugno sinistro"), ("erede_kick", "Erede - calcio"),
    ("erede_kick_volante", "Erede - calcio volante"), ("erede_hurt", "Erede - colpita"),
    ("scagnozzo", "Scagnozzo (bastone)"), ("scagnozzo_corazzato", "Corazzato (kanabo, 2 colpi)"),
    ("scagnozzo_veloce", "Veloce (pugnale)"), ("ninja_lanciatore", "Lanciatore di shuriken"),
]
ENEMY_LBL = ["corsa", "carica", "colpo"]


def frames(name):
    s = Image.open(CH3 / f"{name}.png").convert("RGBA")
    fw = s.width // 3
    return [s.crop((i * fw, 0, (i + 1) * fw, s.height)) for i in range(3)]


def fit(im, h):
    return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)


def sheet():
    cell, lab = 260, 40
    cols = 2
    rows = math.ceil(len(NAMES) / cols)
    W = cols * (3 * cell + 40)
    out = Image.new("RGBA", (W, rows * (cell + lab + 20) + 20), BG)
    d = ImageDraw.Draw(out)
    for k, (n, title) in enumerate(NAMES):
        x0 = 20 + (k % cols) * (3 * cell + 40)
        y0 = 20 + (k // cols) * (cell + lab + 20)
        d.text((x0, y0), title, fill=(40, 30, 50), font=FONT)
        for i, f in enumerate(frames(n)):
            f = fit(f, cell)
            out.alpha_composite(f, (x0 + i * cell, y0 + lab))
            if not n.startswith("erede"):
                d.text((x0 + i * cell + 8, y0 + lab + cell - 24), ENEMY_LBL[i], fill=(90, 70, 60), font=SMALL)
    out.convert("RGB").save(OUT / "anteprima_personaggi.png")


def shadow(bg, p, w):
    sh = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((p[0] - w, p[1] - w * 0.32, p[0] + w, p[1] + w * 0.32), fill=(0, 0, 0, 56))
    bg.alpha_composite(sh)


def put(bg, f, feet, h, flip=False):
    if flip:
        f = f.transpose(Image.FLIP_LEFT_RIGHT)
    f = fit(f, h)
    bg.alpha_composite(f, (int(feet[0] - f.width / 2), int(feet[1] - f.height)))


def ring(bg, col=(255, 255, 255, 110)):
    d = ImageDraw.Draw(bg)
    for i in range(0, 48, 2):
        a0, a1 = math.tau * i / 48, math.tau * (i + 1) / 48
        d.line([(360 + 185 * math.cos(a0), 700 + 185 * math.sin(a0)), (360 + 185 * math.cos(a1), 700 + 185 * math.sin(a1))], fill=col, width=4)


def scene(t):
    """Una scena di gioco al tempo t (secondi), con le stesse dimensioni del gioco."""
    bg = Image.open(CH3 / "piazza.png").convert("RGBA")
    ring(bg)
    sam = Image.open(HERE.parents[2] / "assets" / "comuni" / "Samurai_fronte.png").convert("RGBA")
    shadow(bg, (610, 1040), 40)
    hgt = int(175 / 0.9)
    s2 = fit(sam, hgt)
    bg.alpha_composite(s2, (610 - s2.width // 2, int(1040 - hgt * 0.97)))
    cyc = t % 4.0
    # nemici: dall'alto corre, da destra carica e colpisce, da sinistra il veloce, dal basso il lanciatore
    up_y = 300 + (cyc / 4.0) * 160
    e = []
    e.append(("scagnozzo", int(t * 8) % 2 * 0, (360, up_y), False, (0, -6 * abs(math.sin(t * 12)))))
    e.append(("scagnozzo_corazzato", 1 if cyc < 2.6 else 2, (548, 720), True, (0, 0)))
    e.append(("scagnozzo_veloce", 0 if cyc < 1.5 else 1, (110 + min(cyc, 1.5) * 50, 720), False, (0, -5 * abs(math.sin(t * 16)))))
    e.append(("ninja_lanciatore", 0 if cyc < 1 else (1 if cyc < 1.6 else 2), (360, 1120), False, (0, 0)))
    for n, fr, p, flip, off in e:
        shadow(bg, p, 30)
        put(bg, frames(n)[fr], (p[0] + off[0], p[1] + off[1]), 120, flip)
    # Erede: risponde al corazzato con un pugno, poi calcio al veloce, poi ferma
    if 2.6 <= cyc < 3.0:
        k = (cyc - 2.6) / 0.4
        f, flip = frames("erede_punch_dx")[min(2, int(k * 3))], False
    elif 1.6 <= cyc < 2.0:
        k = (cyc - 1.6) / 0.4
        f, flip = frames("erede_kick")[min(2, int(k * 3))], True
    elif 0.4 <= cyc < 0.8:
        k = (cyc - 0.4) / 0.4
        f, flip = frames("erede_kick_volante")[min(2, int(k * 3))], False
    elif 3.3 <= cyc < 3.6:
        k = (cyc - 3.3) / 0.3
        f, flip = frames("erede_hurt")[min(2, int(k * 3))], False
    else:
        f, flip = frames("erede_idle")[int(t * 4) % 3], False
    shadow(bg, (360, 720), 34)
    put(bg, f, (360, 720), 150, flip)
    return bg


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sheet()
    scene(2.75).convert("RGB").save(OUT / "anteprima_nel_gioco.png")
    gif = []
    for i in range(48):
        im = scene(i / 12.0).convert("RGB").resize((360, 640), Image.LANCZOS)
        gif.append(im.quantize(colors=200, method=Image.MEDIANCUT, dither=Image.NONE))
    gif[0].save(OUT / "anteprima_villaggio.gif", save_all=True, append_images=gif[1:], duration=83, loop=0, optimize=True)
    # animazioni dei personaggi, grandi, in loop
    seq = []
    for n, _ in NAMES:
        fr = frames(n)
        order = [0, 1, 2, 1] if n in ("erede_idle",) else [0, 1, 2, 2]
        for i in order:
            c = Image.new("RGBA", (360, 380), BG)
            ImageDraw.Draw(c).text((12, 8), dict(NAMES)[n], fill=(40, 30, 50), font=SMALL)
            put(c, fr[i], (180, 372), 340)
            seq.append(c.convert("RGB").quantize(colors=200, method=Image.MEDIANCUT, dither=Image.NONE))
    seq[0].save(OUT / "anteprima_animazioni.gif", save_all=True, append_images=seq[1:], duration=220, loop=0)
    print("ok")


if __name__ == "__main__":
    main()
