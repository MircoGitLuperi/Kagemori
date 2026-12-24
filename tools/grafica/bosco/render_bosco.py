"""Anteprima animata: corsa nel bosco (capitolo 2 stile Temple Run).

Usa la stessa prospettiva di scripts/samurai.gd (HY, GY, FOCAL, LANE_W) e gli sprite
samurai_run / samurai_jump del gioco, cosi' l'anteprima corrisponde a come apparirebbe.
Versione 2: alberi piu' realistici (cedri sugi a cono frastagliato, latifoglie con rami e
tante masse di foglie, corteccia, muschio), felci grandi con foglioline.
(Tronco, carretto e cavallo tolti il 2026-12-23: nel gioco ora sono i disegni dell'utente,
calesse_* e ostacolo_*, vedi prepara_calesse_ostacoli.py.)

Uso:  python render_bosco.py      -> ../anteprima_corsa_bosco.gif + ../anteprima_bosco.png
"""
import io
import math
import random
from pathlib import Path

import cairo
from PIL import Image

import katana_fp

HERE = Path(__file__).resolve().parent
OUT = HERE / "anteprime"                                  # anteprime (non nel gioco)
OUT.mkdir(exist_ok=True)
GAME = HERE.parents[2] / "assets"                        # sprite del gioco (divisi per capitolo)

# --- prospettiva identica a samurai.gd ---
W, H = 720, 1280
CX, HY, GY = 360.0, 600.0, 1070.0
# --- PRIMA PERSONA: la telecamera e' negli occhi del samurai ---
F_FP = 300.0        # lunghezza focale (campo visivo ampio)
D_FP = 60.0         # la telecamera sta appena dietro z = 0
EYE = 230.0         # altezza degli occhi (in unita' del mondo, il samurai e' alto ~250)
CAM = [0.0, EYE]    # [corsia della telecamera, altezza occhi] aggiornati a ogni fotogramma
NEAR = -D_FP + 15.0
FOCAL, LANE_W = 520.0, 190.0

FPS = 20
NFR = 120                    # 6 secondi, ciclo perfetto
SPEED = 560.0                # unita'/s (velocita' della prima tappa)
PERIOD = SPEED * NFR / FPS   # 3360: il mondo si ripete con questo passo
ZMAX = 7600.0

INK = (0.07, 0.07, 0.06)
HAZE = (0.80, 0.86, 0.62)    # foschia verde-dorata
GLOW = (1.00, 0.95, 0.72)


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def proj_s(z):
    return F_FP / max(z + D_FP, 12.0)


def proj(lat, z):
    s = proj_s(z)
    return CX + (lat - CAM[0]) * LANE_W * s, HY + CAM[1] * s


def fog(z, start=250.0, span=4200.0, mx=0.9):
    return min(max((z - start) / span, 0.0), mx)


# ------------------------------------------------------------------ mondo
rng = random.Random(7)
TREES = []
for side in (-1, 1):
    z = rng.uniform(0, 60)
    while z < PERIOD:                              # fila interna, a ridosso del sentiero
        kind = rng.choices(["cedar", "broad", "maple"], [0.6, 0.32, 0.08])[0]
        TREES.append(dict(lat=side * rng.uniform(2.1, 2.8), z=z, kind=kind,
                          w=rng.uniform(0.28, 0.44), h=rng.uniform(1350, 1750), seed=rng.random()))
        z += rng.uniform(100, 175)
    z = rng.uniform(0, 80)
    while z < PERIOD:                              # file esterne
        kind = rng.choices(["cedar", "broad"], [0.7, 0.3])[0]
        TREES.append(dict(lat=side * rng.uniform(3.1, 7.5), z=z, kind=kind,
                          w=rng.uniform(0.34, 0.5), h=rng.uniform(1500, 1950), seed=rng.random()))
        z += rng.uniform(70, 140)

SIDE = []
for side in (-1, 1):
    z = rng.uniform(0, 60)
    while z < PERIOD:                              # bordo del sentiero: soprattutto felci
        kind = rng.choices(["fern", "bush", "bush_ajisai", "rock"], [0.68, 0.1, 0.08, 0.14])[0]
        SIDE.append(dict(lat=side * rng.uniform(1.72, 2.05), z=z, kind=kind, size=rng.uniform(0.85, 1.3),
                         seed=rng.random()))
        z += rng.uniform(55, 120)
    z = rng.uniform(0, 60)
    while z < PERIOD:                              # sottobosco tra gli alberi
        SIDE.append(dict(lat=side * rng.uniform(2.3, 5.0), z=z, kind="fern", size=rng.uniform(1.0, 1.6),
                         seed=rng.random()))
        z += rng.uniform(60, 130)

LEAVES = [dict(lat=rng.uniform(-1.5, 1.5), z=rng.uniform(0, PERIOD), a=rng.uniform(0, math.pi),
               c=rng.choice(["#d98a3a", "#e8b04a", "#b8562e", "#c9a04a"])) for _ in range(130)]
SUN = [dict(lat=rng.uniform(-1.3, 1.3), z=rng.uniform(0, PERIOD), r=rng.uniform(0.25, 0.55)) for _ in range(26)]

# --- copione dell'anteprima (secondi) ---
JUMP_T0, JUMP_LEN = 1.25, 0.7   # salto (era sopra il tronco)
DODGE = (3.7, 4.0, 5.35, 5.65)   # il samurai va a destra e poi torna al centro


def world_items(items, t_dist):
    """Ripete gli oggetti del periodo lungo tutta la profondita' visibile."""
    out = []
    for it in items:
        base = (it["z"] - t_dist) % PERIOD
        for k in range(-1, int(ZMAX / PERIOD) + 2):
            z = base + k * PERIOD
            if -350 < z < ZMAX:
                d = dict(it)
                d["z"] = z
                out.append(d)
    return out


# ------------------------------------------------------------------ utilita' di disegno
def fill_stroke(c, col, lw, ink=INK, alpha=1.0):
    c.set_source_rgba(*col, alpha)
    c.fill_preserve()
    c.set_source_rgba(*ink, alpha)
    c.set_line_width(lw)
    c.stroke()


def blob(c, x, y, r):
    c.new_sub_path()
    c.arc(x, y, r, 0, math.tau)


def bumpy(c, x, y, r, rnd, bumps=9, amp=0.14, sx=1.0, sy=1.0):
    """Massa di foglie dal bordo smerlato (piu' credibile di un cerchio liscio)."""
    ph = rnd.uniform(0, math.tau)
    n = 48
    c.new_sub_path()
    for i in range(n + 1):
        a = math.tau * i / n
        rr = r * (1 + amp * abs(math.sin(bumps * a / 2 + ph)) - amp * 0.5)
        px, py = x + math.cos(a) * rr * sx, y + math.sin(a) * rr * sy
        if i == 0:
            c.move_to(px, py)
        else:
            c.line_to(px, py)
    c.close_path()


def background(c):
    g = cairo.LinearGradient(0, 0, 0, HY + 40)
    g.add_color_stop_rgb(0.0, *hexc("#1b3326"))
    g.add_color_stop_rgb(0.55, *hexc("#3f6b45"))
    g.add_color_stop_rgb(1.0, *HAZE)
    c.set_source(g)
    c.rectangle(-200, -200, W + 400, HY + 240)
    c.fill()
    rg = cairo.RadialGradient(CX, HY - 30, 10, CX, HY - 30, 520)
    rg.add_color_stop_rgba(0.0, *GLOW, 1.0)
    rg.add_color_stop_rgba(0.35, *GLOW, 0.55)
    rg.add_color_stop_rgba(1.0, *GLOW, 0.0)
    c.set_source(rg)
    c.rectangle(-200, -200, W + 400, HY + 240)
    c.fill()


def quad(c, z1, z2, la, lb, col):
    pts = [proj(la, z1), proj(lb, z1), proj(lb, z2), proj(la, z2)]
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.close_path()
    c.set_source_rgb(*col)
    c.fill()


def ground(c, dist):
    c.set_source_rgb(*HAZE)
    c.rectangle(-200, HY, W + 400, H - HY + 200)
    c.fill()
    stripe = 240.0
    idx = math.floor(dist / stripe)
    r = dist - idx * stripe
    for j in range(32, -3, -1):
        z1 = j * stripe - r
        z2 = z1 + stripe
        if z2 < NEAR:
            continue
        z1 = max(z1, NEAR)
        odd = (idx + j) % 2 == 1
        f = fog(z2, 300, 4600, 0.95)
        ya, yb = proj(0, z1)[1], proj(0, z2)[1]
        c.set_source_rgb(*mix(hexc("#46672f") if odd else hexc("#3e5d2b"), HAZE, f))
        c.rectangle(-200, yb, W + 400, ya - yb + 1)
        c.fill()
        quad(c, z1, z2, -1.62, 1.62, mix(hexc("#5f7a34"), HAZE, f))
        quad(c, z1, z2, -1.5, 1.5, mix(hexc("#9a7448") if odd else hexc("#916c42"), HAZE, f))
        for lc in (-0.5, 0.5):
            quad(c, z1, z2, lc - 0.05, lc + 0.05, mix(hexc("#83603a"), HAZE, f))
    g = cairo.LinearGradient(0, HY - 20, 0, HY + 60)
    g.add_color_stop_rgba(0, *GLOW, 0.0)
    g.add_color_stop_rgba(0.35, *GLOW, 0.8)
    g.add_color_stop_rgba(1, *GLOW, 0.0)
    c.set_source(g)
    c.rectangle(-200, HY - 20, W + 400, 80)
    c.fill()


def ground_decals(c, dist):
    for it in world_items(SUN, dist):              # chiazze di sole
        s = proj_s(it["z"])
        x, y = proj(it["lat"], it["z"])
        rx, ry = it["r"] * LANE_W * s, it["r"] * LANE_W * s * 0.28
        c.save()
        c.translate(x, y)
        c.scale(rx, ry)
        rg = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
        a = 0.42 * (1 - fog(it["z"], 400, 3000, 1.0))
        rg.add_color_stop_rgba(0, 1.0, 0.93, 0.6, a)
        rg.add_color_stop_rgba(0.6, 1.0, 0.9, 0.55, a * 0.6)
        rg.add_color_stop_rgba(1, 1.0, 0.9, 0.55, 0)
        c.set_source(rg)
        c.arc(0, 0, 1, 0, math.tau)
        c.fill()
        c.restore()
    for it in world_items(LEAVES, dist):           # foglie secche
        if it["z"] > 3000:
            continue
        s = proj_s(it["z"])
        x, y = proj(it["lat"], it["z"])
        c.save()
        c.translate(x, y)
        c.scale(1, 0.4)
        c.rotate(it["a"])
        c.scale(14 * s, 7 * s)
        c.arc(0, 0, 1, 0, math.tau)
        c.restore()
        c.set_source_rgb(*mix(hexc(it["c"]), HAZE, fog(it["z"], 300, 3000)))
        c.fill()


# ------------------------------------------------------------------ alberi
def tree_colors(kind, f):
    if kind == "cedar":
        pal = ["#93573a", "#5e3527", "#c48a62", "#1f4a2c", "#2f6438", "#4f8c46"]
    elif kind == "maple":
        pal = ["#6f5a4c", "#4a3a32", "#a08a78", "#9c3424", "#c8502e", "#ec8a42"]
    else:
        pal = ["#7a6b5e", "#4d4239", "#a8998a", "#2a5a30", "#3c7438", "#67a24a"]
    return [mix(hexc(p), HAZE, f) for p in pal]


def trunk(c, it, x, y, s, w, hgt, inward, cols, ink, lw, rnd):
    bark, bark_d, bark_l = cols[0], cols[1], cols[2]
    top_w = w * 0.45
    flare = w * 0.5
    n = 10
    left, right = [], []
    for k in range(n + 1):                          # bordi leggermente irregolari
        t = k / n
        yy = y - w - (hgt - w) * t
        ww = (w + (top_w - w) * t) / 2
        left.append((x - ww * (1 + rnd.uniform(-0.04, 0.04)), yy))
        right.append((x + ww * (1 + rnd.uniform(-0.04, 0.04)), yy))
    c.move_to(x - w / 2 - flare, y)
    c.curve_to(x - w / 2 - flare * 0.2, y - w * 0.1, x - w / 2, y - w * 0.4, *left[0])
    for p in left[1:]:
        c.line_to(*p)
    for p in reversed(right[1:]):
        c.line_to(*p)
    c.line_to(*right[0])
    c.curve_to(x + w / 2, y - w * 0.4, x + w / 2 + flare * 0.2, y - w * 0.1, x + w / 2 + flare, y)
    # radici che affondano nel terreno
    c.close_path()
    fill_stroke(c, bark, lw, ink)
    # lato in ombra (lontano dal sentiero)
    c.move_to(x - inward * w * 0.05, y)
    for k in range(n + 1):
        t = k / n
        ww = (w + (top_w - w) * t) / 2
        c.line_to(x - inward * ww * 0.15, y - w - (hgt - w) * t)
    edge = right if inward < 0 else left
    for p in reversed(edge):
        c.line_to(*p)
    c.line_to(x - inward * (w / 2 + flare), y)
    c.close_path()
    c.set_source_rgb(*bark_d)
    c.fill()
    # corteccia a fibre lunghe (il cedro) o a placche (latifoglie)
    c.set_line_width(max(0.6, lw * 0.45))
    nstr = 6 if it["kind"] == "cedar" else 4
    for k in range(nstr):
        u = (k + 0.5) / nstr - 0.5
        c.move_to(x + u * w * 0.9, y - w * rnd.uniform(0.3, 0.9))
        yy = y - w
        cx_ = x + u * w * 0.9
        while yy > y - hgt * rnd.uniform(0.6, 0.95):
            yy -= hgt * rnd.uniform(0.05, 0.12)
            t = (y - yy) / hgt
            cx_ = x + u * (w + (top_w - w) * t) * 0.9 + rnd.uniform(-1, 1) * w * 0.03
            c.line_to(cx_, yy)
        c.set_source_rgba(*bark_d, 0.85)
        c.stroke()
    # riflesso di luce verso il sentiero
    c.move_to(x + inward * w * 0.33, y - w * 0.7)
    c.line_to(x + inward * top_w * 0.3, y - hgt * 0.75)
    c.set_source_rgb(*bark_l)
    c.set_line_width(max(1.0, w * 0.07))
    c.stroke()
    # muschio alla base
    c.save()
    c.translate(x + inward * w * 0.1, y - w * 0.25)
    c.scale(w * 0.75, w * 0.35)
    c.arc(0, 0, 1, math.pi, 0)
    c.restore()
    c.set_source_rgb(*mix(cols[5], cols[1], 0.25))
    c.fill()
    # rami secchi corti sul tronco del cedro
    if it["kind"] == "cedar":
        for k in range(3):
            yy = y - hgt * rnd.uniform(0.25, 0.5)
            sd = rnd.choice((-1, 1))
            ww = (w + (top_w - w) * ((y - yy) / hgt)) / 2
            c.move_to(x + sd * ww * 0.9, yy)
            c.line_to(x + sd * (ww + w * rnd.uniform(0.5, 0.9)), yy - w * rnd.uniform(0.3, 0.6))
            c.set_source_rgb(*ink)
            c.set_line_width(max(1.0, w * 0.1))
            c.stroke()


def cedar_crown(c, x, y, w, hgt, inward, cols, ink, lw, rnd):
    """Sugi: cono alto e stretto fatto di palchi spioventi a dente di sega."""
    dark, mid, light = cols[3], cols[4], cols[5]
    y0, y1 = y - hgt * 0.42, y - hgt * 1.03          # base e punta della chioma
    tiers = 9
    # silhouette completa (scura) con dentellatura
    pts_l, pts_r = [], []
    for k in range(tiers * 2 + 1):
        t = k / (tiers * 2)
        yy = y0 + (y1 - y0) * t
        half = w * 1.7 * (1 - t) ** 0.85 + w * 0.08
        jag = 1.0 if k % 2 == 0 else 0.72
        pts_l.append((x - half * jag * rnd.uniform(0.92, 1.08), yy + (w * 0.25 if k % 2 == 0 else 0)))
        pts_r.append((x + half * jag * rnd.uniform(0.92, 1.08), yy + (w * 0.25 if k % 2 == 0 else 0)))
    c.move_to(x, y0 + w * 0.3)
    for p in pts_l:
        c.line_to(*p)
    for p in reversed(pts_r):
        c.line_to(*p)
    c.close_path()
    fill_stroke(c, dark, lw, ink)
    # palchi: ciuffi spioventi piu' chiari sul lato illuminato
    for k in range(tiers):
        t = (k + 0.3) / tiers
        yy = y0 + (y1 - y0) * t
        half = w * 1.7 * (1 - t) ** 0.85
        for side, col in ((inward, mid), (-inward, None)):
            if col is None:
                continue
            ax = x + side * half * 0.05
            bx = x + side * half * rnd.uniform(0.85, 1.0)
            c.move_to(ax, yy - w * 0.35)
            c.curve_to(ax + side * half * 0.4, yy - w * 0.45, bx, yy - w * 0.1, bx, yy + w * 0.2)
            # bordo inferiore frastagliato
            teeth = 4
            for q in range(teeth, -1, -1):
                tx = ax + (bx - ax) * q / teeth
                c.line_to(tx, yy + (w * 0.2 if q % 2 == 0 else w * 0.02))
            c.close_path()
            c.set_source_rgb(*col)
            c.fill()
            c.move_to(ax + side * half * 0.25, yy - w * 0.28)
            c.curve_to(ax + side * half * 0.5, yy - w * 0.32, bx * 0.3 + ax * 0.7 + side * half * 0.4,
                       yy - w * 0.15, ax + side * half * 0.75, yy - w * 0.02)
            c.set_source_rgb(*light)
            c.set_line_width(max(0.8, w * 0.12))
            c.stroke()


def broad_crown(c, x, y, w, hgt, inward, cols, ink, lw, rnd):
    """Latifoglia: rami che salgono dal tronco e tante masse di foglie smerlate."""
    bark, dark, mid, light = cols[0], cols[3], cols[4], cols[5]
    cy = y - hgt * 0.82
    clumps = []
    for _ in range(16):
        a = rnd.uniform(0, math.tau)
        d = rnd.uniform(0, 1) ** 0.6
        clumps.append((x + math.cos(a) * d * w * 2.4, cy + math.sin(a) * d * hgt * 0.14,
                       w * rnd.uniform(0.6, 0.95)))
    clumps.sort(key=lambda p: p[1])
    # rami
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for px, py, pr in clumps[::3]:
        c.move_to(x, y - hgt * 0.62)
        c.curve_to(x, py + (y - hgt * 0.62 - py) * 0.5, px, py + pr, px, py)
        c.set_source_rgb(*ink)
        c.set_line_width(max(1.5, w * 0.24))
        c.stroke_preserve()
        c.set_source_rgb(*bark)
        c.set_line_width(max(1.0, w * 0.14))
        c.stroke()
    # contorno di tutte le masse, poi riempimento scuro, poi luce sopra-dentro
    for px, py, pr in clumps:
        bumpy(c, px, py, pr, rnd)
    c.set_source_rgb(*ink)
    c.set_line_width(lw * 2)
    c.stroke()
    seeds = [rnd.random() for _ in clumps]
    for (px, py, pr), sd in zip(clumps, seeds):
        bumpy(c, px, py, pr, random.Random(sd))
        c.set_source_rgb(*dark)
        c.fill()
        bumpy(c, px + inward * pr * 0.15, py - pr * 0.18, pr * 0.72, random.Random(sd + 1))
        c.set_source_rgb(*mid)
        c.fill()
        if py < cy + hgt * 0.05:
            bumpy(c, px + inward * pr * 0.3, py - pr * 0.4, pr * 0.38, random.Random(sd + 2), amp=0.2)
            c.set_source_rgb(*light)
            c.fill()
        # piccole ombre interne
        c.set_source_rgba(*dark, 1)
        for q in range(2):
            blob(c, px - inward * pr * 0.35 + rnd.uniform(-0.2, 0.2) * pr, py + pr * 0.35, pr * 0.12)
        c.fill()


def tree(c, it):
    z = it["z"]
    s = proj_s(z)
    x, y = proj(it["lat"], z)
    f = fog(z)
    lw = max(0.8, 4.5 * s)
    rnd = random.Random(it["seed"])
    w = it["w"] * LANE_W * s
    hgt = it["h"] * s
    inward = -1 if it["lat"] > 0 else 1
    cols = tree_colors(it["kind"], f)
    ink = mix(INK, HAZE, f * 0.9)
    trunk(c, it, x, y, s, w, hgt, inward, cols, ink, lw, rnd)
    if it["kind"] == "cedar":
        cedar_crown(c, x, y, w, hgt, inward, cols, ink, lw, rnd)
    else:
        broad_crown(c, x, y, w, hgt, inward, cols, ink, lw, rnd)


# ------------------------------------------------------------------ felci
def fern(c, x, y, s, f, seed, size=1.0):
    """Felce: fronde arcuate con foglioline (pinne) che si accorciano verso la punta."""
    rnd = random.Random(seed)
    ink = mix(INK, HAZE, f * 0.9)
    lw = max(0.6, 2.4 * s)
    nf = 9
    fronds = []
    for k in range(nf):
        a = -math.pi + 0.25 + (math.pi - 0.5) * k / (nf - 1) + rnd.uniform(-0.12, 0.12)
        ln = 150 * size * s * rnd.uniform(0.75, 1.15)
        fronds.append((abs(a + math.pi / 2), a, ln, k))
    # prima le fronde dritte in su (dietro), poi quelle laterali che ricadono
    fronds.sort(key=lambda e: e[0])
    for _, a, ln, k in fronds:
        p0 = (x, y)
        p1 = (x + math.cos(a) * ln * 0.55, y + math.sin(a) * ln * 0.75 - ln * 0.15)
        p2 = (x + math.cos(a) * ln, y + math.sin(a) * ln * 0.35 + ln * 0.1)   # punta che ricade

        def bez(t):
            u = 1 - t
            return (u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1])
        col = mix(hexc(rnd.choice(["#3f8f3c", "#357f36", "#4b9a40"])), HAZE, f)
        col_d = mix(hexc("#25602a"), HAZE, f)
        n = 13
        c.new_path()
        leaf_paths = []
        for i in range(1, n):
            t = i / n
            bx, by = bez(t)
            nx, ny = bez(min(1, t + 0.02))
            dx, dy = nx - bx, ny - by
            dl = math.hypot(dx, dy) or 1
            dx, dy = dx / dl, dy / dl
            pl = ln * 0.2 * math.sin(math.pi * (0.15 + 0.85 * (1 - t))) * (1 - t * 0.5)
            for sd in (-1, 1):
                # pinna inclinata in avanti
                ex = bx + (-dy * sd * 0.85 + dx * 0.5) * pl
                ey = by + (dx * sd * 0.85 + dy * 0.5) * pl
                wdt = ln * 0.035 * (1 - t * 0.6)
                leaf_paths.append((bx, by, ex, ey, wdt, sd))
        for bx, by, ex, ey, wdt, sd in leaf_paths:
            mx_, my_ = (bx + ex) / 2, (by + ey) / 2
            ox, oy = -(ey - by), (ex - bx)
            ol = math.hypot(ox, oy) or 1
            ox, oy = ox / ol * wdt, oy / ol * wdt
            c.move_to(bx, by)
            c.curve_to(mx_ + ox, my_ + oy, ex, ey, ex, ey)
            c.curve_to(ex, ey, mx_ - ox, my_ - oy, bx, by)
            c.close_path()
        c.set_source_rgb(*ink)
        c.set_line_width(lw)
        c.stroke_preserve()
        c.set_source_rgb(*col)
        c.fill()
        # meta' in ombra delle pinne inferiori
        for bx, by, ex, ey, wdt, sd in leaf_paths:
            if sd > 0:
                c.move_to(bx, by)
                c.line_to(ex, ey)
        c.set_source_rgb(*col_d)
        c.set_line_width(max(0.5, lw * 0.9))
        c.stroke()
        # rachide
        c.move_to(*p0)
        c.curve_to(p0[0] + (p1[0] - p0[0]) * 0.66, p0[1] + (p1[1] - p0[1]) * 0.66,
                   p2[0] + (p1[0] - p2[0]) * 0.66, p2[1] + (p1[1] - p2[1]) * 0.66, *p2)
        c.set_source_rgb(*mix(hexc("#6b7a2a"), HAZE, f))
        c.set_line_width(max(0.6, lw * 0.8))
        c.stroke()


# ------------------------------------------------------------------ sprite del gioco
SPR = {}


def spr(name, idx=0, frame_w=None):
    key = (name, idx)
    if key not in SPR:
        im = Image.open(next(GAME.glob(f"*/{name}.png"))).convert("RGBA")
        fw = frame_w or im.width
        buf = io.BytesIO()
        im.crop((idx * fw, 0, idx * fw + fw, im.height)).save(buf, "PNG")
        buf.seek(0)
        SPR[key] = cairo.ImageSurface.create_from_png(buf)
    return SPR[key]


def draw_sprite(c, name, idx, x, y, scale, lw_logic, lh_logic, foot_pad=0.0, tint=None, frame_w=None, rot=0.0, flip=False):
    """Come Sprites.draw del gioco: origine centro-basso, PNG a RES=6 con PAD=6."""
    surf = spr(name, idx, frame_w)
    k = scale / 6.0
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    if flip:
        c.scale(-1, 1)
    c.translate(-(lw_logic / 2 + 6) * scale, (-lh_logic + foot_pad - 6) * scale)
    c.scale(k, k)
    c.set_source_surface(surf, 0, 0)
    c.paint()
    if tint is not None and tint[1] > 0:
        c.set_source_rgba(*tint[0], tint[1])
        c.mask_surface(surf, 0, 0)
    c.restore()


def shadow(c, x, y, r, a=0.55):
    c.save()
    c.translate(x, y + r * 0.1)
    c.scale(r, r * 0.3)
    rg = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
    rg.add_color_stop_rgba(0, 0.05, 0.1, 0.05, a)
    rg.add_color_stop_rgba(1, 0.05, 0.1, 0.05, 0)
    c.set_source(rg)
    c.arc(0, 0, 1, 0, math.tau)
    c.fill()
    c.restore()


def side_stuff(c, it):
    z = it["z"]
    s = proj_s(z)
    x, y = proj(it["lat"], z)
    f = fog(z)
    if it["kind"] == "fern":
        fern(c, x, y, s, f, it["seed"], it["size"])
    elif it["kind"] == "rock":
        c.save()
        c.translate(x, y - 18 * s)
        c.scale(48 * s, 26 * s)
        c.arc(0, 0, 1, math.pi, 0)
        c.curve_to(1, 0.7, -1, 0.7, -1, 0)
        c.restore()
        fill_stroke(c, mix(hexc("#7d8475"), HAZE, f), max(1, 4 * s), mix(INK, HAZE, f))
        c.save()
        c.translate(x - 8 * s, y - 34 * s)
        c.scale(36 * s, 12 * s)
        c.arc(0, 0, 1, math.pi, 0)
        c.restore()
        c.set_source_rgb(*mix(hexc("#5c8a3a"), HAZE, f))
        c.fill()
    else:
        draw_sprite(c, it["kind"], 0, x, y + 3 * s, s * 3.2, 56, 40, tint=(HAZE, f))


# ------------------------------------------------------------------ effetti a schermo
def light_shafts(c, t):
    c.save()
    c.set_operator(cairo.OPERATOR_ADD)
    shafts_ = [(130, 0.16, 70), (300, 0.12, 40), (470, 0.18, 90), (610, 0.1, 50), (40, 0.08, 35)]
    for i, (x0, a, wd) in enumerate(shafts_):
        k = a * (0.75 + 0.25 * math.sin(math.tau * (t / 3.0) * (1 + i % 2) + i))
        dx = 260
        g = cairo.LinearGradient(x0, 0, x0 + dx * 0.8, 1000)
        g.add_color_stop_rgba(0, 1, 0.95, 0.7, k)
        g.add_color_stop_rgba(1, 1, 0.95, 0.7, 0)
        c.move_to(x0 - wd * 0.3, -10)
        c.line_to(x0 + wd * 0.3, -10)
        c.line_to(x0 + dx + wd, 1100)
        c.line_to(x0 + dx - wd, 1100)
        c.close_path()
        c.set_source(g)
        c.fill()
    c.restore()


def canopy(c, t):
    """Fronde in primo piano in cima allo schermo."""
    rnd = random.Random(3)
    sway = math.sin(math.tau * t / 3.0) * 6
    blobs = []
    for i in range(16):
        x = i * 50 + rnd.uniform(-20, 20)
        edge = abs(x - CX) / CX
        y = -30 + 90 * edge ** 1.5 + rnd.uniform(0, 60)
        blobs.append((x + sway * (1 - edge), y, rnd.uniform(55, 95), rnd.random()))
    for x in (-20, 740):
        for k in range(3):
            blobs.append((x + rnd.uniform(-30, 10) * (1 if x < 0 else -1) + sway, 150 + k * 70,
                          rnd.uniform(45, 70), rnd.random()))
    for x, y, r, sd in blobs:
        bumpy(c, x, y, r, random.Random(sd), bumps=11, amp=0.12)
    c.set_source_rgb(*INK)
    c.set_line_width(10)
    c.stroke()
    for x, y, r, sd in blobs:
        bumpy(c, x, y, r, random.Random(sd), bumps=11, amp=0.12)
        c.set_source_rgb(*hexc("#1f4428"))
        c.fill()
        bumpy(c, x + 0.15 * r * (1 if x < CX else -1), y + r * 0.3, r * 0.55, random.Random(sd + 1),
              bumps=9, amp=0.18)
        c.set_source_rgb(*hexc("#2f6233"))
        c.fill()


def particles(c, t):
    rnd = random.Random(11)
    c.save()
    c.set_operator(cairo.OPERATOR_ADD)
    for i in range(26):
        x0, y0 = rnd.uniform(0, W), rnd.uniform(150, 1050)
        ph = rnd.random()
        x = x0 + 18 * math.sin(math.tau * (t / 3.0 + ph))
        y = y0 + 12 * math.cos(math.tau * (2 * t / 3.0 + ph))
        a = 0.5 + 0.5 * math.sin(math.tau * (t / 1.5 + ph))
        rg = cairo.RadialGradient(x, y, 0, x, y, 9)
        rg.add_color_stop_rgba(0, 1, 0.95, 0.6, 0.85 * a)
        rg.add_color_stop_rgba(1, 1, 0.9, 0.4, 0)
        c.set_source(rg)
        c.arc(x, y, 9, 0, math.tau)
        c.fill()
    c.restore()
    for i in range(9):
        ph = rnd.random()
        k = (t / 3.0 * 2 + ph) % 1.0
        x = rnd.uniform(40, W - 40) + 40 * math.sin(math.tau * (k * 2 + ph))
        y = -40 + k * (H + 80)
        r = 9 + 7 * k
        c.save()
        c.translate(x, y)
        c.rotate(math.tau * (k * 3 + ph))
        c.scale(r, r * 0.45)
        c.arc(0, 0, 1, 0, math.tau)
        c.restore()
        fill_stroke(c, hexc(rnd.choice(["#e8a43a", "#d4682e", "#9cc24a"])), 2)


def vignette(c):
    rg = cairo.RadialGradient(CX, 640, 300, CX, 640, 900)
    rg.add_color_stop_rgba(0, 0, 0, 0, 0)
    rg.add_color_stop_rgba(1, 0.02, 0.06, 0.03, 0.55)
    c.set_source(rg)
    c.paint()



# ------------------------------------------------------------------ ninja che sbucano dai lati
# Ogni ninja salta fuori da dietro gli alberi (lat ~ +-2.8), corre in diagonale verso il
# sentiero e viene tagliato da uno "slide" del dito. Due ninja insieme = un solo taglio x2.
EN_V = SPEED + 80.0          # come samurai.gd: th.extra = 80
K_EN, ENEMY_SCALE, DEATH_TIME = 4.6, 1.55, 0.45
NINJAS = [
    dict(side=-1, t0=0.05, cut=0.85),
    dict(side=1, t0=1.65, cut=2.45),
    dict(side=-1, t0=2.6, cut=3.35, pair=1),
    dict(side=1, t0=2.6, cut=3.35, pair=1),
]
Z_CUT = 230.0
SWIPES = [                    # (istante del taglio, ninja tagliati)
    (0.85, [0]), (2.45, [1]), (3.35, [2, 3]),
]


def ninja_state(n, t):
    """(z, lat, salto in px a scala 1) oppure None se non e' in scena."""
    if t < n["t0"]:
        return None
    dt = t - n["t0"]
    z = Z_CUT + EN_V * (n["cut"] - n["t0"]) - EN_V * dt
    if t > n["cut"]:
        z = Z_CUT - SPEED * (t - n["cut"])     # da morto resta dove e' caduto
    if t > n["cut"] + DEATH_TIME:
        return None
    k = min(1.0, dt / (n["cut"] - n["t0"]))
    ease = k * k * (3 - 2 * k)
    lat = n["side"] * (2.8 - 2.05 * ease)
    hop = 0.0
    if dt < 0.4:                                 # balzo fuori dal nascondiglio
        hop = 110 * math.sin(math.pi * dt / 0.4)
    return z, lat, hop


def ninja_center(n):
    z, lat, hop = ninja_state(n, n["cut"])
    s = proj_s(z)
    x, y = proj(lat, z)
    return x, y - 23 * K_EN * s


def draw_ninja(c, n, t):
    st = ninja_state(n, t)
    if st is None:
        return
    z, lat, hop = st
    s = proj_s(z)
    x, y = proj(lat, z)
    f = fog(z, 1300, 3500, 0.55)
    if t >= n["cut"]:
        d = min(int((t - n["cut"]) / DEATH_TIME * 4), 3)
        shadow(c, x, y, 34 * ENEMY_SCALE * s * 1.45)
        draw_sprite(c, "ninja_death", d, x, y, s * K_EN, 56, 66, foot_pad=10, tint=(HAZE, f),
                    frame_w=408, flip=n["side"] > 0)
        return
    shadow(c, x, y, 34 * ENEMY_SCALE * s * 1.45 * (1 - hop / 300))
    fr = int((t - n["t0"]) * 10 + n["side"] * 3) % 6
    lean = -n["side"] * 0.12                      # piegato verso il sentiero mentre taglia la strada
    draw_sprite(c, "ninja_run", fr, x, y + 3 * s - hop * s, s * K_EN, 36, 46, tint=(HAZE, f),
                frame_w=288, rot=lean)


def swipe_line(sw):
    tc, ids = sw
    pts = [ninja_center(NINJAS[k]) for k in ids]
    if len(pts) == 1:
        (cx_, cy_), = pts
        side = NINJAS[ids[0]]["side"]
        dx, dy = (1.0, 0.55) if side < 0 else (-1.0, 0.55)
        dl = math.hypot(dx, dy)
        dx, dy = dx / dl, dy / dl
        a = (cx_ - dx * 150, cy_ - dy * 150)
        b = (cx_ + dx * 150, cy_ + dy * 150)
        hit = 0.5
    else:
        (x1, y1), (x2, y2) = sorted(pts)
        a = (x1 - 90, y1 - 30)
        b = (x2 + 90, y2 + 30)
        hit = 0.85
    return a, b, hit


def swipe_fx(c, t):
    """Scia del dito, cerchio del tocco, lampi del taglio e punti."""
    for sw in SWIPES:
        tc = sw[0]
        a, b, hit = swipe_line(sw)
        dur = 0.16                              # il dito percorre la linea in 0.16 s
        t_start = tc - dur * hit
        if not (t_start <= t < tc + 0.7):
            continue
        k_head = min(1.0, (t - t_start) / dur)
        fade = max(0.0, 1 - max(0.0, t - (t_start + dur)) / 0.22)
        if fade > 0:
            n = 14
            for q in range(n):
                k0, k1 = k_head * q / n, k_head * (q + 1) / n
                age = k_head - k1
                al = fade * (1 - age / max(k_head, 0.01)) ** 0.7
                p0 = (a[0] + (b[0] - a[0]) * k0, a[1] + (b[1] - a[1]) * k0)
                p1 = (a[0] + (b[0] - a[0]) * k1, a[1] + (b[1] - a[1]) * k1)
                c.move_to(*p0)
                c.line_to(*p1)
                c.set_line_cap(cairo.LINE_CAP_ROUND)
                c.set_source_rgba(0.55, 0.8, 1.0, 0.45 * al)
                c.set_line_width(22 * al + 4)
                c.stroke_preserve()
                c.set_source_rgba(1, 1, 1, 0.95 * al)
                c.set_line_width(8 * al + 2)
                c.stroke()
            hx, hy = a[0] + (b[0] - a[0]) * k_head, a[1] + (b[1] - a[1]) * k_head
            blob(c, hx, hy, 26)                  # il dito
            c.set_source_rgba(1, 1, 1, 0.25 * fade)
            c.fill_preserve()
            c.set_source_rgba(1, 1, 1, 0.8 * fade)
            c.set_line_width(4)
            c.stroke()
        if t >= tc:
            e = t - tc
            dx, dy = b[0] - a[0], b[1] - a[1]
            dl = math.hypot(dx, dy)
            dx, dy = dx / dl, dy / dl
            for k in sw[1]:
                cx_, cy_ = ninja_center(NINJAS[k])
                if e < 0.18:                     # lampo del taglio
                    ln = 120 + 300 * e
                    al = 1 - e / 0.18
                    c.move_to(cx_ - dx * ln, cy_ - dy * ln)
                    c.line_to(cx_ + dx * ln, cy_ + dy * ln)
                    c.set_source_rgba(1, 0.95, 0.7, al)
                    c.set_line_width(10 * al + 1)
                    c.stroke()
                    rg = cairo.RadialGradient(cx_, cy_, 0, cx_, cy_, 90)
                    rg.add_color_stop_rgba(0, 1, 1, 0.85, 0.8 * al)
                    rg.add_color_stop_rgba(1, 1, 1, 0.85, 0)
                    c.set_source(rg)
                    c.arc(cx_, cy_, 90, 0, math.tau)
                    c.fill()
                rnd = random.Random(k)
                if e < 0.5:                      # schegge scure
                    for q in range(9):
                        ang = rnd.uniform(0, math.tau)
                        sp = rnd.uniform(150, 380)
                        px = cx_ + math.cos(ang) * sp * e
                        py = cy_ + math.sin(ang) * sp * e + 500 * e * e
                        blob(c, px, py, rnd.uniform(4, 8) * (1 - e / 0.5))
                    c.set_source_rgba(0.16, 0.16, 0.25, 1 - e / 0.5)
                    c.fill()
            # punti che salgono
            if e < 0.7:
                cx_, cy_ = ninja_center(NINJAS[sw[1][-1]])
                label = "+10" if len(sw[1]) == 1 else "+25  x2!"
                al = 1 - max(0.0, e - 0.4) / 0.3
                c.select_font_face("Arial Black", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                c.set_font_size(40)
                tx = cx_ - (40 if len(sw[1]) == 1 else 180)
                ty = cy_ - 60 - 110 * e
                c.move_to(tx, ty)
                c.text_path(label)
                c.set_source_rgba(*INK, al)
                c.set_line_width(7)
                c.stroke_preserve()
                c.set_source_rgba(1, 0.88, 0.3, al)
                c.fill()


def slash_pose(t):
    """Fotogramma del colpo di spada del samurai (0.26 s dopo ogni taglio)."""
    for sw in SWIPES:
        e = t - sw[0]
        if 0 <= e < 0.26:
            a, b, _ = swipe_line(sw)
            return min(int(e / 0.26 * 4), 3), (b[0] - a[0]) > 0
    return None

# ------------------------------------------------------------------ samurai
def smooth(a, b, t):
    k = min(max((t - a) / (b - a), 0.0), 1.0)
    return k * k * (3 - 2 * k)


def runner_lat(t):
    a, b, c_, d = DODGE
    return smooth(a, b, t) - smooth(c_, d, t)


def runner(c, t, i):
    lat = runner_lat(t)
    x, y = proj(lat, 0)
    a, b, c_, d = DODGE
    vel = (runner_lat(t + 0.02) - runner_lat(t - 0.02)) / 0.04
    lean = max(-0.14, min(0.14, vel * 0.05))
    jt = t - JUMP_T0
    if 0 <= jt < JUMP_LEN:
        k = jt / JUMP_LEN
        lift = 130 * 4 * k * (1 - k)
        shadow(c, x, y, 70 * (1 - lift / 400))
        fr = 0 if k < 0.15 else (1 if k < 0.55 else 2)
        draw_sprite(c, "samurai_jump", fr, x, y - lift, 3.3, 60, 76, foot_pad=7, frame_w=432)
    elif slash_pose(t) is not None:
        fr, fl = slash_pose(t)
        shadow(c, x, y, 70)
        draw_sprite(c, "samurai_slash", fr, x, y, 3.3, 60, 76, foot_pad=7, frame_w=432, flip=fl)
    else:
        shadow(c, x, y, 70)
        fr = int(i * 0.6) % 6
        draw_sprite(c, "samurai_run", fr, x, y, 3.3, 60, 76, foot_pad=7, frame_w=432, rot=lean)



# ------------------------------------------------------------------ prima persona
STEP = 0.375                 # un passo ogni 0.375 s (16 passi nel ciclo di 6 s)


def camera(t):
    """Corsia, altezza degli occhi, ondeggio verticale e rollio della testa."""
    lat = runner_lat(t)
    lift = 0.0
    jt = t - JUMP_T0
    if 0 <= jt < JUMP_LEN:
        k = jt / JUMP_LEN
        lift = 150 * 4 * k * (1 - k)
    ph = t / STEP
    bob = 9 * abs(math.sin(math.pi * ph)) if lift == 0 else 0.0
    vel = (runner_lat(t + 0.02) - runner_lat(t - 0.02)) / 0.04
    roll = 0.012 * math.sin(math.pi * ph) - vel * 0.035
    return lat, EYE + lift + bob * 0.6, -bob, roll


def speed_lines(c, t):
    rnd = random.Random(21)
    c.save()
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for q in range(34):
        ang = rnd.uniform(0, math.tau)
        ph = rnd.random()
        k = (t * 2.0 + ph) % 1.0                       # 12 giri esatti in 6 s
        r0 = 330 + 700 * k * k
        ln = 60 + 220 * k
        al = 0.32 * math.sin(math.pi * k)
        x0, y0 = CX + math.cos(ang) * r0, HY + math.sin(ang) * r0 * 1.2
        x1, y1 = CX + math.cos(ang) * (r0 + ln), HY + math.sin(ang) * (r0 + ln) * 1.2
        c.move_to(x0, y0)
        c.line_to(x1, y1)
        c.set_source_rgba(1, 0.98, 0.9, al)
        c.set_line_width(2 + 3 * k)
        c.stroke()
    c.restore()


def katana(c, t):
    """Mano destra con la katana in basso a destra; nei tagli spazza lo schermo."""
    ph = t / STEP
    bx = 8 * math.sin(math.pi * ph)
    by = 14 * abs(math.sin(math.pi * ph))
    px, py, ang = 540 + bx, 1060 - by, -1.85           # impugnatura e direzione della lama
    trail = None
    for sw in SWIPES:
        e = t - (sw[0] - 0.06)
        if 0 <= e < 0.36:
            a, b, _ = swipe_line(sw)
            right = b[0] > a[0]
            k = min(1.0, e / 0.2)
            k = 1 - (1 - k) ** 3
            back = max(0.0, (e - 0.2) / 0.16)           # torna in guardia
            a0, a1 = (-2.75, -0.45) if right else (-0.45, -2.75)
            x0, x1 = (260, 560) if right else (560, 240)
            ang_s = a0 + (a1 - a0) * k
            px_s = x0 + (x1 - x0) * k
            py_s = 1060 - 60 * math.sin(math.pi * k)
            ang = ang_s + (ang - ang_s) * back
            px = px_s + (px - px_s) * back
            py = py_s + (py - py_s) * back
            if back == 0:
                trail = (px, py, a0, ang_s)
    if trail:                                           # mezzaluna bianca del fendente
        tx, ty, a0, a1 = trail
        lo, hi = min(a0, a1), max(a0, a1)
        c.move_to(tx + math.cos(lo) * 300, ty + math.sin(lo) * 300)
        c.arc(tx, ty, 470, lo, hi)
        c.arc_negative(tx, ty, 300, hi, lo)
        c.close_path()
        g = cairo.RadialGradient(tx, ty, 300, tx, ty, 470)
        g.add_color_stop_rgba(0, 0.8, 0.92, 1, 0.0)
        g.add_color_stop_rgba(0.8, 0.9, 0.97, 1, 0.3)
        g.add_color_stop_rgba(1, 1, 1, 1, 0.6)
        c.set_source(g)
        c.fill()
    katana_fp.draw(c, px, py, ang)


def frame(i):
    t = i / FPS
    dist = SPEED * t
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(surf)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    CAM[0], CAM[1], dy, roll = camera(t)
    c.save()
    c.translate(CX, HY + dy)
    c.rotate(roll)
    c.translate(-CX, -HY)
    background(c)
    ground(c, dist)
    ground_decals(c, dist)

    things = [(tr["z"], "tree", tr) for tr in world_items(TREES, dist)]
    things += [(b["z"], "side", b) for b in world_items(SIDE, dist)]
    for n in NINJAS:
        st = ninja_state(n, t)
        if st is not None:
            things.append((st[0], "ninja", n))
    things = [e for e in things if e[0] > NEAR]
    things.sort(key=lambda e: -e[0])
    done = True
    for z, kind, obj in things:
        if not done and z <= 0:
            runner(c, t, i)
            done = True
        if kind == "tree":
            tree(c, obj)
        elif kind == "side":
            side_stuff(c, obj)
        elif kind == "ninja":
            draw_ninja(c, obj, t)
    swipe_fx(c, t)
    c.restore()
    light_shafts(c, t)
    canopy(c, t)
    speed_lines(c, t)
    particles(c, t)
    katana(c, t)
    vignette(c)
    buf = io.BytesIO()
    surf.write_to_png(buf)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:                          # prova: python render_bosco.py 30 80 ...
        ims = [frame(int(a)).resize((360, 640), Image.LANCZOS) for a in sys.argv[1:]]
        sheet = Image.new("RGB", (360 * len(ims), 640))
        for k, im in enumerate(ims):
            sheet.paste(im, (360 * k, 0))
        sheet.save(OUT / "prova.png")
        raise SystemExit
    frames = [frame(i) for i in range(NFR)]
    frames[92].save(OUT / "anteprima_prima_persona.png")
    small = [f.resize((360, 640), Image.LANCZOS) for f in frames]
    small[0].save(OUT / "anteprima_prima_persona.gif", save_all=True, append_images=small[1:],
                  duration=int(1000 / FPS), loop=0, optimize=False)
    print("ok", OUT)
