"""Shared modelling kit for the shop's procedural pieces: bevelled boards, turned (lathed) metal, bent bars, and the .glb export.
Blender axes: X = width, Y = depth, Z = up. In game (x, y, z) = Blender (x, z, y).
Materials carry only a name; the mod swaps in the game's own at load. Wood is mapped at vanilla plank density, grain along the board."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix

WOOD_U, WOOD_V = 0.9, 0.19
D = bpy.data


def reset():
    for o in list(D.objects):
        D.objects.remove(o)


class Kit:
    def __init__(self, materials, wood, seed=7):
        """materials: names in slot order; wood: the names that get plank mapping."""
        self.names = list(materials)
        self.mats = [D.materials.new(n) for n in materials]
        self.wood = {self.names.index(w) for w in wood}
        self.rng = random.Random(seed)
        self.objects = []

    def part(self, name):
        return Part(self, name)


class Part:
    """One named mesh (the game finds moving parts by this name)."""
    def __init__(self, kit, name):
        self.kit, self.name = kit, name
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def _done(self, before, mat, long_axis, turn=None, centre=None, slip=True):
        mat = self.kit.names.index(mat)
        new = [f for f in self.bm.faces if f not in before]
        bmesh.ops.recalc_face_normals(self.bm, faces=new)
        self.bm.normal_update()
        r = self.kit.rng
        ou, ov = (r.random(), r.random()) if slip else (0, 0)
        for f in new:
            f.material_index = mat
            na = max(range(3), key=lambda i: abs(f.normal[i]))
            plane = [i for i in range(3) if i != na]
            ua = long_axis if long_axis in plane else plane[0]
            va = plane[1] if ua == plane[0] else plane[0]
            for l in f.loops:
                c = l.vert.co
                l[self.uv].uv = (c[ua] / WOOD_U + ou, c[va] / WOOD_V + ov) if mat in self.kit.wood else (c[ua], c[va])
        if turn is not None:
            verts = list({v for f in new for v in f.verts})
            bmesh.ops.transform(self.bm, matrix=Matrix.Translation(centre) @ turn.to_4x4() @ Matrix.Translation(-centre), verts=verts)
        return new

    def box(self, lo, hi, mat, bev=0.005, rot=(0, 0, 0), seg=1):
        lo, hi = Vector(lo), Vector(hi); d = hi - lo; c = (lo + hi) / 2
        before = set(self.bm.faces)
        vs = bmesh.ops.create_cube(self.bm, size=1.0)["verts"]
        for v in vs:
            v.co = Vector((c.x + v.co.x * d.x, c.y + v.co.y * d.y, c.z + v.co.z * d.z))
        if bev:
            bmesh.ops.bevel(self.bm, geom=list({e for v in vs for e in v.link_edges}), offset=min(bev, min(d) * .3), segments=seg, profile=.5, affect="EDGES", clamp_overlap=True)
        turn = Matrix.Rotation(math.radians(rot[2]), 3, "Z") @ Matrix.Rotation(math.radians(rot[1]), 3, "Y") @ Matrix.Rotation(math.radians(rot[0]), 3, "X") if any(rot) else None
        self._done(before, mat, max(range(3), key=lambda i: d[i]), turn, c)
        return self

    def boards(self, lo, hi, mat, n, along, gap=0.003, wobble=0.0025, bev=0.004):
        """A face made of n separate boards side by side along axis `along`, each very slightly its own size."""
        r = self.kit.rng; step = (hi[along] - lo[along]) / n
        thin = min((i for i in range(3) if i != along), key=lambda i: hi[i] - lo[i])
        for i in range(n):
            a, b = list(lo), list(hi)
            a[along] = lo[along] + step * i + gap / 2; b[along] = lo[along] + step * (i + 1) - gap / 2
            j = (r.random() - .5) * 2 * wobble
            a[thin] += j; b[thin] += j
            self.box(a, b, mat, bev)
        return self

    def prism(self, axis, a, b, outline, mat, bev=0.0):
        """An outline extruded along axis 'X' (outline = (y, z)), 'Y' ((x, z)) or 'Z' ((x, y))."""
        before = set(self.bm.faces)
        put = {"X": lambda p, t: (t, p[0], p[1]), "Y": lambda p, t: (p[0], t, p[1]), "Z": lambda p, t: (p[0], p[1], t)}[axis]
        A = [self.bm.verts.new(put(p, a)) for p in outline]; B = [self.bm.verts.new(put(p, b)) for p in outline]
        n = len(outline)
        self.bm.faces.new(A); self.bm.faces.new(B)
        for i in range(n):
            self.bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
        if bev:
            es = [e for e in {e for v in A + B for e in v.link_edges}]
            bmesh.ops.bevel(self.bm, geom=es, offset=bev, segments=1, affect="EDGES", clamp_overlap=True)
        xs, ys = [p[0] for p in outline], [p[1] for p in outline]
        size = {"X": (abs(b - a), max(xs) - min(xs), max(ys) - min(ys)), "Y": (max(xs) - min(xs), abs(b - a), max(ys) - min(ys)), "Z": (max(xs) - min(xs), max(ys) - min(ys), abs(b - a))}[axis]
        self._done(before, mat, max(range(3), key=lambda i: size[i]))
        return self

    def lathe(self, c, profile, mat, seg=16, axis="Z", turn=0.0):
        """Turned work: profile = (radius, height) from one end to the other; radius 0 closes it. `axis` is where height points."""
        before = set(self.bm.faces); c = Vector(c)
        put = {"Z": lambda x, y, h: (x, y, h), "Y": lambda x, y, h: (x, h, y), "X": lambda x, y, h: (h, x, y), "-Y": lambda x, y, h: (x, -h, y)}[axis]
        rings = []
        for r, h in profile:
            if r < 1e-6:
                rings.append([self.bm.verts.new(c + Vector(put(0, 0, h)))])
            else:
                rings.append([self.bm.verts.new(c + Vector(put(r * math.cos(turn + 2 * math.pi * i / seg), r * math.sin(turn + 2 * math.pi * i / seg), h))) for i in range(seg)])
        for a, b in zip(rings, rings[1:]):
            for i in range(seg):
                j = (i + 1) % seg
                q = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
                q = [v for k, v in enumerate(q) if v not in q[:k]]
                if len(q) > 2:
                    self.bm.faces.new(q)
        for end in (rings[0], rings[-1]):
            if len(end) > 1:
                self.bm.faces.new(end)
        self._done(before, mat, 2)
        return self

    def ring(self, c, R, r, mat, seg=14, sides=6, axis="Z"):
        """A torus."""
        before = set(self.bm.faces); c = Vector(c)
        put = {"Z": lambda a, h: (R_(a), S_(a), h), "Y": lambda a, h: (R_(a), h, S_(a)), "X": lambda a, h: (h, R_(a), S_(a))}[axis]
        rows = []
        for i in range(seg):
            t = 2 * math.pi * i / seg; row = []
            for k in range(sides):
                p = 2 * math.pi * k / sides; q = R + r * math.cos(p)
                R_ = lambda _, q=q, t=t: q * math.cos(t)
                S_ = lambda _, q=q, t=t: q * math.sin(t)
                put = {"Z": lambda h: (R_(0), S_(0), h), "Y": lambda h: (R_(0), h, S_(0)), "X": lambda h: (h, R_(0), S_(0))}[axis]
                row.append(self.bm.verts.new(c + Vector(put(r * math.sin(p)))))
            rows.append(row)
        for i in range(seg):
            for k in range(sides):
                self.bm.faces.new((rows[i][k], rows[(i + 1) % seg][k], rows[(i + 1) % seg][(k + 1) % sides], rows[i][(k + 1) % sides]))
        self._done(before, mat, 0)
        return self

    def bar(self, path, w, h, mat, sides=4, taper=None):
        """A bar bent along a path. sides 4 = forged flat bar (w across, h thick), more = round rod of width w."""
        before = set(self.bm.faces); P = [Vector(p) for p in path]; n = len(P); rows = []; prev = None
        for i in range(n):
            t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
            if prev is None:
                ref = Vector((1, 0, 0)) if abs(t.x) < .9 else Vector((0, 1, 0))
                a = (ref - t * ref.dot(t)).normalized()
            else:
                a = (prev - t * prev.dot(t)).normalized()
            prev = a; b = t.cross(a); k = taper[i] if taper else 1.0
            if sides == 4:
                rows.append([self.bm.verts.new(P[i] + a * x * w / 2 * k + b * y * h / 2 * k) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            else:
                rows.append([self.bm.verts.new(P[i] + (a * math.cos(2 * math.pi * s / sides) + b * math.sin(2 * math.pi * s / sides)) * w / 2 * k) for s in range(sides)])
        for r0, r1 in zip(rows, rows[1:]):
            for s in range(sides):
                self.bm.faces.new((r0[s], r0[(s + 1) % sides], r1[(s + 1) % sides], r1[s]))
        self.bm.faces.new(rows[0]); self.bm.faces.new(rows[-1])
        self._done(before, mat, 2)
        return self

    def nail(self, c, axis, mat="Iron_mat", r=0.008):
        """A domed nail head sticking out along axis: 'Y', '-Y', 'X' or 'Z'."""
        return self.lathe(c, [(r, -.002), (r * .95, r * .35), (0, r * .75)], mat, 6, axis)

    def finish(self, origin=(0, 0, 0), angle=38):
        me = D.meshes.new(self.name)
        bmesh.ops.triangulate(self.bm, faces=[f for f in self.bm.faces if len(f.verts) > 4])
        self.bm.to_mesh(me); self.bm.free()
        for m in self.kit.mats:
            me.materials.append(m)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        sharpen(me, angle)
        me.transform(Matrix.Translation(-Vector(origin)))
        o = D.objects.new(self.name, me); o.location = origin
        bpy.context.scene.collection.objects.link(o)
        self.kit.objects.append(o)
        return o


def sharpen(me, angle):
    """Smooth faces, hard edges above `angle`: set_sharp_from_angle in Blender 4.1+, auto smooth before."""
    if hasattr(me, "set_sharp_from_angle"):
        me.set_sharp_from_angle(angle=math.radians(angle))
    else:
        me.use_auto_smooth = True
        me.auto_smooth_angle = math.radians(angle)


def arc(c, r, a0, a1, n, plane="YZ"):
    """Points on an arc (degrees) in a plane."""
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n); u, v = r * math.cos(a), r * math.sin(a)
        out.append({"YZ": (c[0], c[1] + u, c[2] + v), "XZ": (c[0] + u, c[1], c[2] + v), "XY": (c[0] + u, c[1] + v, c[2])}[plane])
    return out


def export(kit, path):
    for o in bpy.context.scene.objects:
        o.select_set(o in kit.objects)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_cameras=False, export_lights=False, export_apply=True, export_animations=False)
    tris = sum(len(p.vertices) - 2 for o in kit.objects for p in o.data.polygons)
    print(f"KIT {os.path.basename(path)}: {tris} tris, {os.path.getsize(path) // 1024} KB, parts {', '.join(o.name for o in kit.objects)}")


# ---- previews ----
def stage(looks, tex=None):
    """looks: material name -> (rgb tint, roughness, metallic, texture file in tex or None)."""
    for name, (col, rough, metal, img) in looks.items():
        m = D.materials.get(name)
        if m is None:
            continue
        m.use_nodes = True; nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
        b.inputs["Base Color"].default_value = (*col, 1)
        if img and tex and os.path.exists(os.path.join(tex, img)):
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = D.images.load(os.path.join(tex, img)); t.interpolation = "Closest"
            mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1
            nt.links.new(t.outputs["Color"], mix.inputs[6]); mix.inputs[7].default_value = (*col, 1)
            nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    sc = bpy.context.scene; w = D.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.50, .54, .58, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    for e, r in ((4.0, (48, 0, -35)), (1.2, (60, 0, 130))):
        l = D.lights.new("s", "SUN"); l.energy = e; o = D.objects.new("s", l); o.rotation_euler = [math.radians(a) for a in r]; sc.collection.objects.link(o)
    sc.camera = D.objects.new("cam", D.cameras.new("cam")); sc.collection.objects.link(sc.camera)
    sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = 16; sc.eevee.use_gtao = True; sc.eevee.gtao_distance = .3
    sc.view_settings.view_transform = "Standard"


def shoot(path, at, frm, size=(800, 700), lens=55):
    sc = bpy.context.scene; c = sc.camera; c.data.lens = lens; c.data.clip_start = .01
    c.location = frm; c.rotation_euler = (Vector(at) - Vector(frm)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = size; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
