#!/usr/bin/env python3
"""Genera gli sprite cartoon/anime animati di Ninja Guard (vettoriale, antialiasing).
Uso: python3 gen_sprites.py <cartella_progetto>  ->  <cartella>/assets/<capitolo>/*.png (vedi CARTELLA)
Ogni file e' una striscia orizzontale di fotogrammi; le misure logiche sono in scripts/sprites.gd.
Ogni fotogramma e' (w + 2*PAD) x (h + 2*PAD) unita' logiche, R pixel per unita' (vedi sotto)."""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageFilter
from art import Art as _Art, C, INK, cairo, shade_of, light_of

# Risoluzione degli sprite: pixel per unita' logica. In gioco si disegnano con scala ~3-3.8
# su un viewport 720x1280 che il telefono ingrandisce ancora (x1.5 su 1080p): 6 resta nitido.
# Deve coincidere con Sprites.RES in scripts/sprites.gd.
R = 6
# Margine trasparente (unita' logiche) su ogni lato di ogni fotogramma: evita che code, aloni
# e contorni vengano tagliati e separa i fotogrammi per le mipmap.
# Deve coincidere con Sprites.PAD in scripts/sprites.gd.
PAD = 6


def Art(w, h):
    return _Art(w, h, res=R, pad=PAD)

SKIN = "#ffd9b8"
SKIN_SH = (0.93, 0.70, 0.62, 1)


def hair_shine(a, pts, col="#6b7fd0", w=0.9):
    a.curve(pts, col, w)


# ======================================================================
# SAMURAI / GUARDIANO visti da dietro (60x76)
# ======================================================================
def back_figure(phase=0.0, mode="run", k=0, style="samurai"):
    a = Art(60, 76)
    cx = 30
    run = mode == "run"
    sam = style == "samurai"
    bob = abs(math.sin(math.tau * phase)) * 2.2 if run else (math.sin(math.tau * phase) * 0.9 if mode == "idle" else 0)
    sy = 31 - bob
    if mode == "jump":
        sy = [34.5, 28.5, 30.5][k]          # stacco accucciato, apice raccolto, discesa
    if mode == "hurt":
        sy = 32.5
    hip = sy + 17
    coat = "#3b63d4" if sam else "#30304f"
    pants = "#27346e" if sam else "#22223a"
    accent = "#f2c94c" if sam else "#e0343f"
    c = a.c
    c.save()
    if mode == "hurt":   # contraccolpo: tutta la figura si piega di lato
        ang = [-10, -5][k]
        c.translate(cx, 70); c.rotate(math.radians(ang)); c.translate(-cx, -70)

    for side, off in ((-1, 0.0), (1, 0.5)):
        ph = (phase + off) % 1.0
        lift = max(0.0, math.sin(math.tau * ph)) if run else 0.0
        fy = 68.5 - 11 * lift
        fx = cx + side * (5 + lift * 1.8)
        if mode == "jump":
            fy = 68.5 - [0, 15, 4][k] - (0 if side < 0 or k != 1 else -3)
            fx = cx + side * [6.5, 4.0, 8.5][k]
        if mode == "hurt":
            fy = 68.5 - (6 if side > 0 and k == 0 else 0)
            fx = cx + side * 6.5
        a.cap((cx + side * 3.8, hip), (fx, fy - 4), 7.4, pants, lw=0.9)
        a.rr(fx - 4.4, fy - 3.4, 8.8, 4.6, 2.2, "#8a5a36" if sam else "#2a2a3e")
        if lift > 0.35:
            a.rr(fx - 3.6, fy - 1.0, 7.2, 2.2, 1.0, "#c89460" if sam else "#454560", lw=0.6, cel=False)

    if sam:
        a.cap((cx - 9, sy + 12), (cx - 21, sy + 24), 3.6, "#2a2535", lw=0.8)
        a.ell(cx - 9.3, sy + 12.3, 2.2, col="#f2c94c", lw=0.7)
        a.cap((cx - 8, sy + 11), (cx - 5, sy + 8), 3.0, "#c93a45", lw=0.7)
    else:
        a.cap((cx - 10, sy + 1), (cx + 10, sy + 20), 3.6, "#2a2535", lw=0.8)
        a.cap((cx + 9, sy - 1), (cx + 12, sy - 5), 3.2, "#e9e2c8", lw=0.7)
        a.rr(cx + 8, sy - 0.5, 5, 1.8, 0.8, accent, lw=0.6, cel=False)

    sway = math.sin(math.tau * phase) * 1.8 if run else (2.5 if mode == "jump" and k == 1 else 0)
    a.poly([(cx - 10, sy + 12), (cx + 10, sy + 12), (cx + 11.5 + sway * 0.6, sy + 22), (cx - 11 + sway * 0.6, sy + 22)], pants, smooth=0.15)
    a.poly([(cx - 11.5, sy - 0.5), (cx + 11.5, sy - 0.5), (cx + 10, sy + 17), (cx - 10, sy + 17)], coat, smooth=0.5)
    a.line((cx - 8, sy + 2), (cx - 7, sy + 14), light_of(C(coat), 0.4), 0.9)
    a.rr(cx - 10.5, sy + 11, 21, 4.4, 1.6, accent, lw=0.8)
    a.poly([(cx + 1, sy + 13), (cx + 6, sy + 12), (cx + 9 + sway * 0.4, sy + 21), (cx + 3, sy + 19)], accent, smooth=0.5, lw=0.8)
    a.poly([(cx - 1, sy + 14), (cx - 6, sy + 13), (cx - 8 + sway * 0.4, sy + 21), (cx - 2, sy + 19)], shade_of(C(accent), 0.85), smooth=0.5, lw=0.8)

    throw_hand = None
    for side in (-1, 1):
        sh = (cx + side * 10.5, sy + 2.5)
        sw = math.sin(math.tau * (phase + (0.0 if side < 0 else 0.5))) * 4.5 if run else 0
        hand = (cx + side * 14.5, sy + 16 + sw)
        if mode == "jump":
            hand = [(cx + side * 13, sy + 19), (cx + side * 19, sy - 4), (cx + side * 21, sy + 5)][k]
        if mode == "hurt":
            hand = [(cx + side * 19, sy - 7), (cx + side * 17, sy + 3)][k]
        if mode == "throw" and side > 0:
            throw_hand = [(cx + 18, sy + 9), (cx + 15, sy - 15), (cx + 6, sy - 25), (cx - 4, sy + 6)][k % 4]
            continue   # il braccio che lancia si disegna DOPO la testa, in primo piano
        if mode == "slash" and side > 0:
            hand = (cx + 15, sy - 7)
        a.cap(sh, hand, 6.4, coat, lw=0.9)
        a.ell(hand[0], hand[1], 2.6, col=SKIN, lw=0.8)

    a.rr(cx - 2.6, sy - 5.5, 5.2, 6, 2, SKIN, lw=0.8)
    flow = math.sin(math.tau * phase - 0.6) * 2.5 if run else math.sin(math.tau * phase) * 1.0
    if sam:
        hair = "#1d1b2e"
        a.poly([(cx - 2, sy - 12), (cx + 3, sy - 13), (cx + 7 + flow, sy - 3), (cx + 9 + flow * 1.6, sy + 8), (cx + 4 + flow, sy + 5), (cx + 1, sy - 4)], hair, smooth=0.7, lw=0.8)
        a.cap((cx - 1, sy - 12), (cx + 2, sy - 9), 4.5, "#e0343f", lw=0.7, cel=False)
        a.ell(cx, sy - 9, 7.6, 7.0, col=hair, lw=0.9)
        hair_shine(a, [(cx - 5, sy - 11), (cx - 3, sy - 14), (cx + 1, sy - 14.5), (cx + 4, sy - 13)])
        c.save()
        if mode == "hurt" and k == 0:   # cappello sbalzato di traverso
            c.translate(cx, sy - 8); c.rotate(math.radians(14)); c.translate(-cx - 1.5, -(sy - 8) + 2.5)
        a.poly([(cx - 19, sy - 7), (cx - 8, sy - 17), (cx, sy - 22), (cx + 8, sy - 17), (cx + 19, sy - 7), (cx + 11, sy - 4.2), (cx, sy - 3.5), (cx - 11, sy - 4.2)], "#f0c65a", smooth=0.35, lw=1.0)
        for off in (-12, -6, 0, 6, 12):
            a.line((cx + off * 0.5, sy - 20 + abs(off) * 0.18), (cx + off * 1.4, sy - 6 + abs(off) * 0.05), "#b98a2c", 0.6)
        a.curve([(cx - 15, sy - 6.5), (cx - 5, sy - 4.6), (cx + 5, sy - 4.6), (cx + 15, sy - 6.5)], "#9b7220", 0.8)
        c.restore()
        a.cap((cx - 6, sy - 4), (cx - 5, sy + 1.5), 1.2, "#e0343f", lw=0, cel=False)
        a.cap((cx + 6, sy - 4), (cx + 5, sy + 1.5), 1.2, "#e0343f", lw=0, cel=False)
    else:
        hair = "#16162a"
        fl = math.sin(math.tau * phase) * 2.0
        a.poly([(cx - 6, sy - 1), (cx + 8, sy - 2), (cx + 17 + fl, sy + 3), (cx + 26 + fl * 1.6, sy + 9 + fl), (cx + 14 + fl, sy + 8), (cx + 4, sy + 5), (cx - 7, sy + 4)], accent, smooth=0.5, lw=0.9)
        a.poly([(cx - 6, sy - 4), (cx + 6, sy - 4), (cx + 8, sy + 1), (cx - 8, sy + 1)], accent, smooth=0.4, lw=0.8)
        a.ell(cx, sy - 9, 8.6, 8.2, col=hair, lw=0.9)
        a.poly([(cx - 8, sy - 12), (cx - 9, sy - 19), (cx - 4, sy - 15), (cx - 3, sy - 22), (cx + 1, sy - 16), (cx + 4, sy - 22), (cx + 6, sy - 15), (cx + 11, sy - 19), (cx + 9, sy - 11)], hair, smooth=0, lw=0.8)
        hair_shine(a, [(cx - 5, sy - 13), (cx - 2, sy - 16), (cx + 2, sy - 16.5), (cx + 5, sy - 14)])
        a.rr(cx - 8.8, sy - 11.2, 17.6, 3.8, 1.2, accent, lw=0.8)
        for i, dy in enumerate((0, 2.6)):
            w1 = math.sin(math.tau * phase + i) * 2.2
            a.poly([(cx + 7, sy - 10 + dy), (cx + 14, sy - 9.5 + dy + w1), (cx + 22, sy - 6 + dy * 2 + w1 * 1.5), (cx + 14, sy - 6.5 + dy + w1 * 0.6)], accent if i == 0 else shade_of(C(accent), 0.85), smooth=0.5, lw=0.7)

    if throw_hand is not None:
        sh = (cx + 10.5, sy + 2.5)
        a.cap(sh, throw_hand, 6.8, light_of(C(coat), 0.12), lw=0.95)
        a.ell(throw_hand[0], throw_hand[1], 2.8, col=SKIN, lw=0.8)
        if k == 2:  # rilascio: scia accanto al braccio e shuriken appena partito
            for i, o in enumerate((0, 2.2, 4.4)):
                a.line((throw_hand[0] + 6 + o, throw_hand[1] + 14 - i * 2), (throw_hand[0] + 4 + o * 0.6, throw_hand[1] + 1), (1, 1, 1, 0.85 - i * 0.2), 1.2)
            sx0, sy0 = throw_hand[0] + 2, throw_hand[1] - 6
            pts = []
            for i in range(8):
                r = 3.6 if i % 2 == 0 else 1.1
                an = math.radians(5) + i * math.pi / 4
                pts.append((sx0 + math.cos(an) * r, sy0 + math.sin(an) * r))
            a.poly(pts, "#e6eeff", smooth=0, lw=0.7)
        if k < 2:   # shuriken in mano durante la carica
            sx, sy2 = throw_hand[0] + 2.2, throw_hand[1] - 2.2
            pts = []
            for i in range(8):
                r = 3.6 if i % 2 == 0 else 1.1
                an = math.radians(20) + i * math.pi / 4
                pts.append((sx + math.cos(an) * r, sy2 + math.sin(an) * r))
            a.poly(pts, "#cfd8ec", smooth=0, lw=0.7)
    if mode == "hurt" and k == 0:   # stella d'impatto
        ix, iy = cx + 13, sy - 14
        for i in range(8):
            an = i * math.pi / 4
            r0, r1 = 2.0, (7.0 if i % 2 == 0 else 4.5)
            a.line((ix + math.cos(an) * r0, iy + math.sin(an) * r0), (ix + math.cos(an) * r1, iy + math.sin(an) * r1), "#fff3b0", 1.3)
        a.ell(ix, iy, 1.8, col="#ffffff", lw=0, cel=False)
    # arco del taglio
    if mode == "slash":
        ang = [40, 85, 130, 170][k % 4]
        hx, hy = cx + 15, sy - 7
        tip = (cx + math.cos(math.radians(ang)) * 25, sy + 1 - math.sin(math.radians(ang)) * 25)
        a.line((hx, hy), tip, "#10101c", 3.4)
        a.line((hx, hy), tip, "#f4fbff", 2.2)
        a.cap((hx - 1, hy + 1), (hx + (tip[0] - hx) * 0.2, hy + (tip[1] - hy) * 0.2), 3.2, "#c93a45", lw=0.7)
        a0, a1 = ang - 85, ang
        c.save()
        pts_o, pts_i = [], []
        for i in range(25):
            t = i / 24.0
            an = math.radians(a0 + (a1 - a0) * t)
            wid = 7.5 * math.sin(math.pi * t) ** 0.8
            pts_o.append((cx + math.cos(an) * 30, sy + 1 - math.sin(an) * 30))
            pts_i.append((cx + math.cos(an) * (30 - wid), sy + 1 - math.sin(an) * (30 - wid)))
        c.move_to(*pts_o[0])
        for p in pts_o[1:]:
            c.line_to(*p)
        for p in pts_i[::-1]:
            c.line_to(*p)
        c.close_path()
        gr = cairo.LinearGradient(pts_o[0][0], pts_o[0][1], pts_o[-1][0], pts_o[-1][1])
        gr.add_color_stop_rgba(0, 0.7, 0.9, 1, 0.0)
        gr.add_color_stop_rgba(0.6, 0.9, 0.97, 1, 0.85)
        gr.add_color_stop_rgba(1, 1, 1, 1, 1.0)
        c.set_source(gr)
        c.fill()
        c.restore()
    c.restore()
    return a.image()


# ======================================================================
# NINJA visto di fronte (36x46)
# ======================================================================
# Palette dei ninja. `rim` = luce di contorno (da in alto a sinistra) che stacca la tuta scura
# dagli sfondi scuri; `fast` = sagoma del ninja veloce (accucciato, sciarpa a V, due kunai).
NINJA = dict(suit="#41457c", suit2="#5d62a6", accent="#e0343f", eye="#ffcf3a", wrap="#efe6cc", steel="#dfe9f7", rim="#aeb8ff")
FAST = dict(suit="#5a3388", suit2="#7c4bb6", accent="#ff8a2a", eye="#7dffb0", wrap="#ffe0a8", steel="#fff0c8", rim="#e2b6ff", fast=True)


def rim_arc(a, cx, cy, rx, ry, a0, a1, col, w):
    c = a.c
    c.save(); c.translate(cx, cy); c.scale(rx, ry); c.new_path(); c.arc(0, 0, 1, math.radians(a0), math.radians(a1)); c.restore()
    c.save(); c.set_source_rgba(*C(col)); c.set_line_width(w); c.stroke(); c.restore()


def ninja_front(phase=0.0, mode="run", P=NINJA, blink=False):
    a = Art(36, 46)
    cx = 18
    run = mode == "run"
    fast = P.get("fast", False)
    bob = abs(math.sin(math.tau * phase)) * 2.0 if run else math.sin(math.tau * phase) * 0.8
    sy = 19 - bob + (3.0 if fast else 0.0)      # il veloce corre accucciato: sagoma piu' bassa e larga
    hy = sy - 6.5
    wag = math.sin(math.tau * phase + 1.0) * 2.6

    if not fast:
        a.cap((cx + 5, sy + 2), (cx + 12, sy - 9), 3.0, "#26233a", lw=0.7)
        a.cap((cx + 11, sy - 8), (cx + 13, sy - 11), 3.2, P["wrap"], lw=0.7)
    else:
        # sciarpa lunghissima che si apre a V dietro la testa (sagoma inconfondibile)
        for sgn in (-1, 1):
            w1 = math.sin(math.tau * phase + (0 if sgn > 0 else 1.7)) * 2.4
            a.poly([(cx + sgn * 4, hy + 4), (cx + sgn * 13, hy - 1 + w1), (cx + sgn * 22, hy - 7 + w1 * 1.2),
                    (cx + sgn * 19, hy + 0 + w1), (cx + sgn * 10, hy + 6)], P["accent"], smooth=0.5, lw=0.8)

    for side, off in ((-1, 0.0), (1, 0.5)):
        ph = (phase + off) % 1.0
        lift = max(0.0, math.sin(math.tau * ph)) if run else 0.0
        fx = cx + side * (4.2 + lift * 1.5 + (2.2 if fast else 0))
        fy = 43 - 8.5 * lift
        a.cap((cx + side * 3.2, sy + 14), (fx, fy - 3), 6.4, P["suit"], lw=0.9)
        a.rr(fx - 3.8, fy - 3.4, 7.6, 4.4, 2.0, "#26233a", lw=0.8)
        a.rr(fx - 3.4, fy - 4.2, 6.8, 1.8, 0.8, P["wrap"], lw=0.5, cel=False)

    a.poly([(cx - 9.5, sy), (cx + 9.5, sy), (cx + 8, sy + 16), (cx - 8, sy + 16)], P["suit"], smooth=0.55)
    a.line((cx - 3, sy + 0.5), (cx + 4, sy + 9), P["suit2"], 1.0)
    a.line((cx + 3, sy + 0.5), (cx - 4, sy + 9), P["suit2"], 1.0)
    a.rr(cx - 8.6, sy + 10.5, 17.2, 3.8, 1.4, P["accent"], lw=0.8)
    if not fast:
        a.poly([(cx + 4, sy + 12), (cx + 9, sy + 14), (cx + 8, sy + 20 + (math.sin(math.tau * phase) * 1.2 if run else 0)), (cx + 4, sy + 17)], P["accent"], smooth=0.5, lw=0.7)

    for side in (-1, 1):
        sw = math.sin(math.tau * (phase + (0.0 if side < 0 else 0.5))) * 4.5 if run else 0
        sh = (cx + side * 9.8, sy + 2.2)
        hand = (cx + side * 13.5, sy + 15 + sw)
        if fast:
            hand = (cx + side * 15.5, sy + 11 + sw * 0.5)
        if mode == "idle":
            hand = (cx + 12.5, sy + 14) if side > 0 else (cx - 13, sy + 4 + math.sin(math.tau * phase) * 1.0)
        a.cap(sh, hand, 5.6, P["suit"], lw=0.9)
        if P.get("rim") and side < 0:   # luce di contorno sul braccio sinistro
            a.line((sh[0] - 1.6, sh[1] - 1.0), (hand[0] - 1.8, hand[1] - 1.6), P["rim"], 0.9)
        a.ell(hand[0], hand[1], 2.5, col=SKIN, lw=0.8)
        if fast or (side > 0 and mode == "run") or (side < 0 and mode == "idle"):
            tx = hand[0] + (1 if side > 0 else -1)
            a.poly([(tx - 1.2, hand[1] - 1), (tx + 1.2, hand[1] - 1), (tx + 0.3, hand[1] - 10)], P["steel"], smooth=0, lw=0.7)
    if P.get("rim"):  # luce di contorno su spalle (luce da in alto a sinistra)
        a.line((cx - 8.4, sy + 1.3), (cx - 3.2, sy + 1.0), P["rim"], 1.0)

    a.ell(cx, hy, 10.6, 10.2, col="#1d1b33", lw=0.95)
    if P.get("rim"):
        rim_arc(a, cx, hy, 9.4, 9.0, 180, 285, P["rim"], 1.2)
    a.ell(cx, hy + 1.2, 8.3, 4.6, col=SKIN, lw=0.8, cel=False)
    a.ell(cx, hy + 2.4, 8.0, 2.6, col=SKIN_SH, lw=0, cel=False)
    for sgn in (-1, 1):
        ex = cx + sgn * 3.6
        if blink:
            a.line((ex - 2.2, hy + 1.4), (ex + 2.2, hy + 1.4), INK, 0.9)
        else:
            a.ell(ex, hy + 1.0, 2.1, 2.3, col="#ffffff", lw=0.6, cel=False)
            a.ell(ex + sgn * (-0.2), hy + 1.2, 1.4, 1.7, col=P["eye"], lw=0, cel=False)
            a.ell(ex, hy + 1.2, 0.8, 1.2, col="#15101f", lw=0, cel=False)
            a.ell(ex - 0.7, hy + 0.5, 0.55, col="#ffffff", lw=0, cel=False)
        # sopracciglia: il veloce ha lo sguardo piu' aggressivo
        tilt = 1.4 if fast else 0.0
        a.line((ex - sgn * 2.6, hy - 1.6 - tilt * 0.3), (ex + sgn * 2.4, hy - 0.2 + tilt * 0.6), INK, 0.9)
    a.poly([(cx - 10.4, hy - 5.2), (cx + 10.4, hy - 5.2), (cx + 10.2, hy - 2.2), (cx - 10.2, hy - 2.2)], P["accent"], smooth=0.3, lw=0.8)
    a.rr(cx - 3, hy - 5.2, 6, 3.0, 1, "#e8e8f4", lw=0.5, cel=False)
    if not fast:
        a.poly([(cx + 8.5, hy - 4.8), (cx + 14, hy - 4 + wag), (cx + 21, hy - 1 + wag * 1.5), (cx + 14.5, hy - 1.6 + wag)], P["accent"], smooth=0.5, lw=0.7)
        a.poly([(cx + 8.5, hy - 3.8), (cx + 13, hy + wag * 0.4), (cx + 18, hy + 3.5 + wag), (cx + 12, hy + 1.8 + wag)], shade_of(C(P["accent"]), 0.8), smooth=0.5, lw=0.7)
    a.curve([(cx - 7, hy - 6.5), (cx - 4, hy - 9), (cx, hy - 9.5), (cx + 3, hy - 8.8)], "#7d86d8", 0.7)
    return a.image()


def sticker(img, width=1.1, col=(246, 240, 255), alpha=0.92):
    """Contorno esterno chiaro (effetto adesivo) per staccare il nemico da sfondi scuri."""
    al = img.getchannel("A")
    size = 2 * int(round(width * R)) + 1
    grown = al.point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.MaxFilter(size)).filter(ImageFilter.GaussianBlur(1.2))
    layer = Image.new("RGBA", img.size, col + (0,))
    layer.putalpha(grown.point(lambda v: int(v * alpha)))
    layer.alpha_composite(img)
    return layer


def death_frames(src, n=4):
    w, h = src.size
    m = 10 * R
    out = []
    arr = np.array(src)
    ys, xs = np.mgrid[0:h, 0:w]
    side_a = (xs * h - ys * w) > 0
    for i in range(n):
        canvas = Image.new("RGBA", (w + 2 * m, h + 2 * m), (0, 0, 0, 0))
        if i == 0:
            b = arr.copy()
            mask = b[..., 3] > 0
            b[mask, :3] = 255
            canvas.paste(Image.fromarray(b, "RGBA"), (m, m))
            # lampo di taglio diagonale
            from PIL import ImageDraw
            d = ImageDraw.Draw(canvas)
            d.line([(m, m), (m + w, m + h)], fill=(255, 255, 255, 255), width=3 * R)
            d.line([(m - 6 * R, m - 4 * R), (m + w + 6 * R, m + h + 4 * R)], fill=(190, 230, 255, 200), width=R)
        else:
            for half, sign in ((side_a, 1), (~side_a, -1)):
                b = arr.copy()
                b[~half, 3] = 0
                piece = Image.fromarray(b, "RGBA")
                dx = sign * (2 + 3 * i) * R
                dy = (-sign * (1 + 2 * i) + i * 2) * R
                piece = piece.rotate(sign * 7 * i, resample=Image.BICUBIC)
                if i == n - 1:
                    pa = np.array(piece)
                    pa[..., 3] = (pa[..., 3] * 0.4).astype(np.uint8)
                    piece = Image.fromarray(pa, "RGBA")
                canvas.alpha_composite(piece, (m + dx, m + dy))
        out.append(canvas)
    return out


# ======================================================================
# CIVILE (30x42), cammina verso destra
# ======================================================================
def civilian_side(phase=0.0):
    a = Art(30, 42)
    cx = 14
    bob = abs(math.sin(math.tau * phase)) * 1.5
    sy = 15 - bob
    kim, obi, straw = "#f1e3c0", "#4a78d8", "#f0cd6e"
    for side in (-1, 1):
        sw = math.sin(math.tau * phase + (0 if side < 0 else math.pi))
        foot = (cx + sw * 6, 39 - max(0, -sw) * 3)
        a.cap((cx + 0.5, sy + 15), (foot[0], foot[1] - 2), 5, "#9a8660", lw=0.8)
        a.rr(foot[0] - 2.4, foot[1] - 1.8, 7, 3.6, 1.6, "#7a4f2c", lw=0.7)
    a.ell(cx - 8.5, sy + 5, 5.4, col="#6cc16c", lw=0.8)
    a.line((cx - 5, sy + 2), (cx - 2, sy + 1), "#8a5a2a", 0.9)
    hem = math.sin(math.tau * phase) * 1.0
    a.poly([(cx - 6.5, sy), (cx + 5.5, sy), (cx + 7.5 + hem, sy + 21), (cx - 7.5 + hem, sy + 21)], kim, smooth=0.5)
    a.rr(cx - 6.6, sy + 9, 13, 3.4, 1.2, obi, lw=0.7)
    swv = math.sin(math.tau * phase + math.pi) * 3
    a.cap((cx, sy + 2), (cx + 2 + swv, sy + 12), 4.2, "#d9c9a0", lw=0.8)
    a.ell(cx + 2 + swv, sy + 12.3, 1.9, col=SKIN, lw=0.7, cel=False)
    a.ell(cx + 1.2, sy - 4.6, 5.2, col=SKIN, lw=0.85)
    a.ell(cx + 3.4, sy - 4.6, 1.15, 1.45, col="#1d1b2e", lw=0, cel=False)
    a.ell(cx + 3.0, sy - 5.1, 0.45, col="#fff", lw=0, cel=False)
    a.ell(cx + 4.6, sy - 2.4, 1.0, 0.55, col="#f08a8a", lw=0, cel=False)
    a.poly([(cx - 11, sy - 5.5), (cx - 4, sy - 13), (cx + 1.5, sy - 17), (cx + 7, sy - 13), (cx + 13, sy - 5.5), (cx + 1, sy - 3.8)], straw, smooth=0.4, lw=0.95)
    a.line((cx - 5, sy - 6), (cx - 1, sy - 15), "#bd8f34", 0.6)
    a.line((cx + 6, sy - 6), (cx + 3, sy - 14), "#bd8f34", 0.6)
    return a.image()


# ======================================================================
# OSTACOLI E SCENARIO
# ======================================================================
def brickwall(a, x, y, w, h, rows, top_h=5, col="#aab0c8"):
    a.rr(x, y + top_h - 1, w, h - top_h + 1, 1.5, col)
    bh = (h - top_h) / rows
    for r in range(rows):
        yy = y + top_h + r * bh
        a.line((x + 1, yy), (x + w - 1, yy), "#6f7692", 0.7)
        off = 0 if r % 2 == 0 else 6
        xx = x + 6 + off
        while xx < x + w - 2:
            a.line((xx, yy), (xx, yy + bh), "#6f7692", 0.7)
            xx += 12
    a.rr(x - 1.5, y, w + 3, top_h, 2.2, "#d0d5e8")
    for i in range(4):  # muschio
        mx = x + 4 + i * (w - 10) / 3.0
        a.ell(mx, y + h - 2.5, 3.2, 1.6, col="#6bbf5a", lw=0.5, cel=False)


def barrier():
    a = Art(48, 36)
    brickwall(a, 2, 3, 44, 31, 3)
    return a.image()


def wall():
    a = Art(60, 36)
    brickwall(a, 2, 3, 56, 31, 3)
    return a.image()


def log():
    a = Art(50, 18)
    a.rr(5, 2.5, 40, 13, 4, "#9a6a3c")
    for i, yy in enumerate((5.5, 8.5, 11.5)):
        a.line((9 + i * 3, yy), (38 - i * 2, yy), "#6e4726", 0.8)
    for cx in (5, 45):
        a.ell(cx, 9, 5.6, 6.6, col="#d9a868")
        a.ell(cx, 9, 3.8, 4.5, col="#c48f52", lw=0.5, cel=False)
        a.ell(cx, 9, 1.8, 2.2, col="#d9a868", lw=0.5, cel=False)
    return a.image()


def fluff(a, blobs, base, mid, hi, lw=0.95):
    for (x, y, r) in blobs:
        a.ell(x, y, r, col=base, lw=lw)
    for (x, y, r) in blobs:
        a.ell(x - r * 0.12, y - r * 0.18, r * 0.8, r * 0.78, col=mid, lw=0, cel=False)
    for (x, y, r) in blobs[:3]:
        a.ell(x - r * 0.35, y - r * 0.45, r * 0.32, r * 0.22, col=hi, lw=0, cel=False)


def bush():
    a = Art(56, 40)
    fluff(a, [(13, 27, 11), (43, 27, 11), (28, 20, 16), (20, 17, 11), (37, 17, 11)], "#2c8a4a", "#3fb260", "#8ae88a")
    for (x, y) in [(17, 22), (36, 27), (24, 14), (44, 22)]:
        a.ell(x, y, 1.5, col="#f0506a", lw=0.5, cel=False)
    return a.image()


def tree():
    a = Art(60, 80)
    a.poly([(24, 46), (36, 46), (38, 78), (44, 80), (16, 80), (22, 78)], "#8a5a34", smooth=0.3)
    for y in (52, 60, 68):
        a.curve([(26, y), (29, y + 1), (31, y), (34, y + 2)], "#5c3a1e", 0.8)
    fluff(a, [(30, 22, 18), (13, 32, 13), (47, 32, 13), (21, 12, 11), (40, 12, 11)], "#2c8a4a", "#3fb260", "#9af09a")
    return a.image()


def pine():
    a = Art(44, 70)
    cx = 22
    a.poly([(cx - 3.5, 52), (cx + 3.5, 52), (cx + 4, 68), (cx - 4, 68)], "#7a4e2c", smooth=0)
    for (top, bot, half, col) in [(30, 55, 18, "#1f6b4a"), (16, 42, 14.5, "#2a8058"), (3, 28, 11, "#34966a")]:
        a.poly([(cx, top), (cx + half * 0.55, top + (bot - top) * 0.45), (cx + half, bot), (cx, bot - 3), (cx - half, bot), (cx - half * 0.55, top + (bot - top) * 0.45)], col, smooth=0.35, lw=0.95)
    return a.image()


def sakura():
    a = Art(56, 70)
    a.poly([(25, 68), (31, 68), (30, 42), (37, 30), (33, 29), (28.5, 38), (23, 29), (19, 30), (26, 42)], "#7a4a3c", smooth=0.3)
    fluff(a, [(28, 20, 14), (14, 28, 10.5), (42, 28, 10.5), (22, 12, 9.5), (36, 12, 9.5)], "#f08ab0", "#ffa9c8", "#ffe0ec")
    rng = random.Random(3)
    for _ in range(10):
        a.ell(rng.uniform(6, 50), rng.uniform(8, 36), 1.1, 0.7, col="#fff0f6", lw=0, cel=False)
    return a.image()


def lantern(frame=0):
    a = Art(24, 40)
    cx = 12
    # niente alone dipinto: la luce la aggiunge il gioco (samurai.gd, _draw_lights)
    stone = "#b4bbdc"
    a.rr(cx - 7, 34, 14, 4.5, 1.6, stone)
    a.rr(cx - 2.6, 22, 5.2, 13, 1.2, stone)
    a.rr(cx - 7.6, 12, 15.2, 11, 2.2, stone)
    gl = ["#ffd86a", "#ffe58a", "#ffcb55", "#ffe07a"][frame % 4]
    a.rr(cx - 4.6, 14, 9.2, 7, 1.6, gl, lw=0.7, cel=False)
    a.poly([(cx - 11, 12.5), (cx + 11, 12.5), (cx + 6, 5.5), (cx - 6, 5.5)], stone, smooth=0.3)
    a.ell(cx, 3.6, 2.6, 2.4, col=stone)
    return a.image()


def torii():
    a = Art(192, 132)
    red, dark = "#e0343f", "#9c2230"
    for x in (14, 168):
        a.rr(x, 26, 10, 98, 2, red)
        a.rr(x - 3, 116, 16, 12, 3, "#5a5870")
    a.poly([(1, 14), (96, 20), (191, 14), (186, 28), (96, 31), (6, 28)], "#2a2538", smooth=0.2)
    a.poly([(0, 9), (14, 4), (96, 9), (178, 4), (192, 9), (188, 16), (96, 20), (4, 16)], "#2f2a40", smooth=0.2)
    a.rr(10, 18, 172, 8, 2, red)
    a.rr(20, 50, 152, 9, 2, red)
    a.rr(89, 26, 14, 24, 2, dark)
    return a.image()


def shuriken(frame=0):
    a = Art(16, 16)
    cx = cy = 8
    ang0 = math.radians(frame * 22.5)
    pts = []
    for i in range(8):
        r = 7.4 if i % 2 == 0 else 2.2
        an = ang0 + i * math.pi / 4
        pts.append((cx + math.cos(an) * r, cy + math.sin(an) * r))
    a.poly(pts, "#cfd8ec", smooth=0, lw=0.9)
    a.ell(cx, cy, 2.0, col="#2c2c44", lw=0.6, cel=False)
    a.ell(cx - 0.5, cy - 0.5, 0.6, col="#fff", lw=0, cel=False)
    return a.image()


def amulet(frame=0):
    a = Art(40, 40)
    c = 20
    pulse = [0, 1, 2, 1][frame % 4]
    a.glow(c, c, 19 + pulse, "#6fe8ff", 0.75)
    a.glow(c, c, 11, "#c8fbff", 0.6)
    a.ell(c, c, 9.5, col="#f2c94c", lw=0.9)
    a.ell(c, c, 7.0, col="#1c2f64", lw=0.6, cel=False)
    a.ell(c, c, 5.0, col="#7be8ff", lw=0.5, cel=False)
    a.ell(c - 1.5, c - 1.8, 1.6, 1.2, col="#ffffff", lw=0, cel=False)
    for i in range(4):
        an = math.radians(45 + i * 90 + frame * 8)
        a.ell(c + math.cos(an) * 14, c + math.sin(an) * 14, 1.0, col="#fff6c0", lw=0, cel=False)
    return a.image()


def altar():
    a = Art(40, 30)
    a.rr(2, 20, 36, 8.5, 2, "#7a82a8")
    a.rr(5, 12, 30, 8.5, 2, "#9099bd")
    a.rr(8, 4.5, 24, 8, 2.5, "#b4bcdc")
    return a.image()


def heart(full=True):
    a = Art(16, 14)
    col = "#ff4d63" if full else "#443d5e"
    a.poly([(8, 12.6), (1.2, 6.2), (1.0, 3.2), (3.4, 1.2), (6.0, 1.6), (8, 3.8), (10, 1.6), (12.6, 1.2), (15, 3.2), (14.8, 6.2)], col, smooth=0.9, lw=0.95)
    if full:
        a.ell(4.4, 4.0, 1.3, 0.9, col="#ffd0d8", lw=0, cel=False)
    return a.image()


def hurt_tint(img):
    arr = np.array(img).astype(np.int32)
    m = arr[..., 3] > 0
    arr[m, 0] = np.minimum(255, arr[m, 0] + 90)
    arr[m, 1] = (arr[m, 1] * 0.6).astype(np.int32)
    arr[m, 2] = (arr[m, 2] * 0.6).astype(np.int32)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def strip(frames, path):
    w, h = frames[0].size
    sheet = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        sheet.paste(f, (i * w, 0))
    sheet.save(path)
    return (w // R - 2 * PAD, h // R - 2 * PAD, len(frames))  # misure per Sprites.INFO


def build(root):
    # ogni sprite va nella cartella del suo capitolo; quelli non usati dal gioco in tools/anteprime
    CARTELLA = {"guard_idle": "capitolo1_castello", "guard_throw": "capitolo1_castello",
                "lantern": "capitolo2_bosco"}
    for n in ("heart", "shuriken", "ninja_run", "ninja_death", "ninja_idle", "fast_run", "fast_death"):
        CARTELLA[n] = "comuni"
    meta = {}

    def save(name, frames):
        if name in CARTELLA:
            out = os.path.join(root, "assets", CARTELLA[name])
        else:
            out = os.path.join(root, "tools", "anteprime", "gen_sprites")
        os.makedirs(out, exist_ok=True)
        meta[name] = strip(frames, os.path.join(out, name + ".png"))

    n = 6
    save("samurai_run", [back_figure(i / n, "run") for i in range(n)])
    save("samurai_jump", [back_figure(0.0, "jump", k) for k in range(3)])     # stacco, apice, discesa
    save("samurai_slash", [back_figure(0.0, "slash", k) for k in range(4)])
    save("samurai_hurt", [back_figure(0.0, "hurt", k) for k in range(2)])      # contraccolpo
    save("guard_idle", [back_figure(i / 4, "idle", style="ninja") for i in range(4)])
    save("guard_throw", [back_figure(0.0, "throw", k, style="ninja") for k in range(4)])
    # nemici e civile: bordo chiaro esterno per leggerli su qualsiasi sfondo e distanza
    save("ninja_run", [sticker(ninja_front(i / n, "run")) for i in range(n)])
    save("fast_run", [sticker(ninja_front(i / n, "run", FAST)) for i in range(n)])
    save("ninja_idle", [sticker(ninja_front(i / 4, "idle", blink=(i == 3))) for i in range(4)])
    save("ninja_death", death_frames(sticker(ninja_front(2 / n, "run"))))
    save("fast_death", death_frames(sticker(ninja_front(2 / n, "run", FAST))))
    # il tronco "log" del bosco ora e' un disegno dell'utente (assets/bosco/ostacolo_*)
    # civili: ora sono disegni dell'utente (Bambino_girandola, Contadina_gerla, Contadino_anziano, Portatore)
    for nm, fn in (("barrier", barrier), ("pine", pine), ("sakura", sakura), ("torii", torii),
                   ("bush", bush), ("tree", tree), ("wall", wall), ("altar", altar)):
        save(nm, [fn()])
    save("lantern", [lantern(i) for i in range(4)])
    save("shuriken", [shuriken(i) for i in range(4)])
    save("amulet", [amulet(i) for i in range(4)])
    save("heart", [heart(True), heart(False)])
    return meta


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else ".."
    for k, v in build(root).items():
        print(f"{k}: {v[0]}x{v[1]} x{v[2]}")
