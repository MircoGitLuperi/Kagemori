"""Ritaglia i disegni dell'utente per il capitolo 2 (copia di prova del bosco).

- originale_calesse_fronte_passo.png (qui accanto) (griglia 6x2, 12 fotogrammi del passo)
    -> assets/capitolo2_bosco/calesse_0..11.png (+ _sil): stesso riquadro per tutti, base in basso,
       ridotti a CALESSE_H px di altezza (1 px = 1 unita' del disegno).
- originale_ostacoli.png (qui accanto) (2 colonne x 4 righe, 8 ostacoli)
    -> assets/capitolo2_bosco/ostacolo_0..7.png (+ _sil), tutti con la stessa riduzione OST_K.

Le *_sil.png sono sagome bianche con lo stesso alfa, per la foschia (draw_bosco).
Uso: python tools/grafica/bosco/prepara_calesse_ostacoli.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

RADICE = Path(__file__).resolve().parents[3]   # cartella del progetto Godot
BOSCO = RADICE / "assets" / "capitolo2_bosco"
SPRITES = Path(__file__).resolve().parent      # originale_ostacoli.png

CALESSE_H = 680   # altezza finale del calesse (cappello -> zoccoli) in unita' del disegno
OST_K = 0.40      # riduzione degli ostacoli (il mucchio piu' largo ~380 unita')
FOOT = 6          # px trasparenti lasciati sotto la base


def salva(img: Image.Image, nome: str) -> None:
    img.save(BOSCO / f"{nome}.png")
    a = np.array(img)[..., 3]
    sil = np.zeros((*a.shape, 4), np.uint8)
    sil[..., :3] = 255
    sil[..., 3] = a
    Image.fromarray(sil).save(BOSCO / f"{nome}_sil.png")


def bbox(a: np.ndarray, soglia: int = 8):
    ys, xs = np.nonzero(a > soglia)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def calesse() -> None:
    im = Image.open(Path(__file__).parent / "originale_calesse_fronte_passo.png").convert("RGBA")
    W, H = im.size
    cw, ch = W // 6, H // 2
    celle = [im.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch)) for r in range(2) for c in range(6)]
    # riquadro comune: larghezza massima centrata, base comune (zoccoli piu' bassi)
    boxes = [bbox(np.array(c)[..., 3]) for c in celle]
    x0 = min(b[0] for b in boxes); x1 = max(b[2] for b in boxes)
    y0 = min(b[1] for b in boxes); y1 = max(b[3] for b in boxes)
    half = max(cw / 2 - x0, x1 - cw / 2)
    x0, x1 = int(cw / 2 - half) - 4, int(cw / 2 + half) + 4
    k = CALESSE_H / (y1 - y0)
    for i, c in enumerate(celle):
        c = c.crop((max(0, x0), y0, min(cw, x1), y1))
        c = c.resize((round(c.width * k), CALESSE_H), Image.LANCZOS)
        out = Image.new("RGBA", (c.width, c.height + FOOT), (0, 0, 0, 0))
        out.paste(c, (0, 0))
        salva(out, f"calesse_{i}")
    print("calesse:", len(celle), "fotogrammi", out.size)


def ostacoli() -> None:
    im = Image.open(SPRITES / "originale_ostacoli.png").convert("RGBA")
    W, H = im.size
    n = 0
    for col in range(2):
        colonna = im.crop((col * W // 2, 0, (col + 1) * W // 2, H))
        a = np.array(colonna)[..., 3]
        piene = (a > 8).any(axis=1)
        # righe = tratti verticali con pixel pieni, separati da righe vuote
        tratti, y = [], 0
        while y < H:
            if piene[y]:
                s = y
                while y < H and piene[y]:
                    y += 1
                if y - s > 40:
                    tratti.append((s, y))
            y += 1
        for s, e in tratti:
            pezzo = colonna.crop((0, s, colonna.width, e))
            x0, y0, x1, y1 = bbox(np.array(pezzo)[..., 3])
            pezzo = pezzo.crop((x0, y0, x1, y1))
            pezzo = pezzo.resize((round(pezzo.width * OST_K), round(pezzo.height * OST_K)), Image.LANCZOS)
            out = Image.new("RGBA", (pezzo.width + 4, pezzo.height + FOOT), (0, 0, 0, 0))
            out.paste(pezzo, (2, 0))
            # ordine: colonna sinistra 0-3, destra 4-7
            salva(out, f"ostacolo_{n}")
            print(f"ostacolo_{n}", out.size)
            n += 1
    assert n == 8, f"trovati {n} ostacoli invece di 8"


if __name__ == "__main__":
    calesse()
    ostacoli()
