"""Tailoring for the shopkeeper aprons: drapes cloth over the game's own player bodies and skins it to their skeleton.

Space: the player body mesh's own bind space, in metres (the game stores it at 1/100): X across, -Y = front, Z = up.
Every worn mesh in the game (body, female body, armour, capes) shares this space and these 53 bones, so a mesh made here
can be worn like any cape: an "attach_skin" child whose renderer is given the body's bones.
"""
import json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

YC, ZC = 0.02, 1.42          # the fitting axis (a vertical line) and where it turns into a dome over the shoulders
DOME = 0.25                  # metres of "height" per radian of the dome


def tree(V, T):
    """BVHTree crashes on numpy numbers: hand it plain ones."""
    return BVHTree.FromPolygons(np.asarray(V, float).tolist(), np.asarray(T).astype(int).tolist())


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


class Body:
    def __init__(self, path):
        d = json.load(open(path))
        self.P = np.array(d["pos"]) * 100.0
        self.T = np.array(d["tris"]).reshape(-1, 3)
        self.bind = np.array(d["bind"]).reshape(-1, 4, 4)
        self.nb = len(self.bind)
        J, W = np.array(d["joints"]).reshape(-1, 4), np.array(d["weights"]).reshape(-1, 4)
        self.W = np.zeros((len(self.P), self.nb))
        for k in range(4):
            np.add.at(self.W, (np.arange(len(self.P)), J[:, k]), W[:, k])
        self.origin = np.array([np.linalg.inv(m)[:3, 3] for m in self.bind]) * 100.0


NAMES = {"Hips": 0, "Spine": 1, "Spine1": 2, "Spine2": 3, "Neck": 4, "Head": 5, "LeftShoulder": 7, "LeftArm": 8, "RightShoulder": 26,
         "RightArm": 27, "LeftUpLeg": 45, "LeftLeg": 46, "RightUpLeg": 49, "RightLeg": 50}
PARENT = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 7: 3, 26: 3, 45: 0, 46: 45, 47: 46, 48: 47, 49: 0, 50: 49, 51: 50, 52: 51}
for a in (8, 27):
    PARENT[a] = a - 1
ARMS = [i for i in range(8, 26)] + [i for i in range(27, 45)]


def trunk(body):
    """Triangles of the torso, neck and legs (no arms, no head)."""
    w = body.W[:, ARMS].sum(1) + body.W[:, [5, 6]].sum(1)
    return body.T[(w[body.T] < 0.35).all(1)]


class Drape:
    """The body's silhouette about the fitting axis, and the surface cloth takes over it."""
    TH = np.radians(np.arange(-180, 180, 3.0))
    ZS = np.arange(0.36, 1.64, 0.01)

    def __init__(self, body, waist, top, clear=0.012, flare=0.10):
        self.body, self.waist, self.top = body, waist, top
        tr = trunk(body)
        self.bvh = tree(body.P, tr)
        th, zs = self.TH, self.ZS
        R = np.zeros((len(zs), len(th)))
        for i, z in enumerate(zs):
            for j, a in enumerate(th):
                d = Vector((math.sin(a), -math.cos(a), 0))
                hit = self.bvh.ray_cast(Vector((0, YC, z)) + d * 0.9, -d, 0.9)
                if hit[0] is not None:
                    R[i, j] = 0.9 - hit[3]
        H = np.array([self._hull(r) for r in R]) + clear
        self.raw = H
        S = H.copy()
        iw = int(round((waist - zs[0]) / 0.01))
        it = min(len(zs) - 1, int(round((top - zs[0]) / 0.01)) + 2)
        # bib: pulled tight between the belt and the chest, so it bridges hollows (upper concave envelope up the body)
        for j in range(len(th)):
            S[iw:it + 1, j] = self._envelope(zs[iw:it + 1], H[iw:it + 1, j])
        # skirt: hangs from whatever sticks out above it and flares a little
        for i in range(iw - 1, -1, -1):
            S[i] = np.maximum(S[i + 1] + flare * 0.01, H[i])
        for _ in range(3):
            S = np.maximum(H, (np.roll(S, 1, 1) + S + np.roll(S, -1, 1)) / 3)
        self.S = S

    def _hull(self, r):
        """Radius of the slice's convex outline at each angle: cloth spans the gap between the legs."""
        th = self.TH
        pts = np.stack([np.sin(th) * r, -np.cos(th) * r], 1)
        ok = pts[r > 0]
        if len(ok) < 3:
            return r
        order = sorted(map(tuple, ok))
        def half(seq):
            out = []
            for p in seq:
                while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                    out.pop()
                out.append(p)
            return out
        h = np.array(half(order)[:-1] + half(order[::-1])[:-1])
        n = np.roll(h, -1, 0) - h
        nrm = np.stack([n[:, 1], -n[:, 0]], 1)
        nrm /= np.linalg.norm(nrm, axis=1)[:, None]
        off = (nrm * h).sum(1)
        d = np.stack([np.sin(th), -np.cos(th)], 1)
        den = d @ nrm.T
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.where(den > 1e-6, off / den, np.inf)
        return t.min(1)

    @staticmethod
    def _envelope(z, r):
        out = []
        for p in zip(z, r):
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) >= 0:
                out.pop()
            out.append(p)
        o = np.array(out)
        return np.interp(z, o[:, 0], o[:, 1])

    def radius(self, th, z):
        fz = np.clip((z - self.ZS[0]) / 0.01, 0, len(self.ZS) - 1.001)
        ft = ((np.degrees(th) + 180) / 3.0) % len(self.TH)
        i, j = int(fz), int(ft)
        a, b = fz - i, ft - j
        k = (j + 1) % len(self.TH)
        return (self.S[i, j] * (1 - b) + self.S[i, k] * b) * (1 - a) + (self.S[i + 1, j] * (1 - b) + self.S[i + 1, k] * b) * a

    def angle_at(self, arc, z):
        """The angle reached by walking `arc` metres round the cloth from the front."""
        th, left, step = 0.0, abs(arc), math.radians(1.0)
        s = 1 if arc >= 0 else -1
        while left > 1e-9 and th < math.pi:
            ds = self.radius(s * th, z) * step
            if ds >= left:
                th += step * left / ds
                break
            left -= ds
            th += step
        return s * th

    def point(self, th, z, off=0.0):
        r = self.radius(th, z) + off
        return np.array([math.sin(th) * r, YC - math.cos(th) * r, z])

    def skin(self, p, keep_arms=False):
        """Bone weights of the nearest skin."""
        hit = self.bvh.find_nearest(Vector(p))
        tri = trunk(self.body)[hit[2]] if not hasattr(self, "_tr") else self._tr[hit[2]]
        A, B, C = self.body.P[tri]
        q = np.array(hit[0])
        v0, v1, v2 = B - A, C - A, q - A
        d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
        den = d00 * d11 - d01 * d01
        b = (d11 * d20 - d01 * d21) / den if den else 0
        c = (d00 * d21 - d01 * d20) / den if den else 0
        w = np.clip([1 - b - c, b, c], 0, 1) @ self.body.W[tri]
        # cloth ignores forearms, hands, shins and feet: they pull on what they hang from
        for side in (8, 27):
            w[side - 1] += w[side:side + 18].sum()
            w[side:side + 18] = 0
        for up in (45, 49):
            w[up] += w[up + 1:up + 4].sum()
            w[up + 1:up + 4] = 0
        w[4] += w[5] + w[6]
        w[5] = w[6] = 0
        return w / w.sum()


class Cloth:
    """A mesh under construction: position, uv, weights and height above the fitted surface for each vertex."""
    def __init__(self, nb):
        self.nb = nb
        self.v, self.uv, self.w, self.o, self.t = [], [], [], [], []

    def add(self, p, uv, w, off):
        self.v.append(np.asarray(p, float)); self.uv.append(uv); self.w.append(w); self.o.append(off)
        return len(self.v) - 1

    def quad(self, a, b, c, d):
        P = self.v
        # split along the shorter diagonal
        if np.linalg.norm(P[a] - P[c]) <= np.linalg.norm(P[b] - P[d]):
            self.t += [(a, b, c), (a, c, d)]
        else:
            self.t += [(a, b, d), (b, c, d)]

    def ribbon(self, path, normals, half, thick, uvbox, w, off, closed=False, taper=None):
        """A strap with thickness: `path` centre line, `normals` outward. uvbox = (u0, v0, u1, v1): v runs along it."""
        n = len(path)
        path = np.array(path); normals = np.array(normals)
        rows = []
        for i in range(n):
            a, b = path[(i - 1) % n if closed else max(i - 1, 0)], path[(i + 1) % n if closed else min(i + 1, n - 1)]
            tan = (b - a) / np.linalg.norm(b - a)
            across = np.cross(tan, normals[i]); across /= np.linalg.norm(across)
            h = half * (taper[i] if taper is not None else 1.0)
            rows.append((path[i], across, h, normals[i]))
        u0, v0, u1, v1 = uvbox
        count = n + 1 if closed else n
        idx = []
        for i in range(count):
            p, ac, h, nr = rows[i % n]
            v = v0 + (v1 - v0) * i / (count - 1)
            wi, oi = w[i % n], off[i % n]
            um = (u0 + u1) / 2
            idx.append([self.add(p - ac * h, (u0, v), wi, oi), self.add(p - ac * h * 0.72 + nr * thick, (u0 + (u1 - u0) * 0.14, v), wi, oi + thick),
                        self.add(p + ac * h * 0.72 + nr * thick, (u1 - (u1 - u0) * 0.14, v), wi, oi + thick), self.add(p + ac * h, (u1, v), wi, oi),
                        self.add(p + ac * h, (um, v), wi, oi), self.add(p - ac * h, (um, v), wi, oi)])
        for i in range(count - 1):
            a, b = idx[i], idx[i + 1]
            for k in (0, 1, 2, 4):
                self.quad(a[k], a[k + 1], b[k + 1], b[k])
        if not closed:
            for a, flip in ((idx[0], False), (idx[-1], True)):
                q = (a[0], a[3], a[2], a[1]) if not flip else (a[0], a[1], a[2], a[3])
                self.quad(*q)

    def arrays(self):
        V, T = np.array(self.v), np.array(self.t)
        fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        N = np.zeros_like(V)
        for k in range(3):
            np.add.at(N, T[:, k], fn)
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
        W = np.array(self.w)
        J = np.argsort(-W, 1)[:, :4]
        Wt = np.take_along_axis(W, J, 1)
        Wt /= Wt.sum(1)[:, None]
        return dict(V=V, N=N, UV=np.array(self.uv), J=J, W=Wt, O=np.array(self.o), T=T)


def catmull(knots, per):
    k = [np.array(p, float) for p in knots]
    k = [2 * k[0] - k[1]] + k + [2 * k[-1] - k[-2]]
    out = []
    for i in range(1, len(k) - 2):
        for s in range(per):
            t = s / per
            out.append(0.5 * (2 * k[i] + (k[i + 1] - k[i - 1]) * t + (2 * k[i - 1] - 5 * k[i] + 4 * k[i + 1] - k[i + 2]) * t * t
                              + (3 * k[i] - k[i - 1] - 3 * k[i + 1] + k[i + 2]) * t ** 3))
    out.append(k[-2])
    return np.array(out)


# ---- the fitting done in game (ApronFit.cs does the same sums): push the apron out over whatever armour is worn ----

def capsule(V):
    q = V - np.array([0, YC, 0])
    th = np.arctan2(q[:, 0], -q[:, 1])
    flat = np.hypot(q[:, 0], q[:, 1])
    up = V[:, 2] - ZC
    dome = up > 0
    r = np.where(dome, np.hypot(flat, up), flat)
    h = np.where(dome, ZC + np.arctan2(up, flat) * DOME, V[:, 2])
    d = np.stack([q[:, 0], q[:, 1], np.where(dome, up, 0)], 1) / np.maximum(r, 1e-6)[:, None]
    return th, h, r, d


NT, H0, DH, NH = 72, 0.30, 0.02, 78


def armour_map(P, T, W, waist):
    keep = (W[:, ARMS].sum(1) < 0.35)
    M = np.zeros((NH, NT))
    for t in T:
        if not keep[t].all():
            continue
        a, b, c = P[t]
        n = int(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / 0.012) + 1
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1)); m = i + j <= n
        i, j = i[m] / n, j[m] / n
        q = a + (b - a) * i[:, None] + (c - a) * j[:, None]
        th, h, r, _ = capsule(q)
        ti = (np.floor((np.degrees(th) + 180) / 5).astype(int)) % NT
        hi = np.floor((h - H0) / DH).astype(int)
        ok = (hi >= 0) & (hi < NH)
        np.maximum.at(M, (hi[ok], ti[ok]), r[ok] + np.where(h[ok] < waist, 0.03, 0.012))
    return M


def spread(M, waist):
    for _ in range(8):
        N = M.copy()
        N = np.maximum(N, np.maximum(np.roll(M, 1, 1), np.roll(M, -1, 1)) - 0.008)
        N[1:] = np.maximum(N[1:], M[:-1] - 0.010)
        N[:-1] = np.maximum(N[:-1], M[1:] - 0.010)
        M = N
    k = int((waist - H0) / DH)
    for i in range(k, -1, -1):            # cloth hangs from what holds it out
        M[i] = np.maximum(M[i], M[i + 1] - 0.001)
    return M


def fit_over(mesh, M):
    V = mesh["V"].copy()
    th, h, r, d = capsule(V)
    ft = ((np.degrees(th) + 180) / 5 - 0.5) % NT
    fh = np.clip((h - H0) / DH - 0.5, 0, NH - 1.001)
    i, j = fh.astype(int), ft.astype(int) % NT
    a, b = fh - i, ft - np.floor(ft)
    k = (j + 1) % NT
    req = (M[i, j] * (1 - b) + M[i, k] * b) * (1 - a) + (M[i + 1, j] * (1 - b) + M[i + 1, k] * b) * a
    s = r - mesh["O"]
    return V + d * np.maximum(0, req - s)[:, None]


def swing(V, Wfull, armour, waist):
    """The skirt takes 3/4 of its bone weights from the armour behind it, so it moves with thigh plates and pouches."""
    P, W = np.concatenate([b.P for b in armour]), np.concatenate([b.W for b in armour])
    keep = (W[:, ARMS].sum(1) < 0.35) & (P[:, 1] < 0.12)
    P, W = P[keep], W[keep]
    out = Wfull.copy()
    for i, v in enumerate(V):
        share = 0.75 * np.clip((waist + .02 - v[2]) / .25, 0, 1)
        if share <= 0 or v[1] > 0.10:
            continue
        d = ((P - v) ** 2).sum(1); w = np.where(d > 0.0625, 0, 1 / (d + 0.0009) ** 2)
        if w.sum() > 0:
            out[i] = Wfull[i] * (1 - share) + (W * w[:, None]).sum(0) / w.sum() * share
    return out


# ---- posing, for the checks and pictures ----

def rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    x, y, z = axis
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def pose_matrices(body, pose):
    G = {}
    def get(b):
        if b in G:
            return G[b]
        M = np.eye(4)
        r = pose.get(b)
        if r is not None:
            o = body.origin[b]
            M[:3, :3] = r; M[:3, 3] = o - r @ o
        p = PARENT.get(b)
        if p is None and b != 0:
            p = b - 1                       # fingers: close enough
        G[b] = M if b == 0 else get(p) @ M
        return G[b]
    return np.array([get(b) for b in range(body.nb)])


def deform(V, Wfull, G):
    H = np.c_[V, np.ones(len(V))]
    return np.einsum("vb,bij,vj->vi", Wfull, G[:, :3, :], H)


def full(mesh, nb):
    W = np.zeros((len(mesh["V"]), nb))
    for k in range(4):
        np.add.at(W, (np.arange(len(W)), mesh["J"][:, k]), mesh["W"][:, k])
    return W


X = (1, 0, 0)
POSES = {
    "stand": {},
    "walk": {45: rot(X, -28), 46: rot(X, 22), 49: rot(X, 14), 50: rot(X, 18), 1: rot(X, 6)},
    "run": {45: rot(X, -42), 46: rot(X, 35), 49: rot(X, 30), 50: rot(X, 55), 1: rot(X, 8), 2: rot((0, 0, 1), 8)},
    "crouch": {0: rot(X, 12), 1: rot(X, 12), 2: rot(X, 10), 45: rot(X, -75), 46: rot(X, 80), 49: rot(X, -60), 50: rot(X, 85)},
    "swing": {1: rot((0, 0, 1), 18), 2: rot((0, 0, 1), 18), 3: rot(X, 12), 45: rot(X, -22), 49: rot(X, 16), 50: rot(X, 20)},
}
