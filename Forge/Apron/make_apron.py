"""Builds the shopkeeper aprons (mesh, skin weights, textures, icons) on the game's player bodies. See README.md.
  blender -b --python make_apron.py -- <folder with PlayerModel0/1.json + armour json> <assets out> <preview out> [quick]"""
import bpy, gzip, json, math, os, struct, sys
import numpy as np
from mathutils import Vector
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tailor import *

argv = sys.argv[sys.argv.index("--") + 1:]
GAME, OUT, PREVIEW = argv[:3]
QUICK = "quick" in argv
os.makedirs(OUT, exist_ok=True); os.makedirs(PREVIEW, exist_ok=True)

# ---- patterns ----
SHAPES = {   # metres, on the 2.0 m body mesh
    "full":  dict(waist=1.17, top=1.50, hem=0.62, bib=0.128, side=0.255, hemw=0.315, pocket=(0.125, 0.80, 0.98)),
    "long":  dict(waist=1.17, top=1.51, hem=0.50, bib=0.140, side=0.275, hemw=0.345, pocket=(0.135, 0.80, 0.98)),
    "waist": dict(waist=1.17, top=None, hem=0.80, bib=None, side=0.275, hemw=0.315, pocket=(0.205, 0.87, 1.065), pouches=3),   # a booth keeper's money apron
}
PANEL, LEATHER, POCKET, LINING, METAL, TOWEL = (0, 0, .62, 1), (.64, 0, .70, 1), (.72, 0, 1, .22), (.72, .26, 1, .60), (.72, .64, .84, .74), (.72, .78, 1, 1)
CREASES = [(-.62, .10, 1.0, -.05), (-.12, .12, .7, .04), (.48, .10, 1.1, .06)]   # painted only: where, how wide, how strong, how far it drifts to the hem
COLS, SKIRT, BIB = 28, 11, 8


def uvin(box, a, b):
    return (box[0] + (box[2] - box[0]) * a, box[1] + (box[3] - box[1]) * b)


def make(body, s):
    waist, top, hem = s["waist"], s["top"], s["hem"]
    d = Drape(body, waist, top or waist + 0.05)
    d._tr = trunk(body)
    c = Cloth(body.nb)
    rows = SKIRT + (BIB if top else 1)
    ztop = top or waist + 0.018

    def width(z):
        if z >= waist and top:
            t = (z - waist) / (top - waist)
            return s["bib"] + (s["side"] - s["bib"]) * (1 - t) ** 1.8
        t = np.clip((waist - z) / (waist - hem), 0, 1)
        return s["side"] + (s["hemw"] - s["side"]) * t ** 0.8

    def height(u, j):
        if j <= SKIRT:
            zh = hem + 0.075 * smooth((abs(u) - 0.72) / 0.28) ** 1.5         # rounded hem corners
            return zh + (waist - zh) * (j / SKIRT)
        t = (j - SKIRT) / (rows - SKIRT)
        zt = ztop - (0.014 * (1 - u * u) if top else 0)                       # the neckline dips
        return waist + (zt - waist) * t

    ph, pz0, pz1 = s["pocket"]

    def crease(u, z):
        """A few soft creases below the belt. They are light in the texture: the cloth itself hangs smooth."""
        t = np.clip((waist - z) / (waist - hem), 0, 1)
        return sum(h * math.exp(-((u - uc - dr * t) / w) ** 2) for uc, w, h, dr in CREASES) * float(smooth(t / .25))

    # ---- the cloth panel: bib and skirt in one piece, two faces and a hem ----
    U = np.linspace(-1, 1, COLS + 1)
    Z = np.array([[height(u, j) for u in U] for j in range(rows + 1)])
    TH = np.array([[d.angle_at(u * width(z), z) for u, z in zip(U, r)] for r in Z])
    F = np.array([[crease(u, z) for u, z in zip(U, r)] for r in Z])
    W = np.array([[d.skin(d.point(a, z)) for a, z in zip(ra, rz)] for ra, rz in zip(TH, Z)])
    for j in range(rows + 1):                          # legs share the cloth between them: wide blend across the skirt
        t = np.clip((waist - Z[j].mean()) / (waist - hem), 0, 1)
        sig = 0.05 + 0.24 * t
        K = np.exp(-((U[:, None] - U[None]) / sig) ** 2); K /= K.sum(1)[:, None]
        W[j] = K @ W[j]
    for _ in range(3):
        P = np.concatenate([W[:1], W, W[-1:]])
        W = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    OUTER, INNER = 0.008, 0.001
    vv = (Z - hem) / (ztop - hem)
    grid = {}
    for name, off in (("o", OUTER), ("i", INNER)):
        g = np.zeros((rows + 1, COLS + 1), int)
        for j in range(rows + 1):
            for k in range(COLS + 1):
                box = PANEL if name == "o" else LINING
                g[j, k] = c.add(d.point(TH[j, k], Z[j, k], off), uvin(box, (U[k] + 1) / 2, vv[j, k]), W[j, k], off)
        for j in range(rows):
            for k in range(COLS):
                q = (g[j, k], g[j, k + 1], g[j + 1, k + 1], g[j + 1, k])
                c.quad(*(q if name == "o" else q[::-1]))
        grid[name] = g
    border = [(0, k) for k in range(COLS + 1)] + [(j, COLS) for j in range(1, rows + 1)] + [(rows, k) for k in range(COLS - 1, -1, -1)] + [(j, 0) for j in range(rows - 1, 0, -1)]
    ring = []
    for j, k in border:                                # the hem's thickness (own vertices: a crisp edge)
        a, b = grid["o"][j, k], grid["i"][j, k]
        ring.append((c.add(c.v[a], c.uv[a], W[j, k], c.o[a]), c.add(c.v[b], c.uv[a], W[j, k], c.o[b])))
    for n in range(len(ring)):
        a, b = ring[n], ring[(n + 1) % len(ring)]
        c.quad(a[1], b[1], b[0], a[0])

    def lay(arc, z, extra):
        """A point lying on the panel at (arc, z), `extra` above it, with its weights and total height."""
        w_ = width(z); u = np.clip(arc / w_, -1, 1)
        o = OUTER + extra
        th = d.angle_at(arc, z)
        k = (u + 1) / 2 * COLS; k0 = int(min(k, COLS - 1)); fk = k - k0
        j = int(np.clip(np.searchsorted(Z[:, k0], z) - 1, 0, rows - 1))
        fj = np.clip((z - Z[j, k0]) / (Z[j + 1, k0] - Z[j, k0]), 0, 1)
        w = (W[j, k0] * (1 - fk) + W[j, k0 + 1] * fk) * (1 - fj) + (W[j + 1, k0] * (1 - fk) + W[j + 1, k0 + 1] * fk) * fj
        return d.point(th, z, o), w, o

    # ---- patch pocket: stands off the cloth and gapes a little at the top ----
    parts = s.get("pouches", 1)
    pc, pr = (18, 5) if parts > 1 else (10, 5)
    def bulge(a):
        """1 in the middle of a pocket (or of each of its parts), 0 at the seams."""
        q = (a + 1) / 2 * parts % 1 if abs(a) < .999 else 0
        return min(1.0, min(q, 1 - q) * (8 if parts == 1 else 5))
    pg = np.zeros((pr + 3, pc + 1), int)
    for j in range(pr + 1):
        for k in range(pc + 1):
            a, b = k / pc * 2 - 1, j / pr
            corner = 0.022 * smooth((abs(a) - .7) / .3) * (1 - smooth(b / .35))
            z = pz0 + corner + (pz1 - pz0 - corner) * b
            edge = bulge(a)
            puff = 0.0015 + edge * (0.012 * math.sin(math.pi * min(.5, b * .9 + .06)) + 0.008 * b * b)
            sag = 0.008 * (1 - a * a) * b ** 4
            p, w, o = lay(a * ph, z - sag, puff)
            pg[j, k] = c.add(p, uvin(POCKET, (a + 1) / 2, b), w, o)
    for k in range(pc + 1):                            # the lip folds back inside
        a = k / pc * 2 - 1
        sag = 0.008 * (1 - a * a)
        top_v = pg[pr, k]
        pg[pr + 1, k] = c.add(c.v[top_v], uvin(LINING, (a + 1) / 2, .9), c.w[top_v], c.o[top_v])
        p, w, o = lay(a * ph, pz1 - 0.03 - sag, 0.001)
        pg[pr + 2, k] = c.add(p, uvin(LINING, (a + 1) / 2, .05), w, o)
    for j in list(range(pr)) + [pr + 1]:
        for k in range(pc):
            c.quad(pg[j, k], pg[j, k + 1], pg[j + 1, k + 1], pg[j + 1, k])
    band = [lay(a * ph * 0.985, pz1 - 0.012 - 0.008 * (1 - a * a), 0.0025 + bulge(a) * 0.0195) for a in np.linspace(-1, 1, 9 if parts == 1 else pc + 1)]
    c.ribbon([b[0] for b in band], [outward(b[0]) for b in band], 0.011, 0.004, LEATHER, [b[1] for b in band], [b[2] for b in band])

    # ---- belt all the way round, over the panel's waist ----
    n = 36
    ang = np.linspace(-math.pi, math.pi, n, endpoint=False)
    cover = d.angle_at(s["side"], waist)
    bo = [0.004 + 0.007 * float(smooth((cover + 0.12 - abs(a)) / 0.2)) for a in ang]
    bp = [d.point(a, waist + 0.004 * math.cos(a), o) for a, o in zip(ang, bo)]
    bw = [d.skin(d.point(a, waist)) for a in ang]
    c.ribbon(bp, [outward(p) for p in bp], 0.021 if top else 0.017, 0.009, (LEATHER[0], 0, LEATHER[2], 3.0), bw, bo, closed=True)

    # ---- the bow at the back: knot, two loops, two tails ----
    kn = d.skin(d.point(math.pi, waist)); base = d.radius(math.pi, waist)
    hang = np.zeros(body.nb); hang[0] = 1
    def back(x, z, out):
        th = math.pi - math.asin(np.clip(x / base, -1, 1))
        return d.point(th, z, out)
    for sd in (-1, 1):
        prof = [(0.010, .016, 0), (.045, .034, .010), (.085, .034, .004), (.108, .022, -.010), (.085, .012, -.016), (.040, .012, -.006), (.008, .014, 0)]
        path = catmull([back(sd * x, waist + z, o) for x, o, z in prof], 2)
        nr = []
        ctr = np.mean(path, 0)
        for i, p in enumerate(path):
            t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
            m = np.cross(t, (0, 0, 1)); m /= np.linalg.norm(m)
            nr.append(m if m @ (p - ctr) > 0 else -m)
        off = [np.linalg.norm(p[:2] - np.array([0, YC])) - base for p in path]
        c.ribbon(path, nr, 0.017, 0.004, LEATHER, [kn] * len(path), off, taper=np.interp(np.linspace(0, 1, len(path)), [0, .2, .5, .8, 1], [.6, 1, 1.15, 1, .6]))
        ln = 0.25 if sd > 0 else 0.20
        zs = np.linspace(waist - .005, waist - ln, 7)
        path = [back(sd * (0.012 + 0.045 * ((waist - z) / ln) ** .8), z, 0.016 + 0.004 * math.sin((waist - z) * 22 + sd)) for z in zs]
        ws = [kn * (1 - i / 6) + hang * (i / 6) for i in range(7)]
        c.ribbon(path, [outward(p) for p in path], 0.016, 0.004, LEATHER, ws, [0.016] * 7, taper=np.linspace(.75, 1.15, 7))
    path = [back(0, waist + z, 0.022) for z in (.021, .008, -.008, -.021)]
    c.ribbon(path, [outward(p) for p in path], 0.018, 0.014, LEATHER, [kn] * 4, [0.022] * 4, taper=[.75, 1, 1, .75])

    # ---- neck strap: bib corner, over the shoulder, round the nape ----
    if top:
        C = Vector((0, YC, ZC))
        arc = s["bib"] - 0.022
        starts = [lay(sd * arc, top - 0.03, 0.002) for sd in (-1, 1)]
        whole_body = tree(d.body.P, d.body.T)          # the shoulders too: part of them belongs to the arms, which the drape leaves out
        def shell(th, el, off):
            v = Vector((math.sin(th) * math.cos(el), -math.cos(th) * math.cos(el), math.sin(el)))
            hit = whole_body.ray_cast(C + v * 0.6, -v, 0.6)
            r = 0.6 - hit[3] if hit[0] is not None else 0.2
            return np.array(C + v * (r + off))
        up = lay(arc, top + 0.0, 0.002)[0] - np.array(C)
        th0, el0 = math.atan2(up[0], -up[1]), math.atan2(up[2], math.hypot(up[0], up[1]))
        keys = [(th0, el0), (math.radians(44), math.radians(50)), (math.radians(78), math.radians(67)), (math.radians(128), math.radians(71)), (math.pi, math.radians(69))]
        side = [shell(a, e, 0.014) for a, e in keys[1:]]
        tip, tw, to = starts[1]
        half = catmull([tip, lay(arc, top, 0.004)[0]] + side, 4)
        for _ in range(2):                              # pulled taut
            half[4:-1] = (half[3:-2] + 2 * half[4:-1] + half[5:]) / 4
        for i in range(5, len(half)):                   # but never into the skin
            v = Vector(half[i]) - C; r = v.length; v.normalize()
            hit = whole_body.ray_cast(C + v * 0.6, -v, 0.6)
            if hit[0] is not None and r < 0.6 - hit[3] + 0.010:
                half[i] = np.array(C + v * (0.6 - hit[3] + 0.010))
        whole = np.concatenate([half, (half * np.array([-1, 1, 1]))[::-1][1:]])
        inside = 0
        for q0, q1 in zip(whole[5:-5], whole[6:-4]):    # measured between the points as well
            for t in (0, .5):
                v = Vector(q0 + (q1 - q0) * t) - C; r = v.length; v.normalize()
                hit = whole_body.ray_cast(C + v * 0.6, -v, 0.6)
                inside += hit[0] is not None and r < 0.6 - hit[3] + 0.002
        print(f"APRON strap: {inside} points under the skin")
        nrm = [np.array((Vector(p) - C).normalized()) for p in whole]
        ws = [d.skin(p) for p in whole]
        for i in range(4):
            for q in (i, len(whole) - 1 - i):
                ws[q] = lay((arc if q == i else -arc), top - 0.03 + 0.0075 * i, 0)[1]
        ws = np.array(ws)
        for _ in range(3):
            ws[1:-1] = (ws[:-2] + 2 * ws[1:-1] + ws[2:]) / 4
        c.ribbon(whole, nrm, 0.0155, 0.006, (LEATHER[0], 0, LEATHER[2], 2.0), list(ws), [0.010] * len(whole))
        for p, w, o in starts:                          # a bronze stud holds each end
            stud(c, p + outward(p) * 0.006, outward(p), 0.013, w, o + 0.006)
    else:                                               # the money apron: coins, trade slips and a purse on the belt
        third = 2 * ph / 3
        for x, z, tilt in ((-.036, .004, -.35), (-.012, .010, .15), (.014, .005, -.1), (.036, .001, .4)):
            p, w, o = lay(x, pz1 + z - .006, .012 + .004 * (x > 0))
            n = outward(p); n = n + np.cross(n, (0, 0, 1)) * tilt; n /= np.linalg.norm(n)
            coin(c, p, n, .017, w, o)
        for x, up, lean in ((-third - .012, .040, .010), (-third + .014, .028, -.006)):
            pts = [lay(x + lean * q, pz1 - .03 + (up + .03) * q, .010 + .004 * (x > -third)) for q in (0, .5, 1)]
            c.ribbon([p[0] for p in pts], [outward(p[0]) for p in pts], .040, .003, TOWEL, [p[1] for p in pts], [p[2] for p in pts])
        at = s["side"] * 0.90                           # the purse: a drawstring bag, hung stiff from one spot
        _, pw_, _ = lay(at, waist - .06, 0)
        prof = [(waist - .012, .008), (waist - .034, .010), (waist - .042, .021), (waist - .050, .011), (waist - .068, .027), (waist - .092, .036), (waist - .116, .034), (waist - .134, .018), (waist - .138, .001)]
        rings = []
        for i, (z, r) in enumerate(prof):
            p0, _, o0 = lay(at, z, .012 + max(r * .75, .010)); n = outward(p0); sd_ = np.cross((0, 0, 1.), n)
            rings.append([c.add(p0 + sd_ * r * math.cos(q) + n * r * .75 * math.sin(q), uvin(LEATHER, .36 + .28 * abs(math.cos(q)), i / 8 * .5), pw_, o0 + r * .75 * math.sin(q))
                          for q in np.linspace(0, 2 * math.pi, 11)])
        for lo, hi in zip(rings[1:], rings):
            for k in range(10):
                c.quad(lo[k], lo[k + 1], hi[k + 1], hi[k])
    m = c.arrays()
    m["shade"] = panel_shade(m, grid["o"], F, vv, body, U)
    m["panel"] = (rows + 1) * (COLS + 1)              # the outer face comes first
    return m


def outward(p):
    v = np.array([p[0], p[1] - YC, 0.0])
    return v / np.linalg.norm(v)


def coin(c, p, n, r, w, o):
    """A flat gold disc, seen from both sides."""
    a = np.cross(n, (0, 0, 1)); a /= np.linalg.norm(a); b = np.cross(a, n)
    for sg in (1, -1):
        mid = c.add(p + n * .0015 * sg, uvin(METAL, .5, .5), w, o + .0015 * sg)
        ring = [c.add(p + (a * math.cos(q) + b * math.sin(q)) * r + n * .0015 * sg, uvin(METAL, .5 + .48 * math.cos(q), .5 + .48 * math.sin(q)), w, o + .0015 * sg)
                for q in np.linspace(0, 2 * math.pi, 11)[:-1]]
        for i in range(10):
            q, e = ring[i], ring[(i + 1) % 10]
            fn = np.cross(c.v[q] - c.v[mid], c.v[e] - c.v[mid])
            c.t.append((mid, q, e) if fn @ n * sg > 0 else (mid, e, q))


def stud(c, p, n, r, w, o):
    a = np.cross(n, (0, 0, 1)); a /= np.linalg.norm(a); b = np.cross(a, n)
    mid = c.add(p + n * r * .6, uvin(METAL, .5, .5), w, o + r * .6)
    ring = [c.add(p + (a * math.cos(q) + b * math.sin(q)) * r, uvin(METAL, .5 + .45 * math.cos(q), .5 + .45 * math.sin(q)), w, o) for q in np.linspace(0, 2 * math.pi, 7)[:-1]]
    for i in range(6):
        q, e = ring[i], ring[(i + 1) % 6]
        fn = np.cross(c.v[q] - c.v[mid], c.v[e] - c.v[mid])
        c.t.append((mid, q, e) if fn @ n > 0 else (mid, e, q))


def panel_shade(m, g, F, vv, body, U):
    """Baked light for the panel's texture: open sky seen by each point, plus the painted creases."""
    bv = tree(np.r_[m["V"], body.P], np.r_[m["T"], body.T + len(m["V"])])
    rng = np.random.default_rng(3); dirs = rng.normal(size=(40, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]
    S = np.zeros(g.shape)
    for idx, i in np.ndenumerate(g):
        n = m["N"][i]; o = Vector(m["V"][i] + n * 0.004); tot = hit = 0
        for v in dirs:
            v = v if v @ n > 0 else -v
            k = v @ n; tot += k
            if bv.ray_cast(o, Vector(v), 0.25)[0] is not None:
                hit += k
        S[idx] = 1 - hit / tot
    # a crease is a lit ridge with a soft shadow down one side
    S = np.clip(0.45 + 0.55 * S, 0, 1) * (1 + .13 * F - .20 * np.roll(F, 2, 1))
    # onto the texture: rows are at vv (nearly the same for every column)
    H = 256; Wd = int(256 * PANEL[2])
    out = np.zeros((H, Wd))
    x = np.linspace(-1, 1, Wd)
    cols = np.array([[np.interp(y, vv[:, k], S[:, k]) for k in range(len(U))] for y in (np.arange(H) + .5) / H])
    for y in range(H):
        out[y] = np.interp(x, U, cols[y])
    return out


# ---- styles: must match ApronStyles.cs ----
def C(r, g, b): return np.array([r, g, b]) / 255.0
STYLES = {
    "Drake_ShopApron":         ("full",  dict(cloth=C(196, 176, 136), dark=C(140, 118, 84), stitch=C(92, 60, 34), leather=C(92, 58, 34), trim=None, studs=False, hide=False)),
    "Drake_ShopApronBlack":    ("full",  dict(cloth=C(66, 66, 72), dark=C(36, 36, 42), stitch=C(176, 172, 160), leather=C(48, 38, 32), trim=C(158, 152, 140), studs=False, hide=False)),
    "Drake_ShopApronGreen":    ("full",  dict(cloth=C(22, 112, 74), dark=C(10, 70, 48), stitch=C(222, 214, 190), leather=C(70, 46, 30), trim=None, studs=False, hide=False, badge=True)),
    "Drake_ShopApronRed":      ("full",  dict(cloth=C(140, 46, 40), dark=C(88, 26, 26), stitch=C(216, 176, 88), leather=C(68, 42, 28), trim=C(196, 152, 70), studs=False, hide=False)),
    "Drake_ShopApronCafe":     ("waist", dict(cloth=C(108, 74, 50), dark=C(66, 43, 28), stitch=C(220, 202, 164), leather=C(58, 38, 26), trim=None, studs=False, hide=False)),
    "Drake_ShopApronMerchant": ("long",  dict(cloth=C(142, 94, 54), dark=C(88, 54, 30), stitch=C(60, 36, 20), leather=C(66, 42, 26), trim=None, studs=True, hide=True)),
}


def noise(rng, h, w, cell):
    g = rng.random((h // cell + 2, w // cell + 2))
    y, x = np.arange(h) / cell, np.arange(w) / cell
    i, j = y.astype(int), x.astype(int); a, b = smooth(y - i)[:, None], smooth(x - j)[None]
    return (g[i][:, j] * (1 - b) + g[i][:, j + 1] * b) * (1 - a) + (g[i + 1][:, j] * (1 - b) + g[i + 1][:, j + 1] * b) * a


def paint(st, shape, shade):
    """256 x 256, row 0 = bottom while painting."""
    rng = np.random.default_rng(11); N = 256
    img = np.zeros((N, N, 3)); s = SHAPES[shape]
    yy, xx = np.mgrid[0:N, 0:N]
    wear = .5 * noise(rng, N, N, 40) + .3 * noise(rng, N, N, 14) + .2 * noise(rng, N, N, 5)
    grain = rng.random((N, N))
    weave = np.where(((xx + yy) & 1) == 0, 1.0, 0.94) * np.where((yy % 4) == 0, .97, 1.0) if not st["hide"] else 1.0
    base = st["dark"][None, None] + (st["cloth"] - st["dark"])[None, None] * np.clip(.35 + .9 * wear, 0, 1.12)[..., None]
    base = base * (weave * (.95 + .1 * grain))[..., None]
    img[:] = base
    pw = int(N * PANEL[2]); ztop = s["top"] or s["waist"] + .018; mm = (ztop - s["hem"]) / N      # metres per pixel up the panel
    P = img[:, :pw]
    u = np.abs(np.linspace(-1, 1, pw))[None].repeat(N, 0); v = yy[:, :pw]
    # distance in from the edge, in pixels
    ex = (1 - u) * pw / 2; ey = np.minimum(v, N - 1 - v)
    e = np.minimum(ex, ey)
    hemband = e < 6
    P[hemband] = P[hemband] * .80
    if st["trim"] is not None:
        P[e < 4] = st["trim"] * (.85 + .25 * grain[:, :pw][e < 4])[:, None]
    along = np.where(ex < ey, v, xx[:, :pw])
    st_line = (np.abs(e - 7) < .8) & (along % 5 < 3)
    P[st_line] = st["stitch"]
    if st["studs"]:
        for off in range(14, N - 8, 17):
            for px in (11, pw - 12):
                P[off - 1:off + 2, px - 1:px + 2] = C(150, 116, 52); P[off, px] = C(232, 196, 110); P[off - 2, px - 1:px + 2] *= .55
    # use: darker towards the hem and round the hands' reach
    grime = np.clip(1 - v / (N * .30), 0, 1) * .22 * noise(rng, N, pw, 22)
    P *= (1 - grime)[..., None]
    P *= np.clip(shade, .35, 1.25)[..., None]
    img[:, :pw] = P
    # leather straps and belt, stitched down both sides
    a, b = int(N * LEATHER[0]) - 2, int(N * LEATHER[2]) + 2
    L = st["leather"] * (.72 + .55 * wear[:, a:b, None]) * (.9 + .2 * grain[:, a:b, None])
    w = b - a; q = np.minimum(np.arange(w), w - 1 - np.arange(w))
    L[:, q < 4] *= .72
    L[(yy[:, a:b] % 6 < 3) & (q[None] == 6).repeat(N, 0)] = st["stitch"] * .8 + st["leather"] * .2
    L[:, (q > 6)] *= 1.10
    img[:, a:b] = L
    def region(box):
        return slice(int(box[1] * N), int(box[3] * N)), slice(int(box[0] * N), int(box[2] * N))
    r = region(POCKET); Q = base[r] * .97; h, w = Q.shape[:2]
    y, x = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(x, w - 1 - x), y)
    Q[e < 3] *= .74; Q[(e == 4) & ((x + y) % 5 < 3)] = st["stitch"]
    n = s.get("pouches", 2)
    for i in range(1, n):
        sx = round(w * i / n); Q[(np.abs(x - sx) < 1) & (y % 5 < 3)] = st["stitch"] * .6 + st["cloth"] * .4; Q[(np.abs(x - sx) == 1)] *= .85
    Q *= (.80 + .24 * smooth(y / h * 1.4))[..., None]
    img[r] = Q
    r = region(LINING); img[r] = base[r] * .50 + st["dark"] * .10
    r = region(METAL); h, w = img[r].shape[:2]; y, x = np.mgrid[0:h, 0:w]
    img[r] = (C(236, 184, 62) if "pouches" in s else C(186, 142, 66)) * np.clip(1.25 - .9 * np.hypot((x - w * .4) / w, (y - h * .62) / h), .4, 1.3)[..., None]
    r = region(TOWEL); h, w = img[r].shape[:2]; y, x = np.mgrid[0:h, 0:w]
    T = C(208, 196, 168) * (.82 + .22 * wear[r][..., None]) * (.94 + .1 * grain[r][..., None])
    T[(np.abs(y - h * .12) < 2) | (np.abs(y - h * .22) < 1)] = C(128, 48, 40); T[:, (np.minimum(np.arange(w), w - 1 - np.arange(w)) < 2)] *= .8
    if "pouches" in s:                                  # trade slips: lines of ink on parchment
        T = C(214, 198, 158) * (.84 + .22 * wear[r][..., None])
        T[(y % 7 == 3) & (np.abs(x - w / 2) < w * .34) & ((x // 5 + y) % 6 != 0)] = C(82, 60, 44)
    img[r] = T
    if st.get("badge"):
        img = badge(np.repeat(np.repeat(img, 2, 0), 2, 1), s)
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)[::-1]


def badge(img, s):
    """A round coffee-cup badge on the bib. The panel's texture is stretched to the bib's width, so it is drawn in metres."""
    N = len(img); pw = int(N * PANEL[2]); cz, R = 1.360, .084
    Q = 4                                               # samples per pixel each way
    v, u = np.mgrid[0:N * Q, 0:pw * Q]; z = s["hem"] + (v + .5) / (N * Q) * (s["top"] - s["hem"])
    t = np.clip((z - s["waist"]) / (s["top"] - s["waist"]), 0, 1)
    X = ((u + .5) / (pw * Q) * 2 - 1) * (s["bib"] + (s["side"] - s["bib"]) * (1 - t) ** 1.8) / R; Y = (z - cz) / R
    d = np.hypot(X, Y)
    cx = X + .07
    half = .36 - .10 * np.clip((.10 - Y) / .55, 0, 1) ** 2
    cup = (np.abs(cx) < half) & (Y < .10) & (Y > -.45)
    handle = (np.abs(np.hypot((cx - .38) / .9, Y + .13) - .15) < .045) & (cx > .30)
    saucer = (cx / .56) ** 2 + ((Y + .50) / .065) ** 2 < 1
    steam = np.zeros_like(cup)
    for x0 in (-.18, 0, .18):
        steam |= (np.abs(cx - x0 - .045 * np.sin((Y - .18) * 13)) < .034) & (Y > .19) & (Y < .52 + .08 * (x0 == 0))
    ink = cup | handle | saucer | steam
    cream, green = C(236, 230, 212), C(8, 62, 42)
    col = np.where(((d < .74) & ~ink)[..., None], green, cream)
    col = np.where(((d > .80) & (d < .90))[..., None], green, col)
    a = (d < 1).astype(float)
    down = lambda m: m.reshape(N, Q, pw, Q, -1).mean((1, 3))
    a = down(a); col = down(col)
    P = img[:, :pw]; cloth = P.mean(-1, keepdims=True) / max(P[int(N * .8), pw // 4].mean(), 1e-3)
    P[:] = P * (1 - a) + col * np.clip(cloth, .85, 1.1) * a
    return img


# ---- build, check, write ----
bodies = [Body(f"{GAME}/PlayerModel{i}.json") for i in (0, 1)]
meshes = {}
for sh, s in SHAPES.items():
    for g, body in enumerate(bodies):
        m = meshes[sh, g] = make(body, s)
        W = full(m, body.nb); res = []
        tri = trunk(body)
        for pn, pose in POSES.items():
            G = pose_matrices(body, pose)
            Bp, Vp = deform(body.P, body.W, G), deform(m["V"], W, G)
            outer = m["T"][(m["T"] < m["panel"]).all(1)]
            bv = tree(Vp, outer)
            n = 0; worst = 0.0                          # skin standing proud of the panel's outer face
            for i in np.unique(tri):
                x, y, z = body.P[i]
                if y > 0 or abs(x) > .19 or not s["hem"] + .04 < z < (s["top"] or s["waist"]) - .02:
                    continue
                q = bv.find_nearest(Vector(Bp[i].tolist()), 0.12)
                if q[0] is not None:
                    dist = (Vector(Bp[i].tolist()) - q[0]).dot(q[1])
                    if dist > 0.002:
                        n += 1; worst = max(worst, dist)
            res.append(f"{pn} {n} ({worst * 100:.1f}cm)")
        print(f"APRON {sh}/{'fm'[g == 0]}: {len(m['V'])} verts {len(m['T'])} tris | skin through: " + ", ".join(res))


# over armour: how much of what the apron covers comes through it once the wearer moves
IRON = ("ArmorIronChest_attach_skin_IronArmor", "ArmorIronLegs_attach_skin_SilverWolfArmor_Legs.001")
PAD = ("ArmorPaddedCuirass_attach_skin_Padded_Cuirrass", "ArmorPaddedGreaves_attach_skin_Padded_Grieves")


def over(m, worn, waist):
    M = np.zeros((NH, NT))
    for b in worn:
        M = np.maximum(M, armour_map(b.P, b.T, b.W, waist))
    V = fit_over(m, spread(M, waist))
    return V, swing(V, full(m, worn[0].nb), worn, waist)


for label, names in (("iron", IRON), ("padded", PAD)):
    worn = [Body(f"{GAME}/{a}.json") for a in names]; m = meshes["full", 0]
    V, W = over(m, worn, SHAPES["full"]["waist"]); outer = m["T"][(m["T"] < m["panel"]).all(1)]; rest = tree(V, outer)
    covered = []
    for b in worn:
        d = b.P * (1, 1, 0) - (0, YC, 0); d /= np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None]
        covered.append([i for i in np.nonzero((b.W[:, ARMS].sum(1) < .35) & (b.P[:, 1] < 0))[0]
                        if rest.ray_cast(Vector(b.P[i].tolist()), Vector(d[i].tolist()), .12)[0] is not None])
    res = []
    for pn, pose in POSES.items():
        G = pose_matrices(bodies[0], pose); bv = tree(deform(V, W, G), outer); n = 0; worst = 0.0
        for b, ids in zip(worn, covered):
            for p in deform(b.P[ids], b.W[ids], G):
                q = bv.find_nearest(Vector(p.tolist()), .12)
                dist = (Vector(p.tolist()) - q[0]).dot(q[1]) if q[0] is not None else 0
                if dist > .002:
                    n += 1; worst = max(worst, dist)
        res.append(f"{pn} {n} ({worst * 100:.1f}cm)")
    print(f"APRON over {label}, {sum(map(len, covered))} covered points: " + ", ".join(res))

with open(f"{OUT}/apron_meshes.bytes", "wb") as raw:
    b = bytearray(b"DAP1") + struct.pack("<i", len(meshes))
    for (sh, g), m in meshes.items():
        name = f"{sh}{g}".encode()
        n = len(m["V"])
        b += struct.pack("<B", len(name)) + name + struct.pack("<iif", n, len(m["T"]), SHAPES[sh]["waist"])
        b += (m["V"]).astype("<f4").tobytes() + (np.round(m["N"] * 32767)).astype("<i2").tobytes() + m["UV"].astype("<f4").tobytes()
        b += m["O"].astype("<f4").tobytes() + m["J"].astype("u1").tobytes() + np.round(m["W"] * 65535).astype("<u2").tobytes() + m["T"].astype("<u2").tobytes()
    raw.write(gzip.compress(bytes(b), 9, mtime=0))
for name, (sh, st) in STYLES.items():
    Image.fromarray(paint(st, sh, meshes[sh, 0]["shade"])).save(f"{OUT}/{name}.png", optimize=True)
print("APRON wrote", os.path.getsize(f"{OUT}/apron_meshes.bytes"), "bytes of mesh")

# ---- pictures ----
if QUICK:
    sys.exit()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; D = bpy.data


def material(name, image=None, col=(.6, .45, .36, 1), rough=.9):
    mt = D.materials.new(name); mt.use_nodes = True; nt = mt.node_tree
    bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); bs.inputs["Roughness"].default_value = rough
    bs.inputs["Base Color"].default_value = col
    if image:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = D.images.load(image); t.interpolation = "Linear"
        nt.links.new(t.outputs["Color"], bs.inputs["Base Color"])
    mt.use_backface_culling = True
    return mt


def obj(name, V, T, mat, UV=None, N=None):
    me = D.meshes.new(name); me.from_pydata(V.tolist(), [], T.tolist()); me.materials.append(mat)
    if UV is not None:
        l = me.uv_layers.new(); l.data.foreach_set("uv", UV[T.reshape(-1)].reshape(-1).astype("f4"))
    me.update()
    if N is not None:
        me.polygons.foreach_set("use_smooth", [True] * len(T)); me.use_auto_smooth = True; me.normals_split_custom_set_from_vertices(N.tolist())
    o = D.objects.new(name, me); sc.collection.objects.link(o); return o


skin = material("skin"); steel = material("steel", col=(.30, .33, .37, 1), rough=.6)
mats = {n: material(n, f"{OUT}/{n}.png") for n in STYLES}
w = D.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.42, .47, .52, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .9
for e, r in ((3.2, (50, 0, -35)), (.8, (65, 0, 140))):
    l = D.lights.new("s", "SUN"); l.energy = e; lo = D.objects.new("s", l); lo.rotation_euler = [math.radians(a) for a in r]; sc.collection.objects.link(lo)
cam = D.objects.new("cam", D.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = 16; sc.eevee.use_gtao = True
sc.view_settings.view_transform = "Standard"


def shoot(path, at, frm, w_, h_, ortho):
    cam.data.type = "ORTHO"; cam.data.ortho_scale = ortho
    cam.location = frm; cam.rotation_euler = (Vector(at) - Vector(frm)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = w_, h_; sc.render.filepath = path; bpy.ops.render.render(write_still=True)


def dressed(style, g, x, yaw=0, pose="stand", armour=()):
    sh = STYLES[style][0]; m, body = meshes[sh, g], bodies[g]
    G = pose_matrices(body, POSES[pose]); R = rot((0, 0, 1), yaw); T = np.array([x, 0, 0])
    place = lambda V, Wf: deform(V, Wf, G) @ R.T + T
    obj("body", place(body.P, body.W), body.T, skin)
    V, W = m["V"], full(m, body.nb)
    if armour:
        worn = [Body(f"{GAME}/{a}.json") for a in armour]
        for a, b in zip(armour, worn):
            obj(a, place(b.P, b.W), b.T, steel)
        V, W = over(m, worn, SHAPES[sh]["waist"])
    obj("apron", place(V, W), m["T"], mats[style], m["UV"], None)


def clear():
    for o in [o for o in D.objects if o.type == "MESH"]:
        D.objects.remove(o)


base = "Drake_ShopApron"
for i, (g, yaw) in enumerate(((0, 0), (0, 40), (0, 90), (0, 180), (1, 0), (1, 40), (1, 180))):
    dressed(base, g, i * 1.15, yaw)
shoot(f"{PREVIEW}/fit.png", (3.45, 0, 1.08), (3.45, -8, 1.5), 1900, 560, 8.1); clear()
for i, (p, yaw) in enumerate((("run", 25), ("run", 80), ("crouch", 25), ("crouch", 80), ("swing", 25), ("swing", -35))):
    dressed(base, i % 2, i * 1.3, yaw, p)
shoot(f"{PREVIEW}/poses.png", (3.25, 0, 1.05), (3.25, -8, 1.5), 1900, 560, 8.0); clear()
for i, (ar, g, yaw, st) in enumerate(((IRON, 0, 0, base), (IRON, 0, 45, base), (IRON, 0, 180, base), (PAD, 1, 0, "Drake_ShopApronRed"), (PAD, 1, 45, "Drake_ShopApronRed"), (PAD, 0, 180, "Drake_ShopApronMerchant"))):
    dressed(st, g, i * 1.35, yaw, "walk", ar)
shoot(f"{PREVIEW}/armour.png", (3.38, 0, 1.05), (3.38, -8, 1.5), 1900, 560, 8.2); clear()
for i, st in enumerate(STYLES):
    dressed(st, i % 2, i * 1.1, 28)
shoot(f"{PREVIEW}/styles.png", (2.75, 0, 1.05), (2.75, -8, 1.5), 1900, 640, 6.8); clear()

# inventory icons: the apron on its own
sc.render.film_transparent = True
for name, (sh, st) in STYLES.items():
    m = meshes[sh, 0]; R = rot((0, 0, 1), 24)
    obj("apron", m["V"] @ R.T, m["T"], mats[name], m["UV"])
    z0, z1 = m["V"][:, 2].min(), m["V"][:, 2].max(); size = max(z1 - z0, .72)
    tmp = f"{PREVIEW}/icon_tmp.png"
    shoot(tmp, (0, 0, (z0 + z1) / 2), (0, -6, (z0 + z1) / 2 + 1.0), 256, 256, size * 1.10)
    im = Image.open(tmp).resize((128, 128), Image.LANCZOS)
    a = np.array(im).astype(float); al = a[..., 3] / 255                     # the dark outline the game's icons have
    grow = al.copy()
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        grow = np.maximum(grow, np.roll(np.roll(al, dy, 0), dx, 1))
    rgb = np.clip(a[..., :3] * 1.12, 0, 255) * al[..., None] + np.array([22, 15, 10]) * (1 - al[..., None])
    Image.fromarray(np.dstack([rgb, grow * 255]).astype(np.uint8)).save(f"{OUT}/{name}_icon.png", optimize=True)
    clear()
os.remove(tmp)
