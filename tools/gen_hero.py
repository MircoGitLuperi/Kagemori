#!/usr/bin/env python3
"""Illustrazione del ninja protagonista (stile anime) per menu e storia.
Uso: python3 gen_hero.py <cartella_progetto>  ->  assets/comuni/hero.png (personaggio) e hero_title.png (con sfondo)"""
import math, os, random, sys
import cairocffi as cairo
from PIL import Image
from art import Art, C, INK, shade_of, light_of

W, H, RES = 420, 470, 3
BLK, BLK2 = "#241d35", "#322a4a"
RED, RED2 = "#e0262f", "#a81822"
SKIN = "#f3caa2"
METAL, GOLD = "#a9b2c8", "#e2b24c"


def torn(a, pts, col, seed=1, jag=5.0, **k):
    """Poligono con bordo strappato (stoffa)."""
    rng = random.Random(seed)
    out = []
    n = len(pts)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        out.append(p)
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        steps = int(L / 14)
        for s in range(1, steps):
            t = s / steps
            ox, oy = rng.uniform(-jag, jag), rng.uniform(-jag, jag)
            out.append((p[0] + (q[0] - p[0]) * t + ox, p[1] + (q[1] - p[1]) * t + oy))
    a.poly(out, col, smooth=0.5, **k)


def hero(a):
    # ---------------- sciarpa/mantello rosso che vola ----------------
    torn(a, [(238, 118), (180, 70), (120, 40), (50, 36), (14, 66), (50, 88), (40, 118), (92, 120), (86, 150), (150, 150), (190, 150), (236, 158)], RED, seed=3, jag=6, lw=1.6)
    a.curve([(60, 56), (110, 66), (160, 90), (210, 124)], RED2, 3)
    a.curve([(70, 100), (120, 110), (170, 128), (215, 144)], RED2, 2.4)
    # coda posteriore della sciarpa
    torn(a, [(300, 275), (350, 262), (405, 280), (392, 310), (340, 300), (300, 300)], RED, seed=8, jag=4, lw=1.4)

    # ---------------- gamba posteriore (destra schermo) ----------------
    a.poly([(246, 300), (296, 296), (318, 350), (330, 392), (292, 398), (270, 350)], BLK, smooth=0.5, lw=1.8)
    a.rr(286, 384, 52, 26, 9, "#15121f", lw=1.6)
    # ---------------- gamba anteriore piegata ----------------
    a.poly([(176, 262), (252, 270), (268, 330), (214, 346), (150, 330), (130, 296)], BLK, smooth=0.55, lw=1.8)   # coscia / hakama
    a.poly([(150, 318), (190, 322), (178, 392), (130, 394)], BLK2, smooth=0.4, lw=1.6)                           # stinco
    for i in range(4):  # corde rosse sugli stivali
        yy = 336 + i * 15
        a.curve([(140 + i * 2, yy), (155, yy + 6), (172, yy + 6), (184 - i * 3, yy)], RED, 3.4)
    a.poly([(112, 392), (190, 392), (206, 420), (100, 424)], "#15121f", smooth=0.3, lw=1.8)
    a.curve([(112, 406), (140, 416), (180, 414), (200, 410)], RED, 3)

    # ---------------- fascia rossa e code ----------------
    a.poly([(222, 252), (290, 262), (284, 290), (218, 282)], RED, smooth=0.4, lw=1.7)
    a.poly([(250, 276), (292, 296), (280, 352), (238, 330)], RED, smooth=0.4, lw=1.6)
    a.poly([(238, 280), (268, 300), (252, 336), (228, 318)], RED2, smooth=0.4, lw=1.2, cel=False)
    # shuriken alla cintura
    cx, cy = 262, 304
    pts = []
    for i in range(8):
        r = 17 if i % 2 == 0 else 5.5
        an = i * math.pi / 4 + 0.35
        pts.append((cx + math.cos(an) * r, cy + math.sin(an) * r))
    a.poly(pts, "#cfd6e6", lw=1.5)
    a.ell(cx, cy, 4.2, col="#2a2540", lw=1.0, cel=False)

    # ---------------- busto ----------------
    a.poly([(190, 150), (296, 160), (306, 236), (262, 266), (200, 258), (186, 206)], BLK, smooth=0.5, lw=1.9)
    a.poly([(206, 170), (250, 176), (262, 230), (222, 244)], BLK2, smooth=0.5, lw=0, cel=False)
    # corda rossa a croce sul petto
    a.curve([(210, 170), (232, 200), (252, 226), (262, 246)], RED, 3.2)
    a.curve([(252, 172), (240, 200), (224, 226), (212, 246)], RED2, 2.6)
    # emblema dorato sulla spalla
    a.ell(278, 188, 14, col="#3a2a20", lw=1.2)
    for r in (10, 6.5, 3):
        a.c.save(); a.c.new_path(); a.c.arc(278, 188, r, 0, math.tau); a.c.set_source_rgba(*C(GOLD)); a.c.set_line_width(1.8); a.c.stroke(); a.c.restore()
    # spalla destra (schermo)
    a.poly([(268, 160), (312, 168), (326, 222), (290, 238), (270, 200)], BLK, smooth=0.5, lw=1.9)
    a.ell(278, 188, 14, col="#2e2230", lw=0, cel=False)
    for r in (10, 6.5, 3):
        a.c.save(); a.c.new_path(); a.c.arc(278, 188, r, 0, math.tau); a.c.set_source_rgba(*C(GOLD)); a.c.set_line_width(1.6); a.c.stroke(); a.c.restore()

    # ---------------- braccio sinistro (con la katana) ----------------
    a.cap((200, 176), (160, 212), 30, BLK, lw=1.8)
    a.cap((160, 212), (112, 214), 24, BLK2, lw=1.7)
    a.rr(94, 196, 40, 34, 8, METAL, lw=1.7)            # bracciale
    a.line((98, 202), (130, 202), GOLD, 2); a.line((98, 224), (130, 224), GOLD, 2)
    a.ell(90, 206, 15, col="#1b1628", lw=1.6)           # guanto
    # katana
    a.cap((100, 204), (78, 214), 12, "#3a2a24", lw=1.6)                      # impugnatura
    a.rr(70, 196, 10, 28, 3, GOLD, lw=1.4)                                    # tsuba
    c = a.c
    c.save()
    c.move_to(70, 214)
    c.curve_to(40, 236, 16, 270, 2, 304)
    c.line_to(16, 296)
    c.curve_to(34, 262, 56, 236, 74, 204)
    c.close_path()
    g = cairo.LinearGradient(70, 210, 4, 300)
    g.add_color_stop_rgba(0, 0.95, 0.97, 1, 1); g.add_color_stop_rgba(1, 0.62, 0.74, 1, 1)
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(*INK, 1); c.set_line_width(1.6); c.stroke()
    c.restore()
    # scia di energia blu
    c.save()
    c.move_to(60, 196)
    c.curve_to(26, 222, 6, 262, 0, 308)
    c.curve_to(14, 264, 36, 226, 70, 204)
    c.close_path()
    g = cairo.LinearGradient(60, 200, 0, 300)
    g.add_color_stop_rgba(0, 0.4, 0.6, 1, 0.0); g.add_color_stop_rgba(1, 0.4, 0.7, 1, 0.9)
    c.set_source(g); c.fill(); c.restore()

    # ---------------- braccio destro appoggiato ----------------
    a.cap((300, 198), (332, 262), 30, BLK, lw=1.8)
    a.cap((332, 262), (342, 332), 26, BLK2, lw=1.7)
    a.rr(324, 280, 36, 50, 9, METAL, lw=1.7)
    for yy in (288, 322):
        a.line((326, yy), (358, yy), GOLD, 2.2)
    a.poly([(326, 336), (362, 336), (372, 378), (334, 382)], "#1b1628", smooth=0.5, lw=1.6)       # guanto
    for i in range(4):  # dita
        a.cap((336 + i * 9, 372), (340 + i * 10, 392 - (i == 1) * 3), 7, SKIN, lw=1.3)

    # ---------------- testa ----------------
    hx, hy = 244, 108
    a.poly([(214, 140), (228, 168), (260, 170), (272, 140)], SKIN, smooth=0.4, lw=1.4)           # collo
    a.ell(hx, hy, 34, 38, col=SKIN, lw=1.8)
    # maschera nera
    a.poly([(212, 112), (276, 106), (278, 134), (252, 156), (226, 142)], "#1e1830", smooth=0.5, lw=1.6)
    # capelli a punta
    spikes = [(208, 96), (200, 60), (224, 74), (214, 38), (242, 66), (240, 30), (262, 62), (282, 38), (284, 72), (306, 58), (292, 98), (282, 118), (276, 90), (260, 84), (240, 92), (226, 100)]
    a.poly(spikes, "#13101f", smooth=0.0, lw=1.8)
    a.curve([(222, 68), (232, 60), (244, 62), (252, 70)], "#6d7bd8", 2)
    a.curve([(262, 56), (272, 52), (280, 56), (284, 64)], "#6d7bd8", 1.6)
    a.poly([(210, 96), (222, 78), (232, 96), (244, 74), (254, 96), (268, 78), (276, 100), (246, 96)], "#13101f", smooth=0, lw=1.2)
    # occhi (sguardo deciso)
    for (ex, ey) in ((228, 109), (263, 105)):
        a.poly([(ex - 12, ey - 1), (ex - 2, ey - 7), (ex + 12, ey - 6), (ex + 9, ey + 4), (ex - 3, ey + 7)], "#fbf6ee", smooth=0.45, lw=0, cel=False)
        a.ell(ex + 1, ey, 6.2, 6.6, col="#6b4a2a", lw=0, cel=False)
        a.ell(ex + 1, ey + 0.5, 3.6, 4.2, col="#100c18", lw=0, cel=False)
        a.ell(ex - 1.5, ey - 2.2, 1.8, col="#ffffff", lw=0, cel=False)
        a.line((ex - 14, ey - 3), (ex - 3, ey - 9), "#13101f", 3.4)
        a.line((ex - 3, ey - 9), (ex + 14, ey - 8), "#13101f", 3.8)
        a.line((ex - 14, ey - 13), (ex + 11, ey - 19), "#13101f", 3.6)
    # sciarpa attorno al collo
    torn(a, [(212, 150), (250, 168), (300, 150), (322, 120), (336, 160), (296, 212), (240, 200), (206, 176)], RED, seed=5, jag=3, lw=1.8)
    a.curve([(228, 168), (262, 184), (296, 176), (316, 148)], RED2, 2.6)


def roof(a):
    a.rr(0, 418, W, 60, 0, "#17131f", lw=0, cel=False)
    for i in range(7):
        x = -20 + i * 70
        a.rr(x, 404, 66, 40, 14, "#262034", lw=1.8)
        a.line((x + 8, 414), (x + 52, 414), "#3a3350", 2)


def build(root):
    out = os.path.join(root, "assets", "comuni")
    os.makedirs(out, exist_ok=True)
    # personaggio su sfondo trasparente
    a = Art(W, H, RES)
    hero(a)
    roof(a)
    a.image().save(os.path.join(out, "hero.png"))
    # illustrazione completa per il titolo: luna, tempio, ciliegi, petali
    H2, OFF = 747, 277
    t = Art(W, H2, RES)
    t.vgrad([(0, "#070722"), (0.5, "#25266f"), (1, "#4b3a8a")], 0, H2)
    t.c.translate(0, OFF)
    rng = random.Random(7)
    for _ in range(50):
        x, y = rng.uniform(0, W), rng.uniform(-OFF, 260)
        t.ell(x, y, rng.choice([0.6, 0.9, 1.3]), col="#ffffff", lw=0, cel=False)
    t.glow(290, 120, 190, "#fff0b8", 0.55)
    t.ell(290, 120, 112, col="#fff0c4", lw=0, cel=False)
    for (x, y, r) in [(262, 96, 22), (320, 150, 16), (300, 70, 10), (252, 148, 12), (330, 92, 9)]:
        t.ell(x, y, r, col="#efd9a0", lw=0, cel=False)
    # tempio
    for i in range(4):
        wd = 150 - i * 26
        yy = 330 - i * 38
        t.poly([(300 - wd / 2 - 14, yy), (300 - wd / 2 + 10, yy - 20), (300 + wd / 2 - 10, yy - 20), (300 + wd / 2 + 14, yy)], "#14173f", smooth=0, lw=0, cel=False)
        t.rr(300 - wd / 2 + 8, yy, wd - 16, 18, 0, "#1b2054", lw=0, cel=False)
        for j in range(5):
            t.rr(300 - wd / 2 + 16 + j * (wd - 40) / 4, yy + 4, 8, 9, 1, "#ffc864", lw=0, cel=False)
    # ciliegio in alto a sinistra
    for _ in range(40):
        x, y = rng.uniform(0, 110), rng.uniform(0, 70)
        t.ell(x, y, rng.uniform(4, 9), col=rng.choice(["#ee8fb8", "#ffb4d0", "#d86aa0"]), lw=0, cel=False)
    # torii e lanterna
    t.rr(0, 290, 8, 110, 2, "#8a3030", lw=0, cel=False); t.rr(60, 290, 8, 110, 2, "#8a3030", lw=0, cel=False)
    t.rr(-6, 282, 84, 10, 3, "#5c2024", lw=0, cel=False)
    t.glow(34, 340, 40, "#ffb64a", 0.7)
    t.ell(34, 340, 15, 20, col="#ffd88a", lw=1.2)
    # petali
    for _ in range(26):
        x, y = rng.uniform(0, W), rng.uniform(-OFF, H - 60)
        t.ell(x, y, 3.2, 1.8, col="#ffb4d0", lw=0, cel=False)
    img = t.image()
    ch = Image.open(os.path.join(out, "hero.png")).convert("RGBA")
    img.alpha_composite(ch, (0, OFF * RES))
    img.save(os.path.join(out, "hero_title.png"))


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "..")
    print("ok")
