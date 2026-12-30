"""Attacco LATERALE e DI SPALLE dello scagnozzo corazzato dai disegni dell'utente
(originale_corazzato_attacco_laterale.png e originale_corazzato_attacco_dietro.png: fogli 4x2 su nero):
  0 pronto, 1 alza la mazza, 2 piu' in alto, 3 mazza sopra la testa (tenuta durante la carica),
  4 colpo con la scia, 5 colpo, 6 impatto a terra, 7 si rialza.
Il laterale guarda a destra (nel gioco si specchia per chi arriva da destra); quello di spalle e' chi sale dal basso.
Sfondo = nero collegato al bordo (dopo binary_closing), poi fill_holes; i pezzi staccati (scie, schegge)
vanno al riquadro della griglia in cui cadono. Piedi sulla riga di terra di ogni fila, centro sul busto.
Scrive assets/capitolo3_villaggio/scagnozzo_corazzato_attacco_{laterale,dietro}.png (8 fotogrammi)
e stampa l'altezza a cui disegnarle nel gioco perche' il corpo sia grande come in scagnozzo_corazzato.png.
Anche la CORSA laterale (originale_corazzato_corsa_laterale.png, 4x2, 8 passi, guarda a sinistra) ->
scagnozzo_corazzato_corsa_laterale.png, specchiata per guardare a destra come gli altri.
Anche la CORSA DI SPALLE (originale_corazzato_corsa_dietro.png, 4x2, 8 passi) -> scagnozzo_corazzato_corsa_dietro.png.
Uso: python corazzato_attacco_4x2.py
"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[2] / "assets" / "capitolo3_villaggio"
BODY_GAME = 120 * 427 / 450      # corpo del corazzato laterale nel gioco (ENEMY_H 120)
T = 14


def build(src, out, run=False, mirror=True):
    """run=True: corsa (guarda a SINISTRA nel disegno -> specchiata; terra = piede piu' basso della fila, niente taglio)"""
    rgb = np.asarray(Image.open(src).convert("RGB")).copy()
    H0, W0 = rgb.shape[:2]
    dark = rgb.max(axis=2) < T
    core = ndimage.binary_closing(~dark, iterations=3)
    lab, _ = ndimage.label(~core)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    fig = ndimage.binary_fill_holes(~np.isin(lab, list(border)))
    lab2, k2 = ndimage.label(fig)
    cms = ndimage.center_of_mass(fig, lab2, range(1, k2 + 1))
    sizes = ndimage.sum(fig, lab2, range(1, k2 + 1))
    owner = np.full(lab2.shape, -1)
    for j, ((cy, cx), s) in enumerate(zip(cms, sizes), 1):
        if s < 20:
            continue
        cell = int(cy // (H0 / 2)) * 4 + int(cx // (W0 / 4))
        owner[lab2 == j] = cell
    figs = []
    for c in range(8):
        m = owner == c
        ys, xs = np.nonzero(m)
        figs.append(dict(m=m, ys=ys, xs=xs, row=c // 4))
    # riga di terra di ogni fila: mediana dei piedi (le schegge dell'impatto scendono un po' di piu')
    pick = np.max if run else np.median
    ground = {r: int(pick([f["ys"].max() for f in figs if f["row"] == r])) for r in (0, 1)}
    body_h = ground[0] - figs[0]["ys"].min()          # fotogramma 0: cappello -> piedi
    parts = []
    for f in figs:
        g = ground[f["row"]]
        m = f["m"].copy()
        m[g + 3:] = False
        ys, xs = np.nonzero(m)
        sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
        a = np.clip(ndimage.gaussian_filter(m[sl].astype(np.float32), 0.6) * 1.2, 0, 1)
        torso = (ys > g - body_h * 0.72) & (ys < g - body_h * 0.4)
        parts.append(dict(img=Image.fromarray(np.dstack([rgb[sl], (a * 255).astype(np.uint8)]), "RGBA"),
                          x0=sl[1].start, y0=sl[0].start, g=g, cx=float(np.median(xs[torso]))))
    up = max(p["g"] - p["y0"] for p in parts) + 8
    W = 2 * int(max(max(p["cx"] - p["x0"], p["x0"] + p["img"].width - p["cx"]) for p in parts)) + 8
    strip = Image.new("RGBA", (W * 8, up), (0, 0, 0, 0))
    for i, p in enumerate(parts):
        strip.alpha_composite(p["img"], (i * W + round(W / 2 - (p["cx"] - p["x0"])), up - 4 - (p["g"] - p["y0"])))
    if run and mirror:
        strip = Image.fromarray(np.asarray(strip)[:, ::-1].copy(), "RGBA")
        strip = Image.merge("RGBA", strip.split())
        # dopo lo specchio anche l'ordine dei fotogrammi si e' invertito: lo rimetto giusto
        fr = [strip.crop((i * W, 0, (i + 1) * W, up)) for i in range(8)][::-1]
        strip = Image.new("RGBA", (W * 8, up), (0, 0, 0, 0))
        for i, f in enumerate(fr):
            strip.alpha_composite(f, (i * W, 0))
    strip.save(out)
    print("scritto", out.name, strip.size, "altezza nel gioco =", round(up * BODY_GAME / body_h, 1))


def main():
    for nm in ("laterale", "dietro"):
        build(HERE / f"originale_corazzato_attacco_{nm}.png", ASSETS / f"scagnozzo_corazzato_attacco_{nm}.png")
    build(HERE / "originale_corazzato_corsa_laterale.png", ASSETS / "scagnozzo_corazzato_corsa_laterale.png", run=True)
    build(HERE / "originale_corazzato_corsa_dietro.png", ASSETS / "scagnozzo_corazzato_corsa_dietro.png", run=True, mirror=False)


if __name__ == "__main__":
    main()
