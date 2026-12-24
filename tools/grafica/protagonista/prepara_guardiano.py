"""Prepara gli sprite del guardiano (capitolo 1) dalle immagini dell'utente (originale_*.png qui accanto):
- Lancio_corpo_22_fotogrammi.png (griglia 6x4 di celle 528x528) -> guard_throw.png (striscia di 22)
- Ninja_kimono_retro.png (figura grande, vista da dietro)        -> guard_idle.png  (1 fotogramma 432x528)
Formato di Sprites.draw: RES 6, PAD 6; guard_throw 76x76 logiche, guard_idle 60x76; piedi a y~453.
"""
from pathlib import Path
from PIL import Image

SP = Path(__file__).resolve().parents[3] / "assets" / "capitolo1_castello"
QUI = Path(__file__).resolve().parent
CELL, COLS, N = 528, 6, 22

sheet = Image.open(QUI / "originale_Lancio_corpo_22_fotogrammi.png").convert("RGBA")
strip = Image.new("RGBA", (CELL * N, CELL), (0, 0, 0, 0))
for k in range(N):
    x, y = (k % COLS) * CELL, (k // COLS) * CELL
    strip.paste(sheet.crop((x, y, x + CELL, y + CELL)), (k * CELL, 0))
strip.save(SP / "guard_throw.png")

# idle: stessa altezza e stessi piedi del primo fotogramma del lancio
ref = sheet.crop((0, 0, CELL, CELL)).getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
ref_h, feet, cx = ref[3] - ref[1], ref[3], (ref[0] + ref[2]) / 2 - (CELL - 432) / 2
src = Image.open(QUI / "originale_Ninja_kimono_retro.png").convert("RGBA")
box = src.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
fig = src.crop(box)
k = ref_h / fig.height
fig = fig.resize((round(fig.width * k), round(fig.height * k)), Image.LANCZOS)
idle = Image.new("RGBA", (432, CELL), (0, 0, 0, 0))
idle.alpha_composite(fig, (round(cx - fig.width / 2), feet - fig.height))
idle.save(SP / "guard_idle.png")
print("ok", strip.size, idle.size, "scala idle", round(k, 4))
