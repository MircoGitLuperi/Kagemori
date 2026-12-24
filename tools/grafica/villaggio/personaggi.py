"""Capitolo 3 (il villaggio): Erede e scagnozzi dell'Ombra Rossa, stile cartoon atletico.

Ogni file e' una striscia orizzontale di 3 fotogrammi, piedi in basso al centro, personaggio
girato verso DESTRA (il gioco lo specchia quando serve).
  erede_idle / erede_punch_dx / erede_punch_sx / erede_kick / erede_hurt
  scagnozzo / scagnozzo_corazzato / scagnozzo_veloce / ninja_lanciatore
     (scagnozzi: 0 = corsa, 1 = carica, 2 = colpo)

Uso:  python personaggi.py      scrive gli scagnozzi in assets/capitolo3_villaggio/
      (le strisce erede_* disegnate da codice vanno solo in anteprime/: nel gioco c'e' l'Erede dell'utente, vedi erede_utente.py)
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]                  # Kagemori/tools (art.py)
sys.path.insert(0, str(TOOLS))
from art import Art, C, cairo  # noqa: E402
from PIL import Image  # noqa: E402

OUT = HERE.parents[2] / "assets" / "capitolo3_villaggio"
PROVE = HERE / "anteprime"   # la mia vecchia Erede (scartata: nel gioco c'e' quella dell'utente)
FW, FH = 150, 150          # fotogramma logico
RES = 3                    # 450 x 450 px per fotogramma
GROUND = 147
INK = "#161225"
LW = 2.1


def lerp(p, q, t):
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


def add(p, q, k=1.0):
    return (p[0] + q[0] * k, p[1] + q[1] * k)


def norm(v):
    L = math.hypot(*v) or 1e-6
    return (v[0] / L, v[1] / L)


def limb_pts(a, b, ra, rb, n=8):
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    pts = []
    for i in range(n + 1):
        t = ang - math.pi / 2 + math.pi * i / n
        pts.append((b[0] + rb * math.cos(t), b[1] + rb * math.sin(t)))
    for i in range(n + 1):
        t = ang + math.pi / 2 + math.pi * i / n
        pts.append((a[0] + ra * math.cos(t), a[1] + ra * math.sin(t)))
    return pts


class Pen:
    def __init__(self, a, dark=0.0):
        self.a, self.c = a, a.c
        self.dark = dark      # 0..1: parti lontane piu' scure

    def col(self, h):
        c = C(h)
        k = 1.0 - 0.22 * self.dark
        return (c[0] * k, c[1] * k, min(1.0, c[2] * k + 0.02 * self.dark), c[3])

    def fill(self, path, base, lw=LW, shade=True):
        self.a.shape(path, self.col(base), lw=lw, cel=shade, dx=-1.4, dy=-1.6)

    def poly(self, pts, base, smooth=0.0, **k):
        self.fill(lambda: self.a.p_poly(pts, smooth), base, **k)

    def ell(self, x, y, rx, ry, base, **k):
        self.fill(lambda: self.a.p_ell(x, y, rx, ry), base, **k)

    def limb(self, a, b, ra, rb, base, **k):
        self.poly(limb_pts(a, b, ra, rb), base, **k)

    def line(self, pts, col=INK, w=1.0):
        c = self.c
        c.save(); c.new_path(); c.move_to(*pts[0])
        for q in pts[1:]:
            c.line_to(*q)
        c.set_source_rgba(*C(col)); c.set_line_width(w); c.stroke(); c.restore()

    def swoosh(self, center, r, a0, a1, w=7.0, col="#ffffff"):
        """Scia bianca a mezzaluna del colpo."""
        c = self.c
        n = 18
        outer = [(center[0] + r * math.cos(a0 + (a1 - a0) * i / n), center[1] + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
        inner = []
        for i in range(n, -1, -1):
            t = i / n
            rr = r - w * math.sin(math.pi * t) ** 0.8
            a = a0 + (a1 - a0) * t
            inner.append((center[0] + rr * math.cos(a), center[1] + rr * math.sin(a)))
        c.save(); c.new_path(); self.a.p_poly(outer + inner, 0.0)
        c.set_source_rgba(*C(col, 0.85)); c.fill_preserve()
        c.set_source_rgba(*C("#bfe8ff", 0.9)); c.set_line_width(0.8); c.stroke(); c.restore()

    def lines_speed(self, x0, y0, n, length, dy, col="#ffffff", a=0.7):
        c = self.c
        for i in range(n):
            y = y0 + i * dy
            l = length * (0.6 + 0.4 * ((i * 37) % 5) / 4)
            c.save(); c.move_to(x0, y); c.line_to(x0 - l, y)
            c.set_source_rgba(*C(col, a)); c.set_line_width(1.6); c.stroke(); c.restore()


# ------------------------------------------------------------------ corpo generico
def build(p, s):
    """Dalla posa (anca, inclinazione, gomiti/mani, ginocchia/caviglie) ricava le articolazioni."""
    hip = p["hip"]
    lean = math.radians(p.get("lean", 0))
    tl = s["torso"]
    neck = (hip[0] + math.sin(lean) * tl, hip[1] - math.cos(lean) * tl)
    sw = s["shoulder"]
    J = dict(p)
    J["neck"] = neck
    J["sh_n"] = add(neck, (-sw * 0.62 * math.cos(lean), 4 - sw * 0.2 * math.sin(lean)))
    J["sh_f"] = add(neck, (sw * 0.42 * math.cos(lean), 3 + sw * 0.15 * math.sin(lean)))
    hw = s["hipw"]
    J["hip_n"] = add(hip, (-hw * 0.55, 1))
    J["hip_f"] = add(hip, (hw * 0.45, 0))
    ht = math.radians(p.get("head_tilt", 0)) + lean * 0.6
    J["head"] = add(neck, (math.sin(ht) * s["neck"] + 2, -math.cos(ht) * s["neck"]))
    J["head_ang"] = ht
    return J


def draw_leg(pen, s, hipp, knee, ankle, toe=(1.0, 0.05), near=True):
    pen.limb(hipp, knee, s["thigh"], s["knee"], s["legs"])
    pen.limb(knee, ankle, s["knee"], s["ankle"], s["legs"])
    if s.get("wrap"):
        a, b = lerp(knee, ankle, 0.62), ankle
        pen.limb(a, b, s["ankle"] + 0.8, s["ankle"] + 0.6, s["wrap"], lw=LW * 0.8)
        d = norm((b[0] - a[0], b[1] - a[1])); nrm = (-d[1], d[0])
        for t in (0.3, 0.62):
            m = lerp(a, b, t)
            pen.line([add(m, nrm, -s["ankle"] - 0.6), add(m, nrm, s["ankle"] + 0.6)], INK, 0.7)
    d = norm(toe)
    heel = add(ankle, (-d[0] * 2.5, -d[1] * 2.5 + 2.4))
    tip = add(ankle, (d[0] * 9.5, d[1] * 9.5 + 2.6))
    pen.limb(heel, tip, 3.4, 3.0, s["foot"])
    if s.get("sole"):
        pen.line([add(heel, (0, 3.2)), add(tip, (0, 3.0))], s["sole"], 1.6)


def draw_arm(pen, s, sh, el, ha, fist=True, sleeve_to=1.0):
    up = s["arm"]
    if s.get("sleeve"):
        pen.limb(sh, el, up + 0.6, up * 0.9, s["sleeve"])
        if sleeve_to > 1.0:
            pen.limb(el, ha, up * 0.85, s["fore"] + 0.8, s["sleeve"])
        else:
            pen.limb(el, ha, s["fore"], s["fore"] * 0.85, s["forearm"])
    else:
        pen.limb(sh, el, up, up * 0.85, s["upper"])
        pen.limb(el, ha, s["fore"], s["fore"] * 0.85, s["forearm"])
    if s.get("cuff"):
        a = lerp(el, ha, 0.62)
        pen.limb(a, ha, s["fore"] * 0.95 + 0.5, s["fore"] * 0.85 + 0.5, s["cuff"], lw=LW * 0.8)
    if fist:
        d = norm((ha[0] - el[0], ha[1] - el[1]))
        f = add(ha, d, 2.2)
        pen.ell(f[0], f[1], 4.6, 4.2, s["hand"])
        pen.line([add(f, (-1.5, -2.6)), add(f, (2.6, -0.8))], INK, 0.6)


def figure(a, p, s, extras):
    """Ordine: cose dietro, braccio e gamba lontani, gamba vicina, busto, testa, braccio vicino."""
    J = build(p, s)
    far, near = Pen(a, dark=1.0), Pen(a, dark=0.0)
    if "back" in extras:
        extras["back"](near, J)
    if "far_hand_item" in extras:
        extras["far_hand_item"](far, J)
    draw_arm(far, s, J["sh_f"], J["arm_f"][0], J["arm_f"][1], sleeve_to=s.get("sleeve_to", 1.0))
    draw_leg(far, s, J["hip_f"], J["leg_f"][0], J["leg_f"][1], p.get("toe_f", (1, 0.05)))
    draw_leg(near, s, J["hip_n"], J["leg_n"][0], J["leg_n"][1], p.get("toe_n", (1, 0.05)))
    s["torso_fn"](near, J, s)
    s["head_fn"](near, J, s, p)
    if "mid" in extras:
        extras["mid"](near, J)
    draw_arm(near, s, J["sh_n"], J["arm_n"][0], J["arm_n"][1], sleeve_to=s.get("sleeve_to", 1.0))
    if "front" in extras:
        extras["front"](near, J)
    return J


# ------------------------------------------------------------------ EREDE
ER = dict(
    torso=35, shoulder=20, hipw=13, neck=16,
    thigh=6.2, knee=4.8, ankle=3.6, arm=4.2, fore=3.7,
    legs="#2b3150", wrap="#efe7d6", foot="#efe9de", sole="#a8773e",
    sleeve="#c8344a", forearm="#f2c7a5", cuff="#efe7d6", hand="#f2c7a5",
    skin="#f2c7a5", kimono="#c8344a", collar="#f6efe0", obi="#e8b545", obi2="#b23048",
    hair="#221d33", ribbon="#e2323f",
)


def erede_torso(pen, J, s):
    sn, sf = J["sh_n"], J["sh_f"]
    hn, hf = J["hip_n"], J["hip_f"]
    neck = J["neck"]
    hem_n = add(lerp(hn, J["leg_n"][0], 0.42), (-5, 0))
    hem_f = add(lerp(hf, J["leg_f"][0], 0.42), (5, 0))
    wn, wf = add(lerp(sn, hn, 0.62), (2.5, 0)), add(lerp(sf, hf, 0.62), (-1.5, 0))
    body = [add(neck, (-4, -1)), add(sn, (-2, -1)), add(sn, (-2, 7)), wn, add(hn, (-3, 0)), hem_n,
            lerp(hem_n, hem_f, 0.5), hem_f, add(hf, (3, 0)), wf, add(sf, (2, 6)), add(sf, (1, -1)), add(neck, (5, -1))]
    pen.poly(body, s["kimono"], 0.25)
    # spacco del kimono e orlo chiaro
    mid = lerp(hem_n, hem_f, 0.55)
    pen.line([lerp(J["hip"], mid, 0.15), mid], INK, 1.0)
    pen.line([add(hem_n, (1, -1.2)), add(hem_f, (-1, -1.2))], "#f6efe0", 1.3)
    # colletto incrociato bianco
    v = lerp(neck, J["hip"], 0.42)
    pen.poly([add(neck, (-4.5, -0.5)), add(neck, (-1.5, -1)), add(v, (2.5, 0)), add(v, (0.5, 1.5))], s["collar"], lw=1.0)
    pen.poly([add(neck, (5, -0.5)), add(neck, (2, -1)), add(v, (0.5, 1)), add(v, (3.2, -0.5))], s["collar"], lw=1.0)
    # obi dorato con nodo
    o1, o2 = lerp(sn, hn, 0.66), lerp(sf, hf, 0.66)
    ob = [add(o1, (-1.5, -3.2)), add(o2, (1.8, -3.2)), add(o2, (1.6, 3.4)), add(o1, (-1.3, 3.4))]
    pen.poly(ob, s["obi"], lw=1.4)
    pen.line([lerp(ob[0], ob[3], 0.5), lerp(ob[1], ob[2], 0.5)], s["obi2"], 1.4)
    k = add(lerp(o1, o2, 0.1), (-2, 0))
    pen.poly([add(k, (0, -2)), add(k, (-5, -4.5)), add(k, (-6, 1)), add(k, (0, 2))], s["obi2"], lw=1.0)
    pen.poly([add(k, (-1, 1)), add(k, (-4, 8)), add(k, (-1.2, 8.5)), add(k, (1, 2))], s["obi2"], lw=1.0)


def erede_head(pen, J, s, p):
    h = J["head"]
    x, y = h
    hurt = p.get("face") == "hurt"
    shout = p.get("face") == "shout"
    # capelli dietro (coda bassa e massa dietro la nuca)
    pen.poly([(x - 12, y - 4), (x - 6, y - 12), (x + 4, y - 13), (x - 2, y + 6), (x - 9, y + 12), (x - 15, y + 5)], s["hair"], 0.7)
    # chignon con nastri rossi che svolazzano
    bx, by = x - 6, y - 14
    sway = p.get("ribbon", 0.0)
    for k, ang in ((0, 3.6 + sway), (1, 4.2 + sway * 0.6)):
        r0 = (bx - 3, by + 1)
        r1 = (r0[0] + 11 * math.cos(ang), r0[1] + 11 * math.sin(ang) + 6)
        r2 = (r1[0] + 4 * math.cos(ang + 0.8), r1[1] + 5)
        pen.poly([r0, (r0[0], r0[1] + 2.5), r2, r1], s["ribbon"], 0.4, lw=1.1)
    pen.ell(bx, by, 6.2, 5.6, s["hair"])
    pen.line([(bx - 4, by - 1.5), (bx + 3.5, by - 3)], "#4d4570", 1.0)
    pen.ell(bx - 4.2, by + 3.2, 2.2, 2.0, s["ribbon"], lw=1.0)
    # viso (3/4 verso destra) e orecchio
    face = [(x - 10, y - 6), (x - 5, y - 12), (x + 4, y - 12.5), (x + 10, y - 7), (x + 11.5, y + 1), (x + 9.5, y + 7),
            (x + 5, y + 11.5), (x - 0.5, y + 12), (x - 6.5, y + 8.5), (x - 10.5, y + 2)]
    pen.poly(face, s["skin"], 0.85)
    pen.ell(x - 5.5, y + 2.5, 2.4, 3.2, s["skin"], lw=1.2)
    # frangia a ciocche e ciocca davanti all'orecchio
    fr = [(x - 11.5, y + 3), (x - 11.5, y - 7), (x - 5, y - 13.8), (x + 5, y - 14), (x + 12, y - 8), (x + 12.4, y - 2),
          (x + 9.5, y - 4.5), (x + 8, y - 1.2), (x + 5.5, y - 5.5), (x + 2.5, y - 2.5), (x + 0.5, y - 6.5), (x - 3, y - 4),
          (x - 4.5, y - 1), (x - 7, y - 1)]
    pen.poly(fr, s["hair"], 0.25)
    pen.poly([(x - 8, y - 2), (x - 6, y - 1), (x - 6.5, y + 9), (x - 9, y + 11)], s["hair"], 0.4, lw=1.3)
    pen.line([(x - 4, y - 11.5), (x + 4, y - 12)], "#4d4570", 1.2)
    # occhi
    if hurt:
        for ex, w in ((x + 1.5, 3.0), (x + 8.5, 2.2)):
            pen.line([(ex - w, y - 0.5), (ex, y + 1.2), (ex - w, y + 3)], INK, 1.3)
    else:
        for ex, rx in ((x + 1.6, 2.4), (x + 8.6, 1.8)):
            c = pen.c
            c.save(); c.new_path(); pen.a.p_ell(ex, y + 1.6, rx, 3.0)
            c.set_source_rgba(*C("#2a1d3a")); c.fill(); c.restore()
            c.save(); c.new_path(); pen.a.p_ell(ex + 0.2, y + 2.6, rx * 0.65, 1.5)
            c.set_source_rgba(*C("#9a3c58")); c.fill(); c.restore()
            c.save(); c.new_path(); pen.a.p_ell(ex - rx * 0.35, y + 0.4, 0.75, 0.9)
            c.set_source_rgba(*C("#ffffff")); c.fill(); c.restore()
            pen.line([(ex - rx - 0.8, y - 1.6), (ex + rx + 0.8, y - 1.8)], INK, 1.2)
    # sopracciglia decise
    pen.line([(x - 0.8, y - 4.2), (x + 4, y - 3.0)], INK, 1.0)
    pen.line([(x + 6.8, y - 3.3), (x + 10.2, y - 4.2)], INK, 0.9)
    # bocca
    if shout or hurt:
        pen.ell(x + 6.5, y + 8, 1.7, 1.4 if hurt else 1.9, "#7a2236", lw=0.8, shade=False)
    else:
        pen.line([(x + 4.8, y + 8.2), (x + 8, y + 7.8)], INK, 0.9)
    pen.c.save(); pen.c.new_path(); pen.a.p_ell(x + 9, y + 4.5, 1.6, 1.0)
    pen.c.set_source_rgba(*C("#ee8e8e", 0.6)); pen.c.fill(); pen.c.restore()


ER["torso_fn"] = erede_torso
ER["head_fn"] = erede_head


def erede_poses():
    guard_n = ((66, 76), (82, 62))
    guard_f = ((95, 71), (100, 56))
    base = dict(hip=(72, 88), lean=6, arm_n=guard_n, arm_f=guard_f,
                leg_n=((63, 116), (53, 141)), leg_f=((88, 115), (95, 141)), toe_n=(1, 0.1))

    def br(d, **k):
        q = dict(base); q.update(d); q.update(k); return q

    idle = []
    for i, b in enumerate((0.0, 1.0, 0.4)):
        idle.append(br({}, hip=(72, 88 + b), arm_n=((66, 76 + b), (82, 62 + b * 1.2)),
                       arm_f=((95, 71 + b), (100, 56 + b * 1.2)), ribbon=0.2 * i,
                       leg_n=((63, 116 + b * 0.4), (53, 141)), leg_f=((88, 115 + b * 0.4), (95, 141))))
    punch_dx = [
        br({}, hip=(70, 89), lean=2, arm_n=((60, 74), (72, 64)), arm_f=((94, 70), (98, 57)), ribbon=0.3),
        br({}, hip=(78, 89), lean=16, face="shout", arm_n=((112, 58), (134, 55)), arm_f=((93, 76), (88, 62)),
           leg_n=((66, 118), (52, 141)), leg_f=((96, 115), (106, 141)), ribbon=-0.4, fx="pdx"),
        br({}, hip=(75, 88), lean=10, arm_n=((96, 66), (110, 60)), arm_f=((96, 74), (94, 60)),
           leg_f=((92, 115), (100, 141)), ribbon=-0.2),
    ]
    punch_sx = [
        br({}, hip=(71, 89), lean=4, arm_f=((92, 73), (96, 62)), ribbon=0.3),
        br({}, hip=(76, 88), lean=12, face="shout", arm_f=((116, 57), (137, 54)), arm_n=((70, 73), (86, 61)),
           leg_f=((94, 114), (104, 141)), ribbon=-0.4, fx="psx"),
        br({}, hip=(74, 88), lean=8, arm_f=((104, 64), (114, 58)), ribbon=-0.2),
    ]
    kick = [
        br({}, hip=(70, 90), lean=-4, leg_n=((92, 86), (82, 112)), toe_n=(0.6, 0.8),
           leg_f=((80, 116), (82, 141)), arm_n=((62, 76), (74, 62)), arm_f=((92, 73), (96, 58)), ribbon=0.3),
        br({}, hip=(66, 88), lean=-22, face="shout", leg_n=((102, 82), (130, 77)), toe_n=(1, -0.15),
           leg_f=((74, 115), (78, 141)), arm_n=((50, 70), (44, 82)), arm_f=((72, 66), (82, 56)), ribbon=0.8, fx="kick"),
        br({}, hip=(70, 89), lean=-8, leg_n=((96, 92), (90, 116)), toe_n=(0.8, 0.5),
           leg_f=((80, 116), (82, 141)), arm_n=((60, 76), (72, 62)), arm_f=((92, 72), (96, 58)), ribbon=0.5),
    ]
    hurt = [
        br({}, hip=(66, 89), lean=-26, head_tilt=-22, face="hurt", arm_n=((42, 58), (30, 48)), arm_f=((70, 50), (84, 40)),
           leg_n=((58, 117), (44, 141)), leg_f=((86, 116), (96, 141)), ribbon=1.2, fx="hit"),
        br({}, hip=(64, 92), lean=-20, head_tilt=-16, face="hurt", arm_n=((48, 70), (52, 56)), arm_f=((78, 64), (74, 52)),
           leg_n=((56, 118), (44, 141)), leg_f=((84, 118), (94, 141)), ribbon=1.4),
        br({}, hip=(70, 89), lean=-6, head_tilt=-6, arm_n=((64, 77), (78, 66)), arm_f=((92, 72), (96, 58)), ribbon=0.6),
    ]
    return dict(erede_idle=idle, erede_punch_dx=punch_dx, erede_punch_sx=punch_sx, erede_kick=kick, erede_hurt=hurt)


def erede_fx(pen, p, J):
    fx = p.get("fx")
    if fx == "pdx" or fx == "psx":
        ha = J["arm_n"][1] if fx == "pdx" else J["arm_f"][1]
        pen.lines_speed(ha[0] - 12, ha[1] - 6, 4, 22, 4.0)
        pen.swoosh((ha[0] - 10, ha[1] + 14), 18, -2.0, -0.6, 5)
    elif fx == "kick":
        f = J["leg_n"][1]
        pen.swoosh((f[0] - 26, f[1] + 18), 30, -1.9, -0.3, 8)
    elif fx == "hit":
        # scoppio dell'urto davanti al petto
        x, y = add(J["neck"], (18, 12))
        pts = []
        for k in range(14):
            a = k * math.pi / 7
            r = 13 if k % 2 == 0 else 6
            pts.append((x + r * math.cos(a), y + r * math.sin(a)))
        pen.poly(pts, "#ffe066", lw=1.4, shade=False)
        pen.ell(x, y, 3.5, 3.5, "#ffffff", lw=0, shade=False)


# ------------------------------------------------------------------ SCAGNOZZI DELL'OMBRA ROSSA
def thug_style(**k):
    s = dict(
        torso=39, shoulder=25, hipw=15, neck=17,
        thigh=7.0, knee=5.4, ankle=4.0, arm=5.2, fore=4.5,
        legs="#2a2733", wrap="#7d2030", foot="#1d1b24", sole=None,
        sleeve=None, upper="#2f2c3a", forearm="#2f2c3a", cuff="#7d2030", hand="#2b2833",
        skin="#e7b58e", gi="#34303f", sash="#c62a36", mask="#b8222f", hood="#262330",
        eye="#f4d35e",
    )
    s.update(k)
    s["torso_fn"] = thug_torso
    s["head_fn"] = thug_head
    return s


def thug_torso(pen, J, s):
    sn, sf = J["sh_n"], J["sh_f"]
    hn, hf = J["hip_n"], J["hip_f"]
    neck = J["neck"]
    wn, wf = add(lerp(sn, hn, 0.6), (3, 0)), add(lerp(sf, hf, 0.6), (-1.5, 0))
    body = [add(neck, (-5, -1)), add(sn, (-3, -1)), add(sn, (-2.5, 8)), wn, add(hn, (-3, 4)), add(hf, (3, 4)),
            wf, add(sf, (2.5, 7)), add(sf, (1, -1)), add(neck, (5, -1))]
    pen.poly(body, s["gi"], 0.3)
    if s.get("armor"):
        a1, a2 = lerp(sn, hn, 0.12), lerp(sf, hf, 0.12)
        b1, b2 = lerp(sn, hn, 0.86), lerp(sf, hf, 0.86)
        plate = [add(a1, (-1, 0)), add(a2, (2, 0)), add(b2, (2.5, 0)), add(b1, (-1.5, 0))]
        pen.poly(plate, s["armor"], 0.15, lw=LW)
        for t in (0.3, 0.5, 0.7, 0.88):
            pen.line([lerp(plate[0], plate[3], t), lerp(plate[1], plate[2], t)], s["armor_line"], 1.2)
        for t in (0.3, 0.5, 0.7):
            for u in (0.2, 0.5, 0.8):
                q = lerp(lerp(plate[0], plate[3], t), lerp(plate[1], plate[2], t), u)
                pen.c.save(); pen.c.new_path(); pen.a.p_ell(q[0], q[1] - 1.5, 0.7, 0.7)
                pen.c.set_source_rgba(*C("#e8b545")); pen.c.fill(); pen.c.restore()
        # emblema dell'Ombra Rossa: cerchio con ombra
        m = lerp(lerp(plate[0], plate[3], 0.28), lerp(plate[1], plate[2], 0.28), 0.55)
        pen.ell(m[0], m[1], 3.4, 3.4, "#e8b545", lw=1.0, shade=False)
        pen.ell(m[0] + 1.1, m[1] - 0.6, 2.5, 2.6, s["armor"], lw=0, shade=False)
        # gonnellino a lamelle
        for i, u in enumerate((0.0, 0.5)):
            q0 = lerp(add(hn, (-4, 3)), add(hf, (4, 3)), u)
            q1 = lerp(add(hn, (-4, 3)), add(hf, (4, 3)), u + 0.5)
            pen.poly([q0, q1, add(q1, (1.5, 11)), add(q0, (-1.5, 11))], s["armor"], lw=1.6)
            pen.line([add(q0, (-0.6, 5.5)), add(q1, (0.6, 5.5))], s["armor_line"], 1.0)
    else:
        # lembi incrociati della casacca
        v = lerp(neck, J["hip"], 0.5)
        pen.line([add(neck, (-4, 0)), add(v, (2, 0))], INK, 1.1)
        pen.line([add(neck, (4.5, 0)), add(v, (1.5, 1))], INK, 0.9)
    # fascia rossa in vita con i capi che pendono
    o1, o2 = lerp(sn, hn, 0.8), lerp(sf, hf, 0.8)
    if not s.get("armor"):
        sh = [add(o1, (-2, -3)), add(o2, (2, -3)), add(o2, (2, 3.2)), add(o1, (-2, 3.2))]
        pen.poly(sh, s["sash"], lw=1.4)
        k = add(o1, (0, 2))
        sw = J.get("sash_sway", 0)
        pen.poly([k, add(k, (-3 - sw, 13)), add(k, (0.5 - sw, 12)), add(k, (2.5, 1))], s["sash"], 0.3, lw=1.1)
    if s.get("bandolier"):
        a1, b2 = add(sn, (1, 2)), add(lerp(sf, hf, 0.85), (1, 0))
        pen.poly([add(a1, (0, -2)), add(a1, (0, 2.5)), add(b2, (0, 2.5)), add(b2, (0, -2))], "#5a3d2a", lw=1.2)
        for t in (0.25, 0.5, 0.75):
            q = lerp(a1, b2, t)
            star(pen, q[0], q[1], 3.0, t * 2)


def thug_head(pen, J, s, p):
    x, y = J["head"]
    if s.get("scarf"):
        sc = J.get("scarf_wave", 0.0)
        pts = [(x - 8, y + 9)]
        for i in range(1, 7):
            pts.append((x - 8 - i * 7.5, y + 9 + math.sin(sc + i * 0.9) * 3.5 + i * 0.8))
        upper = [(q[0], q[1] - 3.2 + i * 0.2) for i, q in enumerate(pts)]
        lower = [(q[0], q[1] + 3.2 - i * 0.2) for i, q in enumerate(pts)]
        pen.poly(upper + lower[::-1], s["scarf"], 0.3, lw=1.4)
    # cappuccio
    hood = [(x - 13, y + 6), (x - 13, y - 5), (x - 6, y - 13.5), (x + 4, y - 14), (x + 11, y - 8.5), (x + 12.5, y), (x + 11, y + 9),
            (x + 4, y + 13.5), (x - 5, y + 13)]
    pen.poly(hood, s["hood"], 0.85)
    # fessura per gli occhi (pelle)
    pen.poly([(x - 2, y - 4), (x + 11.6, y - 5), (x + 12.2, y + 2.2), (x - 1.5, y + 2.6)], s["skin"], 0.3, lw=1.2)
    # maschera di stoffa rossa
    pen.poly([(x - 4, y + 2), (x + 12.4, y + 1.6), (x + 11, y + 9), (x + 4, y + 13), (x - 3, y + 11)], s["mask"], 0.45, lw=1.4)
    pen.line([(x + 1, y + 6), (x + 9, y + 5.5)], "#7c1622", 0.9)
    # occhi cattivi, gialli, sopracciglia a V
    for ex, w in ((x + 3.5, 2.6), (x + 9.8, 1.8)):
        pen.c.save(); pen.c.new_path(); pen.a.p_poly([(ex - w, y - 1.0), (ex + w, y - 1.8), (ex + w * 0.7, y + 1.0), (ex - w * 0.8, y + 0.8)], 0.5)
        pen.c.set_source_rgba(*C(s["eye"])); pen.c.fill_preserve()
        pen.c.set_source_rgba(*C(INK)); pen.c.set_line_width(0.8); pen.c.stroke(); pen.c.restore()
        pen.c.save(); pen.c.new_path(); pen.a.p_ell(ex + 0.4, y - 0.3, 0.9, 1.0)
        pen.c.set_source_rgba(*C(INK)); pen.c.fill(); pen.c.restore()
    pen.line([(x + 0.5, y - 4.2), (x + 6, y - 2.2)], INK, 1.5)
    pen.line([(x + 8, y - 2.4), (x + 11.6, y - 4.0)], INK, 1.3)
    if s.get("helmet"):
        # jingasa: cappello conico di metallo laccato
        pen.poly([(x - 19, y - 6), (x + 18, y - 9), (x + 3, y - 22), (x - 3, y - 22)], s["helmet"], 0.15, lw=LW)
        pen.line([(x - 15, y - 8.5), (x + 14, y - 11)], "#e8b545", 1.3)
        pen.ell(x, y - 21, 2.2, 1.4, "#e8b545", lw=1.0)
    else:
        # nodo del cappuccio dietro la testa
        pen.poly([(x - 12, y - 2), (x - 20, y - 7), (x - 19, y + 1), (x - 12, y + 2)], s["hood"], 0.4, lw=1.4)
        if s.get("band"):
            pen.poly([(x - 12.6, y - 7.2), (x + 11.5, y - 9), (x + 12.2, y - 5.6), (x - 12.8, y - 3.6)], s["band"], 0.2, lw=1.2)


def star(pen, x, y, r, rot=0.0):
    pts = []
    for k in range(8):
        a = rot + k * math.pi / 4
        rr = r if k % 2 == 0 else r * 0.38
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    pen.poly(pts, "#b9c4d8", lw=0.9)
    pen.c.save(); pen.c.new_path(); pen.a.p_ell(x, y, r * 0.2, r * 0.2)
    pen.c.set_source_rgba(*C(INK)); pen.c.fill(); pen.c.restore()


def club(pen, a, b, w=3.4, col="#9c6b3e"):
    pen.limb(a, b, w * 0.7, w, col)
    pen.line([lerp(a, b, 0.25), lerp(a, b, 0.9)], "#c79a63", 0.9)


def kanabo(pen, a, b):
    pen.limb(a, b, 2.6, 5.6, "#3d3a46")
    d = norm((b[0] - a[0], b[1] - a[1])); n = (-d[1], d[0])
    for t in (0.45, 0.6, 0.75, 0.9):
        q = lerp(a, b, t)
        w = 2.6 + 3.0 * t
        for sgn in (-1, 1):
            r = add(q, n, sgn * w)
            pen.ell(r[0], r[1], 1.2, 1.2, "#b9c4d8", lw=0.7, shade=False)
    pen.limb(a, lerp(a, b, 0.25), 2.9, 3.0, "#7d2030", lw=1.2)


def tanto(pen, hand, d, L=17):
    d = norm(d); n = (-d[1], d[0])
    g = add(hand, d, 3)
    tip = add(g, d, L)
    pen.poly([add(g, n, 1.8), add(tip, n, 0.3), tip, add(g, n, -1.2)], "#d7e0ee", lw=1.1)
    pen.limb(add(hand, d, -3), add(hand, d, 2.5), 1.6, 1.6, "#5a2230", lw=1.0)
    pen.limb(add(g, n, -3), add(g, n, 3), 0.9, 0.9, "#e8b545", lw=0.8)


def thug_specs():
    run = dict(hip=(70, 85), lean=12, leg_n=((84, 108), (96, 136)), leg_f=((58, 112), (44, 128)), toe_f=(0.6, 0.8),
               arm_n=((60, 72), (66, 86)), arm_f=((90, 68), (100, 74)), sash_sway=3)
    grunt = dict(style=thug_style(), frames=[
        dict(run, items="club_run"),
        dict(hip=(68, 87), lean=-8, leg_n=((62, 113), (52, 141)), leg_f=((88, 113), (96, 141)),
             arm_n=((54, 64), (60, 48)), arm_f=((86, 70), (96, 66)), items="club_up"),
        dict(hip=(76, 88), lean=18, leg_n=((66, 114), (52, 141)), leg_f=((98, 113), (108, 141)),
             arm_n=((96, 62), (112, 74)), arm_f=((96, 72), (106, 78)), items="club_hit", fx="smash", sash_sway=-2),
    ])
    armor = dict(style=thug_style(torso=40, shoulder=30, hipw=18, thigh=8.2, knee=6.2, ankle=4.6, arm=6.0, fore=5.2,
                                  gi="#3a2f38", upper="#3a2f38", armor="#8e2630", armor_line="#4e1219",
                                  helmet="#2c2833", mask="#1e1b22", cuff="#8e2630", eye="#ff6a3d"),
                 frames=[
        dict(hip=(70, 86), lean=6, leg_n=((70, 113), (62, 141)), leg_f=((86, 112), (98, 141)),
             arm_n=((60, 74), (72, 86)), arm_f=((90, 70), (98, 82)), items="kanabo_rest"),
        dict(hip=(66, 87), lean=-10, leg_n=((60, 114), (50, 141)), leg_f=((88, 113), (98, 141)),
             arm_n=((58, 56), (66, 40)), arm_f=((80, 54), (70, 40)), items="kanabo_up"),
        dict(hip=(76, 90), lean=22, leg_n=((64, 116), (50, 141)), leg_f=((100, 114), (110, 141)),
             arm_n=((96, 66), (110, 80)), arm_f=((98, 74), (108, 84)), items="kanabo_hit", fx="smash_big"),
    ])
    fast = dict(style=thug_style(torso=37, shoulder=22, hipw=13, thigh=6.3, knee=4.9, arm=4.6, fore=4.0,
                                 gi="#3b2d46", upper="#3b2d46", scarf="#d8532f", sash="#d8532f", band="#d8532f"),
                frames=[
        dict(hip=(66, 88), lean=30, leg_n=((84, 106), (102, 134)), leg_f=((54, 114), (34, 126)), toe_f=(0.5, 0.9),
             arm_n=((54, 76), (46, 90)), arm_f=((92, 74), (104, 82)), scarf_wave=0.0, items="tanto_run", sash_sway=6),
        dict(hip=(66, 98), lean=24, leg_n=((88, 118), (96, 141)), leg_f=((56, 122), (40, 141)), toe_f=(1, 0.2),
             arm_n=((52, 82), (46, 70)), arm_f=((88, 84), (96, 92)), scarf_wave=1.5, items="tanto_cock"),
        dict(hip=(78, 92), lean=34, leg_n=((70, 118), (50, 138)), leg_f=((104, 114), (116, 141)),
             arm_n=((112, 70), (132, 66)), arm_f=((94, 82), (86, 92)), scarf_wave=3.0, items="tanto_hit", fx="slash"),
    ])
    thrower = dict(style=thug_style(gi="#2f3d33", upper="#2f3d33", hood="#26302a", sash="#c62a36", bandolier=True,
                                    eye="#ffe066"),
                   frames=[
        dict(hip=(70, 86), lean=4, leg_n=((66, 113), (58, 141)), leg_f=((86, 113), (94, 141)),
             arm_n=((62, 76), (76, 84)), arm_f=((90, 70), (98, 80)), items="stars_hand"),
        dict(hip=(66, 87), lean=-10, leg_n=((60, 114), (50, 141)), leg_f=((88, 113), (98, 141)),
             arm_n=((48, 62), (40, 46)), arm_f=((86, 64), (100, 60)), items="star_cock"),
        dict(hip=(76, 87), lean=16, leg_n=((66, 114), (52, 141)), leg_f=((96, 113), (106, 141)),
             arm_n=((100, 58), (118, 60)), arm_f=((86, 74), (74, 80)), items="star_fly", fx="throw"),
    ])
    return dict(scagnozzo=grunt, scagnozzo_corazzato=armor, scagnozzo_veloce=fast, ninja_lanciatore=thrower)


def thug_items(name, frame):
    """Armi in mano: ritorna gli extra per figure()."""
    it = frame.get("items")
    ex = {}
    if it == "club_run":
        ex["front"] = lambda pen, J: club(pen, add(J["arm_n"][1], (0, 3)), add(J["arm_n"][1], (-16, -20)))
    elif it == "club_up":
        ex["back"] = lambda pen, J: club(pen, add(J["arm_n"][1], (0, 2)), add(J["arm_n"][1], (-24, -14)))
    elif it == "club_hit":
        ex["front"] = lambda pen, J: club(pen, add(J["arm_n"][1], (-2, -2)), add(J["arm_n"][1], (18, 22)))
    elif it == "kanabo_rest":
        ex["front"] = lambda pen, J: kanabo(pen, add(J["arm_n"][1], (-4, 4)), add(J["arm_n"][1], (-14, -34)))
    elif it == "kanabo_up":
        ex["back"] = lambda pen, J: kanabo(pen, add(J["arm_n"][1], (2, 8)), add(J["arm_n"][1], (-30, -22)))
    elif it == "kanabo_hit":
        ex["front"] = lambda pen, J: kanabo(pen, add(J["arm_n"][1], (-6, -6)), add(J["arm_n"][1], (22, 30)))
    elif it == "tanto_run":
        ex["front"] = lambda pen, J: tanto(pen, J["arm_n"][1], (-0.6, 0.8), 14)
    elif it == "tanto_cock":
        ex["front"] = lambda pen, J: tanto(pen, J["arm_n"][1], (-0.5, -0.9), 14)
    elif it == "tanto_hit":
        ex["front"] = lambda pen, J: tanto(pen, J["arm_n"][1], (1, -0.1), 15)
    elif it == "stars_hand":
        def f(pen, J):
            h = J["arm_n"][1]
            for i in range(3):
                star(pen, h[0] + 3 + i * 2.2, h[1] - 2 + i * 1.3, 4.6, 0.3 + i * 0.4)
        ex["front"] = f
    elif it == "star_cock":
        ex["back"] = lambda pen, J: star(pen, J["arm_n"][1][0] - 1, J["arm_n"][1][1] - 4, 5.2, 0.2)
    elif it == "star_fly":
        def f(pen, J):
            h = J["arm_n"][1]
            pen.lines_speed(h[0] + 18, h[1] - 3, 3, 14, 3.0)
            star(pen, h[0] + 24, h[1], 5.6, 0.7)
        ex["front"] = f
    return ex


def thug_fx(pen, frame, J):
    fx = frame.get("fx")
    h = J["arm_n"][1]
    if fx == "smash":
        pen.swoosh((h[0] - 8, h[1] - 2), 30, -2.2, 0.6, 7)
    elif fx == "smash_big":
        pen.swoosh((h[0] - 12, h[1] - 6), 40, -2.3, 0.7, 9)
    elif fx == "slash":
        pen.swoosh((h[0] - 14, h[1] + 12), 26, -1.9, -0.2, 6)
        pen.lines_speed(h[0] - 30, h[1] + 4, 4, 26, 5.0)


# ------------------------------------------------------------------ uscita
def render_frame(draw):
    a = Art(FW, FH, res=RES)
    draw(a)
    return a.image()


def strip(frames):
    w, h = frames[0].size
    out = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        out.alpha_composite(f, (i * w, 0))
    return out


def shift_down(frames):
    """Porta i piedi esattamente sul fondo del fotogramma (stessa traslazione per tutta la striscia)."""
    bottoms = []
    for f in frames:
        bb = f.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
        bottoms.append(bb[3] if bb else f.height)
    dy = f.height - 2 - max(bottoms)
    out = []
    for f in frames:
        g = Image.new("RGBA", f.size, (0, 0, 0, 0))
        g.alpha_composite(f, (0, dy))
        out.append(g)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    made = {}
    for name, poses in erede_poses().items():
        frames = []
        for p in poses:
            def d(a, p=p):
                pen = Pen(a)
                J = figure(a, p, ER, {})
                erede_fx(pen, p, J)
            frames.append(render_frame(d))
        made[name] = strip(shift_down(frames))
    for name, spec in thug_specs().items():
        frames = []
        for fr in spec["frames"]:
            def d(a, fr=fr, s=spec["style"]):
                pen = Pen(a)
                J = figure(a, fr, s, thug_items(name, fr))
                thug_fx(pen, fr, J)
            frames.append(render_frame(d))
        made[name] = strip(shift_down(frames))
    PROVE.mkdir(parents=True, exist_ok=True)
    for name, im in made.items():
        im.save((PROVE if name.startswith("erede") else OUT) / f"{name}.png")
        print(name, im.size)
    return made


if __name__ == "__main__":
    main()
