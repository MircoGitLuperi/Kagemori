"""Ninja cartoon (cel shading) renderizzato da un modello 3D in sprite 2D (idle 4, corsa 6).

Il personaggio e' un modello 3D fatto di primitive (sfere, ellissoidi, capsule) descritte
come campi di distanza (SDF) e renderizzato in raymarching con numpy:
luce principale con ombre morbide, luce di riempimento, ambient occlusion, riflessi
speculari, luce di contorno (rim) e contorno scuro come negli sprite attuali.

Uso:  python render_ninja.py            (tutti i frame + anteprime)
      python render_ninja.py --test     (un solo frame, veloce)
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

OUT_DIR = Path(__file__).resolve().parent / "anteprime"        # anteprime e prove (non nel gioco)
OUT_DIR.mkdir(exist_ok=True)
GAME_ASSETS = Path(__file__).resolve().parents[3] / "assets"    # assets/ del gioco

FW, FH = 288, 348          # frame come gli sprite esistenti
SS = 2                      # supersampling
PX_PER_UNIT = 78
YAW, PITCH = np.radians(14), np.radians(8)
TARGET_Y = 1.62
GROUND_Y = -0.30
SHADOW_ALPHA = 0.22        # ombra a terra (0 = nessuna)
LIGHT = (-0.50, 0.85, 0.75)  # direzione della luce principale


# ---------------------------------------------------------------- colori
def lin(c):
    c = np.array(c, dtype=np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


COL = {
    "hood": lin((52, 58, 120)),
    "cloth": lin((56, 62, 128)),
    "cloth_light": lin((96, 108, 190)),
    "mask": lin((26, 24, 44)),
    "skin": lin((250, 200, 166)),
    "blush": lin((246, 160, 150)),
    "eye": lin((255, 200, 30)),
    "pupil": lin((22, 16, 28)),
    "white": lin((255, 255, 255)),
    "red": lin((224, 46, 58)),
    "red_dark": lin((170, 28, 44)),
    "silver": lin((214, 220, 236)),
    "cream": lin((244, 232, 200)),
    "shoe": lin((34, 30, 52)),
    "metal": lin((196, 204, 222)),
    "hilt": lin((70, 60, 90)),
}
OUTLINE = np.array([24, 18, 40]) / 255.0

# materiale: (specular, shininess)
MAT = {
    "hood": (0.55, 48), "cloth": (0.12, 12), "skin": (0.10, 10), "red": (0.25, 20),
    "silver": (0.9, 80), "cream": (0.08, 8), "shoe": (0.35, 30), "metal": (1.0, 90),
    "hilt": (0.3, 20),
}


# ---------------------------------------------------------------- SDF
def norm(v):
    return np.sqrt(np.einsum("ij,ij->i", v, v))


def sd_sphere(p, c, r):
    return norm(p - c) - r


def sd_ellipsoid(p, c, rad):
    q = p - c
    k0 = norm(q / rad)
    k1 = norm(q / (rad * rad))
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def sd_capsule(p, a, b, ra, rb=None):
    rb = ra if rb is None else rb
    pa, ba = p - a, b - a
    h = np.clip(pa @ ba / (ba @ ba), 0.0, 1.0)
    return norm(pa - h[:, None] * ba) - (ra + (rb - ra) * h)


def sd_roundbox(p, c, half, r):
    q = np.abs(p - c) - half
    return norm(np.maximum(q, 0)) + np.minimum(q.max(axis=1), 0) - r


def sd_band(p, c, y, radius, thick, half_h, r):
    q = p - c
    dx = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2) - radius
    dy = q[:, 1] - y
    wx, wy = np.abs(dx) - thick, np.abs(dy) - half_h
    return np.sqrt(np.maximum(wx, 0) ** 2 + np.maximum(wy, 0) ** 2) + np.minimum(np.maximum(wx, wy), 0) - r


V = lambda *a: np.array(a, dtype=np.float64)


# ---------------------------------------------------------------- modello
class Part:
    def __init__(self, name, sdf, mat, color, paint=None):
        self.name, self.sdf, self.mat, self.color, self.paint = name, sdf, mat, color, paint


def build(f):
    """f: dict di parametri di posa -> lista di Part."""
    parts = []
    body_y = f["bob"]
    head_c = V(0.0, 2.42 + body_y + f["head_bob"], f["lean"] * 1.6)
    torso_c = V(0.0, 0.95 + body_y, f["lean"])
    torso_r = V(0.80, 0.72 * (1 + 0.025 * f["breathe"]), 0.62)

    # --- testa (cappuccio, viso, maschera, occhi dipinti sulla sfera)
    def paint_head(p, n):
        q = p - head_c
        u = q / np.linalg.norm(q, axis=1, keepdims=True)
        col = np.tile(COL["hood"], (len(p), 1))
        face = (u[:, 2] > 0.34) & (u[:, 1] > -0.17) & (u[:, 1] < 0.34)
        mask = (u[:, 1] <= -0.17) & (u[:, 2] > -0.25)
        col[mask] = COL["mask"]
        col[face] = COL["skin"]
        # guance
        for sx in (-1, 1):
            b = ((((u[:, 0] - sx * 0.52) / 0.09) ** 2 + ((u[:, 1] + 0.10) / 0.045) ** 2) < 1).astype(float)
            b = (b * face)[:, None]
            col = col * (1 - 0.45 * b) + COL["blush"] * 0.45 * b
        for sx in (-1, 1):
            ex, ey = u[:, 0] - sx * 0.30, u[:, 1] - 0.09
            if f["blink"]:
                lid = face & (np.abs(ey + 0.02 + 1.8 * ex ** 2) < 0.03) & (np.abs(ex) < 0.15)
                col[lid] = COL["pupil"]
                continue
            e = (ex / 0.165) ** 2 + (ey / 0.205) ** 2
            col[face & (e < 1.0)] = COL["pupil"]
            col[face & (e < 0.70)] = COL["eye"]
            pe = ((ex - 0.015) / 0.075) ** 2 + ((ey + 0.01) / 0.105) ** 2
            col[face & (pe < 1.0)] = COL["pupil"]
            hl = ((ex + 0.045) / 0.042) ** 2 + ((ey - 0.07) / 0.042) ** 2
            col[face & (hl < 1.0)] = COL["white"]
        return col

    parts.append(Part("head", lambda p: sd_sphere(p, head_c, 1.0), "hood", None, paint_head))
    # fascia + placca
    parts.append(Part("band", lambda p: sd_band(p, head_c, 0.44, 0.90, 0.075, 0.10, 0.025), "red", COL["red"]))
    parts.append(Part("plate", lambda p: sd_roundbox(p, head_c + V(0, 0.44, 0.955), V(0.19, 0.075, 0.03), 0.025),
                      "silver", COL["silver"]))
    # elsa della spada dietro la testa
    parts.append(Part("hilt", lambda p: sd_capsule(p, head_c + V(0.55, 0.45, -0.75), head_c + V(0.85, 0.95, -0.85), 0.085),
                      "hilt", COL["hilt"]))
    parts.append(Part("pommel", lambda p: sd_sphere(p, head_c + V(0.88, 1.0, -0.86), 0.12), "metal", COL["metal"]))

    # code della fascia
    knot = head_c + V(0.32, 0.44, -0.84)
    for k, (off, rad) in enumerate(((0.0, 0.085), (0.9, 0.07))):
        pts = []
        for i in range(6):
            s = i / 5
            if f["run"]:
                pt = knot + V(0.13 * i, 0.05 * i + 0.09 * np.sin(f["tail"] + i * 0.9 + off) * s - 0.10 * k * i,
                              -0.10 * i)
            else:
                pt = knot + V(0.15 * i, -0.09 * i * s - 0.10 * k * i + 0.05 * np.sin(f["tail"] + i * 0.8 + off) * s,
                              -0.03 * i + 0.04 * np.cos(f["tail"] + i))
            pts.append(pt)
        col = COL["red"] if k == 0 else COL["red_dark"]
        for i in range(5):
            a, b = pts[i], pts[i + 1]
            r0, r1 = rad * (1 - 0.12 * i), rad * (1 - 0.12 * (i + 1))
            parts.append(Part(f"tail{k}", (lambda a, b, r0, r1: lambda p: sd_capsule(p, a, b, r0, r1))(a, b, r0, r1),
                              "red", col))

    # --- busto con chevron
    def paint_torso(p, n):
        q = p - torso_c
        col = np.tile(COL["cloth"], (len(p), 1))
        chev = (q[:, 2] > 0) & (np.abs(q[:, 0]) < 0.36) & (np.abs(q[:, 1] - (0.38 - 0.62 * np.abs(q[:, 0]))) < 0.045)
        col[chev] = COL["cloth_light"]
        return col

    parts.append(Part("torso", lambda p: sd_ellipsoid(p, torso_c, torso_r), "cloth", None, paint_torso))
    belt_y = torso_c[1] - 0.33
    parts.append(Part("belt", lambda p: np.maximum(sd_ellipsoid(p, torso_c, torso_r * V(1.05, 1.05, 1.07)),
                                                   np.abs(p[:, 1] - belt_y) - 0.10), "red", COL["red"]))
    sash_c = V(0.40 + f["sash"], belt_y - 0.22, torso_c[2] + 0.50)
    parts.append(Part("sash", lambda p: sd_ellipsoid(p, sash_c, V(0.15, 0.27, 0.06)), "red", COL["red_dark"]))

    # --- gambe
    for side, swing, lift in ((-1, f["leg_l"], f["lift_l"]), (1, f["leg_r"], f["lift_r"])):
        hip = V(side * 0.32, 0.42 + body_y * 0.5, torso_c[2])
        ankle = hip + V(0, -0.50 * np.cos(swing) + lift, 0.50 * np.sin(swing))
        ankle[1] = max(ankle[1], GROUND_Y + 0.22)
        foot = ankle + V(0, -0.08, 0.10)

        def paint_leg(p, n, ankle=ankle):
            col = np.tile(COL["cloth"], (len(p), 1))
            col[p[:, 1] < ankle[1] + 0.16] = COL["cream"]
            return col

        parts.append(Part(f"leg{side}", (lambda h, a: lambda p: sd_capsule(p, h, a, 0.21, 0.19))(hip, ankle),
                          "cloth", None, paint_leg))
        parts.append(Part(f"foot{side}", (lambda c: lambda p: sd_ellipsoid(p, c, V(0.23, 0.15, 0.31)))(foot),
                          "shoe", COL["shoe"]))

    # --- braccia (la sinistra a schermo tiene il kunai)
    for side, swing in ((-1, f["arm_l"]), (1, f["arm_r"])):
        sh = V(side * 0.70, 1.30 + body_y, torso_c[2])
        hand = sh + V(side * 0.20, -0.58 * np.cos(swing), 0.58 * np.sin(swing))
        parts.append(Part(f"arm{side}", (lambda a, b: lambda p: sd_capsule(p, a, b, 0.21, 0.18))(sh, hand),
                          "cloth", COL["cloth"]))
        parts.append(Part(f"hand{side}", (lambda c: lambda p: sd_sphere(p, c, 0.19))(hand), "skin", COL["skin"]))
        if side == -1:
            blade_c = hand + V(-0.02, -0.40, 0.05)
            parts.append(Part("kunai", (lambda c: lambda p: sd_ellipsoid(p, c, V(0.075, 0.27, 0.025)))(blade_c),
                              "metal", COL["metal"]))
    return parts


def scene(parts, p):
    best = np.full(len(p), 1e9)
    idx = np.zeros(len(p), dtype=np.int32)
    for i, part in enumerate(parts):
        d = part.sdf(p)
        m = d < best
        best = np.where(m, d, best)
        idx[m] = i
    return best, idx


# ---------------------------------------------------------------- camera e render
def camera():
    to_cam = V(np.sin(YAW) * np.cos(PITCH), np.sin(PITCH), np.cos(YAW) * np.cos(PITCH))
    fwd = -to_cam
    right = np.cross(fwd, V(0, 1, 0))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return fwd, right, up


def render(f):
    W, H = FW * SS, FH * SS
    fwd, right, up = camera()
    xs = (np.arange(W) + 0.5 - W / 2) / (PX_PER_UNIT * SS)
    ys = (H / 2 - np.arange(H) - 0.5) / (PX_PER_UNIT * SS)
    gx, gy = np.meshgrid(xs, ys)
    target = V(0, TARGET_Y, 0)
    origins = target + gx.reshape(-1, 1) * right + gy.reshape(-1, 1) * up - fwd * 8.0
    N = len(origins)
    parts = build(f)

    # raymarch
    t = np.zeros(N)
    hit = np.zeros(N, bool)
    alive = np.arange(N)
    for _ in range(160):
        if len(alive) == 0:
            break
        p = origins[alive] + t[alive, None] * fwd
        d, _ = scene(parts, p)
        done = d < 0.0015
        hit[alive[done]] = True
        t[alive] += np.where(done, 0, d * 0.85)
        far = t[alive] > 16
        alive = alive[~done & ~far]

    img = np.zeros((N, 3))
    alpha = np.zeros(N)
    part_id = np.full(N, -1)
    hi = np.nonzero(hit)[0]
    p = origins[hi] + t[hi, None] * fwd
    _, pid = scene(parts, p)
    part_id[hi] = pid

    # normali (tetraedro)
    e = 0.0015
    ks = [V(1, -1, -1), V(-1, -1, 1), V(-1, 1, -1), V(1, 1, 1)]
    n = np.zeros_like(p)
    for k in ks:
        n += k * scene(parts, p + e * k)[0][:, None]
    n /= np.linalg.norm(n, axis=1, keepdims=True)

    # colore base per parte
    base = np.zeros_like(p)
    spec_s = np.zeros(len(p))
    shin = np.ones(len(p))
    for i, part in enumerate(parts):
        m = pid == i
        if not m.any():
            continue
        base[m] = part.paint(p[m], n[m]) if part.paint else part.color
        s, sh = MAT[part.mat]
        spec_s[m], shin[m] = s, sh
    # gli occhi e il viso non devono brillare come il cappuccio
    head_ids = [i for i, pt in enumerate(parts) if pt.name == "head"]
    hm = (pid == head_ids[0]) if head_ids else np.zeros(len(pid), bool)
    hood_like = np.all(np.isclose(base, COL["hood"]), axis=1)
    spec_s[hm & ~hood_like] = 0.15
    shin[hm & ~hood_like] = 30

    # luci
    L = V(*LIGHT); L /= np.linalg.norm(L)
    Lf = V(0.95, 0.15, 0.25); Lf /= np.linalg.norm(Lf)
    view = -fwd

    # ombre portate nette (cel shading)
    sh = np.ones(len(p))
    ts = np.full(len(p), 0.03)
    casters = [pt for pt in parts if getattr(pt, "cast", True)]   # parti che proiettano ombra
    for _ in range(30):
        d, _ = scene(casters, p + n * 0.004 + ts[:, None] * L)
        sh = np.minimum(sh, np.clip(16 * d / ts, 0, 1))
        ts += np.clip(d, 0.02, 0.25)
    sh = (sh > 0.5).astype(float)

    def smooth(a, b, x):
        x = np.clip((x - a) / (b - a), 0, 1)
        return x * x * (3 - 2 * x)

    lam = (n @ L) * sh
    lit = smooth(0.04, 0.10, lam)                        # due toni: luce / ombra
    shade = base * lin((150, 135, 200)) * 1.05            # ombra tinta di viola, come nei cartoon
    col = shade * (1 - lit[:, None]) + base * lit[:, None]
    # riflesso netto (macchia bianca) solo sui materiali lucidi
    hvec = L + view; hvec /= np.linalg.norm(hvec)
    glossy = spec_s >= 0.3
    blob = smooth(0.955, 0.965, n @ hvec) * glossy * sh
    col = col * (1 - 0.85 * blob[:, None]) + lin((255, 255, 255)) * 0.85 * blob[:, None]
    # sottile luce di bordo dal lato in ombra
    fres = 1 - np.clip(n @ view, 0, 1)
    rimb = smooth(0.78, 0.80, fres) * smooth(0.0, 0.05, n @ Lf) * 0.35
    col = col * (1 - rimb[:, None]) + lin((190, 200, 255)) * rimb[:, None]
    srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.power(np.clip(col, 0, None), 1 / 2.4) - 0.055)
    img[hi] = np.clip(srgb, 0, 1)
    alpha[hi] = 1

    img = img.reshape(H, W, 3)
    alpha = alpha.reshape(H, W)
    part_id = part_id.reshape(H, W)
    depth = np.where(hit, t, 99).reshape(H, W)

    # linee interne tra parti diverse / salti di profondita'
    edge = np.zeros((H, W), bool)
    for dy, dx in ((0, 1), (1, 0)):
        a, b = part_id, np.roll(np.roll(part_id, -dy, 0), -dx, 1)
        da, db = depth, np.roll(np.roll(depth, -dy, 0), -dx, 1)
        both = (a >= 0) & (b >= 0)
        groups = np.array([pt.name for pt in parts])
        ga = np.where(a >= 0, a, 0); gb = np.where(b >= 0, b, 0)
        same_group = groups[ga] == groups[gb]
        e_ = both & ((~same_group) | (np.abs(da - db) > 0.25))
        edge |= e_
    edge = dilate(edge, 1.25 * SS)
    img[edge & (alpha > 0)] = OUTLINE

    # contorno esterno
    sil = alpha > 0
    ring = dilate(sil, 4.6 * SS) & ~sil

    # ombra a terra
    gyc = origins[:, 1].reshape(H, W)
    gdir = fwd[1]
    tg = (GROUND_Y - gyc) / gdir
    gp_x = origins[:, 0].reshape(H, W) + tg * fwd[0]
    gp_z = origins[:, 2].reshape(H, W) + tg * fwd[2]
    shadow = SHADOW_ALPHA * (((gp_x / 0.85) ** 2 + ((gp_z - 0.05) / 0.5) ** 2) < 1)

    out = np.zeros((H, W, 4))
    out[..., :3] = OUTLINE
    out[..., 3] = shadow
    out[ring] = np.append(OUTLINE, 1.0)
    out[sil, :3] = img[sil]
    out[sil, 3] = 1.0

    im = Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA")
    im = im.convert("RGBa").resize((FW, FH), Image.LANCZOS).convert("RGBA")
    return im


def dilate(mask, r):
    """Dilatazione con disco, senza 'avvolgere' i bordi dell'immagine."""
    ri = int(np.ceil(r))
    H, W = mask.shape
    pad = np.pad(mask, ri)
    out = mask.copy()
    for dy in range(-ri, ri + 1):
        for dx in range(-ri, ri + 1):
            if dx * dx + dy * dy <= r * r and (dx or dy):
                out |= pad[ri + dy:ri + dy + H, ri + dx:ri + dx + W]
    return out


# ---------------------------------------------------------------- pose
def idle_pose(i, n=4):
    ph = 2 * np.pi * i / n
    br = 0.5 - 0.5 * np.cos(ph)
    return dict(run=False, bob=-0.05 * br, head_bob=-0.04 * (0.5 - 0.5 * np.cos(ph - 0.9)), lean=0.0,
                breathe=br, leg_l=0.0, leg_r=0.0, lift_l=0.0, lift_r=0.0,
                arm_l=0.10 + 0.04 * np.sin(ph), arm_r=0.06 - 0.04 * np.sin(ph),
                tail=ph, sash=0.02 * np.sin(ph), blink=(i == n - 1))


def run_pose(i, n=6):
    ph = 2 * np.pi * i / n
    s, c = np.sin(ph), np.cos(ph)
    return dict(run=True, bob=0.06 * np.cos(2 * ph), head_bob=0.0, lean=0.10, breathe=0.0,
                leg_l=0.60 * s, leg_r=-0.60 * s, lift_l=0.24 * max(0, c), lift_r=0.24 * max(0, -c),
                arm_l=-0.75 * s, arm_r=0.75 * s, tail=ph * 2, sash=0.05 * s, blink=False)


# ---------------------------------------------------------------- output
def strip(frames):
    s = Image.new("RGBA", (FW * len(frames), FH), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        s.paste(f, (i * FW, 0))
    return s


def on_bg(img, bg):
    base = Image.new("RGBA", img.size, bg + (255,))
    base.alpha_composite(img)
    return base


def game_background():
    """Sfondo del capitolo 1 del gioco, per vedere il ninja nel contesto."""
    layers = ["sky", "mountains", "treeline", "clouds", "ground"]
    bg = None
    for name in layers:
        path = GAME_ASSETS / "capitolo1_castello" / f"{name}.png"
        if not path.exists():
            return None
        im = Image.open(path).convert("RGBA")
        bg = im if bg is None else (bg.alpha_composite(im) or bg)
    return bg


def main():
    if "--test" in sys.argv:
        render(idle_pose(0)).save(OUT_DIR / "test_frame.png")
        print("ok test")
        return
    idle = [render(idle_pose(i)) for i in range(4)]
    print("idle ok")
    run = [render(run_pose(i)) for i in range(6)]
    print("run ok")
    strip(idle).save(OUT_DIR / "ninja_cartoon_idle.png")
    strip(run).save(OUT_DIR / "ninja_cartoon_run.png")

    bg = (236, 232, 244)
    for name, frames, ms in (("idle", idle, 180), ("corsa", run, 95)):
        g = [on_bg(f, bg).convert("RGB") for f in frames]
        g[0].save(OUT_DIR / f"anteprima_{name}.gif", save_all=True, append_images=g[1:], duration=ms, loop=0)

    # foglio di anteprima
    pad = 20
    sheet = Image.new("RGBA", (pad + 6 * (FW + pad), pad + 2 * (FH + 30 + pad)), bg + (255,))
    d = ImageDraw.Draw(sheet)
    y = pad
    for label, frames in (("IDLE (4 frame)", idle), ("CORSA (6 frame)", run)):
        d.text((pad, y), label, fill=(40, 30, 60))
        y += 24
        for i, f in enumerate(frames):
            sheet.alpha_composite(f, (pad + i * (FW + pad), y))
        y += FH + pad
    sheet.save(OUT_DIR / "anteprima.png")

    # confronto con il ninja attuale
    cur_idle = GAME_ASSETS / "comuni" / "ninja_idle.png"
    if cur_idle.exists():
        cur = Image.open(cur_idle).convert("RGBA").crop((0, 0, FW, FH))
        cmp_ = Image.new("RGBA", (FW * 2 + pad * 3, FH + 30 + pad * 2), bg + (255,))
        dd = ImageDraw.Draw(cmp_)
        dd.text((pad, pad), "ATTUALE", fill=(40, 30, 60))
        dd.text((FW + pad * 2, pad), "NUOVO CARTOON", fill=(40, 30, 60))
        cmp_.alpha_composite(cur, (pad, pad + 24))
        cmp_.alpha_composite(idle[0], (FW + pad * 2, pad + 24))
        cmp_.save(OUT_DIR / "confronto_attuale_vs_cartoon.png")

    # nel gioco
    gb = game_background()
    if gb is not None:
        scene_im = gb.copy()
        x0 = (scene_im.width - FW) // 2
        scene_im.alpha_composite(run[1], (x0, scene_im.height - FH - 170))
        scene_im.convert("RGB").save(OUT_DIR / "anteprima_nel_gioco.png")
    print("ok ->", OUT_DIR)


if __name__ == "__main__":
    main()
