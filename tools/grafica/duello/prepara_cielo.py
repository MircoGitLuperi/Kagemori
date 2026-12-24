"""Sfondo del duello (sei a terra e guardi in su) dal disegno dell'utente
"Cielo tra le chiome luminose.png": ritaglio verticale per lo schermo 720x1280,
con margine per i movimenti della telecamera -> assets/capitolo2_bosco/duello_cielo.png

Uso:  python prepara_cielo.py [centro_x]   (centro del ritaglio nell'originale, predefinito 790)
"""
import sys
from pathlib import Path
from PIL import Image

QUI = Path(__file__).resolve().parent
ORIG = QUI / "originale_cielo.png"
OUT = QUI.parents[2] / "assets" / "capitolo2_bosco" / "duello_cielo.png"
OUT_W, OUT_H = 1000, 1600          # 720x1280 + margine per tremolio e giro di scatto

img = Image.open(ORIG).convert("RGB")
cx = float(sys.argv[1]) if len(sys.argv) > 1 else 790.0
h = img.height
w = h * OUT_W / OUT_H
x0 = max(0.0, min(img.width - w, cx - w / 2))
crop = img.crop((round(x0), 0, round(x0 + w), h)).resize((OUT_W, OUT_H), Image.LANCZOS)
crop.save(OUT)
print("salvato", OUT, crop.size, "ritaglio x", round(x0), "-", round(x0 + w))
