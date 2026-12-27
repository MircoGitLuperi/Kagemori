"""Capitolo 3: piazza del villaggio vista dall'alto (720 x 1280), stile cartoon con contorni scuri.

Rispetta lo spazio di gioco di scripts/villaggio.gd:
  centro della piazza (360, 700), cerchio di combattimento r = 185
  sentiero verticale x 298..422, orizzontale y 668..772 (i nemici arrivano da li')
  samurai alleato in (610, 1040): erba libera intorno
Uso:  python piazza.py      scrive assets/capitolo3_villaggio/piazza.png
      ATTENZIONE (27/12): nel gioco ora c'e' la piazza disegnata dall'utente (piazza_villaggio):
      eseguire questo script la sovrascrive. Era il segnaposto generato.
"""
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]                  # Kagemori/tools (art.py)
sys.path.insert(0, str(TOOLS))
from art import Art, C  # noqa: E402

OUT = HERE.parents[2] / "assets" / "capitolo3_villaggio"
W, H = 720, 1280
CX, CY = 360, 700
PLAZA_R = 262
INK = "#1d1626"
LW = 3.2


class G:
    def __init__(self):
        self.a = Art(W, H, res=2)
        self.c = self.a.c

    def fill(self, path, col, a=1.0):
        c = self.c
        c.save(); c.new_path(); path(); c.set_source_rgba(*C(col, a)); c.fill(); c.restore()

    def shape(self, path, col, lw=LW, dx=-3.0, dy=-3.5, cel=True):
        self.a.shape(path, col, ink=INK, lw=lw, cel=cel, dx=dx, dy=dy)

    def poly(self, pts, col, smooth=0.0, **k):
        self.shape(lambda: self.a.p_poly(pts, smooth), col, **k)

    def ell(self, x, y, rx, ry, col, **k):
        self.shape(lambda: self.a.p_ell(x, y, rx, ry), col, **k)

    def rect(self, x, y, w, h, col, **k):
        self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], col, **k)

    def line(self, pts, col=INK, w=2.0, a=1.0):
        c = self.c
        c.save(); c.new_path(); c.move_to(*pts[0])
        for q in pts[1:]:
            c.line_to(*q)
        c.set_source_rgba(*C(col, a)); c.set_line_width(w); c.stroke(); c.restore()

    def shadow(self, pts, a=0.22, smooth=0.0):
        self.fill(lambda: self.a.p_poly(pts, smooth), "#1a2a10", a)

    def blob_shadow(self, x, y, rx, ry, a=0.22):
        self.fill(lambda: self.a.p_ell(x, y, rx, ry), "#1a2a10", a)


def grass(g, rnd):
    g.fill(lambda: g.c.rectangle(0, 0, W, H), "#93b85c")
    # macchie di colore
    for _ in range(70):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        r = rnd.uniform(30, 90)
        g.fill(lambda x=x, y=y, r=r: g.a.p_ell(x, y, r, r * 0.6), rnd.choice(["#86ad52", "#9fc266", "#8bb158"]), 0.6)
    # ciuffi d'erba
    for _ in range(420):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        col = rnd.choice(["#6f9a42", "#7aa548", "#a9cc6c"])
        for k in (-1, 0, 1):
            g.line([(x + k * 3, y), (x + k * 5 + rnd.uniform(-1, 1), y - rnd.uniform(5, 9))], col, 1.6)
    # fiorellini
    for _ in range(60):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        col = rnd.choice(["#ffffff", "#ffe27a", "#f4a6c0"])
        g.fill(lambda x=x, y=y: g.a.p_ell(x, y, 2.6, 2.6), col)
        g.fill(lambda x=x, y=y: g.a.p_ell(x, y, 1.0, 1.0), "#e8a23a")


def paddy(g, rnd, x, y, w, h):
    # argine di terra
    g.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], "#a98a55", lw=LW, dx=-4, dy=-4)
    ix, iy, iw, ih = x + 10, y + 10, w - 20, h - 20
    g.fill(lambda: g.a.p_poly([(ix, iy), (ix + iw, iy), (ix + iw, iy + ih), (ix, iy + ih)]), "#6fa7a0")
    # riflessi del cielo
    for _ in range(int(iw * ih / 2500)):
        rx, ry = rnd.uniform(ix + 10, ix + iw - 30), rnd.uniform(iy + 6, iy + ih - 6)
        g.line([(rx, ry), (rx + rnd.uniform(10, 26), ry)], "#bfe3dc", 2.0, 0.8)
    # file di piantine
    row = iy + 9
    while row < iy + ih - 4:
        col = ix + 8 + (row * 7) % 9
        while col < ix + iw - 6:
            for k in (-1, 0, 1):
                g.line([(col, row + 3), (col + k * 3.2, row - 5)], "#4f8a2c", 1.8)
            col += 17
        row += 16
    g.line([(ix, iy + 1.5), (ix + iw, iy + 1.5)], "#3f6e6a", 3, 0.7)


def paths_and_plaza(g, rnd):
    dirt, dirt_sh, edge = "#d9b680", "#c49c65", "#b48b55"
    def paths():
        g.c.rectangle(298, -10, 124, H + 20)
        g.c.rectangle(-10, 668, W + 20, 104)
    def plaza():
        g.a.p_ell(CX, CY, PLAZA_R, PLAZA_R)
    # bordo erboso scuro poi terra
    g.c.save(); g.c.new_path(); paths(); plaza(); g.c.set_source_rgba(*C(edge)); g.c.set_line_width(9); g.c.stroke(); g.c.restore()
    g.fill(lambda: (paths(), plaza()), dirt)
    # centro piu' chiaro e battuto
    g.fill(lambda: g.a.p_ell(CX, CY, PLAZA_R - 40, PLAZA_R - 40), "#e3c592")
    g.fill(lambda: g.a.p_ell(CX, CY, 150, 150), "#e8cc9b")
    # solchi delle ruote sui sentieri
    for x0 in (334, 386):
        for seg in ((0, 420), (980, H)):
            g.line([(x0, seg[0]), (x0 + 2, seg[1])], dirt_sh, 4, 0.7)
    for y0 in (700, 742):
        for seg in ((0, 100), (620, W)):
            g.line([(seg[0], y0), (seg[1], y0 + 1)], dirt_sh, 4, 0.7)
    # sassolini
    for _ in range(260):
        if rnd.random() < 0.5:
            x, y = rnd.uniform(300, 420), rnd.uniform(0, H)
        else:
            x, y = rnd.uniform(0, W), rnd.uniform(670, 770)
        if rnd.random() < 0.6:
            a = rnd.uniform(0, math.tau); r = rnd.uniform(0, PLAZA_R - 10)
            x, y = CX + r * math.cos(a), CY + r * math.sin(a)
        rr = rnd.uniform(1.5, 4)
        g.fill(lambda x=x, y=y, rr=rr: g.a.p_ell(x, y, rr, rr * 0.75), rnd.choice([dirt_sh, "#cfae78", "#efd6a8"]))
    # impronte e righe di scopa leggere nella piazza
    for i in range(10):
        r = 70 + i * 17
        a0 = rnd.uniform(0, math.tau)
        g.c.save(); g.c.new_path(); g.c.arc(CX, CY, r, a0, a0 + rnd.uniform(0.6, 1.4))
        g.c.set_source_rgba(*C("#d2b07a", 0.5)); g.c.set_line_width(2); g.c.stroke(); g.c.restore()
    # cordolo di pietre intorno alla piazza (interrotto dove entrano i sentieri)
    n = 64
    for i in range(n):
        a = math.tau * i / n
        x, y = CX + (PLAZA_R + 2) * math.cos(a), CY + (PLAZA_R + 2) * math.sin(a)
        if 292 < x < 428 or 660 < y < 780:
            continue
        rx = rnd.uniform(9, 12)
        g.ell(x, y, rx, rx * 0.72, rnd.choice(["#b7b2a6", "#a9a498", "#c4bfb2"]), lw=2.2, dx=-1.5, dy=-1.8)


def lantern(g, x, y):
    """Lanterna di pietra (toro) vista dall'alto-davanti."""
    g.blob_shadow(x + 8, y + 4, 22, 10)
    g.rect(x - 8, y - 30, 16, 30, "#aaa59a", lw=2.6)
    g.rect(x - 14, y - 46, 28, 16, "#c9c3b4", lw=2.6)
    g.fill(lambda: g.a.p_poly([(x - 7, y - 43), (x + 7, y - 43), (x + 7, y - 33), (x - 7, y - 33)]), "#ffcf6a")
    g.poly([(x - 22, y - 46), (x + 22, y - 46), (x + 10, y - 62), (x - 10, y - 62)], "#9d988c", lw=2.6)
    g.ell(x, y - 64, 5, 4, "#9d988c", lw=2.2)
    g.poly([(x - 14, y + 2), (x + 14, y + 2), (x + 11, y - 4), (x - 11, y - 4)], "#8f8a7f", lw=2.4)


def house(g, rnd, x, y, w, hw, hr, roof="#c6a560", wall="#a36d40", kura=False):
    """Casa vista dall'alto-davanti: x,y = angolo in basso a sinistra del muro anteriore."""
    g.shadow([(x + w, y - hw - hr * 0.6), (x + w + 34, y - hw - hr * 0.4), (x + w + 34, y + 16), (x + 20, y + 16), (x, y)], 0.25)
    # muro anteriore
    g.rect(x, y - hw, w, hw, "#f2ead6" if kura else wall, lw=LW)
    if kura:
        g.rect(x, y - hw * 0.35, w, hw * 0.35, "#3b3440", lw=2.6)
        for i in range(int(w // 24)):
            g.line([(x + 12 + i * 24, y - hw * 0.35), (x + 12 + i * 24, y)], "#55505c", 2)
        g.rect(x + w * 0.5 - 22, y - hw + 6, 44, hw - 6, "#5b3a28", lw=2.6)
        g.line([(x + w * 0.5, y - hw + 6), (x + w * 0.5, y)], INK, 2)
    else:
        # travi e shoji
        for i in range(int(w // 58)):
            sx = x + 12 + i * 58
            g.rect(sx, y - hw + 8, 44, hw - 14, "#f3e9cc", lw=2.2)
            for k in (1, 2):
                g.line([(sx + k * 44 / 3, y - hw + 8), (sx + k * 44 / 3, y - 6)], "#b08a5c", 1.6)
            g.line([(sx, y - hw * 0.5), (sx + 44, y - hw * 0.5)], "#b08a5c", 1.6)
        # veranda di legno
        g.rect(x - 6, y - 2, w + 12, 12, "#8a5a33", lw=2.4)
    # tetto visto dall'alto: falda anteriore grande + falda posteriore
    top = y - hw
    ov = 22
    front = [(x - ov, top + 6), (x + w + ov, top + 6), (x + w - 30, top - hr * 0.62), (x + 30, top - hr * 0.62)]
    back = [(x + 30, top - hr * 0.62), (x + w - 30, top - hr * 0.62), (x + w + ov - 6, top - hr), (x - ov + 6, top - hr)]
    if kura:
        g.poly(back, "#4a4653", lw=LW, dx=-4, dy=-5)
        g.poly(front, "#5d5868", lw=LW, dx=-4, dy=-5)
        for i in range(1, 9):
            t = i / 9
            a = (front[0][0] + (front[3][0] - front[0][0]) * 0, 0)
            xa = front[0][0] + (front[1][0] - front[0][0]) * t
            xb = front[3][0] + (front[2][0] - front[3][0]) * t
            g.line([(xa, top + 6), (xb, top - hr * 0.62)], "#3e3a47", 2.2)
        g.rect(x + 20, top - hr * 0.62 - 7, w - 40, 12, "#2e2b36", lw=2.6)
        g.ell(x + 30, top - hr * 0.62 - 1, 9, 9, "#f2ead6", lw=2.2)
        g.ell(x + w - 30, top - hr * 0.62 - 1, 9, 9, "#f2ead6", lw=2.2)
    else:
        g.poly(back, "#b8964f", lw=LW, dx=-4, dy=-5)
        g.poly(front, roof, lw=LW, dx=-4, dy=-5)
        # paglia: tratti
        for _ in range(int(w * 1.1)):
            t = rnd.random(); u = rnd.uniform(0.05, 0.95)
            xa = front[0][0] + (front[1][0] - front[0][0]) * t
            xb = front[3][0] + (front[2][0] - front[3][0]) * t
            px, py = xa + (xb - xa) * u, top + 6 + (-hr * 0.62 - 6) * u
            g.line([(px, py), (px + (xb - xa) * 0.06, py - 9)], rnd.choice(["#a9883f", "#d8bd78", "#b39248"]), 1.8)
        for _ in range(int(w * 0.5)):
            t = rnd.random(); u = rnd.uniform(0.1, 0.9)
            px = back[3][0] + (back[2][0] - back[3][0]) * t
            py = top - hr * 0.62 - (hr * 0.38) * u
            g.line([(px, py), (px, py - 7)], "#9e7f3c", 1.6)
        # orlo tagliato del tetto e colmo scuro
        g.line([front[0], front[1]], "#8b6c30", 5)
        g.line([front[0], front[1]], INK, 1.6)
        g.rect(x + 22, top - hr * 0.62 - 8, w - 44, 14, "#5b4532", lw=2.6)
        for i in range(int((w - 44) // 22)):
            g.line([(x + 34 + i * 22, top - hr * 0.62 - 8), (x + 34 + i * 22, top - hr * 0.62 + 6)], "#3a2c22", 2)


def fence(g, x0, y0, x1, y1):
    n = int(math.hypot(x1 - x0, y1 - y0) // 12)
    for i in range(n + 1):
        t = i / max(n, 1)
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        g.rect(x - 3, y - 20, 6, 22, "#c9b46a", lw=1.8, dx=-1, dy=-1)
    for dy in (-15, -6):
        g.line([(x0 - 3, y0 + dy), (x1 + 3, y1 + dy)], INK, 4.6)
        g.line([(x0 - 3, y0 + dy), (x1 + 3, y1 + dy)], "#b19a52", 2.6)


def tree(g, rnd, x, y, r, col="#5f9a3c", light="#7fbe52", sakura=False):
    g.blob_shadow(x + r * 0.35, y + r * 0.35, r * 1.05, r * 0.55, 0.25)
    g.rect(x - 5, y - 6, 10, 18, "#6b4a30", lw=2.4)
    pts = []
    for k in range(14):
        a = k * math.tau / 14
        rr = r * (1.0 if k % 2 == 0 else 0.84) * rnd.uniform(0.95, 1.05)
        pts.append((x + rr * math.cos(a), y - r * 0.75 + rr * 0.85 * math.sin(a)))
    g.poly(pts, col, 0.7, dx=-r * 0.18, dy=-r * 0.2)
    for _ in range(5):
        a = rnd.uniform(3.3, 5.6); d = rnd.uniform(0.2, 0.6) * r
        bx, by = x + d * math.cos(a), y - r * 0.75 + d * 0.85 * math.sin(a)
        g.fill(lambda bx=bx, by=by: g.a.p_ell(bx, by, r * 0.26, r * 0.18), light)
    if sakura:
        for _ in range(26):
            a = rnd.uniform(0, math.tau); d = rnd.uniform(0, r * 0.9)
            px, py = x + d * math.cos(a), y - r * 0.75 + d * 0.8 * math.sin(a)
            g.fill(lambda px=px, py=py: g.a.p_ell(px, py, 3.2, 2.6), "#fff3f7")


def well(g, x, y):
    g.blob_shadow(x + 14, y + 10, 46, 20)
    g.ell(x, y, 40, 26, "#a8a39a", lw=LW, dx=-3, dy=-3)
    g.fill(lambda: g.a.p_ell(x, y - 2, 27, 16), "#2f4250")
    g.fill(lambda: g.a.p_ell(x - 6, y - 6, 9, 4), "#6f93a6")
    for sx in (-38, 38):
        g.rect(x + sx - 4, y - 72, 8, 70, "#7a5232", lw=2.4)
    g.poly([(x - 52, y - 76), (x + 52, y - 76), (x + 40, y - 96), (x - 40, y - 96)], "#6a5a4a", lw=2.6)
    g.line([(x, y - 72), (x, y - 30)], "#d8c79a", 2)
    g.rect(x - 9, y - 34, 18, 14, "#8a5a33", lw=2.2)


def props(g, rnd):
    # botti, cesti, legna, carretto
    def barrel(x, y):
        g.blob_shadow(x + 6, y + 4, 16, 7)
        g.rect(x - 13, y - 26, 26, 26, "#9a6a3e", lw=2.4)
        g.ell(x, y - 26, 13, 6, "#b8844f", lw=2.4)
        for dy in (-20, -7):
            g.line([(x - 13, y + dy), (x + 13, y + dy)], "#4c3a30", 2.4)
    def basket(x, y, veg="#ef8a3a"):
        g.blob_shadow(x + 5, y + 3, 15, 6)
        g.poly([(x - 14, y - 18), (x + 14, y - 18), (x + 10, y), (x - 10, y)], "#c79a55", lw=2.2)
        for i in range(4):
            g.ell(x - 8 + i * 5.5, y - 20, 4.5, 3.5, veg if i % 2 == 0 else "#7dbb4a", lw=1.6, dx=-1, dy=-1)
        for i in range(3):
            g.line([(x - 12, y - 13 + i * 5), (x + 12, y - 13 + i * 5)], "#9a7438", 1.4)
    def logs(x, y):
        g.blob_shadow(x + 8, y + 4, 34, 9)
        for row, n in ((0, 4), (1, 3), (2, 2)):
            for i in range(n):
                lx = x - (n - 1) * 8 + i * 16
                ly = y - 8 - row * 13
                g.ell(lx, ly, 8, 7, "#c9955c", lw=2.2, dx=-1, dy=-1)
                g.fill(lambda lx=lx, ly=ly: g.a.p_ell(lx, ly, 3, 2.5), "#a8723f")
    def cart(x, y):
        g.shadow([(x - 50, y + 6), (x + 70, y + 6), (x + 76, y + 18), (x - 40, y + 18)], 0.22)
        g.poly([(x - 46, y - 40), (x + 46, y - 40), (x + 46, y - 6), (x - 46, y - 6)], "#a8763f", lw=LW)
        for i in range(1, 4):
            g.line([(x - 46 + i * 23, y - 40), (x - 46 + i * 23, y - 6)], "#7d5530", 2)
        g.line([(x + 46, y - 18), (x + 96, y - 30)], INK, 7)
        g.line([(x + 46, y - 18), (x + 96, y - 30)], "#8a5a33", 4.4)
        g.ell(x - 16, y - 4, 18, 18, "#7a5232", lw=LW)
        g.ell(x - 16, y - 4, 5, 5, "#4c3a30", lw=2)
        for k in range(6):
            a = k * math.pi / 3
            g.line([(x - 16, y - 4), (x - 16 + 15 * math.cos(a), y - 4 + 15 * math.sin(a))], "#4c3a30", 2)
        for i in range(3):
            g.ell(x - 26 + i * 22, y - 46, 12, 8, "#efe1b8", lw=2.2)
    barrel(238, 528); barrel(214, 546)
    basket(486, 532, "#ef8a3a"); basket(514, 548, "#d8463a")
    logs(60, 1160)
    cart(140, 860)


def main():
    rnd = random.Random(7)
    g = G()
    grass(g, rnd)
    # risaie in alto e in basso a destra
    paddy(g, rnd, -12, 30, 290, 170)
    paddy(g, rnd, 446, 30, 290, 170)
    paddy(g, rnd, 446, 1150, 290, 150)
    paths_and_plaza(g, rnd)
    # case (fuori dalla piazza)
    house(g, rnd, 18, 420, 236, 56, 150)
    house(g, rnd, 470, 416, 220, 60, 140, kura=True)
    house(g, rnd, 14, 1090, 216, 54, 138)
    fence(g, 20, 470, 230, 470)
    # lanterne di pietra agli ingressi dei sentieri
    lantern(g, 524, 868)
    props(g, rnd)
    well(g, 300 - 70, 1225)
    # alberi ai bordi
    tree(g, rnd, 36, 640, 46)
    tree(g, rnd, 690, 600, 50)
    tree(g, rnd, 676, 860, 46, col="#f0a7c2", light="#fbd0df", sakura=True)
    tree(g, rnd, 520, 1240, 40, col="#f0a7c2", light="#fbd0df", sakura=True)
    OUT.mkdir(parents=True, exist_ok=True)
    im = g.a.image().resize((W, H), resample=1)
    im.convert("RGB").save(OUT / "piazza.png")
    print("piazza", im.size)


if __name__ == "__main__":
    main()
