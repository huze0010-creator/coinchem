"""Phase F — render IN THIS TOWN EP01 shots with Blender (bpy, Cycles CPU).

python3 render_ep01.py --set day --shots S05,S06 --res 540x960 --samples 8 --out <dir> [--step 1] [--blend out.blend]
Frames are written to <out>/<shot>/f_0000.png and skipped if they already exist (resumable).
"""
import argparse, json, math, os, sys, time
import bpy
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import itt_world as W
import ep01_blocking as B

ap = argparse.ArgumentParser()
ap.add_argument("--set", default="day")
ap.add_argument("--shots", default="")
ap.add_argument("--res", default="540x960")
ap.add_argument("--samples", type=int, default=8)
ap.add_argument("--out", required=True)
ap.add_argument("--step", type=int, default=1)
ap.add_argument("--only", default="", help="comma list of frame indices to render (debug)")
ap.add_argument("--blend", default="")
args = ap.parse_args()

EP = B.EP
LIPS = json.load(open(os.path.join(EP, "lipsync.json")))
TEX = os.path.join(HERE, "..", "assets", "textures")

bpy.ops.wm.read_factory_settings(use_empty=True)
rw, rh = map(int, args.res.split("x"))
town = W.Town()
W.setup_world(args.set)
W.render_settings(rw, rh, args.samples)
rigs = {k: W.Rig(k) for k in ("mina", "theo", "pike")}
actors = B.build_actors()
CAMS = B.cameras()

# props
def card(name, w, h, img):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=(w, h, 1), verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.uv_layers.new(name="UV")
    for li, loop in enumerate(me.loops):
        co = me.vertices[loop.vertex_index].co
        me.uv_layers[0].data[li].uv = (co.x / w + 0.5, co.y / h + 0.5)
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(W.image_mat(name + "_mat", os.path.join(TEX, img), 0.75))
    W.link(ob)
    return ob

envelope = card("prop_envelope", 1.6, 1.0, "envelope_mina.png")
note = card("prop_note", 1.0, 1.3, "note_stop_counting.png")

cam_data = bpy.data.cameras.new("CAM")
cam = bpy.data.objects.new("CAM", cam_data)
W.link(cam)
bpy.context.scene.camera = cam
cam_data.sensor_fit = "VERTICAL"
cam_data.sensor_height = 24.0
cam_data.clip_start = 0.1
cam_data.clip_end = 2000

# frame for objects held in front of the chest, facing the reader (see notes in ep01_blocking)
def held_matrix(torso_mw, kind):
    if kind == "env":
        n = Vector((0, 0.82, 0.57))
        u = Vector((0, -0.57, 0.82))
        off = Vector((0, -2.35, 1.25))
    else:  # note, held higher and more upright
        n = Vector((0, 0.94, 0.34))
        u = Vector((0, -0.34, 0.94))
        off = Vector((0, -2.3, 1.75))
    r = u.cross(n)
    rot = Matrix((r, u, n)).transposed().to_4x4()
    loc = Matrix.Translation(off)
    return torso_mw @ loc @ rot


def apply(t, frame):
    st = {}
    ws = B.world_state(t)
    night = ws["set"] == "night"
    for k, a in actors.items():
        s = a.state(t, LIPS, frame)
        st[k] = s
        r = rigs[k]
        r.pose(s["x"], s["y"], s["heading"], walk_phase=s["walk_phase"], walk_amt=s["walk_amt"], lean=s["lean"],
               head_yaw=s["head_yaw"], head_pitch=s["head_pitch"], head_roll=s["head_roll"], armL=s["armL"], armR=s["armR"],
               arm_swing=s["arm_swing"], expr=s["expr"], talk=s["talk"], blink=s["blink"], breath=s["breath"])
        r.root.location.z = s["z"]
        vis = s["visible"] and not night
        if r.root.get("_vis", None) != vis:
            for ob in r.root.children_recursive:
                if ob.type in ("MESH", "FONT"):
                    ob.hide_render = not vis
            r.root["_vis"] = vis
    # world
    town.set_clock(*ws["clock"])
    town.set_lamps(ws["lamps"])
    W.set_emission(town.clock["face_mat"], ws["clockface_glow"])
    town.house_half.location.z = ws["half_z"]
    W.set_emission(town.half_parts["glass"], ws["half_glow"])
    W.set_emission(town.half_parts["porch_mat"], 25.0 * ws["porch"])
    town.half_parts["porch_light"].energy = 900 * ws["porch"]
    town.half_parts["hinge"].rotation_euler.z = math.radians(ws["door"])
    lid = [o for o in town.half_parts["mailbox"].children if o.name.endswith("_lidP")][0]
    lid.rotation_euler.x = math.radians(ws["lid"])
    # pike's walkie
    ps = B.prop_state(t)
    wsock = rigs["pike"].extras["walkie_socket"]
    for ob in [wsock] + list(wsock.children_recursive):
        ob.hide_render = not ps["walkie"]
    bpy.context.view_layer.update()
    st["_props"] = {}
    for name, ob in (("envelope", envelope), ("note", note)):
        spec = ps.get(name)
        if not spec:
            ob.hide_render = True
            ob.location = (0, 0, -100)
            continue
        ob.hide_render = False
        mode, who, which = spec
        r = rigs[who]
        if mode == "hand":
            sock = r.handR if which == "R" else r.handL
            ob.matrix_world = sock.matrix_world @ Matrix.Translation((0, -0.2, -0.3)) @ \
                Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(math.radians(90), 4, "Z")
        else:
            m = held_matrix(r.torso.matrix_world, which)
            if name == "note" and t > B.T("S21", 0.0):  # trembling hands
                m = Matrix.Translation((0.012 * math.sin(t * 31), 0, 0.01 * math.sin(t * 27))) @ m
            ob.matrix_world = m
        st["_props"][name] = tuple(ob.matrix_world.translation)
    return st


def point_cam(sid, t, st):
    c = CAMS[sid]
    ev = lambda ch: ch(st, t) if not isinstance(ch, B.Ch) else ch(t)
    pos = Vector(ev(c["pos"]))
    tgt = Vector(ev(c["tgt"]))
    if c["shake"]:
        a = c["shake"]
        pos += Vector((math.sin(t * 1.3) + 0.5 * math.sin(t * 3.7), math.sin(t * 1.1 + 2), math.sin(t * 1.7 + 1) + 0.4 * math.sin(t * 4.3))) * a * 4
        tgt += Vector((math.sin(t * 0.9 + 4), 0, math.sin(t * 1.2 + 3))) * a * 3
    cam.location = pos
    q = (tgt - pos).to_track_quat("-Z", "Y")
    cam.rotation_euler = q.to_euler()
    cam_data.lens = c["lens"](t)
    if c["fstop"]:
        cam_data.dof.use_dof = True
        cam_data.dof.aperture_fstop = c["fstop"]
        f = c["focus"]
        if isinstance(f, str):
            fp = Vector(st["_props"][f]) if f in st["_props"] else Vector(B.head(st[f]))
        else:
            fp = Vector(f)
        cam_data.dof.focus_distance = (fp - pos).length
    else:
        cam_data.dof.use_dof = False


shots = [s for s in B.TL["shots"] if s["set"] == args.set and (not args.shots or s["id"] in args.shots.split(","))]
only = set(int(x) for x in args.only.split(",")) if args.only else None
t_all = time.time()
nr = 0
for s in shots:
    od = os.path.join(args.out, s["id"])
    os.makedirs(od, exist_ok=True)
    for i in range(0, s["frames"], args.step):
        if only is not None and i not in only:
            continue
        fp = os.path.join(od, f"f_{i:04d}.png")
        if os.path.exists(fp):
            continue
        f = s["frame_start"] + i
        t = f / B.FPS
        st = apply(t, f)
        point_cam(s["id"], t, st)
        bpy.context.scene.render.filepath = fp
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        nr += 1
        print(f"[{s['id']}] {i + 1}/{s['frames']} {time.time() - t0:.1f}s", flush=True)
print(f"DONE {nr} frames in {time.time() - t_all:.0f}s", flush=True)

if args.blend:
    # keep a representative posed state in the saved project file
    s0 = shots[0]
    t = (s0["frame_start"] + s0["frames"] // 2) / B.FPS
    st = apply(t, s0["frame_start"] + s0["frames"] // 2)
    point_cam(s0["id"], t, st)
    bpy.ops.wm.save_as_mainfile(filepath=args.blend, compress=True)
    print("saved", args.blend)
