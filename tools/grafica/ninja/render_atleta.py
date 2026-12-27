"""Ninja atletico in stile cartoon (cel shading), idle 4 frame + corsa 6 frame.

Riusa il renderer di render_cartoon.py (stessa cartella) (raymarching SDF + cel shading)
e sostituisce solo il modello: proporzioni slanciate, busto a V, arti con gomiti e ginocchia.

Uso:  python render_atleta.py            (tutti i frame + anteprime)
      python render_atleta.py --test     (frame idle 0 e corsa 1)
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_cartoon as rc  # noqa: E402
from render_cartoon import V, COL, Part, sd_sphere, sd_ellipsoid, sd_capsule, sd_roundbox, sd_band  # noqa: E402

OUT_DIR = HERE / "anteprime"          # anteprime e prove (non nel gioco)
OUT_DIR.mkdir(exist_ok=True)
FW, FH = rc.FW, rc.FH
GROUND_ANKLE = -0.05          # altezza caviglia quando il piede poggia
COL["scabbard"] = rc.lin((92, 40, 52))
COL["brow"] = rc.lin((22, 16, 28))
rc.MAT["scabbard"] = (0.35, 30)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def unit(v):
    return v / np.linalg.norm(v)


def build(f):
    parts = []
    R = 0.47                                   # raggio testa (era 1.0: testa molto piu' piccola)

    # ---------------- gambe (relative alle anche, poi appoggiate a terra)
    legs = []
    for side, (th, kb) in ((-1, f["leg_l"]), (1, f["leg_r"])):
        hip = V(side * 0.19, 0, 0)
        knee = hip + 0.72 * unit(V(side * f["spread"], -np.cos(th), np.sin(th)))
        ang = th - kb
        ankle = knee + 0.72 * unit(V(side * f["spread"] * 0.4, -np.cos(ang), np.sin(ang)))
        legs.append((side, hip, knee, ankle))
    y0 = GROUND_ANKLE - min(l[3][1] for l in legs)   # anche all'altezza giusta
    lean = f["lean"]

    def W(rel):
        """Da coordinate relative alle anche a mondo, con inclinazione in avanti del busto."""
        w = rel + V(0, y0, 0)
        w[2] += lean * max(rel[1], 0)
        return w

    b = f["bob"]
    pelvis_c = W(V(0, 0.08, 0))
    belly_c = W(V(0, 0.46 + b, 0))
    chest_c = W(V(0, 0.91 + b, 0))
    head_c = W(V(0, 1.86 + b + f["head_bob"], 0.02))
    chest_r = V(0.56, 0.40 * (1 + 0.03 * f["breathe"]), 0.31)

    # ---------------- busto unico: bacino + addome + petto fusi (forma a V)
    def torso_sdf(p):
        d = smin(sd_ellipsoid(p, belly_c, V(0.33, 0.34, 0.24)), sd_ellipsoid(p, chest_c, chest_r), 0.16)
        d = smin(d, sd_ellipsoid(p, pelvis_c, V(0.36, 0.24, 0.25)), 0.10)
        return smin(d, sd_capsule(p, chest_c + V(0, 0.3, 0), head_c - V(0, 0.35, 0), 0.12), 0.08)

    def paint_torso(p, n):
        q = p - chest_c
        col = np.tile(COL["cloth"], (len(p), 1))
        chev = (q[:, 2] > 0) & (np.abs(q[:, 0]) < 0.26) & (np.abs(q[:, 1] - (0.12 - 0.62 * np.abs(q[:, 0]))) < 0.032)
        col[chev] = COL["cloth_light"]
        col[p[:, 1] > head_c[1] - 0.62] = COL["mask"]          # collo coperto dalla maschera
        return col

    parts.append(Part("torso", torso_sdf, "cloth", None, paint_torso))
    belt_c = W(V(0, 0.24 + b * 0.5, 0))
    parts.append(Part("belt", lambda p: np.maximum(sd_ellipsoid(p, belt_c, V(0.36, 0.30, 0.27)),
                                                   np.abs(p[:, 1] - belt_c[1]) - 0.07), "red", COL["red"]))
    sash_c = belt_c + V(0.24 + f["sash"], -0.20, 0.20)
    parts.append(Part("sash", lambda p: sd_ellipsoid(p, sash_c, V(0.08, 0.20, 0.04)), "red", COL["red_dark"]))

    # ---------------- spada sulla schiena (elsa oltre la spalla destra, fodero dietro l'anca sinistra)
    tsuba = W(V(0.34, 1.40 + b, -0.36))
    top = W(V(0.66, 1.98 + b, -0.40))
    tip = W(V(-0.42, 0.05 + b, -0.36))
    parts.append(Part("scabbard", lambda p: sd_capsule(p, tsuba, tip, 0.065, 0.05), "scabbard", COL["scabbard"]))
    parts.append(Part("tsuba", lambda p: sd_ellipsoid(p, tsuba, V(0.11, 0.035, 0.11)), "metal", COL["metal"]))
    if not f.get("grip"):          # nell'attacco la spada e' sguainata: resta solo il fodero
        parts.append(Part("hilt", lambda p: sd_capsule(p, tsuba, top, 0.055), "hilt", COL["hilt"]))
        parts.append(Part("pommel", lambda p: sd_sphere(p, top, 0.06), "metal", COL["metal"]))

    # ---------------- testa (stessa pittura del cartoon, piu' sopracciglia)
    def paint_head(p, n):
        col = rc_head_paint(p, n)
        u = (p - head_c) / np.linalg.norm(p - head_c, axis=1, keepdims=True)
        if not f["blink"]:
            for sx in (-1, 1):
                ex, ey = u[:, 0] - sx * 0.30, u[:, 1]
                brow_y = 0.165 + 0.40 * (ex * sx)
                brow = (u[:, 2] > 0.3) & (np.abs(ey - brow_y) < 0.03) & (np.abs(ex) < 0.17)
                col[brow] = COL["brow"]
        return col

    def rc_head_paint(p, n):
        q = p - head_c
        u = q / np.linalg.norm(q, axis=1, keepdims=True)
        col = np.tile(COL["hood"], (len(p), 1))
        face = (u[:, 2] > 0.36) & (u[:, 1] > -0.13) & (u[:, 1] < 0.32)
        col[(u[:, 1] <= -0.13) & (u[:, 2] > -0.25)] = COL["mask"]
        col[face] = COL["skin"]
        for sx in (-1, 1):
            ex, ey = u[:, 0] - sx * 0.30, u[:, 1] - 0.03
            if f["blink"]:
                lid = face & (np.abs(ey + 0.01 + 1.5 * ex ** 2) < 0.03) & (np.abs(ex) < 0.15)
                col[lid] = COL["pupil"]
                continue
            ey = ey - 0.25 * ex * sx
            e = (ex / 0.175) ** 2 + (ey / 0.115) ** 2
            col[face & (e < 1.0)] = COL["pupil"]
            col[face & (e < 0.62)] = COL["eye"]
            pe = ((ex - 0.02 * sx * 0 - 0.012) / 0.065) ** 2 + (ey / 0.085) ** 2
            col[face & (pe < 1.0)] = COL["pupil"]
            hl = ((ex + 0.04) / 0.035) ** 2 + ((ey - 0.04) / 0.035) ** 2
            col[face & (hl < 1.0)] = COL["white"]
        return col

    def scaled(fn, *args):
        return lambda p: R * fn(head_c + (p - head_c) / R, head_c, *args)

    def smax(a, b, k):
        return -smin(-a, -b, k)

    JAW_L = unit(V(-0.78, -0.62, 0.0))
    JAW_R = unit(V(0.78, -0.62, 0.0))
    CHIN_F = unit(V(0.0, -0.55, 0.84))
    TOP_L = unit(V(-0.62, 0.78, 0.0))
    TOP_R = unit(V(0.62, 0.78, 0.0))
    TOP_F = unit(V(0.0, 0.70, 0.71))
    CHEEK_L = unit(V(-0.70, 0.0, 0.71))
    CHEEK_R = unit(V(0.70, 0.0, 0.71))

    def head_sdf(p):
        """Testa squadrata: ellissoide tagliato da piani (tempie, zigomi, mascella, mento)."""
        q = (p - head_c) / R
        d = sd_ellipsoid(q, V(0, 0, 0), V(0.94, 1.06, 0.98))
        k = 0.035
        d = smax(d, np.abs(q[:, 0]) - 0.80, k)                 # tempie piatte
        d = smax(d, q[:, 2] - 0.90, k)                         # viso frontale piatto
        d = smax(d, q @ CHEEK_L - 0.80, k)                     # zigomi
        d = smax(d, q @ CHEEK_R - 0.80, k)
        d = smax(d, q @ JAW_L - 0.70, k)                       # mascella angolata
        d = smax(d, q @ JAW_R - 0.70, k)
        d = smax(d, q @ CHIN_F - 0.74, k)                      # smusso del mento
        d = smax(d, -q[:, 1] - 0.88, k)                        # mento piatto
        d = smax(d, q[:, 1] - 0.92, k)                         # calotta appiattita
        d = smax(d, q @ TOP_L - 0.84, k)                       # spigoli superiori
        d = smax(d, q @ TOP_R - 0.84, k)
        d = smax(d, q @ TOP_F - 0.88, k)
        return d * R

    parts.append(Part("head", head_sdf, "hood", None, paint_head))
    band_y = head_c[1] + 0.40 * R
    parts.append(Part("band", lambda p: smax(head_sdf(p) - 0.045, np.abs(p[:, 1] - band_y) - 0.13 * R, 0.012),
                      "red", COL["red"]))
    parts.append(Part("plate", lambda p: sd_roundbox(p, head_c + R * V(0, 0.40, 0.985), R * V(0.20, 0.085, 0.03),
                                                     R * 0.025), "silver", COL["silver"]))

    knot = head_c + R * V(0.30, 0.40, -0.88)
    for k, (off, rad) in enumerate(((0.0, 0.055), (0.9, 0.045))):
        pts = []
        for i in range(6):
            s = i / 5
            if f["run"]:
                d = V(0.09 * i, 0.04 * i + 0.07 * np.sin(f["tail"] + i * 0.9 + off) * s - 0.07 * k * i, -0.10 * i)
            else:
                d = V(0.09 * i, -0.08 * i * s - 0.06 * k * i + 0.035 * np.sin(f["tail"] + i * 0.8 + off) * s,
                      -0.03 * i)
            pts.append(knot + d)
        col = COL["red"] if k == 0 else COL["red_dark"]
        for i in range(5):
            a, b2 = pts[i], pts[i + 1]
            r0, r1 = rad * (1 - 0.12 * i), rad * (1 - 0.12 * (i + 1))
            parts.append(Part(f"tail{k}", (lambda a, b2, r0, r1: lambda p: sd_capsule(p, a, b2, r0, r1))(a, b2, r0, r1),
                              "red", col))

    # ---------------- gambe: coscia + stinco con fasce crema + tabi
    for side, hip, knee, ankle in legs:
        hip_w, knee_w, ankle_w = W(hip), W(knee), W(ankle)
        # il piede resta a terra: niente inclinazione del busto sotto le anche
        knee_w[2], ankle_w[2] = knee[2], ankle[2]
        foot = ankle_w + V(0, -0.11, 0.10)

        def leg_sdf(p, h=hip_w, k=knee_w, a=ankle_w):
            return smin(sd_capsule(p, h, k, 0.19, 0.14), sd_capsule(p, k, a, 0.14, 0.10), 0.05)

        def paint_leg(p, n, k=knee_w, a=ankle_w):
            col = np.tile(COL["cloth"], (len(p), 1))
            ka = a - k
            h = np.clip((p - k) @ ka / (ka @ ka), -1, 1.2)
            col[h > 0.45] = COL["cream"]
            return col

        parts.append(Part(f"leg{side}", leg_sdf, "cloth", None, paint_leg))
        parts.append(Part(f"foot{side}", (lambda c: lambda p: sd_ellipsoid(p, c, V(0.135, 0.12, 0.26)))(foot),
                          "shoe", COL["shoe"]))

    # ---------------- spada impugnata (attacco): impugnatura, tsuba, lama
    grip = f.get("grip")
    if grip:
        G = W(V(*grip[0]))
        A = unit(V(*grip[1]))
        butt, guard = G - A * 0.26, G + A * 0.12
        base, tipb = G + A * 0.17, G + A * 1.20
        parts.append(Part("g_hilt", lambda p: sd_capsule(p, butt, guard, 0.05), "hilt", COL["hilt"]))
        parts.append(Part("g_tsuba", lambda p: sd_capsule(p, guard, guard + A * 0.03, 0.12), "metal", COL["metal"]))
        parts.append(Part("g_blade", lambda p: sd_capsule(p, base, tipb, 0.045, 0.012), "silver", COL["silver"]))

    # ---------------- braccia: spalla, gomito, polso fasciato, mano
    for side, (a, c) in ((-1, f["arm_l"]), (1, f["arm_r"])):
        sh = W(V(side * 0.56, 1.16 + b, 0))
        elbow = sh + 0.50 * unit(V(side * f["abd"], -np.cos(a), np.sin(a)))
        hand = elbow + 0.46 * unit(V(side * 0.04, -np.cos(a + c), np.sin(a + c)))
        ik = (f.get("ik") or {}).get(side)      # mano portata in un punto preciso (boss: lancio)
        if grip or ik is not None:
            # IK a due ossa: la mano va sull'impugnatura (destra in alto, sinistra in basso)
            if ik is not None:
                want = W(V(*ik))
            elif side == 1:
                want = G + A * 0.04
            elif f.get("lh") is not None:
                want = W(V(*f["lh"]))
            else:
                want = G - A * 0.16
            L1, L2 = 0.55, 0.52
            dv = want - sh
            L = float(np.clip(np.linalg.norm(dv), 0.15, L1 + L2 - 0.01))
            dn = dv / np.linalg.norm(dv)
            hand = sh + dn * L
            aa = (L1 * L1 - L2 * L2 + L * L) / (2 * L)
            hh = np.sqrt(max(L1 * L1 - aa * aa, 0.0))
            pole = V(*f["pole"][side]) if f.get("pole") and side in f["pole"] else V(side * 1.0, -0.7, -0.35)
            pole = unit(pole - dn * (pole @ dn))
            elbow = sh + dn * aa + pole * hh

        def arm_sdf(p, s=sh, e=elbow, h=hand):
            d = smin(sd_capsule(p, s, e, 0.145, 0.115), sd_capsule(p, e, h, 0.115, 0.095), 0.05)
            return smin(d, sd_sphere(p, s + V(0, 0.02, 0), 0.165), 0.06)

        def paint_arm(p, n, e=elbow, h=hand):
            col = np.tile(COL["cloth"], (len(p), 1))
            eh = h - e
            t = np.clip((p - e) @ eh / (eh @ eh), -1, 1.2)
            col[t > 0.40] = COL["cream"]
            return col

        parts.append(Part(f"arm{side}", arm_sdf, "cloth", None, paint_arm))
        f.setdefault("_hands", {})[side] = hand
        f.setdefault("_shoulders", {})[side] = sh
        parts.append(Part(f"hand{side}", (lambda cc: lambda p: sd_sphere(p, cc, 0.12))(hand), "skin", COL["skin"]))
        if side == -1 and not grip:
            blade = hand + V(0, -0.24, 0.02)
            parts.append(Part("kunai", (lambda cc: lambda p: sd_ellipsoid(p, cc, V(0.05, 0.19, 0.018)))(blade),
                              "metal", COL["metal"]))
    if f.get("extra"):                 # pezzi in piu' (boss: spallacci, shuriken in mano)
        f["extra"](parts, W, b, f)
    return parts


# ---------------------------------------------------------------- pose
def idle_pose(i, n=4):
    ph = 2 * np.pi * i / n
    br = 0.5 - 0.5 * np.cos(ph)
    return dict(run=False, bob=-0.02 * br, head_bob=-0.015 * (0.5 - 0.5 * np.cos(ph - 0.9)), lean=0.03,
                breathe=br, spread=0.13, leg_l=(0.05, 0.16), leg_r=(-0.02, 0.12),
                arm_l=(0.18 + 0.02 * np.sin(ph), 0.75), arm_r=(0.05 - 0.02 * np.sin(ph), 0.35), abd=0.20,
                tail=ph, sash=0.01 * np.sin(ph), blink=(i == n - 1))


def run_pose(i, n=6):
    ph = 2 * np.pi * i / n

    def leg(q):
        return (0.75 * np.sin(q), 0.30 + 1.40 * max(0.0, np.cos(q)))

    s = np.sin(ph)
    return dict(run=True, bob=0.03 * np.cos(2 * ph), head_bob=0.0, lean=0.17, breathe=0.0, spread=0.05,
                leg_l=leg(ph), leg_r=leg(ph + np.pi),
                arm_l=(-0.85 * s, 1.45), arm_r=(0.85 * s, 1.45), abd=0.12,
                tail=ph * 2, sash=0.03 * s, blink=False)


def attack_pose(k):
    """Fendente da in alto a destra a in basso a sinistra (come lo vede chi viene attaccato).
    k: 0 carica (spada alta), 1 colpo (lama verso di noi), 2 fine del taglio, 3 ritorno."""
    grips = [((0.52, 2.02, 0.12), (-0.30, 0.80, -0.52)),
             ((0.15, 1.45, 0.62), (-0.15, 0.45, 0.88)),
             ((-0.22, 0.80, 0.52), (-0.70, -0.60, 0.35)),
             ((-0.15, 0.86, 0.42), (-0.45, -0.85, 0.25))]
    lean = [0.02, 0.16, 0.24, 0.18][k]
    return dict(run=False, bob=[0.03, 0.0, -0.06, -0.04][k], head_bob=0.0, lean=lean, breathe=0.0, spread=0.16,
                leg_l=(0.38, 0.55), leg_r=(-0.30, 0.25), arm_l=(0.2, 0.5), arm_r=(0.2, 0.5), abd=0.2,
                tail=0.8 * k, sash=0.02, blink=False, grip=grips[k],
                lh=(-0.05, 1.35, 0.5) if k == 0 else None)


# ---------------------------------------------------------------- output
def strip(frames):
    s = Image.new("RGBA", (FW * len(frames), FH), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        s.paste(fr, (i * FW, 0))
    return s


def main():
    rc.build = build
    if "--test" in sys.argv:
        strip([rc.render(idle_pose(0)), rc.render(run_pose(1))]).save(OUT_DIR / "test.png")
        print("ok test")
        return
    idle = [rc.render(idle_pose(i)) for i in range(4)]
    run = [rc.render(run_pose(i)) for i in range(6)]
    strip(idle).save(OUT_DIR / "ninja_atleta_idle.png")
    strip(run).save(OUT_DIR / "ninja_atleta_run.png")

    bg = (236, 232, 244)
    for name, frames, ms in (("idle", idle, 180), ("corsa", run, 95)):
        g = [rc.on_bg(fr, bg).convert("RGB") for fr in frames]
        g[0].save(OUT_DIR / f"anteprima_{name}.gif", save_all=True, append_images=g[1:], duration=ms, loop=0)

    pad = 20
    sheet = Image.new("RGBA", (pad + 6 * (FW + pad), pad + 2 * (FH + 30 + pad)), bg + (255,))
    d = ImageDraw.Draw(sheet)
    y = pad
    for label, frames in (("IDLE (4 frame)", idle), ("CORSA (6 frame)", run)):
        d.text((pad, y), label, fill=(40, 30, 60))
        y += 24
        for i, fr in enumerate(frames):
            sheet.alpha_composite(fr, (pad + i * (FW + pad), y))
        y += FH + pad
    sheet.save(OUT_DIR / "anteprima.png")

    cur = rc.GAME_ASSETS / "comuni" / "ninja_idle.png"
    if cur.exists():
        c = Image.open(cur).convert("RGBA").crop((0, 0, FW, FH))
        cmp_ = Image.new("RGBA", (FW * 2 + pad * 3, FH + 30 + pad * 2), bg + (255,))
        dd = ImageDraw.Draw(cmp_)
        dd.text((pad, pad), "ATTUALE", fill=(40, 30, 60))
        dd.text((FW + pad * 2, pad), "NUOVO ATLETICO", fill=(40, 30, 60))
        cmp_.alpha_composite(c, (pad, pad + 24))
        cmp_.alpha_composite(idle[0], (FW + pad * 2, pad + 24))
        cmp_.save(OUT_DIR / "confronto_attuale_vs_atleta.png")
    print("ok ->", OUT_DIR)


if __name__ == "__main__":
    main()
