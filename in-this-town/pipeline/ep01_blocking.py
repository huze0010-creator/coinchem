"""IN THIS TOWN EP01 — blocking (Phase E/F).

One continuous performance for the whole episode, evaluated at any time t.
Shots are camera windows onto it, so continuity between cuts is automatic.
Pure python (no bpy) so audio (footsteps) and docs can import it too.
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.join(HERE, "..", "04_episodes", "ep01")
TL = json.load(open(os.path.join(EP, "timeline.json")))
SH = {s["id"]: s for s in TL["shots"]}
FPS = 30
D = math.radians


def T(shot, off=0.0):
    return SH[shot]["start"] + off


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def walk_ease(u, dur, ramp=0.35):
    """Trapezoidal velocity: accelerate over `ramp` s, cruise, decelerate."""
    u = min(1.0, max(0.0, u))
    r = min(0.45, ramp / max(dur, 1e-6))
    vmax = 1.0 / (1.0 - r)
    if u < r:
        return 0.5 * vmax * u * u / r
    if u > 1 - r:
        v = 1 - u
        return 1 - 0.5 * vmax * v * v / r
    return 0.5 * vmax * r + vmax * (u - r)


def lerp(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(x + (y - x) * k for x, y in zip(a, b))
    return a + (b - a) * k


class Ch:
    """Channel: initial value + ordered moves (t0, dur, value, ease)."""

    def __init__(self, init, *moves):
        self.init = init
        self.moves = sorted([m if len(m) == 4 else (m[0], m[1], m[2], "s") for m in moves], key=lambda m: m[0])

    def add(self, t0, dur, value, ease="s"):
        self.moves.append((t0, dur, value, ease))
        self.moves.sort(key=lambda m: m[0])
        return self

    def __call__(self, t):
        cur = self.init
        for t0, dur, val, ease in self.moves:
            if t >= t0 + dur:
                cur = val
            elif t > t0:
                u = (t - t0) / dur
                k = walk_ease(u, dur) if ease == "w" else (u if ease == "l" else smooth(u))
                return lerp(cur, val, k)
            else:
                break
        return cur


EXPR = {}  # filled from itt_world.EXPRESSIONS by renderer (pure data copy here)
EXPR_DATA = {
    "neutral": (0.00, 0.00, 1.00, 0.20, 0.00, 6), "smile": (0.02, 0.00, 1.00, 0.24, 0.00, 22),
    "wide": (0.04, 0.00, 0.95, 0.44, 0.35, 32), "worried": (0.03, 0.22, 1.05, 0.18, 0.05, -10),
    "scared": (0.07, 0.28, 1.25, 0.20, 0.40, -14), "focused": (-0.03, -0.18, 0.92, 0.18, 0.00, 0),
    "annoyed": (-0.02, -0.25, 0.85, 0.20, 0.00, -8), "suspicious": (-0.04, -0.15, 0.80, 0.16, 0.00, -4),
    "smirk": (0.02, 0.05, 0.95, 0.22, 0.00, 16),
}


def X(name):
    return EXPR_DATA[name]


def ground(x, y):
    a = abs(y)
    if a < 8.0:
        return 0.15
    if a < 8.6:
        return 0.55
    if a <= 12.2:
        return 0.4
    return 0.3


class Actor:
    def __init__(self, key, pos, heading, expr="neutral"):
        self.key = key
        self.pos = Ch(pos)
        self.hd = Ch(heading)            # degrees
        self.yaw = Ch(0.0)               # head, degrees (+ = look to own left)
        self.pitch = Ch(0.0)             # head, degrees (+ = look down)
        self.roll = Ch(0.0)
        self.armL = Ch((0.0, 0.0, 0.0))  # degrees (x: - = forward/up, y: side, z: twist/aim)
        self.armR = Ch((0.0, 0.0, 0.0))
        self.swing = Ch(1.0)
        self.lean = Ch(0.0)
        self.expr = Ch(X(expr))
        self.visible = Ch(1.0)
        self.run = Ch(0.0)               # 0 walk .. 1 run (bigger stride/swing)
        self._dist = None

    def say_expr(self, t, name, dur=0.25):
        self.expr.add(t, dur, X(name))

    def build_dist(self, t1):
        dt = 1 / 120
        self._dist = [0.0]
        px, py = self.pos(0)
        t = dt
        while t < t1 + 1:
            x, y = self.pos(t)
            self._dist.append(self._dist[-1] + math.hypot(x - px, y - py))
            px, py = x, y
            t += dt

    def state(self, t, lips=None, frame=0):
        if self._dist is None:
            self.build_dist(TL["duration"])
        i = min(len(self._dist) - 1, int(t * 120))
        x, y = self.pos(t)
        x2, y2 = self.pos(t + 0.05)
        x1, y1 = self.pos(t - 0.05)
        speed = math.hypot(x2 - x1, y2 - y1) / 0.1
        run = self.run(t)
        stride = 1.55 + 0.9 * run
        phase = self._dist[i] / stride * math.pi
        amt = min(1.0, speed / 3.0) * (1 + 0.35 * run)
        talk = 0.0
        if lips and self.key in lips:
            arr = lips[self.key]
            talk = arr[frame] if 0 <= frame < len(arr) else 0.0
        # blink: deterministic, every ~3.1-4.6 s
        seed = sum(map(ord, self.key))
        bt = (t + seed * 0.37) % (3.1 + (seed % 7) * 0.22)
        blink = 1.0 if bt < 0.07 else (0.5 if bt < 0.12 else 0.0)
        breath = math.sin(t * 1.7 + seed)
        idle_y = 2.2 * math.sin(t * 0.63 + seed) + 1.1 * math.sin(t * 1.31 + seed * 2)
        idle_p = 1.2 * math.sin(t * 0.81 + seed * 3)
        nod = 5.0 * talk * math.sin(t * 9.0 + seed)
        a = lambda v: tuple(D(c) for c in v)
        return dict(
            x=x, y=y, z=ground(x, y), heading=D(self.hd(t)), walk_phase=phase, walk_amt=amt,
            lean=D(self.lean(t) + 6 * run * min(1, speed / 4)), head_yaw=D(self.yaw(t) + idle_y * (1 - min(1, amt))),
            head_pitch=D(self.pitch(t) + idle_p - nod * 0.5), head_roll=D(self.roll(t)),
            armL=a(self.armL(t)), armR=a(self.armR(t)), arm_swing=self.swing(t) * (1 + 0.6 * run),
            expr=self.expr(t), talk=talk, blink=blink, breath=breath, visible=self.visible(t) > 0.5)


# ---------------------------------------------------------------- the cast's performance
def build_actors():
    mina = Actor("mina", (-26.0, 11.4), 90.0, "neutral")
    theo = Actor("theo", (-23.8, 9.0), 90.0, "smile")
    pike = Actor("pike", (140.0, 10.6), -90.0, "neutral")

    # S04-S05: walking to school; Mina stops dead.
    mina.pos.add(T("S04", 2.3), T("S05", 3.15) - T("S04", 2.3), (-6.0, 11.4), "w")
    theo.pos.add(T("S04", 2.3), T("S05", 3.75) - T("S04", 2.3), (-1.0, 9.0), "w")
    theo.yaw.add(T("S05", 0.2), 0.4, 30).add(T("S05", 2.6), 0.4, 15)   # chatting toward Mina
    theo.say_expr(T("S05", 0.2), "smirk")
    mina.say_expr(T("S05", 0.4), "smile")
    mina.yaw.add(T("S05", 0.4), 0.5, -15)
    mina.yaw.add(T("S05", 2.7), 0.35, 55)                               # she sees it
    mina.say_expr(T("S05", 2.7), "focused", 0.3)
    # S06: Theo turns back, shrugs
    theo.hd.add(T("S05", 3.75), 0.45, -90)
    theo.yaw.add(T("S05", 3.75), 0.4, 0)
    theo.armL.add(T("S06", 0.2), 0.25, (-25, -30, 0)).add(T("S06", 1.2), 0.35, (0, 0, 0))
    theo.armR.add(T("S06", 0.2), 0.25, (-25, 30, 0)).add(T("S06", 1.2), 0.35, (0, 0, 0))
    theo.roll.add(T("S06", 0.2), 0.3, 8).add(T("S06", 1.3), 0.3, 0)
    mina.hd.add(T("S06", 0.9), 0.5, 180)
    mina.yaw.add(T("S06", 0.9), 0.5, 0)
    # S07-S08: Theo walks back beside her, then counts
    theo.pos.add(T("S06", 1.6), 1.9, (-10.4, 10.6), "w")
    theo.hd.add(T("S06", 1.55), 0.3, -80).add(T("S07", 1.5), 0.4, 180)
    theo.say_expr(T("S07", 1.6), "annoyed")
    c0 = T("S08", 0.2)
    theo.armR.add(c0, 0.3, (-78, 0, 55)).add(c0 + 0.35, 0.9, (-80, 0, 18), "l") \
        .add(c0 + 1.35, 0.25, (-80, 0, -32)).add(c0 + 1.8, 0.35, (0, 0, 0))
    theo.yaw.add(c0, 0.3, 50).add(c0 + 0.35, 0.9, 18, "l").add(c0 + 1.35, 0.25, -30).add(c0 + 1.85, 0.35, -38)
    theo.say_expr(c0 + 1.8, "smirk")
    mina.say_expr(T("S08", 0.0), "focused")
    # S09: Mina points: seven ... this one ... eight
    p0 = T("S09", 0.15)
    mina.armR.add(p0, 0.25, (-84, 0, 38)).add(p0 + 0.75, 0.3, (-88, 0, -6)).add(p0 + 1.55, 0.3, (-84, 0, -34)) \
        .add(p0 + 2.3, 0.4, (0, 0, 0))
    mina.yaw.add(p0, 0.25, 34).add(p0 + 0.75, 0.3, -6).add(p0 + 1.55, 0.3, -30).add(p0 + 2.3, 0.4, 0)
    theo.yaw.add(T("S09", 0.2), 0.4, -30)
    theo.say_expr(T("S09", 0.8), "neutral")
    # S10: both look up at the house
    for a in (mina, theo):
        a.pitch.add(T("S10", 0.2), 0.8, -14)
    theo.yaw.add(T("S10", 0.2), 0.8, -8)
    # S11: Theo, unsure
    theo.pitch.add(T("S11", 0.3), 0.4, -4)
    theo.yaw.add(T("S11", 0.9), 0.35, -42)
    theo.say_expr(T("S11", 0.1), "worried")
    mina.pitch.add(T("S11", 0.3), 0.5, -6)
    # S12: Mina, quiet certainty; turns to Theo at the end
    mina.say_expr(T("S12", 0.0), "focused")
    mina.yaw.add(T("S12", 3.4), 0.45, 28)
    mina.pitch.add(T("S12", 3.4), 0.45, 0)
    # S13: Pike walks in, posts the letter without looking at the house
    pike.pos.add(T("S13", 0.0) - 0.05, 0.0, (14.5, 10.6), "l")
    pike.pos.add(T("S13", 0.0), 2.1, (2.6, 10.6), "w")
    pike.pitch.add(T("S13", 0.0) - 0.05, 0.0, 22)
    pike.hd.add(T("S13", 2.05), 0.3, 180)
    pike.armR.add(T("S13", 0.0) - 0.05, 0.0, (-20, 0, 0)).add(T("S13", 2.15), 0.3, (-72, 0, -6)) \
        .add(T("S13", 2.75), 0.3, (-15, 0, 0))
    pike.swing.add(T("S13", 1.8), 0.3, 0.25)
    pike.say_expr(T("S13", 0.0), "neutral")
    mina.yaw.add(T("S13", 2.55), 0.3, -58)
    mina.say_expr(T("S13", 2.6), "neutral")
    mina.armR.add(T("S13", 2.85), 0.2, (-35, 0, -10)).add(T("S13", 3.9), 0.4, (0, 0, 0))
    theo.yaw.add(T("S13", 2.6), 0.4, -62)
    # S14: answers without turning... then turns, smile far too wide
    pike.pitch.add(T("S14", 0.0), 0.5, 8)
    pike.yaw.add(T("S14", 2.0), 0.28, 78)
    pike.hd.add(T("S14", 2.0), 0.45, 200)
    pike.pitch.add(T("S14", 2.0), 0.28, -2)
    pike.say_expr(T("S14", 2.05), "wide", 0.2)
    pike.roll.add(T("S14", 2.1), 0.3, -6)
    # S15: he walks away; kids watch
    pike.say_expr(T("S15", 0.0), "neutral")
    pike.yaw.add(T("S15", -0.15), 0.35, 0)
    pike.roll.add(T("S15", -0.15), 0.3, 0)
    pike.pitch.add(T("S15", -0.15), 0.3, 8)
    pike.hd.add(T("S15", -0.2), 0.4, 90)
    pike.swing.add(T("S15", -0.2), 0.3, 1.0)
    pike.armR.add(T("S15", -0.2), 0.3, (0, 0, 0))
    pike.pos.add(T("S15", 0.1), 4.0, (24.0, 10.6), "w")
    mina.yaw.add(T("S15", 0.0), 2.2, -85)
    mina.say_expr(T("S15", 0.2), "suspicious")
    theo.say_expr(T("S15", 0.25), "annoyed")
    theo.yaw.add(T("S15", 0.2), 0.6, -70).add(T("S15", 1.6), 0.4, -40)
    # S16: Mina marches to the mailbox, Theo protests
    m0 = T("S16", 0.2)
    mina.yaw.add(m0 - 0.2, 0.3, 0)
    mina.say_expr(m0, "focused")
    mina.hd.add(m0 - 0.1, 0.3, 100)
    mina.pos.add(m0, 1.45, (0.6, 10.6), "w")
    mina.hd.add(m0 + 1.35, 0.35, 180)
    mina.armR.add(m0 + 1.75, 0.3, (-62, 0, 0)).add(m0 + 2.2, 0.25, (-78, 0, 0)).add(m0 + 2.6, 0.3, (-70, 0, -15))
    mina.pitch.add(m0 + 1.7, 0.3, 14)
    theo.hd.add(m0, 0.3, 100)
    theo.pos.add(m0 + 0.2, 1.6, (-4.7, 10.0), "w")
    theo.hd.add(m0 + 1.7, 0.35, 118)
    theo.armL.add(T("S16", 0.3), 0.25, (-55, 0, -20)).add(T("S16", 2.2), 0.4, (0, 0, 0))
    theo.armR.add(T("S16", 0.3), 0.25, (-55, 0, 20)).add(T("S16", 2.2), 0.4, (0, 0, 0))
    theo.say_expr(T("S16", 0.3), "worried")
    theo.yaw.add(T("S16", 0.1), 0.4, 0)
    # S17: holding the envelope (insert)
    h0 = T("S17", -0.15)
    hold = ((-64, 0, -18), (-64, 0, 18))
    mina.armL.add(h0, 0.35, hold[0])
    mina.armR.add(h0, 0.35, hold[1])
    mina.pitch.add(h0, 0.4, 24)
    mina.pos.add(T("S16", 3.0), 0.55, (-0.4, 9.3))
    # S18: Theo leans in
    theo.yaw.add(T("S18", 0.1), 0.4, -18)
    theo.pitch.add(T("S18", 0.1), 0.4, 12)
    theo.lean.add(T("S18", 0.1), 0.4, 6)
    theo.say_expr(T("S18", 0.1), "worried")
    # S19: porch light snaps on; heads snap up; door creaks open
    l0 = T("S19", 0.4)
    for a in (mina, theo):
        a.pitch.add(l0 + 0.08, 0.15, -10)
        a.say_expr(l0 + 0.1, "scared", 0.15)
    theo.yaw.add(l0 + 0.08, 0.2, 6)
    theo.lean.add(l0 + 0.1, 0.3, -4)
    theo.pos.add(l0 + 0.15, 0.4, (-5.3, 9.3))
    mina.yaw.add(l0 + 0.08, 0.2, 0)
    # S20: frozen; she tears it open anyway
    tear = T("S20", 0.9)
    mina.armL.add(tear - 0.1, 0.15, (-66, 0, -34)).add(tear + 0.25, 0.3, (-72, 0, -14))
    mina.armR.add(tear - 0.1, 0.15, (-66, 0, 34)).add(tear + 0.25, 0.3, (-72, 0, 14))
    mina.pitch.add(tear - 0.2, 0.3, 20)
    theo.armL.add(T("S20", 0.1), 0.3, (-40, 0, -12))
    theo.armR.add(T("S20", 0.1), 0.3, (-40, 0, 12))
    # S21: reading
    mina.pitch.add(T("S21", 0.0), 0.4, 16)
    # S22: horrified; looks up at the house
    mina.say_expr(T("S22", 0.0), "scared")
    mina.pitch.add(T("S22", 1.6), 0.4, -8)
    mina.armL.add(T("S22", 1.5), 0.5, (-35, 0, -10))
    mina.armR.add(T("S22", 1.5), 0.5, (-35, 0, 10))
    # S23: Theo grabs her arm; they run. Door slams.
    g0 = T("S23", 0.4)
    theo.armL.add(T("S23", 0.0), 0.3, (0, 0, 0))
    theo.armR.add(g0, 0.25, (-70, 0, -40))
    theo.say_expr(T("S23", 0.0), "scared")
    theo.yaw.add(T("S23", 0.0), 0.2, -20)
    theo.pitch.add(T("S23", 0.0), 0.2, 0)
    mina.armL.add(g0 + 0.25, 0.2, (-50, 0, 0))
    mina.armR.add(g0 + 0.1, 0.3, (0, 0, 0))
    for a, dest, dl in ((theo, (-34.0, 9.6), 0.0), (mina, (-30.5, 10.8), 0.12)):
        a.hd.add(g0 + 0.35 + dl, 0.35, -90 if a is mina else -90)
        a.yaw.add(g0 + 0.35 + dl, 0.3, 0)
        a.pitch.add(g0 + 0.35 + dl, 0.3, 0)
        a.run.add(g0 + 0.4, 0.2, 1.0)
        a.pos.add(g0 + 0.55 + dl, 3.4, dest, "w")
    theo.armR.add(g0 + 0.6, 0.3, (-35, 0, -10))
    mina.armL.add(g0 + 0.6, 0.3, (-30, 0, 0))
    mina.yaw.add(T("S23", 2.25), 0.2, 70)  # looks back as it slams
    # S24: Pike at the truck, walkie up
    pike.pos.add(T("S20", 0.0), 0.0, (80.6, 0.6), "l")
    pike.hd.add(T("S20", 0.0), 0.0, -78, "l")
    pike.swing.add(T("S20", 0.0), 0.0, 1.0, "l")
    pike.armR.add(T("S24", 0.0), 0.0, (-128, 0, 30), "l")
    pike.armL.add(T("S24", 0.0), 0.0, (-8, 0, 0), "l")
    pike.pitch.add(T("S24", 0.0), 0.0, 12, "l")
    pike.yaw.add(T("S24", 0.0), 0.0, 14, "l")
    pike.say_expr(T("S24", 0.0), "neutral", 0.0)
    pike.say_expr(T("S24", 2.2), "suspicious")
    pike.yaw.add(T("S24", 5.6), 0.5, 4)
    pike.pitch.add(T("S24", 5.6), 0.5, 2)
    pike.say_expr(T("S24", 5.8), "smirk", 0.4)
    return {"mina": mina, "theo": theo, "pike": pike}


# ---------------------------------------------------------------- world state
def world_state(t):
    s = {}
    night_end = T("S03")
    s["set"] = "night" if t < night_end else "day"
    # clock: 3:02 -> 3:03 at S01+1.5 with a damped wobble
    tc = t - T("S01", 1.5)
    if tc < 0:
        s["clock"] = (3, 2.0)
    elif tc < 0.6:
        s["clock"] = (3, 3.0 + 0.25 * math.exp(-tc * 9) * math.sin(tc * 40))
    else:
        s["clock"] = (3, 3.0)
    # streetlights die in pairs from the far end toward camera
    pops = [T("S02", o) for o in (0.5, 0.95, 1.4, 1.85)]
    lamps = []
    n_lamps = 8  # = len(itt_world.LAMP_X)
    for i in range(n_lamps):
        far_rank = n_lamps - 1 - i  # LAMP_X sorted west->east; east is far from S02 camera
        pt = pops[min(3, far_rank // 2)]
        flick = 1
        if pt - 0.12 < t < pt:
            flick = int((t * 60) % 2)
        lamps.append(1 if (t < pt and flick) else 0)
    s["lamps"] = lamps if s["set"] == "night" else [0] * n_lamps
    # 7½ rises out of the ground
    r0, r1 = T("S02", 2.1), T("S02", 4.7)
    if t < r0:
        z = -30.0
    elif t < r1:
        u = (t - r0) / (r1 - r0)
        z = -30.0 * (1 - u) ** 2.2 + 0.25 * math.sin(t * 45) * (1 - u)
    else:
        z = 0.0
    s["half_z"] = z if s["set"] == "night" else 0.0
    s["half_glow"] = (2.2 if t > r0 - 0.4 else 0.0) if s["set"] == "night" else 0.0
    # porch light & door
    on, off = T("S19", 0.4), T("S23", 2.4)
    flick = on < t < on + 0.15 and int(t * 50) % 2 == 0
    s["porch"] = 1.0 if (on <= t < off and not flick) else 0.0
    o0 = T("S19", 1.1)
    if t < o0:
        door = 0.0
    elif t < off - 0.08:
        u = min(1.0, (t - o0) / 1.6)
        door = 21.0 * smooth(u) + 0.8 * math.sin(t * 14) * (1 - u) * (u > 0)
    elif t < off:
        door = 21.0 * (1 - (t - (off - 0.08)) / 0.08)
    else:
        door = 0.0
    s["door"] = door
    # mailbox lid (7½)
    lid = 0.0
    if T("S13", 2.15) < t < T("S13", 2.7):
        lid = 95 * smooth((t - T("S13", 2.15)) / 0.15)
    elif T("S13", 2.7) <= t < T("S13", 2.75):
        lid = 95 * (1 - (t - T("S13", 2.7)) / 0.05)
    elif t >= T("S16", 2.25):
        lid = 100 * smooth((t - T("S16", 2.25)) / 0.25)
    s["lid"] = lid
    s["clockface_glow"] = 1.4 if s["set"] == "night" else 0.0
    return s


# ---------------------------------------------------------------- props
def prop_state(t):
    """Which prop is where. Returns dict prop -> (mode, owner, local_offset_name) or None."""
    p = {}
    if T("S13", -0.1) <= t < T("S13", 2.55):
        p["envelope"] = ("hand", "pike", "R")
    elif T("S16", 2.6) <= t < T("S16", 3.2):
        p["envelope"] = ("hand", "mina", "R")
    elif T("S16", 3.2) <= t < T("S20", 0.95):
        p["envelope"] = ("held", "mina", "env")
    if T("S20", 0.95) <= t < T("S23", 0.9):
        p["note"] = ("held", "mina", "note")
    elif T("S23", 0.9) <= t < T("S24", 0.0):
        p["note"] = ("hand", "mina", "R")
    p["walkie"] = T("S24", 0.0) <= t
    return p


# ---------------------------------------------------------------- cameras
def head(actor_state, up=0.0):
    s = actor_state
    return (s["x"], s["y"], s["z"] + 4.75 + up)


def cameras():
    """shot -> dict(pos=Ch|callable, tgt=Ch|callable, lens=Ch, fstop, focus, shake)."""
    C = {}

    def cam(sid, pos, tgt, lens, fstop=None, focus=None, shake=0.0, roll=0.0):
        C[sid] = dict(pos=pos, tgt=tgt, lens=lens, fstop=fstop, focus=focus, shake=shake, roll=roll)

    s = lambda sid, o: T(sid, o)
    # S01 night clock tower, low angle push
    cam("S01", Ch((66, 58, 3), (s("S01", 0), 3.2, (71, 62, 5), "l")), Ch((97, 80, 58.5)), Ch(30, (s("S01", 0), 3.2, 34, "l")))
    cam("S02", Ch((-31, -7, 4.2), (s("S02", 0), 5.2, (-28, -4.5, 4.6), "l")), Ch((1, 23, 9.5)), Ch(20))
    cam("S04", Ch((-88, 9, 4.2), (s("S04", 0), 3.4, (-88, 1.5, 5.2), "l")), Ch((-88, -15.5, 6.3)), Ch(30))
    # S05 side tracking with Mina
    cam("S05", lambda st, t: (st["mina"]["x"] + 2.4, -5.0, 4.6),
        lambda st, t: (st["mina"]["x"] + 2.0, 10.2, 3.9), Ch(30), fstop=5.0, focus="mina", shake=0.04)
    cam("S06", Ch((-3.6, -11.0, 4.9)), Ch((-3.6, 10.4, 4.0)), Ch(30), fstop=5.6, focus="theo", shake=0.03)
    cam("S07", Ch((-6.9, 17.8, 5.1), (s("S07", 0), 1.8, (-6.7, 16.6, 5.1), "l")), lambda st, t: head(st["mina"], -0.1),
        Ch(62), fstop=2.2, focus="mina", shake=0.02)
    cam("S08", Ch((-8.2, 2.2, 7.4)), Ch((-30, 26, 6.5), (s("S08", 0.2), 1.3, (-12, 26, 6.5), "l"), (s("S08", 1.5), 0.6, (12, 26, 6.5))),
        Ch(19), shake=0.03)
    cam("S09", Ch((-17.5, 19.0, 5.6)), lambda st, t: head(st["mina"], -0.9), Ch(38), fstop=4.0, focus="mina", shake=0.03)
    cam("S10", Ch((-4.6, 3.8, 1.5), (s("S10", 0), 3.0, (-3.7, 7.4, 2.0), "l")), Ch((-2.2, 26, 13.5), (s("S10", 0), 3.0, (-2.1, 26, 14.5), "l")),
        Ch(22, (s("S10", 0), 3.0, 25, "l")), roll=0.0)
    cam("S11", Ch((-12.2, 17.6, 5.4)), lambda st, t: head(st["theo"], -0.15), Ch(58), fstop=2.2, focus="theo", shake=0.02)
    cam("S12", Ch((-4.4, 18.2, 5.3), (s("S12", 0), 4.6, (-4.9, 16.4, 5.2), "l")), lambda st, t: head(st["mina"], -0.15),
        Ch(64), fstop=2.2, focus="mina", shake=0.015)
    cam("S13", Ch((-15.5, -9.5, 6.2)), Ch((-2.0, 12.5, 4.2)), Ch(22), shake=0.02)
    cam("S14", Ch((-5.0, 8.4, 5.3), (s("S14", 0), 4.1, (-3.8, 8.8, 5.3), "l")), lambda st, t: head(st["pike"], -0.1),
        Ch(55), fstop=2.4, focus="pike", shake=0.015)
    cam("S15", Ch((5.5, 18.5, 5.4)), Ch((-7.0, 10.8, 4.4)), Ch(30), fstop=4.5, focus="mina", shake=0.02)
    cam("S16", Ch((-6.5, -3.5, 5.0)), lambda st, t: (st["mina"]["x"] * 0.7 - 1.2, 11.5, 3.9), Ch(28), shake=0.03)
    cam("S17", lambda st, t: (st["mina"]["x"] + 2.7 - 0.15 * (t - T("S17")), st["mina"]["y"] - 1.0 + 0.2 * (t - T("S17")), 6.9), lambda st, t: st["_props"].get("envelope", (0.6, 13, 3.6)),
        Ch(55), fstop=2.0, focus="envelope", shake=0.01)
    cam("S18", Ch((1.9, 12.6, 5.5)), lambda st, t: head(st["theo"], -0.25), Ch(46), fstop=2.8, focus="theo", shake=0.02)
    cam("S19", Ch((-2.95, 5.6, 2.7), (s("S19", 0), 3.2, (-2.9, 6.9, 2.8), "l")), Ch((-2.1, 26, 5.2)), Ch(30, (s("S19", 1.0), 2.2, 36)),
        fstop=5.6, focus=(-2.0, 26.0, 4.0), shake=0.01)
    cam("S20", Ch((-2.8, 24.5, 5.2)), Ch((-2.8, 9.3, 4.3)), Ch(28), fstop=4.0, focus="mina", shake=0.04)
    cam("S21", lambda st, t: (st["mina"]["x"] + 2.6 - 0.12 * (t - T("S21")), st["mina"]["y"] - 0.8 + 0.15 * (t - T("S21")), 7.0), lambda st, t: st["_props"].get("note", (0.6, 13, 4)),
        Ch(55), fstop=2.0, focus="note", shake=0.012)
    cam("S22", Ch((-1.0, 16.0, 5.2), (s("S22", 0), 2.6, (-0.8, 14.8, 5.2), "l")), lambda st, t: head(st["mina"], -0.15),
        Ch(64), fstop=2.0, focus="mina", shake=0.02)
    cam("S23", Ch((7.5, -6.5, 4.8)), Ch((-3.5, 17.0, 6.0)), Ch(22), shake=0.03)
    cam("S24", Ch((71.5, -2.4, 4.9), (s("S24", 0), 6.6, (73.6, -1.6, 4.9), "l")), lambda st, t: head(st["pike"], -0.35),
        Ch(44), fstop=2.8, focus="pike", shake=0.012)
    cam("S25", Ch((66, 58, 3), (s("S25", 0), 3.4, (72, 63, 5.5), "l")), Ch((97, 80, 58.5)), Ch(30, (s("S25", 0), 3.4, 38, "l")))
    return C


def footstep_times(tl=None):
    """Footfall times (t, who, weight) for the sound mix, from the same walk phase the renderer uses."""
    actors = build_actors()
    out = []
    for k, a in actors.items():
        a.build_dist(TL["duration"])
        prev = None
        for f in range(TL["total_frames"]):
            t = f / FPS
            st = a.state(t)
            if not (T("S04") <= t < T("S26")):
                prev = None
                continue
            c = math.floor(st["walk_phase"] / math.pi + 0.5)
            if prev is not None and c != prev and st["walk_amt"] > 0.25:
                out.append((t, k, 0.6 + 0.4 * min(1, st["walk_amt"])))
            prev = c
    return out
