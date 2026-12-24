#!/usr/bin/env python3
"""Sfondi cartoon/anime (vettoriali, sfumati) a livelli per i due capitoli.
Uso: python3 gen_backgrounds.py <cartella_progetto>"""
import math, os, random, sys
try:
    import cairocffi as cairo
except ImportError:  # su Windows: pip install pycairo
    import cairo
from art import Art, C, light_of


def ridge(w, base, comps, seed=0, step=4):
    """Profilo di montagna come somma di sinusoidi a frequenza intera (si ripete senza giunture)."""
    rng = random.Random(seed)
    phases = [rng.uniform(0, math.tau) for _ in comps]
    pts = []
    for x in range(0, w + step, step):
        y = base
        for (f, amp), ph in zip(comps, phases):
            y += amp * math.sin(math.tau * f * x / w + ph)
        pts.append((x, y))
    return pts


def fill_pts(a, pts, bottom, col_top, col_bot, y_top, y_bot):
    c = a.c
    c.save()
    c.move_to(pts[0][0], bottom)
    for p in pts:
        c.line_to(*p)
    c.line_to(pts[-1][0], bottom)
    c.close_path()
    g = cairo.LinearGradient(0, y_top, 0, y_bot)
    g.add_color_stop_rgba(0, *C(col_top))
    g.add_color_stop_rgba(1, *C(col_bot))
    c.set_source(g)
    c.fill()
    c.restore()


def cloud(a, cx, cy, w, top, mid, under, a_=1.0):
    r = w / 5.0
    blobs = [(cx - w * 0.30, cy + r * 0.2, r * 0.8), (cx - w * 0.1, cy - r * 0.25, r * 1.1), (cx + w * 0.12, cy - r * 0.05, r * 0.95), (cx + w * 0.32, cy + r * 0.25, r * 0.75)]
    for (x, y, rr) in blobs:
        a.glow(x, y, rr * 1.0, under, 0.0)
    c = a.c
    c.save()
    c.push_group()
    for (x, y, rr) in blobs:
        c.arc(x, y, rr, 0, math.tau); c.close_path()
    c.rectangle(cx - w * 0.4, cy + r * 0.2, w * 0.8, r * 0.7)
    c.set_source_rgba(*C(mid)); c.fill()
    # base piatta ombreggiata
    c.rectangle(cx - w * 0.45, cy + r * 0.55, w * 0.9, r * 1.2)
    c.set_operator(cairo.OPERATOR_DEST_OUT); c.fill()
    c.set_operator(cairo.OPERATOR_OVER)
    c.pop_group_to_source()
    c.paint_with_alpha(a_)
    c.restore()
    for (x, y, rr) in blobs:
        a.ell(x - rr * 0.1, y - rr * 0.22, rr * 0.7, rr * 0.55, col=top, lw=0, cel=False)


def fluffy_cloud(a, cx, cy, w, lit, mid, shade, wrapw=None):
    xs = [0] if not wrapw else [-wrapw, 0, wrapw]
    for dx in xs:
        r = w / 5.0
        blobs = [(cx - w * 0.32, cy + r * 0.35, r * 0.75), (cx - w * 0.12, cy - r * 0.1, r * 1.05), (cx + w * 0.12, cy - r * 0.2, r * 1.0), (cx + w * 0.33, cy + r * 0.3, r * 0.8)]
        for (x, y, rr) in blobs:
            a.ell(x + dx, y + r * 0.25, rr, col=shade, lw=0, cel=False)
        for (x, y, rr) in blobs:
            a.ell(x + dx, y, rr, col=mid, lw=0, cel=False)
        for (x, y, rr) in blobs:
            a.ell(x + dx - rr * 0.1, y - rr * 0.2, rr * 0.72, col=lit, lw=0, cel=False)
        a.rr(cx - w * 0.38 + dx, cy + r * 0.45, w * 0.78, r * 0.9, r * 0.4, mid, lw=0, cel=False)


def pine_sil(a, x, base, h, col, rim=None):
    w = h * 0.34
    tiers = 4
    for i in range(tiers):
        t0 = base - h + i * h * 0.22
        t1 = base - h * 0.18 + (i - tiers + 1) * h * 0.04
        half = w * (0.42 + 0.2 * i)
        a.p_poly([(x, t0), (x + half, t0 + h * 0.34), (x - half, t0 + h * 0.34)])
        a.c.set_source_rgba(*C(col)); a.c.fill()
    a.c.rectangle(x - h * 0.02, base - h * 0.12, h * 0.04, h * 0.12)
    a.c.set_source_rgba(*C(col)); a.c.fill()


def pagoda(a, cx, base, tiers, w, body, roof, win):
    h = 0
    th = w * 0.36
    for i in range(tiers):
        ww = w * (1.0 - 0.15 * i)
        y1 = base - i * th * 1.25
        a.rr(cx - ww * 0.36, y1 - th * 0.85, ww * 0.72, th * 0.85, 2, body, lw=0, cel=False)
        a.rr(cx - ww * 0.07, y1 - th * 0.7, ww * 0.14, th * 0.4, 2, win, lw=0, cel=False)
        a.poly([(cx - ww * 0.62, y1 - th * 0.78), (cx - ww * 0.3, y1 - th * 1.1), (cx + ww * 0.3, y1 - th * 1.1), (cx + ww * 0.62, y1 - th * 0.78), (cx + ww * 0.34, y1 - th * 0.86), (cx - ww * 0.34, y1 - th * 0.86)], roof, smooth=0, lw=0, cel=False)
        top = y1 - th * 1.1
    a.rr(cx - 1.5, top - w * 0.25, 3, w * 0.25, 1, roof, lw=0, cel=False)


def stars(a, rng, n, y0, y1, w):
    for _ in range(n):
        x, y = rng.uniform(0, w), rng.uniform(y0, y1)
        r = rng.choice([0.9, 1.2, 1.6, 2.2])
        a.glow(x, y, r * 3.2, "#cfe0ff", 0.35)
        a.ell(x, y, r, col="#ffffff", lw=0, cel=False)


# ---------------------------------------------------------------------
def chapter2(out):
    W, H, HZ = 1024, 1280, 1000
    os.makedirs(out, exist_ok=True)
    # cielo al tramonto
    a = Art(W, H, 1)
    a.vgrad([(0, "#3c2a78"), (0.35, "#9a4a9c"), (0.6, "#ee6f8a"), (0.82, "#ffa77a"), (1.0, "#ffdc9a")], 0, HZ + 4)
    a.rr(0, HZ, W, H - HZ, 0, "#ffdc9a", lw=0, cel=False)
    rng = random.Random(2)
    stars(a, rng, 30, 20, 380, W)
    a.glow(580, 880, 230, "#fff0b0", 0.9)
    a.glow(580, 880, 120, "#ffffff", 0.8)
    a.ell(580, 880, 62, col="#fff7d0", lw=0, cel=False)
    a.image().save(os.path.join(out, "sky.png"))

    # nuvole che scorrono (ripetibili)
    a = Art(W, H, 1)
    for (x, y, w) in [(110, 600, 260), (640, 690, 300), (930, 610, 240), (300, 790, 200), (860, 770, 220)]:
        fluffy_cloud(a, x, y, w, "#ffd2c2", "#f59fb0", "#b8639e", wrapw=W)
    a.image().save(os.path.join(out, "clouds.png"))

    # Fuji e creste lontane
    a = Art(W, H, 1)
    fx = 400
    fuji = [(0, HZ - 60)]
    for x in range(0, W + 8, 8):
        d = abs(x - fx)
        y = HZ - 60 - max(0.0, 345 - d * 0.78) * (1 if d < 450 else 0) - 6 * math.sin(x * 0.05)
        fuji.append((x, y))
    # base: rilievi lontani
    fill_pts(a, ridge(W, HZ - 110, [(2, 30), (3, 16), (5, 8)], 5), HZ + 5, "#b46aa8", "#e888a0", HZ - 200, HZ)
    fill_pts(a, fuji, HZ + 5, "#8f5fb4", "#d47fa6", HZ - 520, HZ)
    # calotta innevata
    c = a.c
    c.save()
    c.move_to(fuji[0][0], HZ + 5)
    for p in fuji:
        c.line_to(*p)
    c.line_to(W, HZ + 5); c.close_path(); c.clip()
    snow = [(0, 0)]
    pts = []
    for x in range(0, W + 8, 8):
        d = abs(x - fx)
        pts.append((x, HZ - 60 - max(0, 345 - d * 0.78) * (1 if d < 450 else 0)))
    ytop = min(p[1] for p in pts)
    path = [(fx - 170, ytop + 110)]
    for i in range(0, 11):
        t = i / 10.0
        path.append((fx - 170 + 340 * t, ytop + 120 + (30 if i % 2 else 6) + 16 * math.sin(i * 1.7)))
    c.move_to(fx - 400, ytop - 10)
    for p in path:
        c.line_to(*p)
    c.line_to(fx + 400, ytop - 10); c.close_path()
    g = cairo.LinearGradient(0, ytop, 0, ytop + 200)
    g.add_color_stop_rgba(0, 1, 0.97, 0.98, 1); g.add_color_stop_rgba(1, 1, 0.82, 0.88, 1)
    c.set_source(g); c.fill()
    c.restore()
    a.image().save(os.path.join(out, "mountains_far.png"))

    # colline e pagode
    a = Art(W, H, 1)
    fill_pts(a, ridge(W, HZ - 52, [(1, 16), (3, 12), (6, 5)], 9), HZ + 5, "#8a4f94", "#c0688e", HZ - 120, HZ)
    for (x, b, t, w) in [(150, HZ - 62, 4, 66), (640, HZ - 56, 5, 76), (940, HZ - 58, 3, 54)]:
        pagoda(a, x, b, t, w, "#6c3d7e", "#4a2a64", "#ffd27a")
    fill_pts(a, ridge(W, HZ - 26, [(2, 10), (4, 7), (7, 3)], 12), HZ + 5, "#6e3a7c", "#a85787", HZ - 70, HZ)
    a.image().save(os.path.join(out, "hills_pagoda.png"))

    # fila di pini
    a = Art(W, H, 1)
    rng = random.Random(4)
    x = -20
    while x < W + 40:
        h = rng.uniform(70, 150)
        pine_sil(a, x, HZ + 6, h, "#3f2a6a" if rng.random() < 0.5 else "#4a3174")
        x += rng.uniform(22, 44)
    a.rr(0, HZ, W, 10, 0, "#46306e", lw=0, cel=False)
    a.image().save(os.path.join(out, "treeline.png"))


# ---------------------------------------------------------------------
def chapter1(out):
    W, H, HZ, TERR = 720, 1280, 268, 1100   # TERR: bordo del camminamento del guardiano
    os.makedirs(out, exist_ok=True)
    rng = random.Random(1)
    a = Art(W, H, 1)
    a.vgrad([(0, "#0a0f2e"), (0.5, "#24307a"), (1.0, "#4f5db0")], 0, HZ + 4)
    a.rr(0, HZ, W, H - HZ, 0, "#4f5db0", lw=0, cel=False)
    stars(a, rng, 70, 8, 230, W)
    a.glow(600, 150, 120, "#fff2b8", 0.55)
    a.glow(600, 150, 70, "#fff7d8", 0.7)
    a.ell(600, 150, 44, col="#fff5cf", lw=0, cel=False)
    a.ell(588, 142, 8, col="#efe2b0", lw=0, cel=False)
    a.ell(612, 160, 5.5, col="#efe2b0", lw=0, cel=False)
    a.image().save(os.path.join(out, "sky.png"))

    a = Art(W, H, 1)
    for (x, y, w) in [(100, 92, 190), (420, 54, 150), (700, 40, 120)]:
        fluffy_cloud(a, x, y, w, "#8fa0e8", "#5a68b8", "#37418a", wrapw=W)
    a.image().save(os.path.join(out, "clouds.png"))

    a = Art(W, H, 1)
    fx = 250
    prof = []
    for x in range(0, W + 8, 8):
        d = abs(x - fx)
        prof.append((x, HZ - 6 - max(0.0, 190 - d * 0.55) + 3 * math.sin(x * 0.07)))
    fill_pts(a, ridge(W, HZ - 58, [(1, 14), (2, 12), (4, 5)], 7), HZ + 4, "#2a3680", "#3a4a9a", HZ - 120, HZ)
    fill_pts(a, prof, HZ + 4, "#33408f", "#4a5cae", HZ - 200, HZ)
    c = a.c
    c.save()
    c.move_to(0, HZ + 4)
    for p in prof:
        c.line_to(*p)
    c.line_to(W, HZ + 4); c.close_path(); c.clip()
    ytop = min(p[1] for p in prof)
    c.move_to(fx - 220, ytop - 4)
    for i in range(0, 11):
        t = i / 10.0
        c.line_to(fx - 130 + 260 * t, ytop + 60 + (22 if i % 2 else 6) + 10 * math.sin(i * 1.9))
    c.line_to(fx + 220, ytop - 4); c.close_path()
    g = cairo.LinearGradient(0, ytop, 0, ytop + 100)
    g.add_color_stop_rgba(0, 0.88, 0.93, 1, 1); g.add_color_stop_rgba(1, 0.6, 0.7, 0.95, 1)
    c.set_source(g); c.fill()
    c.restore()
    for (x, b, t, w) in [(410, HZ - 4, 4, 70), (520, HZ - 8, 5, 76)]:
        pagoda(a, x, b, t, w, "#18204f", "#101638", "#ffd27a")
    a.image().save(os.path.join(out, "mountains.png"))

    a = Art(W, H, 1)
    x = -10
    while x < W + 30:
        h = rng.uniform(60, 130)
        pine_sil(a, x, HZ + 8, h, "#101a3e" if rng.random() < 0.5 else "#16224c")
        x += rng.uniform(18, 36)
    a.image().save(os.path.join(out, "treeline.png"))

    # prato e terrazza di pietra merlata
    a = Art(W, H, 1)
    a.vgrad([(0, "#2a5a5a"), (0.12, "#245c40"), (1.0, "#184630")], HZ, TERR)
    for _ in range(420):
        gx, gy = rng.uniform(0, W), rng.uniform(HZ + 10, TERR - 4)
        s = 3 + (gy - HZ) / 90.0
        col = "#2f7a50" if rng.random() < 0.6 else "#1a4a32"
        a.c.save()
        a.c.move_to(gx - s * 0.5, gy); a.c.line_to(gx - s * 0.2, gy - s * 2.4); a.c.line_to(gx + s * 0.3, gy)
        a.c.close_path(); a.c.set_source_rgba(*C(col, 0.8)); a.c.fill(); a.c.restore()
    for _ in range(70):
        fx_, fy_ = rng.uniform(10, W - 10), rng.uniform(HZ + 30, TERR - 10)
        a.ell(fx_, fy_, 2.2, col=rng.choice(["#fff3a8", "#ffd0e0", "#ffffff"]), lw=0, cel=False)
    castle_wall(a, W, H, TERR)
    a.image().save(os.path.join(out, "ground.png"))

    # merli (bordo merlato da castello) in un livello a parte: in gioco stanno DAVANTI ai
    # muretti-nascondiglio (z 35 in main.gd) e dietro ai ninja che corrono all'attacco
    battlement(W, H, TERR).save(os.path.join(out, "battlement.png"))


# ---------------------------------------------------------------------
# Muro del guardiano: vecchio castello di pietra (pietre irregolari, muschio, edera,
# stendardi del clan) e merli con cappello sporgente, feritoie a croce, alcuni scheggiati.
INK2, MORTAR = "#1e2248", "#252a50"
STONES = ["#626ca0", "#6a74a8", "#5a6396", "#7079ac", "#656ea0"]
MOSS = ["#4f9a5a", "#3f8a4a", "#6ab868"]


def stone(a, rng, x, y, w, h, col, lw=2.0):
    """Pietra squadrata a mano: angoli smussati in modo irregolare, luce sul bordo alto."""
    j = lambda m: rng.uniform(0, m)
    pts = [(x + j(4), y + j(2)), (x + w * 0.5, y + j(1.5)), (x + w - j(4), y + j(2)),
           (x + w - j(2), y + h * 0.5), (x + w - j(4), y + h - j(2)), (x + w * 0.5, y + h - j(1.5)),
           (x + j(4), y + h - j(2)), (x + j(2), y + h * 0.5)]
    a.poly(pts, col, smooth=0.3, lw=lw, ink=INK2)
    a.line((x + 5, y + 3.5), (x + w * rng.uniform(0.4, 0.8), y + 3.5), light_of(C(col), 0.25), 2.0)


def moss(a, rng, x, y, w):
    for _ in range(int(w / 7)):
        a.ell(x + rng.uniform(0, w), y + rng.uniform(-1, 2), rng.uniform(3, 6), rng.uniform(2, 3.5),
              col=rng.choice(MOSS), lw=0, cel=False)


def ivy(a, rng, x, y, length):
    """Edera che pende: fusto ondulato con foglie a goccia."""
    pts = [(x + 4 * math.sin(t * 0.9) + rng.uniform(-1, 1), y + t * 12) for t in range(int(length / 12) + 1)]
    for p0, p1 in zip(pts, pts[1:]):
        a.line(p0, p1, "#2c5a36", 2.0)
    for i, (px, py) in enumerate(pts[1:]):
        for side in (-1, 1):
            if rng.random() < 0.75:
                a.ell(px + side * rng.uniform(4, 7), py + rng.uniform(-3, 3), rng.uniform(4, 5.5), rng.uniform(3, 4),
                      col=rng.choice(MOSS), lw=1.2, ink="#1a3a24", cel=False)


def banner(a, cx, top, w=56, h=112):
    """Stendardo rosso del clan con mon dorato, coda a rondine."""
    a.rr(cx - w / 2 - 8, top - 4, w + 16, 7, 3, "#7a4e2c", lw=2.0, ink=INK2)          # asta
    pts = [(cx - w / 2, top), (cx + w / 2, top), (cx + w / 2, top + h), (cx, top + h - 18), (cx - w / 2, top + h)]
    a.poly(pts, "#b8323c", smooth=0.0, lw=2.5, ink=INK2)
    a.poly([(cx + w / 2 - 10, top + 3), (cx + w / 2, top + 3), (cx + w / 2, top + h - 2), (cx + w / 2 - 10, top + h - 6)],
           "#8c2230", smooth=0.0, lw=0, cel=False)                                     # piega in ombra
    a.line((cx - w / 2 + 4, top + 10), (cx + w / 2 - 4, top + 10), "#e8c060", 2.0)
    my = top + 46
    a.ell(cx, my, 17, col="#e8c060", lw=2.0, ink=INK2, cel=False)
    a.ell(cx, my, 13, col="#b8323c", lw=0, cel=False)
    for k in range(4):                                                                  # mon: shuriken a 4 punte
        ang = k * math.pi / 2 + math.pi / 4
        tip = (cx + math.cos(ang) * 11, my + math.sin(ang) * 11)
        l = (cx + math.cos(ang + 1.2) * 3.5, my + math.sin(ang + 1.2) * 3.5)
        r = (cx + math.cos(ang - 1.2) * 3.5, my + math.sin(ang - 1.2) * 3.5)
        a.poly([l, tip, r], "#e8c060", smooth=0.0, lw=0, cel=False)
    a.ell(cx, my, 2.5, col="#b8323c", lw=0, cel=False)


def castle_wall(a, W, H, TERR):
    rng = random.Random(77)
    a.rr(0, TERR, W, H - TERR, 0, MORTAR, lw=0, cel=False)          # fughe scure tra le pietre
    # corsi di pietre irregolari
    y = TERR + 16
    while y < H:
        rh = rng.uniform(28, 38)
        x = -rng.uniform(0, 40)
        while x < W:
            sw = rng.uniform(44, 86)
            col = rng.choice(STONES)
            stone(a, rng, x + 2, y + 2, sw - 4, rh - 4, col)
            if rng.random() < 0.08:                                   # pietra crepata
                cx = x + sw * rng.uniform(0.3, 0.7)
                a.curve([(cx, y + 4), (cx + 4, y + rh * 0.4), (cx - 2, y + rh * 0.7), (cx + 3, y + rh - 4)], INK2, 1.6)
            if rng.random() < 0.18:
                moss(a, rng, x + 6, y + 4, sw * 0.5)
            x += sw
        y += rh
    # ombra sotto al bordo del camminamento
    a.vgrad([(0, "#0a0e2a"), (1, "#0a0e2a")], TERR + 12, TERR + 22)
    # bordo del camminamento: lastre di pietra sporgenti
    x = 0
    while x < W:
        sw = rng.uniform(70, 110)
        stone(a, rng, x, TERR - 6, sw - 1, 18, "#a4aed8", lw=2.2)
        x += sw
    # edera che pende dal bordo
    for ix in (40, 255, 455, 690):
        ivy(a, rng, ix + rng.uniform(-10, 10), TERR + 10, rng.uniform(50, 95))
        moss(a, rng, ix - 18, TERR - 5, 40)
    # stendardi del clan
    for bx in (150, 515):
        banner(a, bx, TERR + 16)


def battlement(W, H, TERR):
    a = Art(W, H, 1)
    MW, MG, MH = 64, 28, 50          # larghezza merlo, larghezza feritoia, altezza
    n = 8
    x0 = (W - (n * MW + (n - 1) * MG)) / 2
    broken = {2: [(0, 0.55), (0.3, 0.35), (0.55, 0.6), (0.8, 0.2), (1, 0.4)],     # profilo spezzato (x, quota)
              6: [(0, 0.3), (0.35, 0.7), (0.6, 0.45), (1, 0.75)]}
    for i in range(n):
        rng = random.Random(40 + i)
        mx = x0 + i * (MW + MG)
        base = TERR + 2
        top = base - MH
        if i in broken:
            # merlo crollato: profilo frastagliato, pietre a vista, niente cappello
            prof = broken[i]
            pts = [(mx + fx * MW, top + (1 - fy) * MH * 0.9 + 6) for fx, fy in prof]
            pts = [(mx, base)] + pts + [(mx + MW, base)]
            a.poly(pts, "#9aa4d2", smooth=0.15, lw=2.8, ink=INK2)
            a.line((mx + 3, base - 18), (mx + MW - 3, base - 18), "#3a4170", 2.2)
            a.line((mx + MW * 0.5, base - 18), (mx + MW * 0.5, base - 2), "#3a4170", 2.2)
            for k in range(2):                                         # sassi caduti sul bordo
                rx = mx + rng.uniform(4, MW - 14)
                stone(a, rng, rx, base - 10, rng.uniform(12, 18), rng.uniform(8, 11), "#8e98c8", lw=2.0)
            continue
        h = MH
        body_top = top + 10
        a.rr(mx + 3, body_top, MW - 6, base - body_top, 2, "#a4aed8", lw=2.8, ink=INK2)
        a.rr(mx + MW - 15, body_top + 3, 11, base - body_top - 5, 0, "#7d87b8", lw=0, cel=False)   # fianco in ombra
        # due corsi di pietre
        ym = body_top + (base - body_top) * 0.5
        a.line((mx + 4, ym), (mx + MW - 4, ym), "#3a4170", 2.2)
        a.line((mx + MW * 0.62, body_top + 2), (mx + MW * 0.62, ym), "#3a4170", 2.2)
        a.line((mx + MW * 0.3, ym), (mx + MW * 0.3, base - 2), "#3a4170", 2.2)
        # feritoia a croce sui merli alterni
        if i in (0, 3, 5, 7):
            cx = mx + MW * 0.42
            a.rr(cx - 2.5, body_top + 6, 5, 26, 2, "#10132e", lw=0, cel=False)
            a.rr(cx - 8, body_top + 14, 16, 5, 2, "#10132e", lw=0, cel=False)
        # cappello di pietra sporgente
        a.rr(mx - 3, top, MW + 6, 12, 3, "#c4ccec", lw=2.8, ink=INK2)
        a.line((mx + 2, top + 4), (mx + MW * 0.6, top + 4), "#e4e8fa", 2.0)
        # scheggiature e muschio
        cx = mx + rng.uniform(10, MW - 10)
        a.poly([(cx - 6, top - 1), (cx + 6, top - 1), (cx + 1, top + 6)], "#8e98c8", smooth=0.2, lw=0, cel=False)
        if rng.random() < 0.6:
            moss(a, rng, mx + rng.uniform(0, MW * 0.4), top - 1, MW * 0.45)
    # edera su un paio di merli
    rng = random.Random(9)
    for i in (0, 5):
        ivy(a, rng, x0 + i * (MW + MG) + MW * 0.75, TERR - MH + 4, 46)
    return a.image()


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else ".."
    chapter1(os.path.join(root, "assets", "capitolo1_castello"))
    chapter2(os.path.join(root, "assets", "capitolo2_bosco"))
    print("ok")
