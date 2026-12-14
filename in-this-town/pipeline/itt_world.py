"""IN THIS TOWN — reusable Blender asset library (Phases B & C).

Builds the Roblox-style cast and the town of Wrenfield procedurally, so every
episode rebuilds identical models from the same code (continuity by design).

Units: 1 Blender unit = 1 stud-ish. Characters are ~5.3 units tall.
Characters face -Y at heading 0. Heading h means forward = (sin h, -cos h).
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

D = math.radians
_MATS = {}
FONT_BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FONT_BLACK = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"


# ============================================================ basics
def hexcol(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    # sRGB -> linear
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


def mat(name, color="#ffffff", rough=0.55, metal=0.0, emit=None, emit_strength=0.0, spec=0.4, coat=0.0):
    key = name
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = hexcol(color) if isinstance(color, str) else color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = spec
    if coat and "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = hexcol(emit)
        b.inputs["Emission Strength"].default_value = emit_strength
    m.diffuse_color = hexcol(color) if isinstance(color, str) else color
    _MATS[key] = m
    return m


def set_emission(m, strength):
    m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = strength


def image_mat(name, path, rough=0.7, emit=0.0, back="#ece4cf"):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(geo.outputs["Backfacing"], mix.inputs["Factor"])
    nt.links.new(tex.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = hexcol(back)
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    if emit:
        nt.links.new(tex.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    b.inputs["Roughness"].default_value = rough
    _MATS[name] = m
    return m


def link(ob, coll=None):
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.3
    e.location = loc
    e.rotation_euler = rot
    link(e)
    if parent:
        e.parent = parent
    return e


def _mesh_obj(name, bm, material, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    if material:
        ob.data.materials.append(material)
    ob.location = loc
    ob.rotation_euler = rot
    link(ob)
    if parent:
        ob.parent = parent
    return ob


def box(name, size, loc=(0, 0, 0), material=None, parent=None, bevel=0.0, rot=(0, 0, 0), seg=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = _mesh_obj(name, bm, material, parent, loc, rot)
    if bevel > 0:
        md = ob.modifiers.new("bev", "BEVEL")
        md.width = bevel
        md.segments = seg
        md.limit_method = "ANGLE"
        md.harden_normals = False
    return ob


def cyl(name, r, h, loc=(0, 0, 0), material=None, parent=None, rot=(0, 0, 0), verts=24, bevel=0.0, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=h)
    ob = _mesh_obj(name, bm, material, parent, loc, rot)
    for p in ob.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    if bevel > 0:
        md = ob.modifiers.new("bev", "BEVEL")
        md.width = bevel
        md.segments = 2
        md.limit_method = "ANGLE"
    return ob


def sphere(name, r, loc=(0, 0, 0), material=None, parent=None, scale=(1, 1, 1), sub=2, smooth=True, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    ob = _mesh_obj(name, bm, material, parent, loc, rot)
    ob.scale = scale
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    return ob


def prism_roof(name, w, d, h, overhang, loc, material, parent=None):
    """Gable roof, ridge along X."""
    bm = bmesh.new()
    W, Dd = w / 2 + overhang, d / 2 + overhang
    v = [bm.verts.new(p) for p in ((-W, -Dd, 0), (W, -Dd, 0), (W, Dd, 0), (-W, Dd, 0), (-W, 0, h), (W, 0, h))]
    for f in ((0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)):
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _mesh_obj(name, bm, material, parent, loc)
    sol = ob.modifiers.new("sol", "SOLIDIFY")
    sol.thickness = 0.35
    return ob


def pyramid(name, w, h, loc, material, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=w * 0.7071, radius2=0, depth=h)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(D(45), 3, "Z"))
    return _mesh_obj(name, bm, material, parent, loc)


def text(name, body, size, loc, material, parent=None, rot=(D(90), 0, 0), font=FONT_BOLD, align="CENTER", extrude=0.02):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = extrude
    try:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    except Exception:
        pass
    ob = bpy.data.objects.new(name, cu)
    ob.data.materials.append(material)
    ob.location = loc
    ob.rotation_euler = rot
    link(ob)
    if parent:
        ob.parent = parent
    return ob


# ============================================================ characters
SKIN = {"mina": "#7a4a2e", "theo": "#f2c7a5", "pike": "#e8b49a"}

CAST = {
    "mina": dict(skin="#7a4a2e", torso="#f6c624", arms="#f6c624", legs="#2c3f6b", shoes="#f3f3f3", hair="#1b1210",
                 eye="#140f0d", brow="#1b1210", mouth="#2e0f0f"),
    "theo": dict(skin="#f2c7a5", torso="#3f9a54", arms="#3f9a54", legs="#8a8f98", shoes="#d6402e", hair="#c4582a",
                 eye="#1f2a33", brow="#a2461f", mouth="#3a1414"),
    "pike": dict(skin="#e8b49a", torso="#8fb3d9", arms="#8fb3d9", legs="#1f2d4d", shoes="#1a1a1a", hair="#7d7d7d",
                 eye="#16181c", brow="#8a8a8a", mouth="#331212"),
}

EXPRESSIONS = {
    # brow_z, brow_roll(+ = worried inner-up), eye_s, mouth_w, mouth_open_base, smile(corner deg)
    "neutral":   (0.00, 0.00, 1.00, 0.20, 0.00, 6),
    "smile":     (0.02, 0.00, 1.00, 0.24, 0.00, 22),
    "wide":      (0.04, 0.00, 0.95, 0.44, 0.35, 32),  # Pike's too-wide smile (teeth)
    "worried":   (0.03, 0.22, 1.05, 0.18, 0.05, -10),
    "scared":    (0.07, 0.28, 1.25, 0.20, 0.40, -14),
    "focused":   (-0.03, -0.18, 0.92, 0.18, 0.00, 0),
    "annoyed":   (-0.02, -0.25, 0.85, 0.20, 0.00, -8),
    "suspicious": (-0.04, -0.15, 0.80, 0.16, 0.00, -4),
    "smirk":     (0.02, 0.05, 0.95, 0.22, 0.00, 16),
}


class Rig:
    """A blocky R6-style character with a swappable-expression face."""

    def __init__(self, key):
        self.key = key
        c = CAST[key]
        M = lambda n, col, r=0.6: mat(f"{key}_{n}", col, r)
        self.m_skin = M("skin", c["skin"], 0.45)
        self.root = empty(f"{key}_ROOT")
        self.body = empty(f"{key}_body", (0, 0, 0), self.root)
        # legs
        self.hipL = empty(f"{key}_hipL", (0.5, 0, 2.0), self.body)
        self.hipR = empty(f"{key}_hipR", (-0.5, 0, 2.0), self.body)
        for hp, s in ((self.hipL, "L"), (self.hipR, "R")):
            box(f"{key}_leg{s}", (0.98, 1.0, 1.75), (0, 0, -0.875), M("legs", c["legs"]), hp, bevel=0.06)
            box(f"{key}_shoe{s}", (1.0, 1.15, 0.32), (0, -0.07, -1.84), M("shoes", c["shoes"], 0.4), hp, bevel=0.08)
        # torso
        self.torso = empty(f"{key}_torso", (0, 0, 2.0), self.body)
        box(f"{key}_torsoM", (2.0, 1.0, 2.0), (0, 0, 1.0), M("torso", c["torso"]), self.torso, bevel=0.07)
        self.shL = empty(f"{key}_shL", (1.5, 0, 1.8), self.torso)
        self.shR = empty(f"{key}_shR", (-1.5, 0, 1.8), self.torso)
        for sp, s in ((self.shL, "L"), (self.shR, "R")):
            box(f"{key}_arm{s}", (0.98, 0.98, 1.6), (0, 0, -0.62), M("arms", c["arms"]), sp, bevel=0.07)
            box(f"{key}_hand{s}", (0.92, 0.92, 0.42), (0, 0, -1.6), self.m_skin, sp, bevel=0.12)
        self.handL = empty(f"{key}_handL_socket", (0, -0.1, -1.85), self.shL)
        self.handR = empty(f"{key}_handR_socket", (0, -0.1, -1.85), self.shR)
        # head
        self.neck = empty(f"{key}_neck", (0, 0, 2.0), self.torso)
        self.head = cyl(f"{key}_head", 0.66, 1.22, (0, 0, 0.64), self.m_skin, self.neck, bevel=0.22, verts=32)
        self.face = empty(f"{key}_face", (0, 0, 0.64), self.neck)
        R = 0.675
        self.eyes, self.brows = [], []
        m_eye = mat(f"{key}_eye", c["eye"], 0.25, spec=0.8)
        m_white = mat("eye_glint", "#ffffff", 0.3, emit="#ffffff", emit_strength=0.6)
        m_brow = mat(f"{key}_brow", c["brow"], 0.8)
        for s, th in (("L", 0.30), ("R", -0.30)):
            p = empty(f"{key}_eyeP{s}", (R * math.sin(th), -R * math.cos(th), 0.1), self.face, (0, 0, th))
            sphere(f"{key}_eye{s}", 1.0, (0, 0, 0), m_eye, p, scale=(0.085, 0.03, 0.13))
            sphere(f"{key}_glint{s}", 1.0, (0.03, -0.028, 0.05), m_white, p, scale=(0.03, 0.01, 0.03), sub=1)
            self.eyes.append(p)
            bp = empty(f"{key}_browP{s}", (R * math.sin(th * 1.05), -R * math.cos(th * 1.05), 0.33), self.face, (0, 0, th))
            box(f"{key}_brow{s}", (0.24, 0.03, 0.05), (0, 0, 0), m_brow, bp, bevel=0.015)
            bp["side"] = 1 if s == "L" else -1
            bp["th"] = th
            self.brows.append(bp)
        # mouth: pivot scaled for width/open; disk + teeth + smile corners
        self.mouth = empty(f"{key}_mouthP", (0, -R - 0.004, -0.22), self.face)
        m_mouth = mat(f"{key}_mouth", c["mouth"], 0.6)
        self.mouth_disk = cyl(f"{key}_mouth", 1.0, 0.02, (0, 0, 0), m_mouth, self.mouth, rot=(D(90), 0, 0), verts=20)
        self.teeth = box(f"{key}_teeth", (1.5, 0.02, 0.42), (0, -0.012, 0.55), mat("teeth", "#f4f1e8", 0.4), self.mouth)
        self.corners = []
        for s in (1, -1):
            cp = empty(f"{key}_cornerP{s}", (s * 0.1, -R - 0.006, -0.22), self.face)
            box(f"{key}_corner{s}", (0.075, 0.02, 0.03), (s * 0.03, 0, 0), m_mouth, cp)
            cp["side"] = s
            self.corners.append(cp)
        self.extras = {}
        getattr(self, "_dress_" + key)(c)
        self.root["rig"] = key

    # ---------------- wardrobe (locked: see 02_characters/characters.md)
    def _dress_mina(self, c):
        k = "mina"
        yel = mat("mina_coat", "#f6c624", 0.45, coat=0.4)
        hair = mat("mina_hair", c["hair"], 0.85)
        # raincoat skirt over thighs + toggles + hood rolled at neck
        box("mina_coatskirt", (2.1, 1.08, 0.7), (0, 0, -0.25), yel, self.torso, bevel=0.08)
        for i, z in enumerate((1.45, 0.95, 0.45)):
            box(f"mina_toggle{i}", (0.28, 0.08, 0.1), (0.0, -0.53, z), mat("toggle", "#5b3a1e", 0.6), self.torso, bevel=0.02)
        cyl("mina_zipline", 0.03, 2.4, (0, -0.51, 0.75), mat("coatseam", "#c99a10", 0.6), self.torso)
        box("mina_hood", (1.8, 0.75, 0.45), (0, 0.45, 2.05), yel, self.torso, bevel=0.18)
        # crossbody strap + bag
        box("mina_strap", (0.18, 1.06, 2.6), (0.05, 0, 1.0), mat("strap", "#6a3d22", 0.7), self.torso, rot=(0, D(40), 0))
        box("mina_bag", (0.85, 0.35, 0.7), (-1.0, -0.35, 0.05), mat("bag", "#8a4b25", 0.7), self.torso, bevel=0.08)
        # hair: cap + big curly puff on top-back + side curls
        sphere("mina_haircap", 0.71, (0, 0.1, 1.12), hair, self.neck, scale=(1.0, 1.0, 0.55), sub=3)
        sphere("mina_puff", 0.62, (0, 0.38, 1.62), hair, self.neck, scale=(1.0, 0.95, 0.9), sub=3)
        for i, (x, y, z) in enumerate(((0.35, 0.5, 1.55), (-0.35, 0.5, 1.6), (0.1, 0.1, 1.85), (-0.2, 0.7, 1.85), (0.3, 0.75, 1.3))):
            sphere(f"mina_curl{i}", 0.3, (x, y, z), hair, self.neck, sub=2)
        box("mina_band", (0.75, 0.75, 0.12), (0, 0.32, 1.3), mat("band", "#d93a4b", 0.5), self.neck, bevel=0.05, rot=(D(-18), 0, 0))
        # red notebook (prop that lives in her hand later in the series)
        self.extras["notebook"] = box("mina_notebook", (0.55, 0.12, 0.75), (0, -0.2, -0.1), mat("notebook", "#b3262e", 0.5), self.handL, bevel=0.03)
        self.extras["notebook"].rotation_euler = (D(-10), 0, D(90))

    def _dress_theo(self, c):
        k = "theo"
        hood = mat("theo_hoodie", "#3f9a54", 0.75)
        stripe = mat("theo_stripe", "#f08a24", 0.6)
        hair = mat("theo_hair", c["hair"], 0.8)
        box("theo_stripe", (2.04, 1.04, 0.28), (0, 0, 1.25), stripe, self.torso, bevel=0.03)
        box("theo_pocket", (1.3, 0.08, 0.5), (0, -0.52, 0.35), mat("theo_pocket", "#358548", 0.8), self.torso, bevel=0.05)
        box("theo_hood", (1.9, 0.8, 0.6), (0, 0.42, 2.05), hood, self.torso, bevel=0.22)
        for s in (0.28, -0.28):
            box(f"theo_string{s}", (0.05, 0.05, 0.5), (s, -0.53, 1.7), mat("string", "#f5f5f5", 0.5), self.torso)
        box("theo_backpack", (1.6, 0.6, 1.5), (0, 0.8, 1.0), mat("backpack", "#e2632a", 0.6), self.torso, bevel=0.15)
        # messy ginger hair: cap + tufts
        sphere("theo_haircap", 0.71, (0, 0.06, 1.12), hair, self.neck, scale=(1.02, 1.04, 0.5), sub=3)
        import random
        r = random.Random(7)
        for i in range(11):
            a = r.uniform(-2.6, 2.6)
            rr = 0.48
            box(f"theo_tuft{i}", (0.32, 0.32, 0.45), (rr * math.sin(a), 0.14 - rr * math.cos(a) * 0.85, 1.3 + r.uniform(0, 0.15)),
                hair, self.neck, bevel=0.06, rot=(r.uniform(-0.6, 0.6), r.uniform(-0.6, 0.6), a))
        box("theo_fringe", (1.0, 0.35, 0.28), (0.12, -0.5, 1.24), hair, self.neck, bevel=0.1, rot=(D(-25), D(8), D(-6)))
        # round glasses
        g = mat("theo_glasses", "#1c1c1c", 0.3)
        R = 0.70
        for s, th in (("L", 0.3), ("R", -0.3)):
            p = empty(f"theo_glassP{s}", (R * math.sin(th), -R * math.cos(th), 0.74), self.neck, (D(90), 0, th))
            ring = bpy.data.meshes.new(f"theo_ring{s}")
            bm = bmesh.new()
            bmesh.ops.create_circle(bm, cap_ends=False, segments=24, radius=0.19)
            bm.to_mesh(ring)
            bm.free()
            ob = bpy.data.objects.new(f"theo_ring{s}", ring)
            link(ob)
            ob.parent = p
            ob.data.materials.append(g)
            sk = ob.modifiers.new("sk", "SKIN")
            for v in ob.data.skin_vertices[0].data:
                v.radius = (0.025, 0.025)
        box("theo_bridge", (0.2, 0.03, 0.03), (0, -0.715, 0.76), g, self.neck)

    def _dress_pike(self, c):
        navy = mat("pike_navy", "#1f2d4d", 0.6)
        box("pike_belt", (2.04, 1.04, 0.22), (0, 0, 0.12), mat("belt", "#2a1d14", 0.5), self.torso)
        box("pike_buckle", (0.3, 0.06, 0.18), (0, -0.53, 0.12), mat("brass", "#c9a13a", 0.3, metal=0.9), self.torso)
        box("pike_tie", (0.22, 0.06, 1.0), (0, -0.52, 1.35), navy, self.torso, bevel=0.02)
        box("pike_patch", (0.42, 0.05, 0.42), (-1.5, -0.5, 1.4), mat("patch", "#c8102e", 0.6), self.torso, bevel=0.04)
        box("pike_badge", (0.32, 0.05, 0.22), (0.55, -0.53, 1.55), mat("brass", "#c9a13a", 0.3, metal=0.9), self.torso)
        # mailbag on strap
        box("pike_strap", (0.2, 1.06, 2.8), (0, 0, 1.0), mat("bagstrap", "#3b2414", 0.7), self.torso, rot=(0, D(-42), 0))
        self.extras["mailbag"] = box("pike_mailbag", (0.6, 1.4, 1.1), (1.35, -0.1, 0.0), mat("mailbag", "#5b3a22", 0.75), self.torso, bevel=0.12)
        # cap with brim
        cap = mat("pike_cap", "#1f2d4d", 0.55)
        cyl("pike_cap", 0.72, 0.42, (0, 0.02, 1.32), cap, self.neck, bevel=0.06, verts=32)
        box("pike_brim", (1.1, 0.6, 0.08), (0, -0.72, 1.14), mat("pike_brim", "#121a2e", 0.4), self.neck, bevel=0.05, rot=(D(-8), 0, 0))
        box("pike_capbadge", (0.3, 0.04, 0.2), (0, -0.72, 1.35), mat("brass", "#c9a13a", 0.3, metal=0.9), self.neck)
        hair = mat("pike_hair", c["hair"], 0.8)
        cyl("pike_backhair", 0.69, 0.28, (0, 0.06, 1.0), hair, self.neck, verts=32)
        box("pike_moustache", (0.5, 0.1, 0.12), (0, -0.69, 0.49), hair, self.neck, bevel=0.05)
        # nose (only Pike has one: deliberate design cue)
        box("pike_nose", (0.14, 0.12, 0.2), (0, -0.7, 0.62), self.m_skin, self.neck, bevel=0.04)
        # walkie-talkie (hidden until S24)
        w = empty("pike_walkie_socket", (0, 0, 0), self.handR)
        self.extras["walkie"] = box("pike_walkie", (0.32, 0.22, 0.7), (0, -0.1, 0.2), mat("walkie", "#222222", 0.4), w, bevel=0.04)
        cyl("pike_antenna", 0.04, 0.5, (0.08, -0.1, 0.75), mat("walkie", "#222222", 0.4), w)
        w.hide_render = True
        self.extras["walkie_socket"] = w
        for ch in w.children_recursive:
            ch.hide_render = True
        self.root.scale = (1.04, 1.04, 1.04)

    # ---------------- per-frame pose API
    def pose(self, x, y, heading, walk_phase=0.0, walk_amt=0.0, bob=0.0, lean=0.0, head_yaw=0.0, head_pitch=0.0,
             head_roll=0.0, armL=(0, 0, 0), armR=(0, 0, 0), arm_swing=1.0, expr=None, talk=0.0, blink=0.0, breath=0.0,
             torso_yaw=0.0):
        self.root.location = (x, y, 0)
        self.root.rotation_euler = (0, 0, heading)
        sw = math.sin(walk_phase) * D(32) * walk_amt
        self.hipL.rotation_euler = (sw, 0, 0)
        self.hipR.rotation_euler = (-sw, 0, 0)
        self.body.location = (0, 0, abs(math.cos(walk_phase)) * 0.12 * walk_amt + bob)
        self.torso.rotation_euler = (lean, 0, torso_yaw)
        self.torso.scale = (1, 1, 1 + 0.012 * breath)
        aw = -sw * arm_swing
        self.shL.rotation_euler = (armL[0] + aw, armL[1], armL[2])
        self.shR.rotation_euler = (armR[0] - aw, armR[1], armR[2])
        self.neck.rotation_euler = (head_pitch, head_roll, head_yaw)
        # face
        bz, broll, es, mw, mo, smile = expr if expr else EXPRESSIONS["neutral"]
        eye_s = es * (1 - 0.92 * blink)
        for e in self.eyes:
            e.scale = (es, 1, eye_s)
        for b in self.brows:
            b.location.z = 0.33 + bz + (0.02 * (es - 1))
            b.rotation_euler = (0, b["side"] * -broll, b["th"])
        open_ = min(1.0, mo + talk * 0.85)
        w = mw * (1 - 0.15 * talk)
        self.mouth.scale = (w, 1, 0.03 + 0.115 * open_)
        self.teeth.hide_render = not (self.key == "pike" and mo > 0.2)
        for cp in self.corners:
            s = cp["side"]
            cp.location.x = s * (w * 0.95)
            cp.location.z = -0.22 + 0.04 * math.sin(D(smile)) * 2
            cp.rotation_euler = (D(-90) * 0 + 0, s * -D(smile) * 1.2 + 0, 0)
            # corners roll around the face normal (local Y)
            cp.rotation_euler = (0, -s * D(smile) * 1.4, 0)


# ============================================================ town of Wrenfield
HOUSES_NORTH = [  # (number, x, width, height, wall, roof, trim, door)
    ("5", -64, 15, 11, "#f28e7f", "#6e3b3b", "#fff6ea", "#3b6e8f"),
    ("6", -43, 16, 12, "#9ed9c4", "#3d5a6e", "#ffffff", "#c4473a"),
    ("7", -21, 16, 11, "#f7d774", "#7a4b32", "#ffffff", "#2f5d8a"),
    ("8", 17, 16, 12, "#c7b2e6", "#45406b", "#ffffff", "#f2c14e"),
    ("9", 38, 15, 11, "#ffb3c7", "#7a3550", "#ffffff", "#3c8a5f"),
    ("10", 59, 16, 12, "#a8d4f0", "#2f4a6b", "#ffffff", "#d9583b"),
]
HOUSES_SOUTH = [
    ("4", -58, 16, 11, "#e9e2c9", "#5d4a3a", "#ffffff", "#7a2f2f"),
    ("2", -24, 16, 12, "#b9e0a5", "#4a5d3a", "#ffffff", "#2f4f7a"),
    ("12", 14, 16, 11, "#f5c6a0", "#7a4a3a", "#ffffff", "#2a6a6a"),
    ("14", 46, 16, 12, "#d6e4f0", "#4a556b", "#ffffff", "#b03a5b"),
]
HALF = dict(x=-2.0, width=8.6, height=17.5)  # No. 7½ (the house that wasn't there)
FRONT_Y = 26.0
LAMP_X = [-92, -70, -48, -30, 6.5, 28, 50, 72]


class Town:
    def __init__(self):
        self.window_mats = []
        self.lamps = []          # (bulb_mat, light_obj, x)
        self.house_half = None
        self.half_parts = {}
        self.clock = {}
        self._build()

    # ---------------- helpers
    def _window(self, name, x, y, z, w, h, parent, glass, frame, facing=-1):
        box(name + "_frame", (w + 0.3, 0.3, h + 0.3), (x, y + facing * 0.08, z), frame, parent)
        box(name + "_glass", (w, 0.3, h), (x, y + facing * 0.15, z), glass, parent)
        box(name + "_mull", (0.12, 0.32, h), (x, y + facing * 0.17, z), frame, parent)
        box(name + "_sill", (w + 0.6, 0.6, 0.18), (x, y + facing * 0.3, z - h / 2 - 0.15), frame, parent)

    def _house(self, num, x, w, h, wall, roof, trim, door, side=1, idx=0):
        """side=+1 north row (faces -Y), -1 south row (faces +Y)."""
        f = -side  # facing direction in y
        yfront = side * FRONT_Y
        d = 14
        cy = yfront + side * d / 2
        P = empty(f"house_{num}", (x, cy, 0))
        mw = mat(f"wall_{num}", wall, 0.85)
        mt = mat(f"trim_{num}", trim, 0.5)
        mr = mat(f"roof_{num}", roof, 0.7)
        box(f"h{num}_walls", (w, d, h), (0, 0, h / 2), mw, P, bevel=0.1)
        # siding lines
        for k in range(1, int(h / 1.4)):
            box(f"h{num}_siding{k}", (w + 0.05, 0.06, 0.06), (0, f * (d / 2 + 0.02), k * 1.4), mat(f"siding_{num}", wall, 0.9), P)
        box(f"h{num}_base", (w + 0.4, d + 0.4, 0.8), (0, 0, 0.4), mat("foundation", "#9a958c", 0.9), P)
        prism_roof(f"h{num}_roof", w, d, 6.5, 1.0, (0, 0, h), mr, P)
        box(f"h{num}_chimney", (1.6, 1.6, 4.5), (w * 0.28, side * 2.5, h + 3.5), mat("brick", "#8b4a3c", 0.9), P, bevel=0.05)
        glass_m = mat(f"glass_{num}", "#26384a", 0.08, emit="#ffcf7a", emit_strength=0.0, spec=0.9)
        self.window_mats.append(glass_m)
        fy = f * d / 2
        for wx in (-w * 0.3, w * 0.3):
            self._window(f"h{num}_wg{wx:.0f}", wx, fy, 3.4, 2.6, 2.6, P, glass_m, mt, f)
        for wx in (-w * 0.25, w * 0.25):
            self._window(f"h{num}_wu{wx:.0f}", wx, fy, h - 3.2, 2.4, 2.2, P, glass_m, mt, f)
        # door + porch
        box(f"h{num}_door", (2.6, 0.3, 4.6), (0, fy + f * 0.1, 3.1), mat(f"door_{num}", door, 0.45), P, bevel=0.05)
        box(f"h{num}_doorframe", (3.2, 0.25, 5.1), (0, fy + f * 0.02, 3.1), mt, P)
        box(f"h{num}_knob", (0.25, 0.25, 0.25), (0.8, fy + f * 0.3, 3.0), mat("brass", "#c9a13a", 0.3, metal=0.9), P)
        box(f"h{num}_step1", (5, 2.2, 0.5), (0, fy + f * 1.1, 0.55), mat("step", "#bdb8ae", 0.9), P, bevel=0.04)
        box(f"h{num}_step2", (4.2, 1.2, 0.4), (0, fy + f * 0.6, 1.0), mat("step", "#bdb8ae", 0.9), P, bevel=0.04)
        box(f"h{num}_awning", (5.2, 2.2, 0.3), (0, fy + f * 1.1, 6.0), mr, P, bevel=0.05)
        for px in (-2.2, 2.2):
            box(f"h{num}_post{px}", (0.35, 0.35, 5.4), (px, fy + f * 1.9, 3.0), mt, P)
        text(f"h{num}_num", num, 0.8, (2.3, fy + f * 0.18, 5.0), mat("numtxt", "#2a2a2a", 0.5), P,
             rot=(D(90), 0, 0 if f < 0 else D(180)))
        # lawn, path, bushes, mailbox
        lawn = mat("lawn", "#5fae4a", 0.95)
        box(f"h{num}_lawn", (w + 4.5, FRONT_Y - 12.4, 0.3), (x, side * (12.2 + (FRONT_Y - 12.4) / 2), 0.15), lawn)
        box(f"h{num}_path", (2.4, FRONT_Y - 12.4, 0.34), (x, side * (12.2 + (FRONT_Y - 12.4) / 2), 0.17), mat("path", "#d9d2c3", 0.9))
        bush = mat("bush", "#3f8a3a", 0.9)
        for bx in (-w * 0.35, -w * 0.2, w * 0.2, w * 0.35):
            sphere(f"h{num}_bush{bx:.0f}", 1.2, (x + bx, side * (FRONT_Y - 1.2), 1.0), bush, scale=(1.1, 0.9, 0.8), sub=1, smooth=False)
        self._mailbox(f"mb_{num}", x + 3.6, side * 13.4, side)
        return P

    def _mailbox(self, name, x, y, side):
        P = empty(name, (x, y, 0), rot=(0, 0, 0 if side > 0 else D(180)))
        box(name + "_post", (0.35, 0.35, 3.0), (0, 0, 1.5), mat("mbpost", "#6b4a2e", 0.8), P)
        body = box(name + "_box", (0.9, 1.7, 0.9), (0, 0, 3.4), mat("mbbox", "#3a3f46", 0.35, metal=0.6), P, bevel=0.3, seg=3)
        flag = box(name + "_flag", (0.06, 0.6, 0.18), (0.5, 0.3, 3.6), mat("flag", "#d62e2e", 0.5), P)
        lid = empty(name + "_lidP", (0, -0.85, 3.0), P)  # hinge at bottom-front
        box(name + "_lid", (0.92, 0.06, 0.88), (0, 0, 0.44), mat("mbbox", "#3a3f46", 0.35, metal=0.6), lid, bevel=0.02)
        return P

    def _lamp(self, x, y):
        P = empty(f"lamp_{x}", (x, y, 0))
        pole = mat("lamppole", "#2b2f35", 0.4, metal=0.7)
        cyl(f"lamp{x}_pole", 0.22, 12, (0, 0, 6), pole, P, verts=12)
        cyl(f"lamp{x}_base", 0.5, 1.0, (0, 0, 0.5), pole, P, verts=12)
        box(f"lamp{x}_arm", (0.2, 3.2, 0.2), (0, -1.5, 11.8), pole, P)
        box(f"lamp{x}_head", (1.2, 1.6, 0.5), (0, -3.0, 11.6), pole, P, bevel=0.1)
        bulb_m = mat(f"bulb_{x}", "#fff1c9", 0.3, emit="#ffd28a", emit_strength=0.0)
        box(f"lamp{x}_bulb", (0.9, 1.2, 0.12), (0, -3.0, 11.33), bulb_m, P)
        ld = bpy.data.lights.new(f"lampL_{x}", "SPOT")
        ld.energy = 0
        ld.color = (1.0, 0.78, 0.48)
        ld.spot_size = D(110)
        ld.spot_blend = 0.6
        ld.shadow_soft_size = 0.6
        lo = bpy.data.objects.new(f"lampL_{x}", ld)
        lo.location = (0, -3.0, 11.1)
        link(lo)
        lo.parent = P
        self.lamps.append((bulb_m, ld, x))

    def _tree(self, name, x, y, s=1.0, col="#4d9a3f"):
        P = empty(name, (x, y, 0))
        cyl(name + "_trunk", 0.6 * s, 7 * s, (0, 0, 3.5 * s), mat("trunk", "#6b4a2e", 0.9), P, verts=8)
        leaf = mat("leaf_" + col, col, 0.85)
        for i, (dx, dy, dz, r) in enumerate(((0, 0, 9, 3.6), (1.8, 0.5, 7.6, 2.6), (-1.7, -0.6, 7.8, 2.7), (0.4, -1.5, 10.6, 2.4))):
            sphere(f"{name}_leaf{i}", r * s, (dx * s, dy * s, dz * s), leaf, P, sub=1, smooth=False)
        return P

    def _house_half(self):
        """No. 7½ — narrow, too tall, faded blue, steep roof, one round attic window."""
        x, w, h = HALF["x"], HALF["width"], HALF["height"]
        d = 13
        cy = FRONT_Y + d / 2
        P = empty("house_7half", (x, cy, 0))
        wall = mat("wall_7half", "#506a7a", 0.92)
        trim = mat("trim_7half", "#c9cfc8", 0.7)
        roofm = mat("roof_7half", "#2b2f3a", 0.75)
        box("h7h_walls", (w, d, h), (0, 0, h / 2), wall, P, bevel=0.08)
        for k in range(1, int(h / 1.2)):
            box(f"h7h_siding{k}", (w + 0.05, 0.06, 0.07), (0, -(d / 2 + 0.02), k * 1.2), mat("siding_7h", "#41596a", 0.95), P)
        box("h7h_base", (w + 0.4, d + 0.4, 0.8), (0, 0, 0.4), mat("foundation_dark", "#6d6962", 0.95), P)
        prism = bmesh.new()
        W, Dd, H = w / 2 + 0.8, d / 2 + 0.8, 9.5
        v = [prism.verts.new(p) for p in ((-W, -Dd, 0), (W, -Dd, 0), (W, Dd, 0), (-W, Dd, 0), (0, -Dd, H), (0, Dd, H))]
        for f in ((0, 1, 4), (3, 5, 2), (0, 4, 5, 3), (1, 2, 5, 4), (0, 3, 2, 1)):
            prism.faces.new([v[i] for i in f])
        bmesh.ops.recalc_face_normals(prism, faces=prism.faces)
        r = _mesh_obj("h7h_roof", prism, roofm, P, (0, 0, h))
        r.modifiers.new("sol", "SOLIDIFY").thickness = 0.35
        glass = mat("glass_7half", "#101820", 0.06, emit="#9ff5ff", emit_strength=0.0, spec=1.0)
        self.half_parts["glass"] = glass
        fy = -d / 2
        self._window("h7h_w1", 0, fy, 9.2, 2.2, 3.0, P, glass, trim)
        self._window("h7h_w2", 0, fy, 13.6, 2.2, 2.6, P, glass, trim)
        rw = cyl("h7h_round", 1.1, 0.4, (0, fy - 0.1, h + 3.0), glass, P, rot=(D(90), 0, 0), verts=24)
        cyl("h7h_roundframe", 1.35, 0.3, (0, fy - 0.02, h + 3.0), trim, P, rot=(D(90), 0, 0), verts=24)
        # door on a hinge (opens inward a few inches in S19)
        for fx in (-1.45, 1.45):
            box(f"h7h_doorjamb{fx}", (0.3, 0.3, 5.2), (fx, fy - 0.05, 3.1), trim, P)
        box("h7h_doorhead", (3.2, 0.3, 0.3), (0, fy - 0.05, 5.55), trim, P)
        box("h7h_doorvoid", (2.55, 0.02, 4.5), (0, fy - 0.09, 3.05), mat("void", "#000000", 1.0, spec=0.0), P)
        hinge = empty("h7h_doorHinge", (-1.3, fy - 0.1, 0.8), P)
        box("h7h_door", (2.6, 0.25, 4.6), (1.3, 0, 2.3), mat("door_7half", "#3a2e3f", 0.5), hinge, bevel=0.04)
        box("h7h_knob", (0.25, 0.25, 0.25), (2.2, -0.2, 2.2), mat("brass_dull", "#8f7a3a", 0.5, metal=0.8), hinge)
        self.half_parts["hinge"] = hinge
        box("h7h_step1", (4.2, 2.2, 0.5), (0, fy - 1.1, 0.55), mat("step_dark", "#9a958c", 0.9), P, bevel=0.04)
        box("h7h_step2", (3.6, 1.2, 0.4), (0, fy - 0.6, 1.0), mat("step_dark", "#9a958c", 0.9), P, bevel=0.04)
        # plaque 7½
        box("h7h_plaque", (2.0, 0.15, 1.2), (0, fy - 0.12, 6.6), mat("plaque", "#1d1f22", 0.4), P, bevel=0.05)
        text("h7h_num", "7½", 0.95, (0, fy - 0.22, 6.58), mat("plaque_txt", "#e7dfc6", 0.3, metal=0.6), P, font=FONT_SERIF)
        # porch lamp (snaps on in S19)
        box("h7h_lampbox", (0.5, 0.5, 0.8), (1.95, fy - 0.35, 5.6), mat("lampcage", "#1a1a1a", 0.4), P, bevel=0.05)
        pl_m = mat("porch_bulb", "#fff4dc", 0.3, emit="#bff8ff", emit_strength=0.0)
        box("h7h_lampglass", (0.36, 0.36, 0.6), (1.95, fy - 0.45, 5.6), pl_m, P)
        ld = bpy.data.lights.new("porchL", "POINT")
        ld.energy = 0
        ld.color = (0.75, 0.97, 1.0)
        ld.shadow_soft_size = 0.3
        lo = bpy.data.objects.new("porchL", ld)
        lo.location = (1.95, fy - 1.0, 5.6)
        link(lo)
        lo.parent = P
        self.half_parts["porch_mat"] = pl_m
        self.half_parts["porch_light"] = ld
        # lawn: dead grass + path; its mailbox
        box("h7h_lawn", (w + 2.6, FRONT_Y - 12.4, 0.3), (x, 12.2 + (FRONT_Y - 12.4) / 2, 0.15), mat("deadlawn", "#8f9a5a", 0.95))
        box("h7h_path", (2.0, FRONT_Y - 12.4, 0.34), (x, 12.2 + (FRONT_Y - 12.4) / 2, 0.17), mat("path", "#d9d2c3", 0.9))
        mb = self._mailbox("mb_7half", x + 2.6, 13.4, 1)
        self.half_parts["mailbox"] = mb
        self.house_half = P
        return P

    def _clock_tower(self):
        X, Y = 104, 80
        P = empty("clocktower", (X, Y, 0))
        brick = mat("tower_brick", "#a5503c", 0.9)
        stone = mat("tower_stone", "#e2dccd", 0.8)
        box("tw_base", (16, 16, 8), (0, 0, 4), stone, P, bevel=0.2)
        box("tw_shaft", (12, 12, 46), (0, 0, 31), brick, P, bevel=0.15)
        for z in (14, 24, 34):
            box(f"tw_band{z}", (12.6, 12.6, 0.8), (0, 0, z), stone, P)
            for (wx, wy) in ((-6.05, 0), (0, -6.05)):
                box(f"tw_slit{z}{wx}", (0.4 if wx else 1.4, 1.4 if wx else 0.4, 3.2), (wx, wy, z + 3.5), mat("void", "#000000", 1.0, spec=0.0), P)
        box("tw_head", (14, 14, 12), (0, 0, 60), stone, P, bevel=0.2)
        pyramid("tw_roof", 15.5, 12, (0, 0, 72), mat("tower_roof", "#2f5d5a", 0.5, metal=0.3), P)
        cyl("tw_spire", 0.25, 6, (0, 0, 80), mat("brass", "#c9a13a", 0.3, metal=0.9), P, verts=8)
        face_m = mat("clockface", "#f4efe1", 0.4, emit="#fff3d0", emit_strength=0.0)
        self.clock["face_mat"] = face_m
        hands_m = mat("clockhands", "#151515", 0.4)
        self.clock["hands"] = []
        for side, (fx, fy, rz) in {"W": (-7.05, 0, D(-90)), "S": (0, -7.05, 0)}.items():
            F = empty(f"tw_face{side}", (fx, fy, 60), P, (0, 0, rz))  # local -Y points out
            cyl(f"tw_rim{side}", 5.3, 0.5, (0, 0, 0), mat("tower_rim", "#2b2b2b", 0.5, metal=0.5), F, rot=(D(90), 0, 0), verts=48)
            cyl(f"tw_dial{side}", 4.8, 0.6, (0, -0.06, 0), face_m, F, rot=(D(90), 0, 0), verts=48)
            for i in range(12):
                a = i * math.pi / 6
                L = 0.9 if i % 3 == 0 else 0.5
                box(f"tw_tick{side}{i}", (0.22, 0.1, L), (4.1 * math.sin(a), -0.4, 4.1 * math.cos(a)), hands_m, F, rot=(0, a, 0))
            hh = empty(f"tw_hourP{side}", (0, -0.5, 0), F)
            box(f"tw_hour{side}", (0.4, 0.12, 2.6), (0, 0, 1.1), hands_m, hh)
            mh = empty(f"tw_minP{side}", (0, -0.62, 0), F)
            box(f"tw_min{side}", (0.26, 0.12, 4.0), (0, 0, 1.7), hands_m, mh)
            cyl(f"tw_hub{side}", 0.35, 0.3, (0, -0.7, 0), hands_m, F, rot=(D(90), 0, 0), verts=12)
            self.clock["hands"].append((hh, mh))
        # town hall wings beside the tower
        for s in (-1, 1):
            box(f"hall{s}", (26, 18, 14), (s * 20, 4, 7), stone, P, bevel=0.2)
            prism_roof(f"hallroof{s}", 26, 18, 6, 0.8, (s * 20, 4, 14), mat("tower_roof", "#2f5d5a", 0.5, metal=0.3), P)
            for k in range(4):
                box(f"hallwin{s}{k}", (2.4, 0.3, 4.0), (s * 20 - 9 + k * 6, -5.1, 7), mat("hallglass", "#2a3a4a", 0.1, spec=0.9), P)
        return P

    def set_clock(self, hours, minutes):
        for hh, mh in self.clock["hands"]:
            mh.rotation_euler = (0, D(minutes * 6), 0)
            hh.rotation_euler = (0, D((hours % 12) * 30 + minutes * 0.5), 0)

    def _sign(self):
        P = empty("welcome_sign", (-88, -15.5, 0), rot=(0, 0, D(180)))  # faces +Y (the road)
        wood = mat("signwood", "#6b4a2e", 0.8)
        board = mat("signboard", "#2f6b4f", 0.6)
        cream = mat("signtext", "#f6efd9", 0.5)
        gold = mat("signgold", "#e3b341", 0.35, metal=0.5)
        for px in (-7.5, 7.5):
            box(f"sign_post{px}", (0.8, 0.8, 9), (px, 0, 4.5), wood, P, bevel=0.1)
        box("sign_board", (17, 0.6, 7.6), (0, 0, 5.8), board, P, bevel=0.2)
        box("sign_border", (17.6, 0.4, 8.2), (0, 0.15, 5.8), wood, P, bevel=0.1)
        box("sign_cap", (18.4, 1.2, 0.6), (0, 0, 9.9), wood, P, bevel=0.1)
        tf = -0.35  # in front of board (local -Y), sign rotated so -Y faces road
        text("sign_t1", "WELCOME TO", 0.9, (0, tf, 8.5), cream, P)
        text("sign_t2", "WRENFIELD", 2.3, (0, tf, 6.8), gold, P, font=FONT_BLACK, extrude=0.08)
        text("sign_t3", "EST. 1891  ·  POP. 1,204", 0.62, (0, tf, 5.1), cream, P)
        text("sign_t4", "Nothing Ever Changes Here", 0.85, (0, tf, 3.6), cream, P, font=FONT_SERIF)
        fl = [mat("flower_r", "#e8475a", 0.6), mat("flower_y", "#f7d23c", 0.6), mat("flower_w", "#f5f5f5", 0.6)]
        box("sign_bed", (19, 3.2, 0.7), (0, -0.4, 0.35), mat("soil", "#4a3326", 0.95), P, bevel=0.15)
        import random
        r = random.Random(3)
        for i in range(36):
            sphere(f"flower{i}", 0.32, (r.uniform(-9, 9), r.uniform(-1.6, 0.8), 0.9), fl[i % 3], P, sub=1, smooth=False)
        return P

    def _truck(self):
        P = empty("mailtruck", (84, -4.5, 0), rot=(0, 0, D(90)))  # faces +X... local -Y forward
        white = mat("truck_white", "#f2f2ee", 0.35, coat=0.6)
        blue = mat("truck_blue", "#1f4fa0", 0.4)
        red = mat("truck_red", "#c8102e", 0.4)
        box("truck_body", (5.6, 8.0, 6.0), (0, 2.0, 3.8), white, P, bevel=0.3)
        box("truck_cab", (5.6, 3.6, 4.6), (0, -3.6, 3.1), white, P, bevel=0.35)
        box("truck_windshield", (4.8, 0.3, 1.8), (0, -5.38, 4.3), mat("truck_glass", "#1d2b38", 0.05, spec=1.0), P)
        for s in (1, -1):
            box(f"truck_stripeB{s}", (0.1, 8.0, 0.5), (s * 2.82, 2.0, 3.6), blue, P)
            box(f"truck_stripeR{s}", (0.1, 8.0, 0.3), (s * 2.82, 2.0, 3.1), red, P)
            box(f"truck_side{s}", (0.1, 2.2, 1.6), (s * 2.82, -3.6, 4.3), mat("truck_glass", "#1d2b38", 0.05, spec=1.0), P)
            for wy in (-3.4, 4.0):
                cyl(f"truck_wheel{s}{wy}", 1.1, 0.8, (s * 2.6, wy, 1.1), mat("tire", "#1a1a1a", 0.8), P, rot=(0, D(90), 0))
                cyl(f"truck_hub{s}{wy}", 0.5, 0.85, (s * 2.6, wy, 1.1), mat("hub", "#b0b0b0", 0.3, metal=0.8), P, rot=(0, D(90), 0))
        text("truck_logo", "WRENFIELD POST", 0.55, (2.9, 2.0, 5.2), blue, P, rot=(D(90), 0, D(90)))
        text("truck_logo2", "WRENFIELD POST", 0.55, (-2.9, 2.0, 5.2), blue, P, rot=(D(90), 0, D(-90)))
        box("truck_bumper", (5.8, 0.5, 0.6), (0, -5.5, 1.2), mat("bumper", "#555555", 0.5, metal=0.5), P)
        for s in (1, -1):
            box(f"truck_head{s}", (0.9, 0.1, 0.6), (s * 2.0, -5.42, 2.2), mat("headlamp", "#fffbe8", 0.2, emit="#fffbe8", emit_strength=0.5), P)
        return P

    def _build(self):
        # ground & street
        box("ground", (900, 900, 1), (0, 0, -0.5), mat("grass_far", "#5a9e45", 0.95))
        box("road", (400, 16, 0.2), (0, 0, 0.05), mat("asphalt", "#3b3d42", 0.85))
        for k in range(-40, 40):
            box(f"dash{k}", (3.0, 0.35, 0.05), (k * 6 + 1.5, 0, 0.17), mat("roadline", "#e8c547", 0.6))
        for s in (1, -1):
            box(f"curb{s}", (400, 0.6, 0.55), (0, s * 8.3, 0.27), mat("curb", "#b7b3ab", 0.8))
            box(f"walk{s}", (400, 3.6, 0.4), (0, s * 10.4, 0.2), mat("sidewalk", "#cfcac0", 0.85))
            for k in range(-50, 50):
                box(f"seam{s}_{k}", (0.08, 3.62, 0.41), (k * 4, s * 10.4, 0.2), mat("seam", "#a9a59d", 0.9))
            box(f"verge{s}", (400, 50, 0.25), (0, s * 37.2, 0.12), mat("lawn_far", "#63a84d", 0.95))
        for h in HOUSES_NORTH:
            self._house(*h, side=1)
        for h in HOUSES_SOUTH:
            self._house(*h, side=-1)
        self._house_half()
        for x in LAMP_X:
            self._lamp(x, 8.9)
        # trees and fences
        tx = [(-75, 20), (-54, 19), (-32, 19.5), (27, 19), (48, 19.5), (70, 20), (-70, -20), (-40, -19), (-6, -20), (30, -19), (62, -20)]
        for i, (x, y) in enumerate(tx):
            self._tree(f"tree{i}", x, y, 0.85 + 0.1 * (i % 3), ["#4d9a3f", "#5aa845", "#3f8a3a"][i % 3])
        fence = mat("fence", "#f4f1ea", 0.6)
        for x0, x1 in ((-73, -71), (-53, -51), (-31, -29), (8, 10), (27, 29), (48, 50)):
            pass
        # far backdrop: tree line + hills
        import random
        r = random.Random(11)
        for i in range(60):
            a = r.uniform(0, 2 * math.pi)
            rad = r.uniform(170, 230)
            self._tree(f"far{i}", rad * math.cos(a), rad * math.sin(a), r.uniform(1.6, 2.6), ["#3d7f37", "#4a8f3f", "#356f32"][i % 3])
        for i in range(10):
            a = i / 10 * 2 * math.pi
            sphere(f"hill{i}", 90, (330 * math.cos(a), 330 * math.sin(a), -40), mat("hill", "#4f8a48", 0.95),
                   scale=(1.6, 1.0, 0.6), sub=2, smooth=True)
        self._clock_tower()
        self._sign()
        self._truck()

    # ---------------- lighting states
    def set_lamps(self, on_mask):
        for (bm, ld, x), on in zip(self.lamps, on_mask):
            set_emission(bm, 40.0 if on else 0.0)
            ld.energy = 16000 if on else 0


def setup_world(mode):
    sc = bpy.context.scene
    w = sc.world or bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs[0], out.inputs[0])
    for o in [o for o in bpy.data.objects if o.name.startswith("SUN_")]:
        bpy.data.objects.remove(o)
    if mode == "day":
        sky = nt.nodes.new("ShaderNodeTexSky")
        sky.sky_type = "MULTIPLE_SCATTERING"
        try:
            sky.sun_elevation = D(24)
            sky.sun_rotation = D(140)
            sky.altitude = 100
            sky.air_density = 1.2
            sky.aerosol_density = 1.6
        except Exception:
            pass
        nt.links.new(sky.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = 0.32
        sd = bpy.data.lights.new("SUN_key", "SUN")
        sd.energy = 4.2
        sd.color = (1.0, 0.9, 0.78)
        sd.angle = D(2.5)
        so = bpy.data.objects.new("SUN_key", sd)
        so.rotation_euler = (D(58), D(0), D(-38))
        link(so)
    else:
        bg.inputs[0].default_value = (0.03, 0.045, 0.1, 1)
        bg.inputs[1].default_value = 1.0
        sd = bpy.data.lights.new("SUN_moon", "SUN")
        sd.energy = 0.9
        sd.color = (0.6, 0.72, 1.0)
        sd.angle = D(1)
        so = bpy.data.objects.new("SUN_moon", sd)
        so.rotation_euler = (D(55), 0, D(130))
        link(so)
        # moon disk
        if "moon" not in bpy.data.objects:
            sphere("moon", 9, (-60, 380, 120), mat("moon", "#e9efff", 0.5, emit="#dfe8ff", emit_strength=3.0), sub=2)


def render_settings(width, height, samples=20):
    sc = bpy.context.scene
    r = sc.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y = width, height
    r.resolution_percentage = 100
    r.fps = 30
    r.use_persistent_data = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    c = sc.cycles
    c.device = "CPU"
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.04
    c.use_denoising = True
    try:
        c.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    c.max_bounces = 4
    c.diffuse_bounces = 2
    c.glossy_bounces = 1
    c.transmission_bounces = 1
    c.transparent_max_bounces = 2
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.use_light_tree = True
    c.blur_glossy = 1.0
    try:
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        sc.view_settings.exposure = -1.05
    except Exception:
        pass
