"""The desk bell, the door bell and the trade counter. See README.md for the part names the mod moves.
  blender -b --python make_storefront.py -- <models out> <preview out> [game texture folder]"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, PREVIEW, TEX = argv[0], argv[1], argv[2] if len(argv) > 2 else None
os.makedirs(PREVIEW, exist_ok=True)
MATS = ["Wood_mat", "Dark_mat", "Iron_mat", "Bronze_mat", "Gold_mat", "Bead_mat", "Leather_mat", "Paper_mat"]
WOOD = ["Wood_mat", "Dark_mat"]
W, K, I, B, G, E, L, P = MATS
LOOKS = {W: ((1, 1, 1), .85, 0, "window_wood.png"), K: ((.62, .54, .48), .85, 0, "window_wood.png"), I: ((.30, .31, .33), .5, .7, None), B: ((.72, .50, .22), .38, .85, None),
         G: ((.95, .70, .16), .3, .9, None), E: ((.05, .42, .20), .2, 0, None), L: ((.20, .10, .05), .8, 0, None), P: ((.66, .58, .42), .9, 0, None)}


def desk_bell():
    k = Kit(MATS, WOOD)
    b = k.part("desk_bell")
    b.lathe((0, 0, 0), [(.077, 0), (.082, .004), (.082, .013), (.076, .018), (.073, .0185), (.071, .025), (.066, .027), (0, .027)], K, 16)
    b.lathe((0, 0, .026), [(.060, 0), (.061, .004), (.056, .007), (.030, .008), (.012, .010), (.012, .016), (0, .016)], B, 16)
    for a in (45, 135, 225, 315):
        x, y = .0795 * math.cos(math.radians(a)), .0795 * math.sin(math.radians(a))
        b.lathe((x * .87, y * .87, .0265), [(.0045, 0), (.004, .0025), (0, .0035)], B, 6)
    b.finish()
    d = k.part("bell")                                   # the dome: a rolled lip, a raised band, a small crown
    d.lathe((0, 0, .036), [(0, .050), (.030, .046), (.050, .030), (.0585, .010), (.062, .001), (.067, 0), (.0695, .003), (.0690, .007), (.0650, .010), (.0635, .019),
                           (.0650, .021), (.0650, .025), (.0622, .027), (.0585, .037), (.0510, .048), (.0400, .057), (.0260, .0635), (.0150, .066), (.0140, .069), (.0090, .070), (0, .070)], B, 20)
    d.finish((0, 0, .036))
    p = k.part("plunger")
    p.lathe((0, 0, .100), [(.0048, 0), (.0048, .024), (.0085, .0255), (.0135, .028), (.0145, .032), (.0125, .0365), (.0070, .0395), (0, .0405)], B, 12)
    p.finish((0, 0, .104))
    return k


def door_bell():
    k = Kit(MATS, WOOD, 5)
    b = k.part("door_bell")
    # back board: pointed ends, an iron strap top and bottom
    b.prism("Y", 0, -.022, [(-.040, -.135), (-.020, -.160), (.020, -.160), (.040, -.135), (.040, .135), (.020, .160), (-.020, .160), (-.040, .135)], K, .004)
    for z in (-.105, .105):
        b.box((-.043, -.030, z - .013), (.043, -.004, z + .013), I, .003)
        for x in (-.028, .028):
            b.nail((x, -.030, z), "-Y", I, .007)
    # forged bracket: the arm, a sweeping brace and a curl at the end
    b.bar([(0, -.020, .105), (0, -.10, .112), (0, -.20, .116), (0, -.300, .114), (0, -.336, .108)], .017, .011, I)
    b.bar([(0, -.350 + .0, .100)] + arc((0, -.336, .094), .016, 180, 460, 9), .013, .007, I, taper=[1, 1, 1, .95, .9, .85, .8, .75, .7, .62, .5])
    b.bar(arc((0, -.222, -.090), .200, 3, 88, 9), .013, .009, I)
    b.ring((0, -.056, .077), .026, .0045, I, 14, 4, "X")                       # filling the corner
    b.ring((0, -.310, .100), .013, .0038, I, 10, 5, "X")
    b.finish()
    d = k.part("bell")
    d.ring((0, -.310, .074), .013, .0045, B, 10, 5, "Y")                     # the loop it hangs by (hinge at z .08)
    prof = [(0, -.048), (.022, -.052), (.031, -.075), (.036, -.110), (.046, -.140), (.062, -.165), (.069, -.177), (.0735, -.180), (.0755, -.176), (.0745, -.170), (.0660, -.156), (.0585, -.143),
            (.0600, -.140), (.0590, -.135), (.0545, -.133), (.0475, -.112), (.0425, -.085), (.0405, -.064), (.0420, -.062), (.0415, -.057), (.0390, -.055), (.0355, -.044), (.0270, -.035), (.0140, -.030), (.0130, -.022), (.0070, -.019), (0, -.018)]
    d.lathe((0, -.310, .080), prof, B, 20)
    d.finish((0, -.310, .080))
    c = k.part("clapper")
    c.bar([(0, -.310, .036), (0, -.310, -.085)], .0065, .0065, I, 5)
    c.lathe((0, -.310, -.100), [(0, -.012), (.0095, -.009), (.0150, 0), (.0150, .006), (.0090, .014), (.0035, .018), (0, .018)], I, 10)
    c.bar([(0, -.310, -.110), (0, -.310, -.150)], .010, .003, L)               # a leather pull
    c.lathe((0, -.310, -.163), [(0, -.009), (.007, -.006), (.0085, 0), (.006, .010), (0, .013)], K, 8)
    c.finish((0, -.310, .080))
    return k


# ---- the trade counter: customer side = -Y, shopkeeper = +Y ----
TOP = .80                                # counter height
TX, TY = -.215, .045                       # the till's middle
SX, SY, SZ = .335, .03, 1.150              # the scale's fulcrum


def counter():
    k = Kit(MATS, WOOD, 21)
    c = k.part("counter")
    # frame
    for x in (-1, 1):
        for y in (-1, 1):
            c.box((x * .575 - .035 * (x > 0) - .035 * (x < 0), y * .280 - .035, .0), (x * .575 + .025 + .0 * x, y * .280 + .035, .735), K, .008)
    c.box((-.575, -.290, .03), (.575, -.262, .10), K, .006)                                       # customer plinth
    c.box((-.575, -.290, .668), (.575, -.262, .738), K, .006)                                     # rail under the top
    c.box((-.030, -.293, .10), (.030, -.258, .668), K, .006)
    c.boards((-.545, -.272, .10), (-.030, -.252, .668), W, 5, 0)                                    # panels: upright boards
    c.boards((.030, -.272, .10), (.545, -.252, .440), W, 5, 0)
    c.box((.030, -.288, .440), (.545, -.262, .478), K, .005)                                      # rail under the payment drawer
    for x in (-1, 1):                                                                              # ends: lying boards
        a, b = sorted((x * .552, x * .578))
        c.boards((a, -.25, .06), (b, .25, .735), W, 5, 2)
        a, b = sorted((x * .572, x * .592))
        c.box((a, -.25, .03), (b, .25, .085), K, .005)
    # the shopkeeper's side is open: floor, a shelf, a divider
    c.box((-.555, -.250, .06), (.555, .285, .090), W, .005)
    c.box((-.555, -.250, .395), (.555, .265, .420), W, .005)
    c.box((-.014, -.250, .09), (.014, .262, .735), W, .005)
    c.box((-.545, .262, .678), (.545, .292, .738), K, .006)
    # top: three planks with a dark edge, iron at the corners
    c.boards((-.600, -.318, TOP - .058), (.600, .318, TOP), W, 4, 1, .003, .0015, .006)
    for y in (-1, 1):
        a, b = sorted((y * .314, y * .338))
        c.box((-.600, a, TOP - .066), (.600, b, TOP + .004), K, .006)
    for x in (-1, 1):
        for y in (-1, 1):
            a, b = sorted((x * .520, x * .604)); p, q = sorted((y * .262, y * .343))
            c.box((a, p, TOP - .050), (b, q, TOP + .009), I, .004)
            c.nail((x * .562, y * .303, TOP + .009), "Z", I, .009)
    # trade shield on the left panel: a turned roundel with a bronze rim and boss
    c.lathe((-.2875, -.272, .385), [(.158, 0), (.158, .012), (.150, .018), (0, .020)], K, 20, "-Y")
    c.ring((-.2875, -.288, .385), .151, .0085, B, 24, 5, "Y")
    c.lathe((-.2875, -.290, .385), [(.055, 0), (.052, .007), (.040, .010), (.036, .020), (.020, .030), (0, .033)], B, 14, "-Y")
    for a in range(0, 360, 45):
        t = math.radians(a + 22.5)
        c.nail((-.2875 + .103 * math.cos(t), -.291, .385 + .103 * math.sin(t)), "-Y", B, .010)
    # something on the shelves: a jar, sacks tied at the neck, scrolls
    c.lathe((-.42, .10, .420), [(.040, 0), (.058, .03), (.060, .09), (.040, .13), (.038, .145), (.046, .152), (0, .152)], L, 12)
    for x, y, s in ((-.27, .12, 1), (-.16, .06, .8), (.38, .08, 1.15)):
        z = .420 if x < 0 else .090
        c.lathe((x, y, z), [(.050 * s, 0), (.066 * s, .02 * s), (.064 * s, .06 * s), (.040 * s, .10 * s), (.015 * s, .118 * s), (.024 * s, .140 * s), (0, .136 * s)], P, 9)
        c.ring((x, y, z + .117 * s), .016 * s, .004, L, 8, 4)
    for i, (x, z) in enumerate(((.14, .110), (.185, .110), (.1625, .149))):
        c.lathe((x, .02 + .01 * i, z), [(.020, 0), (.020, .20), (0, .20)], P, 8, "Y")
    # the till's body: base, side cheeks with the classic slope, back and crown
    x0, x1 = TX - .205, TX + .205
    base = TOP + .004
    yb, yf = TY - .175, TY + .185                                                                  # customer face, shopkeeper face
    c.box((x0 - .012, yb - .012, base), (x1 + .012, yf + .008, base + .022), K, .006)
    cheek = [(yf, base + .02), (yf, base + .135), (yf - .035, base + .150), (TY + .010, base + .285), (TY - .012, base + .385), (yb + .015, base + .385), (yb, base + .370), (yb, base + .02)]
    for a, b in ((x0, x0 + .024), (x1 - .024, x1)):
        c.prism("X", a, b, cheek, K, .003)
    c.box((x0 + .02, yb + .006, base + .02), (x1 - .02, yb + .028, base + .375), W, .003)           # customer face
    c.box((x0 + .02, yb + .02, base + .122), (x1 - .02, yf - .008, base + .140), W, .003)           # over the drawer
    a = math.atan2(.135, .150); mid = ((yf - .035 + TY + .010) / 2, base + (.150 + .285) / 2)         # the sloping keyboard
    c.box((x0 + .02, mid[0] - .105, mid[1] - .018), (x1 - .02, mid[0] + .105, mid[1] + .002), W, .003, (-math.degrees(a), 0, 0))
    c.box((x0 + .02, TY - .014, base + .275), (x1 - .02, TY + .008, base + .385), W, .003)           # shopkeeper's side of the head
    c.box((x0 - .010, yb - .008, base + .380), (x1 + .010, TY + .014, base + .400), K, .005)          # crown board, with a slot for the flag
    for sx in (x0 + .012, x1 - .012):                                                                # turned finials
        c.lathe((sx, (yb + TY) / 2, base + .400), [(.012, 0), (.012, .006), (.007, .011), (.012, .020), (.009, .029), (0, .033)], B, 8)
    n = (math.sin(a), math.cos(a))                                                                   # out of the slope (y, z)
    up = (-math.cos(a), math.sin(a))
    for r in range(3):
        for q in range(6):
            u = -.058 + r * .055
            x = TX - .1425 + q * .057
            y, z = mid[0] + up[0] * u, mid[1] + up[1] * u + .002
            mat = E if q == 5 else (B if (q + r) % 2 == 0 else P)
            c.bar([(x, y, z), (x, y + n[0] * .016, z + n[1] * .016)], .008, .008, I, 4)
            tip = [(x, y + n[0] * t, z + n[1] * t) for t in (.014, .018, .023)]
            c.bar(tip, .033, .033, mat, 8, [1, 1.05, .8])
    # customer face: a bronze plate with a coin on it, iron straps
    c.prism("Y", yb + .008, yb - .004, [(TX - .115, base + .215), (TX - .095, base + .195), (TX + .095, base + .195), (TX + .115, base + .215), (TX + .115, base + .325), (TX + .095, base + .345), (TX - .095, base + .345), (TX - .115, base + .325)], B, .002)
    c.lathe((TX, yb - .003, base + .270), [(.052, 0), (.052, .006), (.045, .008), (.043, .005), (0, .005)], G, 16, "-Y")
    c.box((TX - .008, yb - .016, base + .245), (TX + .008, yb - .004, base + .295), G, .003)
    c.box((TX - .022, yb - .015, base + .262), (TX + .022, yb - .004, base + .278), G, .003, (0, 45, 0))
    for z in (.050, .160):
        c.box((x0 - .004, yb - .002, base + z - .011), (x1 + .004, yb + .012, base + z + .011), I, .003)
        for x in (x0 + .03, TX, x1 - .03):
            c.nail((x, yb - .002, base + z), "-Y", I, .008)
    c.lathe((x1, TY - .055, base + .230), [(.026, -.002), (.026, .006), (.016, .010), (.014, .016), (0, .016)], I, 10, "X")   # crank seat
    # balance scale: foot, column
    c.lathe((SX, SY, TOP), [(.062, 0), (.064, .008), (.050, .016), (.030, .020), (.014, .030), (.010, .060), (.013, .075), (.010, .090), (.0085, .300), (.013, .312), (.013, .322), (0, .322)], B, 12)
    c.box((SX - .007, SY - .013, SZ - .034), (SX + .007, SY - .009, SZ + .022), I, .002)
    c.box((SX - .007, SY + .009, SZ - .034), (SX + .007, SY + .013, SZ + .022), I, .002)
    c.lathe((SX, SY - .016, SZ), [(.007, 0), (.007, .032), (0, .032)], B, 6, "Y")
    c.finish()

    b = k.part("scale_beam")
    b.bar([(SX - .135, SY, SZ - .002), (SX - .07, SY, SZ + .010), (SX, SY, SZ + .012), (SX + .07, SY, SZ + .010), (SX + .135, SY, SZ - .002)], .008, .013, B, 4, [.7, .95, 1.4, .95, .7])
    b.bar([(SX, SY, SZ - .004), (SX, SY, SZ - .070)], .005, .005, I, 4, [1.2, .4])
    b.finish((SX, SY, SZ))
    for side, name in ((-1, "scale_pan_L"), (1, "scale_pan_R")):
        x = SX + side * .135; p = k.part(name)
        p.ring((x, SY, SZ - .010), .006, .002, I, 8, 4, "Y")
        for a in (90, 210, 330):
            t = math.radians(a)
            p.bar([(x, SY, SZ - .015), (x + .050 * math.cos(t), SY + .050 * math.sin(t), SZ - .205)], .0026, .0026, I, 3)
        p.lathe((x, SY, SZ - .225), [(0, 0), (.030, .003), (.048, .012), (.056, .022), (.053, .022), (.045, .015), (.028, .007), (0, .005)], B, 14)
        p.finish((x, SY, SZ))
    coins = k.part("coins_pan")
    for i, (dx, dy) in enumerate(((0, 0), (.018, .006), (-.014, .012), (.004, -.016), (.003, .002))):
        coin(coins, SX + .135 + dx, SY + dy, SZ - .216 + .004 * (i + 1), k.rng.uniform(-14, 14))
    coins.finish((SX + .135, SY, SZ))

    d = k.part("gold_drawer")                                                                      # the till's cash drawer
    z0, z1 = base + .024, base + .118
    dx0, dx1 = x0 + .028, x1 - .028
    d.box((dx0, yf - .020, z0), (dx1, yf + .006, z1), K, .005)
    d.box((dx0, yb + .040, z0), (dx1, yf - .015, z0 + .010), W, .002)
    for a, e in ((dx0, dx0 + .010), (dx1 - .010, dx1), (TX - .004, TX + .004)):
        d.box((a, yb + .040, z0), (e, yf - .015, z1 - .025), W, .002)
    d.box((dx0, yb + .040, z0), (dx1, yb + .050, z1 - .025), W, .002)
    d.lathe((TX, yf + .006, (z0 + z1) / 2), [(.017, 0), (.017, .004), (.008, .007), (.008, .014), (.015, .020), (.013, .028), (0, .030)], B, 10, "Y")
    for x in (dx0 + .035, dx1 - .035):
        d.nail((x, yf + .006, (z0 + z1) / 2), "Y", B, .009)
    d.finish()
    g = k.part("gold_drawer_coins")
    for i in range(16):
        s = -1 if i % 2 else 1
        coin(g, TX + s * k.rng.uniform(.03, .13), k.rng.uniform(TY - .09, TY + .12), z0 + .013 + .0045 * (i // 4), k.rng.uniform(-22, 22))
    g.finish()

    p = k.part("payment_drawer")                                                                   # slides out to the customer
    z0, z1 = .484, .660
    p.box((.040, -.292, z0), (.540, -.262, z1), K, .006)
    p.box((.062, -.300, z0 + .022), (.518, -.288, z1 - .022), W, .005)
    p.box((.055, -.265, z0 + .006), (.525, .190, z0 + .018), W, .002)
    for a, e in ((.055, .067), (.513, .525)):
        p.box((a, -.265, z0 + .006), (e, .190, z1 - .035), W, .002)
    p.box((.055, .178, z0 + .006), (.525, .190, z1 - .035), W, .002)
    for x in (.175, .405):
        p.lathe((x, -.300, (z0 + z1) / 2 + .012), [(.020, 0), (.020, .003), (.010, .008), (0, .010)], I, 10, "-Y")
        p.bar(arc((x, -.310, (z0 + z1) / 2 + .010), .024, 180, 360, 8, "XZ"), .007, .007, I, 5)
    p.box((.262, -.304, z0 + .060), (.318, -.299, z0 + .115), I, .003)                               # a coin slot plate
    p.box((.269, -.306, z0 + .083), (.311, -.3035, z0 + .092), L, .0)
    p.finish()

    h = k.part("till_crank")
    hx, hy, hz = x1 + .016, TY - .055, base + .230
    h.lathe((hx - .004, hy, hz), [(.010, 0), (.010, .014), (0, .016)], B, 8, "X")
    h.bar([(hx + .006, hy, hz), (hx + .010, hy + .030, hz - .030), (hx + .012, hy + .062, hz - .062)], .012, .007, I, 4, [1.2, .9, 1])
    h.lathe((hx + .012, hy + .062, hz - .062), [(.005, 0), (.0085, .006), (.012, .020), (.011, .034), (.006, .040), (0, .041)], K, 8, "X")
    h.finish((hx, hy, hz))
    f = k.part("till_flag")                                                                          # pops out of the crown on a sale
    fy = (yb + TY) / 2
    f.box((TX - .004, fy - .003, base + .330), (TX + .004, fy + .003, base + .345), I, .001)
    f.lathe((TX, fy - .004, base + .352), [(.040, 0), (.040, .008), (0, .008)], G, 14, "Y")
    f.finish()

    s = k.part("scale_weights")
    for i, (x, r) in enumerate(((.225, .017), (.187, .014), (.156, .011))):
        s.lathe((x, -.130, TOP), [(r, 0), (r * 1.05, r * .3), (r, r * 1.3), (r * .4, r * 1.6), (r * .45, r * 1.95), (0, r * 2.2)], B, 8)
    s.finish()
    q = k.part("coins_counter")
    for x, y, n in ((.075, -.205, 5), (.112, -.180, 3), (.085, -.160, 2)):
        for i in range(n):
            coin(q, x + k.rng.uniform(-.0015, .0015), y + k.rng.uniform(-.0015, .0015), TOP + .0045 * i + .002, 0)
    q.finish()
    l = k.part("ledger")                                                                              # open, turned to the shopkeeper
    lx, ly = .160, .185
    l.box((lx - .120, ly - .082, TOP), (lx + .120, ly + .082, TOP + .008), L, .003)
    for sx in (-1, 1):
        page = [(lx + sx * .002, TOP + .010), (lx + sx * .020, TOP + .024), (lx + sx * .060, TOP + .024), (lx + sx * .112, TOP + .014), (lx + sx * .112, TOP + .008), (lx + sx * .002, TOP + .008)]
        l.prism("Y", ly - .075, ly + .075, page, P)
    l.box((lx - .006, ly - .02, TOP + .012), (lx + .006, ly + .098, TOP + .016), B, .001)
    l.finish()
    return k


def coin(part, x, y, z, tilt):
    before = set(part.bm.faces)
    part.lathe((x, y, z), [(.0125, -.0018), (.0128, .0018), (0, .0022)], G, 9)
    if tilt:
        vs = list({v for f in part.bm.faces if f not in before for v in f.verts})
        bmesh.ops.rotate(part.bm, cent=(x, y, z), matrix=Matrix.Rotation(math.radians(tilt), 3, "X") @ Matrix.Rotation(math.radians(tilt * .7), 3, "Y"), verts=vs)


for name, make, views in (("desk_bell", desk_bell, [("", (0, 0, .062), (.22, -.40, .26))]),
                          ("door_bell", door_bell, [("", (0, -.17, 0), (.85, -.62, .28)), ("_low", (0, -.2, -.02), (.5, -.75, -.3))]),
                          ("tradebox", counter, [("_customer", (0, 0, .58), (1.25, -2.3, 1.65)), ("_shop", (0, 0, .62), (-1.0, 2.2, 1.75)), ("_till", (-.12, .05, 1.0), (-.55, .95, 1.55))])):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    k = make()
    export(k, os.path.join(OUT, name + ".glb"))
    stage(LOOKS, TEX)
    for tag, at, frm in views:
        shoot(os.path.join(PREVIEW, name + tag + ".png"), at, frm)
