"""Piccola libreria di disegno vettoriale (cairo) per lo stile cartoon/anime di Ninja Guard.
Coordinate "logiche" (come i vecchi sprite); il rendering e' R volte piu' grande."""
import math
try:
    import cairocffi as cairo
except ImportError:  # su Windows pycairo include gia' la libreria Cairo (pip install pycairo)
    import cairo
import numpy as np
from PIL import Image

R = 3  # risoluzione di rendering rispetto alle coordinate logiche
INK = (0.09, 0.06, 0.15)
# Resa "ricca": sfumatura di volume, luce di riflesso sul bordo in alto a sinistra e
# contorno un filo piu' spesso. False = resa originale (identica a prima).
RICH = False


def C(h, a=1.0):
    if isinstance(h, tuple):
        return h if len(h) == 4 else (h[0], h[1], h[2], a)
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def shade_of(c, f=0.70):
    # ombra anime: piu' scura e leggermente spostata verso il blu/viola
    return (c[0] * f * 0.95, c[1] * f * 0.95, min(1, c[2] * f * 1.12 + 0.03), c[3])


def light_of(c, f=0.35):
    return (c[0] + (1 - c[0]) * f, c[1] + (1 - c[1]) * f, c[2] + (1 - c[2]) * f, c[3])


class Art:
    def __init__(self, w, h, res=R, pad=0):
        # `pad`: margine trasparente (in unita' logiche) su ogni lato, cosi' contorni,
        # code e aloni che escono dal riquadro w x h non vengono tagliati.
        # Le coordinate di disegno restano quelle del riquadro w x h.
        self.w, self.h, self.res, self.pad = w, h, res, pad
        self.surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, int((w + 2 * pad) * res), int((h + 2 * pad) * res))
        self.c = cairo.Context(self.surf)
        self.c.scale(res, res)
        self.c.translate(pad, pad)
        self.c.set_line_join(cairo.LINE_JOIN_ROUND)
        self.c.set_line_cap(cairo.LINE_CAP_ROUND)

    # ---- tracciati -------------------------------------------------
    def p_ell(self, cx, cy, rx, ry=None):
        ry = rx if ry is None else ry
        c = self.c
        c.save(); c.translate(cx, cy); c.scale(rx, ry); c.new_sub_path(); c.arc(0, 0, 1, 0, math.tau); c.restore()

    def p_poly(self, pts, smooth=0.0):
        c = self.c
        n = len(pts)
        if smooth <= 0:
            c.move_to(*pts[0])
            for p in pts[1:]:
                c.line_to(*p)
            c.close_path()
            return
        # curva morbida tra i punti (Catmull-Rom chiusa)
        c.move_to(*pts[0])
        for i in range(n):
            p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
            t = smooth
            c1 = (p1[0] + (p2[0] - p0[0]) * t / 3 * 1.0, p1[1] + (p2[1] - p0[1]) * t / 3 * 1.0)
            c2 = (p2[0] - (p3[0] - p1[0]) * t / 3 * 1.0, p2[1] - (p3[1] - p1[1]) * t / 3 * 1.0)
            c.curve_to(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
        c.close_path()

    def p_cap(self, a, b, w):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1e-6
        ang = math.atan2(dy, dx)
        r = w / 2
        c = self.c
        c.new_sub_path()
        c.arc(a[0], a[1], r, ang + math.pi / 2, ang + 3 * math.pi / 2)
        c.arc(b[0], b[1], r, ang - math.pi / 2, ang + math.pi / 2)
        c.close_path()

    def p_rr(self, x, y, w, h, r):
        c = self.c
        r = min(r, w / 2, h / 2)
        c.new_sub_path()
        c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        c.close_path()

    # ---- riempimenti -------------------------------------------------
    def shape(self, path, base, ink=INK, lw=0.9, cel=True, shade=None, dx=-1.1, dy=-1.3):
        """Riempie con ombra cel-shading (mezzaluna scura in basso a destra) e contorno."""
        c = self.c
        base = C(base)
        c.save()
        c.new_path()
        path()
        c.set_source_rgba(*base)
        c.fill_preserve()
        if cel:
            c.clip()
            c.set_source_rgba(*(shade or shade_of(base)))
            c.paint()
            c.save()
            c.translate(dx, dy)
            c.new_path()
            path()
            c.set_source_rgba(*base)
            c.fill()
            c.restore()
            if RICH:
                # volume: piu' chiaro in alto, piu' scuro in basso
                x0, y0, x1, y1 = c.clip_extents()
                g = cairo.LinearGradient(0, y0, 0, y1)
                lt, dk = light_of(base, 0.32), shade_of(base, 0.78)
                g.add_color_stop_rgba(0.0, lt[0], lt[1], lt[2], 0.6)
                g.add_color_stop_rgba(0.45, base[0], base[1], base[2], 0.0)
                g.add_color_stop_rgba(1.0, dk[0], dk[1], dk[2], 0.55)
                c.set_source(g)
                c.paint()
                # luce di riflesso: sottile falce chiara sul bordo in alto a sinistra
                c.push_group()
                hl = light_of(base, 0.6)
                c.set_source_rgba(hl[0], hl[1], hl[2], 1.0)
                c.paint()
                c.translate(-dx * 0.95, -dy * 0.95)
                c.new_path()
                path()
                c.set_operator(cairo.OPERATOR_CLEAR)
                c.fill()
                c.pop_group_to_source()
                c.paint_with_alpha(0.9)
        c.restore()
        c.new_path()
        if ink is not None and lw > 0:
            c.save()
            c.new_path()
            path()
            c.set_source_rgba(*C(ink))
            c.set_line_width(lw * (1.15 if RICH else 1.0))
            c.stroke()
            c.restore()

    def ell(self, cx, cy, rx, ry=None, col="#fff", **k):
        self.shape(lambda: self.p_ell(cx, cy, rx, ry), col, **k)

    def poly(self, pts, col, smooth=0.0, **k):
        self.shape(lambda: self.p_poly(pts, smooth), col, **k)

    def cap(self, a, b, w, col, **k):
        self.shape(lambda: self.p_cap(a, b, w), col, **k)

    def rr(self, x, y, w, h, r, col, **k):
        self.shape(lambda: self.p_rr(x, y, w, h, r), col, **k)

    def line(self, a, b, col, w=1.0, cap=True):
        c = self.c
        c.save()
        c.move_to(*a); c.line_to(*b)
        c.set_source_rgba(*C(col)); c.set_line_width(w)
        c.stroke(); c.restore()

    def curve(self, pts, col, w=1.0):
        c = self.c
        c.save()
        c.move_to(*pts[0]); c.curve_to(*pts[1], *pts[2], *pts[3])
        c.set_source_rgba(*C(col)); c.set_line_width(w); c.stroke(); c.restore()

    def glow(self, cx, cy, r, col, a=0.6):
        c = self.c
        col = C(col)
        g = cairo.RadialGradient(cx, cy, 0, cx, cy, r)
        g.add_color_stop_rgba(0, col[0], col[1], col[2], a)
        g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        c.save(); c.set_source(g); c.arc(cx, cy, r, 0, math.tau); c.fill(); c.restore()

    def vgrad(self, stops, y0, y1, x0=0, x1=None, path=None):
        """Rettangolo (o tracciato) con gradiente verticale: stops=[(pos,colore),...]."""
        c = self.c
        g = cairo.LinearGradient(0, y0, 0, y1)
        for pos, col in stops:
            g.add_color_stop_rgba(pos, *C(col))
        c.save(); c.set_source(g)
        if path:
            path()
        else:
            c.rectangle(x0, y0, (self.w if x1 is None else x1) - x0, y1 - y0)
        c.fill(); c.restore()

    def image(self):
        self.surf.flush()
        buf = np.frombuffer(self.surf.get_data(), np.uint8).reshape(self.surf.get_height(), self.surf.get_width(), 4).astype(np.float32)
        a = buf[..., 3:4] / 255.0
        rgb = np.where(a > 0, buf[..., :3] / np.maximum(a, 1e-6), 0)[..., ::-1]
        out = np.concatenate([np.clip(rgb, 0, 255), buf[..., 3:4]], axis=2).astype(np.uint8)
        return Image.fromarray(out, "RGBA")
