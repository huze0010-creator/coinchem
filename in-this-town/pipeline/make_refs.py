"""Reference sheets: character turnarounds, expression sheet, location stills, town plan.

python3 make_refs.py [chars|expr|env|map|all]
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
from PIL import Image, ImageDraw, ImageFont

FON = os.path.join(ROOT, "assets", "fonts")
OUT_C = os.path.join(ROOT, "02_characters")
OUT_E = os.path.join(ROOT, "03_environments")
TMP = os.path.join("/tmp", "itt_refs")
os.makedirs(TMP, exist_ok=True)
bebas = lambda n: ImageFont.truetype(os.path.join(FON, "BebasNeue-Regular.ttf"), n)
elite = lambda n: ImageFont.truetype(os.path.join(FON, "SpecialElite-Regular.ttf"), n)


def _scene():
    import bpy
    import itt_world as W
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy, W


def _cam(bpy, pos, tgt, lens, w, h):
    from mathutils import Vector
    cd = bpy.data.cameras.new("refcam")
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 24
    c = bpy.data.objects.new("refcam", cd)
    bpy.context.scene.collection.objects.link(c)
    bpy.context.scene.camera = c
    c.location = pos
    c.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    r = bpy.context.scene.render
    r.resolution_x, r.resolution_y = w, h
    return c


def studio(bpy, W):
    W.box("studio_floor", (200, 200, 1), (0, 0, -0.5), W.mat("studio", "#e9e6df", 0.9))
    W.box("studio_wall", (200, 1, 80), (0, 30, 30), W.mat("studio", "#e9e6df", 0.9))
    W.setup_world("day")
    W.render_settings(800, 1200, 24)


def chars():
    bpy, W = _scene()
    studio(bpy, W)
    rigs = {k: W.Rig(k) for k in ("mina", "theo", "pike")}
    views = [("FRONT", 0), ("3/4", 35), ("SIDE", 90), ("BACK", 180)]
    tiles = {}
    for k, r in rigs.items():
        for o in rigs:
            rigs[o].root.location = (0, 0, -100)
        for vname, ang in views:
            r.pose(0, 0, math.radians(ang), expr=W.EXPRESSIONS["smile" if k != "pike" else "neutral"])
            if k == "pike":
                for ob in [r.extras["walkie_socket"]] + list(r.extras["walkie_socket"].children_recursive):
                    ob.hide_render = True
            c = _cam(bpy, (0, -15, 3.2), (0, 0, 2.75), 40, 600, 1000)
            p = os.path.join(TMP, f"{k}_{ang}.png")
            bpy.context.scene.render.filepath = p
            bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(c)
            tiles[(k, vname)] = p
    names = {"mina": ("MINA OKAFOR", "16 · yellow raincoat · curly puff + red band · satchel · red notebook"),
             "theo": ("THEO LINDQVIST", "16 · green hoodie + orange stripe · round glasses · orange backpack"),
             "pike": ("HARLAN PIKE", "64 · postal cap · moustache · mailbag · the only nose in town")}
    tw, th = 600, 1000
    sheet = Image.new("RGB", (tw * 4 + 80, (th + 170) * 3 + 220), (24, 26, 32))
    d = ImageDraw.Draw(sheet)
    d.text((40, 40), "IN THIS TOWN — CHARACTER REFERENCE (LOCKED)", font=bebas(110), fill=(236, 232, 220))
    for row, k in enumerate(("mina", "theo", "pike")):
        y = 220 + row * (th + 170)
        d.text((40, y), names[k][0], font=bebas(80), fill=(255, 216, 74) if k == "mina" else ((139, 227, 139) if k == "theo" else (156, 199, 255)))
        d.text((40, y + 85), names[k][1], font=elite(34), fill=(200, 200, 200))
        for col, (vn, _) in enumerate(views):
            im = Image.open(tiles[(k, vn)])
            sheet.paste(im, (40 + col * tw, y + 150))
            d.text((50 + col * tw, y + 160), vn, font=elite(32), fill=(40, 40, 40))
    sheet.save(os.path.join(OUT_C, "character_sheet.png"))
    print("character_sheet.png")


def expr():
    bpy, W = _scene()
    studio(bpy, W)
    rigs = {k: W.Rig(k) for k in ("mina", "theo", "pike")}
    sets = {"mina": ["neutral", "focused", "suspicious", "worried", "scared"],
            "theo": ["smirk", "annoyed", "worried", "scared", "smile"],
            "pike": ["neutral", "suspicious", "smirk", "wide", "neutral"]}
    tiles = []
    for k, names in sets.items():
        for o in rigs:
            rigs[o].root.location = (0, 0, -100)
        for e in names:
            talk = 0.6 if (k == "pike" and e == "neutral" and names.index(e) == 4 and False) else 0.0
            rigs[k].pose(0, 0, math.radians(12), expr=W.EXPRESSIONS[e], talk=talk)
            c = _cam(bpy, (0.8, -7.5, 4.9), (0, 0, 4.7), 70, 500, 500)
            p = os.path.join(TMP, f"x_{k}_{e}.png")
            bpy.context.scene.render.filepath = p
            bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(c)
            tiles.append((k, e, p))
    sheet = Image.new("RGB", (500 * 5 + 40, 560 * 3 + 160), (24, 26, 32))
    d = ImageDraw.Draw(sheet)
    d.text((20, 20), "EXPRESSION GUIDE", font=bebas(100), fill=(236, 232, 220))
    for i, (k, e, p) in enumerate(tiles):
        x, y = 20 + (i % 5) * 500, 140 + (i // 5) * 560
        sheet.paste(Image.open(p), (x, y))
        d.text((x + 10, y + 505), f"{k.upper()} · {e}", font=elite(32), fill=(220, 220, 220))
    sheet.save(os.path.join(OUT_C, "expression_sheet.png"))
    print("expression_sheet.png")


def env():
    bpy, W = _scene()
    town = W.Town()
    shots = {
        "env_larkspur_lane_day": ("day", (-30, -22, 9), (5, 22, 6), 22),
        "env_no7half_day": ("day", (-2.5, 4, 2.5), (-2, 26, 12), 22),
        "env_larkspur_lane_night": ("night", (-31, -7, 4.2), (1, 23, 9.5), 20),
        "env_clocktower_day": ("day", (60, 40, 6), (100, 80, 45), 24),
        "env_welcome_sign": ("day", (-88, 9, 4.6), (-88, -15.5, 6.3), 30),
        "env_mail_truck": ("day", (70, -18, 6), (84, -4.5, 3.5), 30),
    }
    for name, (mode, pos, tgt, lens) in shots.items():
        W.setup_world(mode)
        W.render_settings(720, 1280, 20)
        town.set_clock(3, 3)
        town.set_lamps([1] * 8 if mode == "night" else [0] * 8)
        W.set_emission(town.half_parts["glass"], 2.2 if mode == "night" else 0.0)
        W.set_emission(town.clock["face_mat"], 1.4 if mode == "night" else 0.0)
        c = _cam(bpy, pos, tgt, lens, 720, 1280)
        bpy.context.scene.render.filepath = os.path.join(OUT_E, name + ".png")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(c)
        print(name)


def town_map():
    from itt_world import HOUSES_NORTH, HOUSES_SOUTH, HALF, LAMP_X, FRONT_Y
    S = 9  # px per unit
    Wd, Hd = 260 * S, 160 * S
    ox, oy = 110 * S, 108 * S
    im = Image.new("RGB", (Wd, Hd), (95, 160, 75))
    d = ImageDraw.Draw(im)
    _rect, _ell = d.rectangle, d.ellipse
    srt = lambda b: [min(b[0], b[2]), min(b[1], b[3]), max(b[0], b[2]), max(b[1], b[3])]
    d.rectangle = lambda b, **k: _rect(srt(b), **k)
    d.ellipse = lambda b, **k: _ell(srt(b), **k)
    P = lambda x, y: (ox + x * S, oy - y * S)
    d.rectangle([*P(-110, 8), *P(150, -8)], fill=(60, 62, 68))
    for k in range(-18, 25):
        d.rectangle([*P(k * 6, 0.25), *P(k * 6 + 3, -0.25)], fill=(232, 197, 71))
    for s in (1, -1):
        d.rectangle([*P(-110, s * 12.2), *P(150, s * 8.6)], fill=(207, 202, 192))
    def house(num, x, w, col, side, d14=14):
        y0 = side * FRONT_Y
        y1 = side * (FRONT_Y + d14)
        d.rectangle([*P(x - w / 2, max(y0, y1)), *P(x + w / 2, min(y0, y1))], fill=col, outline=(30, 30, 30), width=3)
        d.text(P(x, (y0 + y1) / 2), num, font=bebas(70), fill=(30, 30, 30), anchor="mm")
    for (num, x, w, h, wall, roof, trim, door) in HOUSES_NORTH:
        house(num, x, w, wall, 1)
    for (num, x, w, h, wall, roof, trim, door) in HOUSES_SOUTH:
        house(num, x, w, wall, -1)
    house("7½", HALF["x"], HALF["width"], "#506a7a", 1, 13)
    d.text(P(HALF["x"], 44), "THE HOUSE THAT WASN'T THERE", font=elite(30), fill=(20, 40, 60), anchor="mm")
    for x in LAMP_X:
        d.ellipse([*P(x - 0.8, 9.7), *P(x + 0.8, 8.1)], fill=(255, 220, 120), outline=(0, 0, 0))
    d.text(P(-100, -1), "LARKSPUR LANE", font=bebas(80), fill=(235, 235, 235), anchor="lm")
    d.rectangle([*P(96, 88), *P(112, 72)], fill=(165, 80, 60), outline=(0, 0, 0), width=3)
    d.text(P(104, 95), "CLOCK TOWER (3:03)", font=elite(30), fill=(20, 20, 20), anchor="mm")
    d.rectangle([*P(-96.5, -15), *P(-79.5, -16)], fill=(47, 107, 79))
    d.text(P(-88, -20), "WELCOME SIGN", font=elite(28), fill=(20, 20, 20), anchor="mm")
    d.rectangle([*P(78.5, -1.7), *P(89.5, -7.3)], fill=(240, 240, 235), outline=(31, 79, 160), width=4)
    d.text(P(84, -11), "MAIL TRUCK", font=elite(28), fill=(20, 20, 20), anchor="mm")
    # route of the kids, Pike
    d.line([*P(-26, 11.4), *P(-6, 11.4)], fill=(246, 198, 36), width=6)
    d.line([*P(14.5, 10.6), *P(2.6, 10.6)], fill=(143, 179, 217), width=6)
    d.text((40, 30), "WRENFIELD — LARKSPUR LANE · PLAN (EP01 blocking)", font=bebas(90), fill=(255, 255, 255))
    d.text((40, 130), "yellow = Mina & Theo's walk · blue = Mr. Pike's route · dots = street lamps", font=elite(34), fill=(255, 255, 255))
    im.save(os.path.join(OUT_E, "town_map.png"))
    print("town_map.png")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("map", "all"):
        town_map()
    if what in ("chars", "all"):
        chars()
    if what in ("expr", "all"):
        expr()
    if what in ("env", "all"):
        env()
