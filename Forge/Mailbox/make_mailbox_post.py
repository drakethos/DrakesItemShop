"""The Norse mailbox on its post (mailbox_post.glb). Public side = +Y with the send flap, owner side = -Y with the door, flag on +X.
Hinges are fixed by Mailbox/MailboxPiece.cs and must stay: Flap (0, .265, 1.375), Door (-.26, -.241, 1.205), Flag (.40, 0, 1.41).
  blender -b --python make_mailbox_post.py -- <models out> <preview out> [game texture folder]"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, PREVIEW, TEX = argv[0], argv[1], argv[2] if len(argv) > 2 else None
os.makedirs(PREVIEW, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
W, K, M, C, B, S = "Wood", "Dark", "Metal", "Cloth", "Black", "Stone"
k = Kit([W, K, M, C, B, S], [W, K], 11)
X, YF, YB, Z0, Z1 = .37, .23, -.23, 1.0, 1.5          # the box

m = k.part("Mailbox")
# stones heaped round the foot, a square post, braces up to the box
for i in range(9):
    a = 2 * math.pi * i / 9 + k.rng.uniform(-.12, .12); r = k.rng.uniform(.130, .155); s = k.rng.uniform(.048, .068)
    m.lathe((r * math.cos(a), r * math.sin(a), 0), [(s * .95, 0), (s * 1.1, s * .45), (s * .85, s * 1.0), (s * .35, s * 1.35), (0, s * 1.4)], S, 6, turn=k.rng.random() * 3)
m.box((-.065, -.065, 0), (.065, .065, 1.0), K, .014)
m.box((-.075, -.075, .60), (.075, .075, .64), M, .005)
m.box((-.075, -.075, .16), (.075, .075, .20), M, .005)
for s in (-1, 1):
    curve = [(s * .05, .66), (s * .05, .74)] + [(s * (.06 + .25 * (1 - math.cos(t))), .74 + .235 * math.sin(t)) for t in [math.pi / 2 * i / 5 for i in range(1, 6)]] \
        + [(s * .325, .975), (s * .325, .925)] + [(s * (.105 + .20 * (1 - math.cos(t))), .70 + .20 * math.sin(t)) for t in [math.pi / 2 * i / 5 for i in range(4, -1, -1)]] + [(s * .07, .64)]
    m.prism("Y", -.026, .026, curve if s > 0 else curve[::-1], K, .004)
for y in (-.15, .15):                                   # bearers under the box
    m.box((-.36, y - .035, .965), (.36, y + .035, 1.004), K, .006)

# body: upright boards between corner posts, open at the back behind the door
m.box((-X, YB, Z0), (X, YF, Z0 + .03), W, .006)
m.box((-X, YB, Z1 - .03), (X, YF, Z1), W, .006)
m.boards((-X + .03, YF - .032, Z0 + .01), (X - .03, YF - .006, Z1), W, 6, 0, .004, .002)
for s in (-1, 1):
    a, b = sorted((s * (X - .032), s * (X - .006)))
    m.boards((a, YB + .03, Z0 + .01), (b, YF - .03, Z1), W, 4, 1, .004, .002)
    for y in (YB, YF):
        p, q = sorted((y, y - math.copysign(.05, y))); a, b = sorted((s * X, s * (X - .05)))
        m.box((a, p, Z0 - .01), (b, q, Z1), K, .007)
for a, b in ((-X + .03, -.26), (.26, X - .03)):         # the back wall round the door opening
    m.box((a, YB + .004, Z0 + .01), (b, YB + .03, Z1), W, .004)
m.box((-.262, YB + .004, Z0 + .01), (.262, YB + .03, Z0 + .06), W, .004)
m.box((-.262, YB + .004, Z1 - .15), (.262, YB + .03, Z1), W, .004)
x0, x1, y0, y1, z0, z1, e = -X + .034, X - .034, YB + .032, YF - .034, Z0 + .032, Z1 - .032, .004     # black lining: an open door shows a deep dark box
for lo, hi in (((x0, y0, z0), (x1, y1, z0 + e)), ((x0, y0, z1 - e), (x1, y1, z1)), ((x0, y0, z0), (x0 + e, y1, z1)), ((x1 - e, y0, z0), (x1, y1, z1)), ((x0, y1 - e, z0), (x1, y1, z1))):
    m.box(lo, hi, B, 0)
# one iron band low down, nailed; it stops either side of the door
bz0, bz1 = Z0 + .012, Z0 + .050
m.box((-X - .006, YF - .004, bz0), (X + .006, YF + .008, bz1), M, .003)
m.box((-X - .006, YB - .008, bz0), (X + .006, YB + .004, bz1), M, .003)
for s in (-1, 1):
    a, b = sorted((s * (X - .004), s * (X + .008)))
    m.box((a, YB - .004, bz0), (b, YF + .004, bz1), M, .003)
for x in (-.31, -.155, 0, .155, .31):
    m.nail((x, YF + .008, (bz0 + bz1) / 2), "Y", M, .010)
    m.nail((x, YB - .008, (bz0 + bz1) / 2), "-Y", M, .010)

# public front: the slot, its iron surround and a carved letter on a plaque
m.box((-.215, YF - .010, 1.262), (.215, YF + .010, 1.395), M, .005)
m.box((-.185, YF + .006, 1.292), (.185, YF + .013, 1.352), B, .001)
m.bar([(-.205, .262, 1.377), (.205, .262, 1.377)], .013, .013, M, 6)
for x in (-.200, .200):
    m.box((x - .012, YF, 1.366), (x + .012, .270, 1.388), M, .003)
m.box((-.110, YF - .008, 1.080), (.110, YF + .012, 1.215), K, .006)
m.box((-.075, YF + .010, 1.103), (.075, YF + .018, 1.192), W, .003)            # an envelope with its flap
for a, b in (((-.072, 1.189), (0, 1.142)), ((.072, 1.189), (0, 1.142))):
    m.bar([(a[0], YF + .020, a[1]), (b[0], YF + .020, b[1])], .006, .006, M, 4)
m.lathe((0, YF + .018, 1.142), [(.013, 0), (.012, .004), (0, .005)], M, 9, "Y")  # the seal

# flag staff on the +X side
m.box((X - .004, -.016, 1.36), (X + .026, .016, 1.46), M, .005)
m.lathe((X + .022, 0, 1.41), [(.014, 0), (.014, .010), (0, .013)], M, 8, "X")

# roof: gable ends, three courses of shingles a side, a ridge log with crossed dragon-prow boards
rise = math.radians(33); half = .305; ridge = Z1 + .012 + half * math.tan(rise)
for s in (-1, 1):
    a, b = sorted((s * (X - .034), s * (X - .008)))
    m.prism("X", a, b, [(YB, Z1 - .005), (YF, Z1 - .005), (0, Z1 + .23 * math.tan(rise) + .010)], W, .003)
for s in (-1, 1):
    slope = half / math.cos(rise); n = 3; run = slope / n + .03
    for c in range(n):
        d = slope - (c + .5) * slope / n + (.012 if c == 0 else 0)            # distance down from the ridge
        lift = .010 + .004 * c
        cy = s * (d * math.cos(rise) + 0) + s * math.sin(rise) * lift; cz = ridge - d * math.sin(rise) + math.cos(rise) * lift
        cuts = [-.44]
        while cuts[-1] < .44 - .12:
            cuts.append(cuts[-1] + k.rng.uniform(.085, .125))
        cuts[-1] = .44
        for x0, x1 in zip(cuts, cuts[1:]):
            j = k.rng.uniform(-.010, .010)
            tilt = -s * (math.degrees(rise) - 4)
            m.box((x0 + .0015, cy - run / 2 + s * j, cz - .010), (x1 - .0015, cy + run / 2 + s * j, cz + .010), K, .004, (tilt, 0, 0))
m.bar([(-.455, 0, ridge + .012), (.455, 0, ridge + .012)], .062, .062, W, 8)
for s in (-1, 1):                                       # barge boards that cross at the ridge and end in prows
    x = s * .452
    for d in (-1, 1):
        path = [(x + s * .006 * d, d * (half + .012), ridge - (half + .012) * math.tan(rise) + .008), (x + s * .006 * d, 0, ridge + .008), (x + s * .006 * d, -d * .070, ridge + .062),
                (x + s * .006 * d, -d * .100, ridge + .112), (x + s * .006 * d, -d * .092, ridge + .158), (x + s * .006 * d, -d * .058, ridge + .172), (x + s * .006 * d, -d * .036, ridge + .156)]
        m.bar(path, .022, .044, W, 4, [1, 1, .92, .82, .74, .60, .22])
    m.lathe((x + s * .008, 0, ridge + .014), [(.022, 0), (.020, .010), (0, .016)], M, 8, "X" if s > 0 else "X")
m.finish()

f = k.part("Flap")
f.box((-.190, .252, 1.283), (.190, .270, 1.372), W, .005)
f.box((-.035, .268, 1.280), (.035, .280, 1.302), M, .004)
for x in (-.135, .135):
    f.box((x - .014, .266, 1.296), (x + .014, .274, 1.384), M, .003)
f.finish((0, .265, 1.375))

d = k.part("Door")
d.boards((-.256, YB - .022, 1.064), (.256, YB + .002, 1.346), W, 4, 0, .004, .0015)
for z in (1.110, 1.268):                                # strap hinges with forked ends
    d.box((-.268, YB - .031, z), (.120, YB - .018, z + .032), M, .004)
    d.lathe((-.260, YB - .012, z - .006), [(.013, 0), (.013, .044), (0, .044)], M, 8)
    for x in (-.20, -.06, .08):
        d.nail((x, YB - .031, z + .016), "-Y", M, .008)
    for t in (-1, 1):
        d.bar([(.112, YB - .026, z + .016), (.145, YB - .026, z + .016 + t * .016), (.168, YB - .026, z + .016 + t * .012)], .009, .012, M, 4, [1, .9, .5])
d.box((.165, YB - .034, 1.168), (.250, YB - .018, 1.248), M, .005)
d.ring((.205, YB - .042, 1.192), .024, .005, M, 12, 5, "Y")
d.lathe((.205, YB - .034, 1.216), [(.010, 0), (.008, .010), (0, .013)], M, 7, "-Y")
d.finish((-.26, -.241, 1.205))

g = k.part("Flag")                                       # a small swallow-tailed pennant on a rod; all Cloth, as the game tints every part of it green or red
g.bar([(.402, 0, 1.410), (.590, 0, 1.410)], .011, .011, C, 6)
g.prism("Y", -.005, .005, [(.425, 1.410), (.575, 1.410), (.575, 1.500), (.500, 1.472), (.425, 1.500)], C, .001)
g.lathe((.590, 0, 1.410), [(.011, 0), (.009, .008), (0, .012)], C, 6, "X")
g.finish((.40, 0, 1.41))

export(k, os.path.join(OUT, "mailbox_post.glb"))
lo = [min((o.matrix_world @ v.co)[i] for o in k.objects for v in o.data.vertices) for i in range(3)]
hi = [max((o.matrix_world @ v.co)[i] for o in k.objects for v in o.data.vertices) for i in range(3)]
print("KIT bounds", [round(v, 3) for v in lo], [round(v, 3) for v in hi])
stage({W: ((1, 1, 1), .85, 0, "window_wood.png"), K: ((.62, .54, .48), .85, 0, "window_wood.png"), M: ((.13, .13, .14), .5, .7, None), C: ((.10, .32, .10), .9, 0, None), B: ((0, 0, 0), 1, 0, None),
       S: ((.24, .24, .23), .95, 0, None)}, TEX)
shoot(os.path.join(PREVIEW, "post_front.png"), (0, 0, .95), (1.7, 3.3, 1.9))
shoot(os.path.join(PREVIEW, "post_back.png"), (0, 0, .95), (-1.7, -3.3, 1.9))
shoot(os.path.join(PREVIEW, "post_close.png"), (0, 0, 1.38), (.9, 1.9, 1.75))
