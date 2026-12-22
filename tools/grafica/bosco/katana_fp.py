"""Katana e braccia in prima persona (presa a due mani), stile cartoon a contorno spesso.

Coordinate locali della spada: asse x lungo la lama (punta verso +x), origine sulla tsuba,
y positivo = lato del filo (ha), y negativo = dorso (mune).
"""
import math

import cairo

INK = (0.07, 0.07, 0.06)


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def fs(c, col, lw, ink=INK):
    c.set_source_rgb(*col)
    c.fill_preserve()
    c.set_source_rgb(*ink)
    c.set_line_width(lw)
    c.stroke()


BLADE_L = 640.0       # dalla tsuba alla punta
YOKOTE = 560.0        # inizio della punta (kissaki)
TSUKA_L = 250.0       # impugnatura
SCALE = 0.72
SORI = 78.0           # curvatura ben visibile (esagerata in stile cartoon)


def _curve(x):
    """Curvatura (sori): la lama si incurva verso il dorso andando alla punta."""
    u = max(x, 0.0) / BLADE_L
    return -SORI * u * u


def _width(x):
    return 36.0 - 10.0 * (x / YOKOTE)


def _blade_pts(x0, x1, frac, n=24):
    """Punti lungo la lama a una frazione della larghezza (0 = dorso, 1 = filo)."""
    pts = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        w = _width(x)
        pts.append((x, _curve(x) - w / 2 + w * frac))
    return pts


def _poly(c, pts, move=True):
    for i, p in enumerate(pts):
        if i == 0 and move:
            c.move_to(*p)
        else:
            c.line_to(*p)


def _slope(x):
    return -2.0 * SORI * max(x, 0.0) / (BLADE_L * BLADE_L)


def _tip_pts(n=10):
    """Dorso oltre lo yokote: prosegue la curva e scende appena verso la punta."""
    wy = _width(YOKOTE)
    pts = []
    for i in range(1, n + 1):
        x = YOKOTE + (BLADE_L - YOKOTE) * i / n
        k = (x - YOKOTE) / (BLADE_L - YOKOTE)
        pts.append((x, _curve(x) - wy / 2 + wy * 0.18 * k * k))
    return pts


def _silhouette(c):
    back = _blade_pts(18, YOKOTE, 0.0)
    edge = _blade_pts(18, YOKOTE, 1.0)
    tp = _tip_pts()
    tip = tp[-1]
    ye = edge[-1]
    _poly(c, back)
    _poly(c, tp, move=False)
    c.line_to(*tip)
    # ritorno: dalla punta al filo (percorso inverso del kissaki)
    d = tip[0] - ye[0]
    m = _slope(ye[0])
    c.curve_to(tip[0] - d * 0.18, tip[1] + 6, ye[0] + d * 0.45, ye[1] + d * 0.45 * m, *ye)
    _poly(c, list(reversed(edge)), move=False)
    c.close_path()
    return back, edge, tip, ye


def blade(c, lw):
    blw = lw * 1.3                                   # contorno piu' spesso della lama
    # alone chiaro e sottile dietro la lama: la stacca dal fogliame
    _silhouette(c)
    c.set_source_rgba(1, 1, 0.94, 0.35)
    c.set_line_width(20)
    c.stroke()
    back, edge, tip, ye = _silhouette(c)
    fs(c, hexc("#e2ebf2"), blw)
    c.save()
    _silhouette(c)
    c.clip()
    # shinogi-ji (fascia vicino al dorso, scura: crea contrasto col filo chiaro)
    ridge = _blade_pts(18, YOKOTE, 0.36)
    _poly(c, [(x, y - 40) for x, y in back])
    _poly(c, [(BLADE_L + 40, _curve(BLADE_L) - 40)], move=False)
    _poly(c, [(BLADE_L + 40, tip[1] + 1)], move=False)
    _poly(c, list(reversed(ridge)), move=False)
    c.close_path()
    c.set_source_rgb(*hexc("#6f8499"))
    c.fill()
    _poly(c, _blade_pts(80, YOKOTE - 60, 0.16, 12))      # riflesso sul dorso scuro
    c.set_source_rgba(0.75, 0.84, 0.92, 0.8)
    c.set_line_width(3)
    c.stroke()
    # hamon: zona temprata bianca e ondulata lungo il filo
    wav = []
    for i in range(0, 61):
        x = 22 + (YOKOTE - 22) * i / 60
        w = _width(x)
        frac = 0.66 + 0.09 * math.sin(x / 15.0) + 0.04 * math.sin(x / 5.3)
        wav.append((x, _curve(x) - w / 2 + w * frac))
    _poly(c, wav)
    c.line_to(BLADE_L + 40, tip[1] + 4)
    c.line_to(BLADE_L + 40, tip[1] + 80)
    c.line_to(wav[0][0], wav[0][1] + 80)
    c.close_path()
    c.set_source_rgb(1, 1, 1)
    c.fill()
    _poly(c, wav)
    c.set_source_rgb(*hexc("#a9bccd"))
    c.set_line_width(2.4)
    c.stroke()
    # linea della costola (shinogi) fino alla punta, e yokote
    _poly(c, ridge)
    c.line_to(*tip)
    c.set_source_rgb(*hexc("#3f5163"))
    c.set_line_width(3)
    c.stroke()
    w = _width(YOKOTE)
    c.move_to(YOKOTE, _curve(YOKOTE) - w / 2 + w * 0.36)
    c.line_to(YOKOTE + 3, _curve(YOKOTE) + w / 2)
    c.stroke()
    _poly(c, _blade_pts(60, YOKOTE - 30, 0.52, 14))      # riflesso di luce lungo il centro
    c.set_source_rgba(1, 1, 1, 1)
    c.set_line_width(4.5)
    c.stroke()
    c.restore()
    _silhouette(c)
    c.set_source_rgb(*INK)
    c.set_line_width(blw)
    c.stroke()


def fittings(c, lw):
    gold, gold_d = hexc("#e0b54a"), hexc("#a77c22")
    # habaki (collarino di rame dorato)
    c.move_to(4, -17)
    c.line_to(26, -16)
    c.line_to(26, 15)
    c.line_to(4, 17)
    c.close_path()
    fs(c, gold, lw * 0.8)
    c.set_source_rgb(*gold_d)
    c.set_line_width(2.5)
    for q in range(3):
        c.move_to(9 + q * 5, -14)
        c.line_to(13 + q * 5, 13)
    c.stroke()
    # seppa e tsuba (guardia rotonda in ferro, vista di sbieco) con bordo dorato
    c.rectangle(-3, -26, 7, 52)
    fs(c, gold, lw * 0.6)
    c.save()
    c.scale(15, 50)
    c.arc(0, 0, 1, 0, math.tau)
    c.restore()
    fs(c, hexc("#3b3a40"), lw)
    c.save()
    c.scale(10, 42)
    c.arc(0, 0, 1, 0, math.tau)
    c.restore()
    c.set_source_rgb(*hexc("#55545c"))
    c.fill()
    c.save()                         # due finestrelle traforate (sukashi)
    for sy in (-1, 1):
        c.save()
        c.translate(0, sy * 27)
        c.scale(4, 8)
        c.arc(0, 0, 1, 0, math.tau)
        c.restore()
    c.set_source_rgb(*INK)
    c.fill()
    c.restore()
    c.save()
    c.scale(15, 50)
    c.arc(0, 0, 1, 0, math.tau)
    c.restore()
    c.set_source_rgb(*gold_d)
    c.set_line_width(3)
    c.stroke()


def tsuka(c, lw):
    gold, gold_d = hexc("#e0b54a"), hexc("#a77c22")
    x0, x1 = -10, -TSUKA_L
    # sagoma con leggero restringimento al centro
    c.move_to(x0 - 6, -19)
    c.curve_to(-110, -16, -160, -16, x1, -18)
    c.line_to(x1, 18)
    c.curve_to(-160, 16, -110, 16, x0 - 6, 19)
    c.close_path()
    fs(c, hexc("#efe8d8"), lw)                       # samegawa (pelle di razza) bianca
    # avvolgimento in seta (tsuka-ito) a incroci: lascia vedere rombi bianchi
    n = 8
    step = (TSUKA_L - 40) / n
    for q in range(n):
        xa = -30 - q * step
        xb = xa - step
        xm = (xa + xb) / 2
        for sgn in (-1, 1):
            c.move_to(xa, sgn * 18)
            c.line_to(xm + step * 0.18, sgn * 3)
            c.line_to(xm - step * 0.18, sgn * 3)
            c.line_to(xb, sgn * 18)
            c.close_path()
            c.set_source_rgb(*hexc("#1f2748"))
            c.fill_preserve()
            c.set_source_rgb(*INK)
            c.set_line_width(2)
            c.stroke()
        c.move_to(xa + 2, -14)                         # riflesso sulla seta
        c.line_to(xm + step * 0.12, -4)
        c.set_source_rgb(*hexc("#4e5c92"))
        c.set_line_width(3)
        c.stroke()
    # menuki (ornamento dorato sotto l'avvolgimento)
    c.save()
    c.translate(-118, 0)
    c.scale(14, 7)
    c.arc(0, 0, 1, 0, math.tau)
    c.restore()
    fs(c, gold, 2.5)
    # fuchi (collare) e kashira (pomolo)
    c.rectangle(-30, -20, 22, 40)
    fs(c, hexc("#3b3a40"), lw * 0.8)
    c.rectangle(-30, -20, 22, 6)
    c.set_source_rgb(*gold)
    c.fill()
    c.move_to(x1, -20)
    c.line_to(x1 - 16, -17)
    c.curve_to(x1 - 26, -10, x1 - 26, 10, x1 - 16, 17)
    c.line_to(x1, 20)
    c.close_path()
    fs(c, hexc("#3b3a40"), lw * 0.8)
    c.move_to(x1 - 4, -14)
    c.line_to(x1 - 4, 14)
    c.set_source_rgb(*gold_d)
    c.set_line_width(3)
    c.stroke()


def hand(c, x, lw, front=True):
    """Pugno chiuso attorno all'impugnatura, visto dal dorso.

    Il dorso della mano copre il manico; dalle nocche spuntano solo le prime falangi,
    corte e in scorcio, che girano oltre il bordo del manico. Il pollice e' steso
    lungo il manico verso la tsuba.
    """
    skin, skin_d, skin_l = hexc("#e9b98f"), hexc("#c48a63"), hexc("#f8d8b8")
    shade = hexc("#b97b55")
    flw = lw * 0.75
    # ombra di contatto sul manico, ai due lati del pugno
    for sx in (-1, 1):
        g = cairo.LinearGradient(x + sx * 40, 0, x + sx * 58, 0)
        g.add_color_stop_rgba(0, 0, 0, 0, 0.45)
        g.add_color_stop_rgba(1, 0, 0, 0, 0.0)
        c.rectangle(min(x + sx * 40, x + sx * 58), -19, 18, 38)
        c.set_source(g)
        c.fill()
    # (centro, larghezza, cima): mignolo verso il pomolo, indice verso la tsuba
    fingers = [(-28, 16, -24), (-11, 18, -28), (8, 19, -30), (27, 18, -28)]

    def finger_path(fx, w, top):
        l, r = fx - w / 2, fx + w / 2
        c.move_to(l, -6)
        c.curve_to(l - 1, top + 8, l + 2, top, fx, top)
        c.curve_to(r - 2, top, r + 1, top + 8, r, -6)
        c.close_path()

    for f, w, top in fingers:
        fx = x + f
        finger_path(fx, w, top)
        c.set_source_rgb(*skin)
        c.fill()
        c.save()                                    # la punta gira dietro: in ombra
        finger_path(fx, w, top)
        c.clip()
        g = cairo.LinearGradient(0, top, 0, top + 14)
        g.add_color_stop_rgb(0, *shade)
        g.add_color_stop_rgba(1, *shade, 0)
        c.rectangle(fx - 20, top - 2, 40, 16)
        c.set_source(g)
        c.fill()
        c.move_to(fx - w / 2 + 3, -8)                 # luce sul fianco del dito
        c.line_to(fx - w / 2 + 3, top + 9)
        c.set_source_rgb(*skin_l)
        c.set_line_width(3)
        c.stroke()
        c.restore()
        finger_path(fx, w, top)
        c.set_source_rgb(*INK)
        c.set_line_width(flw)
        c.stroke()

    # dorso della mano: copre il manico, nocche in alto, polso in basso
    knuck = [(x + f, w) for f, w, _ in fingers]
    c.move_to(x - 39, -6)
    for fx, w in knuck:
        c.curve_to(fx - w / 2, -16, fx + w / 2, -16, fx + w / 2 + 0.5, -6)
    c.curve_to(x + 42, 10, x + 42, 44, x + 30, 66)
    c.line_to(x - 22, 66)
    c.curve_to(x - 38, 48, x - 42, 18, x - 39, -6)
    c.close_path()
    fs(c, skin, lw)
    c.set_source_rgb(*skin_l)                       # luce sulle nocche
    c.set_line_width(4)
    for fx, w in knuck:
        c.move_to(fx - w / 2 + 4, -8)
        c.curve_to(fx - 2, -12, fx + 2, -12, fx + w / 2 - 4, -9)
        c.stroke()
    c.move_to(x - 30, 6)                            # luce sul bordo del dorso
    c.curve_to(x - 33, 24, x - 30, 42, x - 20, 56)
    c.set_line_width(5)
    c.stroke()
    c.set_source_rgb(*skin_d)                       # tendini
    c.set_line_width(2.2)
    for fx, w in knuck[1:]:
        d = fx - x
        c.move_to(x + d * 0.6, 54)
        c.curve_to(x + d * 0.75, 36, x + d * 0.95, 14, x + d, 2)
        c.stroke()
    # pollice steso lungo il manico verso la tsuba
    c.move_to(x + 30, 6)
    c.curve_to(x + 38, 2, x + 46, 0, x + 52, 1)
    c.curve_to(x + 60, 2, x + 61, 15, x + 53, 16)
    c.curve_to(x + 46, 17, x + 40, 22, x + 36, 30)
    c.close_path()
    fs(c, skin, flw)
    c.move_to(x + 48, 3)                            # unghia
    c.curve_to(x + 55, 1, x + 58, 6, x + 57, 11)
    c.curve_to(x + 53, 12, x + 48, 10, x + 48, 3)
    c.close_path()
    fs(c, skin_l, 2.2, skin_d)
    c.move_to(x + 34, 9)
    c.curve_to(x + 38, 6, x + 42, 5, x + 46, 5)
    c.set_source_rgb(*skin_l)
    c.set_line_width(3)
    c.stroke()


def arm(c, sh, wr, lw, sleeve_side=1):
    """Braccio dalla spalla (fuori schermo) al polso: manica larga del kimono, parabraccio scuro."""
    sx, sy = sh
    wx, wy = wr
    dx, dy = wx - sx, wy - sy
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux

    def P(t, off):
        return sx + ux * L * t + nx * off, sy + uy * L * t + ny * off
    # avambraccio con tekko (parabraccio) blu scuro e lacci
    pts = [P(0.42, -36), P(0.97, -27), P(0.97, 27), P(0.42, 36)]
    _poly(c, pts)
    c.close_path()
    fs(c, hexc("#22304f"), lw)
    c.set_source_rgb(*hexc("#e0b54a"))
    c.set_line_width(3)
    for k in range(4):
        t0 = 0.56 + k * 0.1
        a, b = P(t0, -30 + k * 2), P(t0 + 0.07, 28 - k * 2)
        c.move_to(*a)
        c.line_to(*b)
        a, b = P(t0, 30 - k * 2), P(t0 + 0.07, -28 + k * 2)
        c.move_to(*a)
        c.line_to(*b)
    c.stroke()
    # polsino bianco
    pts = [P(0.93, -29), P(1.0, -28), P(1.0, 28), P(0.93, 29)]
    _poly(c, pts)
    c.close_path()
    fs(c, hexc("#ece6d8"), lw * 0.8)
    # manica larga (kimono blu) con bordo, che ondeggia
    pts = [P(-0.1, -78), P(0.42, -62), P(0.48, -30), P(0.5, 40), P(0.42, 86), P(-0.1, 100)]
    c.move_to(*pts[0])
    c.curve_to(*P(0.15, -86), *P(0.35, -70), *pts[1])
    c.curve_to(*P(0.46, -50), *P(0.49, -38), *pts[2])
    c.line_to(*pts[3])
    c.curve_to(*P(0.49, 60), *P(0.47, 76), *pts[4])
    c.line_to(*pts[5])
    c.close_path()
    fs(c, hexc("#2e5fb0"), lw)
    c.move_to(*P(0.05, -68))
    c.curve_to(*P(0.2, -72), *P(0.36, -58), *P(0.42, -40))
    c.set_source_rgb(*hexc("#4f82d4"))
    c.set_line_width(12)
    c.stroke()
    c.move_to(*P(0.08, 84))
    c.curve_to(*P(0.25, 84), *P(0.38, 72), *P(0.44, 52))
    c.set_source_rgb(*hexc("#1f4588"))
    c.set_line_width(14)
    c.stroke()
    # orlo chiaro della manica
    c.move_to(*P(0.47, -34))
    c.line_to(*P(0.49, 42))
    c.set_source_rgb(*hexc("#ece6d8"))
    c.set_line_width(7)
    c.stroke()


R_HAND_X, L_HAND_X = -62.0, -188.0


def to_screen(px, py, ang, lx, ly, k=SCALE):
    ca, sa = math.cos(ang), math.sin(ang)
    return px + (lx * ca - ly * sa) * k, py + (lx * sa + ly * ca) * k


def draw(c, px, py, ang, scale=SCALE):
    """Disegna braccia, katana e mani. (px, py) = tsuba sullo schermo, ang = direzione della lama."""
    lw = 5.5
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    wr_r = to_screen(px, py, ang, R_HAND_X, 50, scale)
    wr_l = to_screen(px, py, ang, L_HAND_X, 50, scale)
    # braccio sinistro (dalla spalla sinistra, in basso al centro) e destro (in basso a destra)
    c.save()
    c.translate(*wr_l)
    c.scale(scale, scale)
    c.translate(-wr_l[0], -wr_l[1])
    arm(c, (wr_l[0] - 330, wr_l[1] + 380), wr_l, lw, 1)
    c.restore()
    c.save()
    c.translate(*wr_r)
    c.scale(scale, scale)
    c.translate(-wr_r[0], -wr_r[1])
    arm(c, (wr_r[0] + 300, wr_r[1] + 420), wr_r, lw, -1)
    c.restore()
    c.save()
    c.translate(px, py)
    c.rotate(ang)
    c.scale(scale, scale)
    tsuka(c, lw)
    blade(c, lw)
    fittings(c, lw)
    hand(c, L_HAND_X, lw)
    hand(c, R_HAND_X, lw)
    c.restore()


if __name__ == "__main__":
    import sys
    from pathlib import Path
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 720, 1280)
    c = cairo.Context(surf)
    c.set_source_rgb(0.55, 0.62, 0.45)
    c.paint()
    draw(c, 520, 1100, -1.95, 1.0)
    surf.write_to_png(sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent.parent / "prova_katana.png"))
