"""Phase G — audio for IN THIS TOWN EP01.

1. Synthesises every dialogue line with Kokoro (sherpa-onnx), per-character
   pitch/EQ/room processing.
2. Builds the episode timeline (shots stretched to fit dialogue) -> timeline.json
3. Writes per-frame mouth-open envelopes for lip-sync -> lipsync.json
4. Synthesises SFX and a score procedurally (numpy) and mixes everything.

Usage: python3 make_audio.py <kokoro_dir>
"""
import json, os, subprocess, sys, math
import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ep01_data import EPISODE, VOICES, LINES, SHOTS, CUSTOM_LEXICON

EP = os.path.join(HERE, "..", "04_episodes", "ep01")
AUD = os.path.join(EP, "audio")
SR = 48000
FPS = EPISODE["fps"]
rng = np.random.default_rng(1404)


# ---------------------------------------------------------------- utilities
def ff(args):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + args, check=True)


def load(path):
    a, sr = sf.read(path, dtype="float32", always_2d=False)
    if a.ndim > 1:
        a = a.mean(1)
    assert sr == SR, (path, sr)
    return a


def norm(a, peak=0.9):
    m = np.max(np.abs(a)) + 1e-9
    return a * (peak / m)


def env_adsr(n, a=0.005, d=0.1, s=0.0, r=0.1, sr=SR):
    t = np.arange(n) / sr
    e = np.ones(n)
    na = max(1, int(a * sr))
    e[:na] = np.linspace(0, 1, na)
    # exponential decay after attack towards sustain
    dec = np.exp(-(t[na:] - t[na]) / max(d, 1e-4))
    e[na:] = s + (1 - s) * dec
    nr = int(r * sr)
    if nr > 0 and nr < n:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def lowpass(x, cutoff):
    # one-pole, run twice
    a = math.exp(-2 * math.pi * cutoff / SR)
    y = np.empty_like(x)
    for _ in range(2):
        acc = 0.0
        # vectorised one-pole via scipy-free loop in chunks
        y = _onepole(x, a)
        x = y
    return y


def _onepole(x, a):
    # y[n] = (1-a) x[n] + a y[n-1]; use lfilter-like recursion via numpy cumulative trick
    try:
        from scipy.signal import lfilter
        return lfilter([1 - a], [1, -a], x).astype(np.float32)
    except ImportError:
        y = np.zeros_like(x)
        acc = 0.0
        b = 1 - a
        for i in range(len(x)):
            acc = b * x[i] + a * acc
            y[i] = acc
        return y


def highpass(x, cutoff):
    return x - lowpass(x, cutoff)


def bandpass(x, lo, hi):
    return lowpass(highpass(x, lo), hi)


def noise(n):
    return rng.standard_normal(n).astype(np.float32)


def reverb(x, seconds=1.2, wet=0.25, tone=4000):
    n = int(round(seconds * SR))
    ir = noise(n) * np.exp(-np.arange(n) / SR * (6.9 / seconds))
    ir = lowpass(ir, tone)
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    from scipy.signal import fftconvolve
    wetsig = fftconvolve(x, ir)
    out = np.zeros(len(wetsig), dtype=np.float32)
    out[: len(x)] += x * (1 - wet)
    out += wetsig * wet
    return out


def place(buf, clip, t, gain=1.0):
    i = int(round(t * SR))
    if i < 0:
        clip = clip[-i:]
        i = 0
    j = min(len(buf), i + len(clip))
    if j > i:
        buf[i:j] += clip[: j - i] * gain


# ---------------------------------------------------------------- dialogue
def make_tts(kdir):
    import sherpa_onnx
    lex = os.path.join(AUD, "voice", "custom-lexicon.txt")
    with open(lex, "w") as f:
        f.write(CUSTOM_LEXICON)
    d = kdir.rstrip("/") + "/"
    cfg = sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(
        kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(
            model=d + "model.onnx", voices=d + "voices.bin", tokens=d + "tokens.txt",
            data_dir=d + "espeak-ng-data", dict_dir=d + "dict",
            lexicon=lex + "," + d + "lexicon-us-en.txt" + "," + d + "lexicon-gb-en.txt", lang="en-us"),
        num_threads=4))
    tts = sherpa_onnx.OfflineTts(cfg)
    out = {}
    for lid, (spk, _sub, text) in LINES.items():
        v = VOICES[spk]
        g = tts.generate(text, sid=v["sid"], speed=v["speed"])
        raw = os.path.join(AUD, "voice", f"_raw_{lid}.wav")
        sf.write(raw, np.asarray(g.samples, dtype=np.float32), g.sample_rate)
        dst = os.path.join(AUD, "voice", f"{lid}.wav")
        p = v["pitch"]
        chain = [f"asetrate={int(g.sample_rate * p)}", f"aresample={SR}", f"atempo={1 / p:.5f}",
                 "silenceremove=start_periods=1:start_threshold=-50dB",
                 "areverse", "silenceremove=start_periods=1:start_threshold=-50dB", "areverse"]
        if spk == "radio":
            chain += ["highpass=f=450", "lowpass=f=2800", "acrusher=bits=10:mix=0.25",
                      "volume=1.6"]
        elif spk == "pike":
            chain += ["equalizer=f=180:t=q:w=1:g=2.5", "highpass=f=70"]
        else:
            chain += ["highpass=f=90", "equalizer=f=3500:t=q:w=1:g=1.5"]
        ff(["-i", raw, "-af", ",".join(chain), "-ar", str(SR), "-ac", "1", dst])
        os.remove(raw)
        a = load(dst)
        out[lid] = {"speaker": spk, "dur": len(a) / SR, "file": f"audio/voice/{lid}.wav"}
        print(f"  {lid:12s} {spk:5s} {len(a) / SR:5.2f}s")
    return out


def build_timeline(lines):
    t = 0.0
    shots, events = [], []
    for s in SHOTS:
        dur = s["dur"]
        for lid, off in s.get("lines", []):
            dur = max(dur, off + lines[lid]["dur"] + 0.25)
        dur = round(dur * FPS) / FPS
        shot = dict(s)
        shot["start"] = round(t, 4)
        shot["dur"] = dur
        shot["frame_start"] = int(round(t * FPS))
        shot["frames"] = int(round(dur * FPS))
        shots.append(shot)
        for lid, off in s.get("lines", []):
            spk, sub, _ = LINES[lid]
            events.append({"line": lid, "speaker": spk, "text": sub, "start": round(t + off, 4),
                           "end": round(t + off + lines[lid]["dur"], 4), "shot": s["id"]})
        t += dur
    return {"episode": EPISODE, "duration": round(t, 4), "total_frames": int(round(t * FPS)),
            "shots": shots, "lines": events}


def lipsync(tl):
    nfr = tl["total_frames"]
    env = {}
    for ev in tl["lines"]:
        a = load(os.path.join(AUD, "voice", ev["line"] + ".wav"))
        hop = SR // FPS
        nfrm = len(a) // hop + 1
        rms = np.array([np.sqrt(np.mean(a[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(nfrm)])
        db = 20 * np.log10(rms + 1e-9)
        o = np.clip((db + 42) / 28, 0, 1)  # -42 dB closed .. -14 dB fully open
        # smooth a little, keep syllable motion
        o = np.convolve(o, [0.25, 0.5, 0.25], mode="same")
        e = env.setdefault(ev["speaker"], [0.0] * nfr)
        f0 = int(round(ev["start"] * FPS))
        for i, v in enumerate(o):
            if 0 <= f0 + i < nfr:
                e[f0 + i] = round(float(max(e[f0 + i], v)), 3)
    return env


# ---------------------------------------------------------------- sfx
def tone(freq, dur, kind="sine", phase=0.0):
    t = np.arange(int(round(dur * SR))) / SR
    f = freq(t) if callable(freq) else np.full_like(t, freq)
    ph = 2 * np.pi * np.cumsum(f) / SR + phase
    if kind == "sine":
        return np.sin(ph).astype(np.float32)
    if kind == "saw":
        return (2 * ((ph / (2 * np.pi)) % 1) - 1).astype(np.float32)
    if kind == "tri":
        return (2 * np.abs(2 * ((ph / (2 * np.pi)) % 1) - 1) - 1).astype(np.float32)


def bell(f0=196, dur=5.0, detune=1.0):
    partials = [(0.5, 1.0, 4.0), (1.0, 0.8, 3.0), (1.19 * detune, 0.5, 2.2), (1.5, 0.35, 1.8),
                (2.0, 0.4, 1.4), (2.51, 0.25, 1.0), (2.99 * detune, 0.2, 0.8), (4.07, 0.12, 0.5)]
    n = int(round(dur * SR))
    out = np.zeros(n, np.float32)
    t = np.arange(n) / SR
    for r, amp, dec in partials:
        out += amp * np.sin(2 * np.pi * f0 * r * t + rng.random() * 6) * np.exp(-t / dec)
    strike = lowpass(noise(int(round(0.03 * SR))), 3000) * np.linspace(1, 0, int(round(0.03 * SR)))
    out[: len(strike)] += strike * 0.6
    return norm(reverb(out, 3.0, 0.35, 3000), 0.8)


def sfx_bank():
    S = {}
    # clock tick / clunk
    n = int(round(0.06 * SR))
    S["clock_tick"] = norm(bandpass(noise(n), 1500, 6000) * env_adsr(n, 0.001, 0.008), 0.5)
    n = int(round(0.5 * SR))
    clunk = bandpass(noise(n), 100, 1200) * env_adsr(n, 0.001, 0.05) + \
        0.6 * tone(85, 0.5) * env_adsr(n, 0.001, 0.12)
    S["clock_clunk"] = norm(reverb(clunk, 1.5, 0.3), 0.8)
    S["bell_wrong"] = bell(146.8, 6.0, detune=1.035)
    # streetlight pop: click + electrical buzz dying
    n = int(round(0.45 * SR))
    t = np.arange(n) / SR
    buzz = (tone(120, 0.45, "saw") * 0.3 + tone(240, 0.45, "saw") * 0.15) * np.exp(-t / 0.08)
    pop = highpass(noise(n), 800) * env_adsr(n, 0.0005, 0.01)
    S["light_pop"] = norm(reverb(buzz + pop * 1.4, 0.8, 0.2), 0.6)
    S["light_on"] = norm(reverb(highpass(noise(int(round(0.2 * SR))), 1500) * env_adsr(int(round(0.2 * SR)), 0.0005, 0.012)
                                + tone(110, 0.2, "saw") * 0.25 * env_adsr(int(round(0.2 * SR)), 0.001, 0.15), 0.6, 0.2), 0.7)
    # rumble (house rising): low noise + creaking wood
    n = int(round(3.4 * SR))
    t = np.arange(n) / SR
    rum = lowpass(noise(n), 90) * 6 * np.clip(t / 0.6, 0, 1) * np.clip((3.4 - t) / 0.8, 0, 1)
    creak = np.zeros(n, np.float32)
    for k in range(7):
        st = rng.uniform(0.2, 2.8)
        cn = int(round(rng.uniform(0.15, 0.4) * SR))
        f = rng.uniform(180, 420)
        c = tone(lambda tt: f + 40 * np.sin(2 * np.pi * 7 * tt), cn / SR, "saw")
        c = bandpass(c * (np.sin(np.linspace(0, np.pi, cn)) ** 2), 300, 2500)
        place(creak, c * 0.25, st)
    S["rumble"] = norm(rum + creak, 0.9)
    # riser
    n = int(round(2.0 * SR))
    t = np.arange(n) / SR
    r = bandpass(noise(n), 400, 6000) * (t / 2.0) ** 2.5 + tone(lambda tt: 200 + 600 * (tt / 2) ** 2, 2.0, "saw") * 0.08 * (t / 2)
    S["riser"] = norm(r, 0.6)
    # title hit: boom + metallic
    n = int(round(3.0 * SR))
    t = np.arange(n) / SR
    boom = tone(lambda tt: 55 * np.exp(-tt * 1.5) + 30, 3.0) * np.exp(-t / 0.9)
    hit = bandpass(noise(n), 200, 5000) * np.exp(-t / 0.08)
    S["title_hit"] = norm(reverb(boom * 1.5 + hit * 0.5, 2.5, 0.4), 0.95)
    S["end_hit"] = S["title_hit"]
    # birds (morning ambience bed, 4 s, chirps)
    n = int(round(4.0 * SR))
    b = np.zeros(n, np.float32)
    for k in range(14):
        st = rng.uniform(0, 3.6)
        f0 = rng.uniform(2800, 4800)
        cn = int(round(rng.uniform(0.05, 0.12) * SR))
        ch = tone(lambda tt: f0 + 1500 * np.sin(2 * np.pi * rng.uniform(15, 30) * tt), cn / SR)
        ch *= np.sin(np.linspace(0, np.pi, cn)) ** 2
        place(b, ch * rng.uniform(0.1, 0.3), st)
    S["birds"] = reverb(b, 0.8, 0.3)
    # stings
    n = int(round(3.2 * SR))
    t = np.arange(n) / SR
    low = (tone(41.2, 3.2, "saw") + tone(41.6, 3.2, "saw")) * 0.5
    S["sting_low"] = norm(reverb(lowpass(low, 300) * np.exp(-t / 1.2) +
                                 bandpass(noise(n), 2000, 8000) * 0.15 * np.exp(-t / 0.4), 2.0, 0.4), 0.8)
    n = int(round(2.0 * SR))
    t = np.arange(n) / SR
    cl = sum(tone(f, 2.0) for f in (1046, 1108, 1174)) / 3
    S["sting_soft"] = norm(reverb(cl * np.clip(t / 0.3, 0, 1) * np.exp(-t / 0.7), 1.5, 0.4), 0.35)
    n = int(round(2.5 * SR))
    t = np.arange(n) / SR
    S["sting_hit"] = norm(reverb(tone(lambda tt: 70 * np.exp(-tt * 2) + 35, 2.5) * np.exp(-t / 0.6) * 1.5 +
                                 sum(tone(f, 2.5, "saw") for f in (311, 330, 466)) * 0.05 * np.exp(-t / 0.5) +
                                 highpass(noise(n), 3000) * 0.2 * np.exp(-t / 0.05), 2.0, 0.4), 0.9)
    # mailbox: metal lid clank
    n = int(round(0.6 * SR))
    t = np.arange(n) / SR
    metal = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, d in ((870, 0.12), (1320, 0.09), (2310, 0.05), (3140, 0.04)))
    S["mailbox"] = norm(reverb(metal + highpass(noise(n), 2000) * np.exp(-t / 0.01), 0.6, 0.15), 0.5)
    sq = tone(lambda tt: 900 + 500 * tt, 0.35, "saw") * np.sin(np.linspace(0, np.pi, int(round(0.35 * SR)))) * 0.12
    mo = np.zeros(int(round(0.9 * SR)), np.float32)
    place(mo, bandpass(sq, 600, 3000), 0)
    place(mo, S["mailbox"], 0.3, 0.8)
    S["mailbox_open"] = mo
    # paper
    n = int(round(0.5 * SR))
    S["paper"] = norm(bandpass(noise(n), 2000, 9000) * (np.abs(np.sin(np.linspace(0, 9, n))) ** 3) * np.linspace(1, 0.3, n), 0.3)
    n = int(round(0.7 * SR))
    tear = bandpass(noise(n), 1500, 8000) * (0.5 + 0.5 * (rng.random(n) > 0.7)) * np.sin(np.linspace(0, np.pi, n))
    S["paper_tear"] = norm(tear, 0.45)
    # door creak (long, slow)
    n = int(round(2.0 * SR))
    t = np.arange(n) / SR
    fc = lambda tt: 140 + 60 * np.sin(2 * np.pi * 0.7 * tt) + 25 * np.sin(2 * np.pi * 11 * tt)
    cr = tone(fc, 2.0, "saw") * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t) ** 2)
    S["door_creak"] = norm(reverb(bandpass(cr, 200, 3000) * np.sin(np.linspace(0, np.pi, n)) ** 0.5, 1.2, 0.3), 0.55)
    # door slam
    n = int(round(1.6 * SR))
    t = np.arange(n) / SR
    slam = lowpass(noise(n), 400) * np.exp(-t / 0.06) * 3 + tone(70, 1.6) * np.exp(-t / 0.15) + \
        bandpass(noise(n), 1000, 5000) * np.exp(-t / 0.02)
    S["door_slam"] = norm(reverb(slam, 1.8, 0.35), 0.95)
    # radio click + squelch
    n = int(round(0.25 * SR))
    t = np.arange(n) / SR
    S["radio_click"] = norm(highpass(noise(n), 1200) * (np.exp(-t / 0.01) + 0.25 * (t < 0.18)), 0.3)
    # footsteps (single step; placed by mixer)
    n = int(round(0.18 * SR))
    t = np.arange(n) / SR
    S["step"] = norm(lowpass(noise(n), 900) * np.exp(-t / 0.025) + bandpass(noise(n), 2000, 6000) * 0.2 * np.exp(-t / 0.01), 0.35)
    return S


# ---------------------------------------------------------------- score
NOTE = lambda m: 440 * 2 ** ((m - 69) / 12)


def pluck(f, dur=1.2, bright=0.5):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    x = sum((1 / k) * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (2 + k * 2.5 * (1 - bright))) for k in range(1, 6))
    x[: int(round(0.003 * SR))] *= np.linspace(0, 1, int(round(0.003 * SR)))
    return x.astype(np.float32)


def pad(freqs, dur, attack=1.5, release=1.5, bright=900):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    for f in freqs:
        for dt in (-0.12, 0.0, 0.13):
            x += tone(f * 2 ** (dt / 12), dur, "saw") * 0.2
    x = lowpass(x, bright)
    e = np.clip(t / attack, 0, 1) * np.clip((dur - t) / release, 0, 1)
    return x * e


def score(tl):
    total = tl["duration"] + 4
    n = int(round(total * SR))
    m = np.zeros(n, np.float32)
    sh = {s["id"]: s for s in tl["shots"]}
    st = lambda i, off=0.0: sh[i]["start"] + off
    # Hook: drone + heartbeat under S01-S02
    d0, d1 = st("S01"), st("S03")
    dr = pad([NOTE(33), NOTE(40), NOTE(45)], d1 - d0 + 0.6, 0.4, 0.5, 300)
    place(m, dr * 0.45, d0)
    for k, tt in enumerate(np.arange(d0 + 0.2, d1, 0.85)):
        hb = tone(48, 0.25) * np.exp(-np.arange(int(round(0.25 * SR))) / SR / 0.05)
        place(m, hb * 0.5, tt)
        place(m, hb * 0.35, tt + 0.22)
    # Morning motif: music box melody, slightly detuned 7th note (something is off)
    a, b = st("S04"), st("S10")
    mel = [76, 79, 83, 81, 79, 76, 74, 76, 79, 83, 86, 84.4, 83, 79]  # note 84.4: the wrong note
    beat = 0.36
    tt = a + 0.1
    i = 0
    while tt < b - 0.3:
        mnote = mel[i % len(mel)]
        place(m, pluck(NOTE(mnote), 1.4, 0.7) * 0.16, tt)
        if i % 4 == 0:
            place(m, pluck(NOTE(mnote - 24), 2.0, 0.3) * 0.12, tt)
        tt += beat
        i += 1
    place(m, pad([NOTE(52), NOTE(59), NOTE(64)], b - a, 1.0, 1.0, 1200) * 0.12, a)
    # Suspense: S10 -> S16 low cluster + slow pulse
    a, b = st("S10"), st("S17")
    place(m, pad([NOTE(38), NOTE(45), NOTE(46)], b - a + 1, 0.3, 1.5, 500) * 0.3, a)
    for tt in np.arange(a + 0.5, b, 1.2):
        place(m, pluck(NOTE(50), 1.0, 0.2) * 0.12, tt)
        place(m, pluck(NOTE(51), 1.0, 0.2) * 0.06, tt + 0.6)
    # Tension build: S17 -> S24, tremolo strings rising
    a, b = st("S17"), st("S24")
    dur = b - a
    n2 = int(round(dur * SR))
    t2 = np.arange(n2) / SR
    trem = (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t2)) * (t2 / dur) ** 1.5
    strings = pad([NOTE(62), NOTE(63), NOTE(69)], dur, 0.5, 0.2, 2500)
    place(m, strings * trem.astype(np.float32) * 0.35, a)
    place(m, pad([NOTE(26), NOTE(33)], dur, 0.5, 0.2, 200) * 0.4, a)
    # S24: sparse ticking clock pulse + low drone
    a, b = st("S24"), st("S25")
    place(m, pad([NOTE(31), NOTE(38)], b - a + 0.5, 0.8, 0.5, 250) * 0.35, a)
    for tt in np.arange(a + 0.25, b, 0.5):
        place(m, pluck(NOTE(96), 0.15, 1.0) * 0.05, tt)
    # S25 + end card: wrong music box, slowed
    a = st("S26")
    tt = a + 0.6
    for k, mnote in enumerate([76, 79, 83, 81, 79, 76.6]):
        place(m, reverb(pluck(NOTE(mnote), 2.0, 0.7), 2.0, 0.45)[: int(round(2.2 * SR))] * 0.18, tt)
        tt += 0.5 + k * 0.05
    return m


def footsteps(tl):
    """Footstep times come from the animation blocking (ep01_blocking)."""
    try:
        from ep01_blocking import footstep_times
        return footstep_times(tl)
    except Exception as e:  # blocking module optional at first pass
        print("  (no footsteps yet:", e, ")")
        return []


def mix(tl):
    S = sfx_bank()
    for k, v in S.items():
        sf.write(os.path.join(AUD, "sfx", f"{k}.wav"), v, SR)
    total = tl["duration"] + 0.5
    n = int(round(total * SR))
    dia = np.zeros(n, np.float32)
    fx = np.zeros(n, np.float32)
    amb = np.zeros(n, np.float32)
    for ev in tl["lines"]:
        a = load(os.path.join(AUD, "voice", ev["line"] + ".wav"))
        g = 1.0
        place(dia, a, ev["start"], g)
    gains = {"birds": 0.6, "rumble": 0.8, "title_hit": 0.9, "end_hit": 0.9, "door_slam": 0.85,
             "bell_wrong": 0.55, "riser": 0.5, "sting_low": 0.7, "sting_hit": 0.75}
    for s in tl["shots"]:
        for cue, off in s.get("sfx", []):
            place(fx, S[cue], s["start"] + off, gains.get(cue, 0.6))
    for (t, who, w) in footsteps(tl):
        st = S["step"] * (0.8 + 0.4 * rng.random())
        place(fx, st, t, 0.32 * w)
    # ambience: night wind, day suburb (birds + distant traffic)
    shots = {s["id"]: s for s in tl["shots"]}
    night_end = shots["S03"]["start"]
    wn = int(round(night_end * SR))
    wind = lowpass(noise(wn), 400) * (0.6 + 0.4 * np.sin(np.linspace(0, 7, wn)))
    amb[:wn] += wind * 0.08
    d0 = shots["S04"]["start"]
    d1 = shots["S26"]["start"]
    dn = int(round((d1 - d0) * SR))
    traffic = lowpass(noise(dn), 250) * 0.05 * (0.7 + 0.3 * np.sin(np.linspace(0, 11, dn)))
    amb[int(round(d0 * SR)):int(round(d0 * SR)) + dn] += traffic
    for tt in np.arange(d0 + 3, d1, 3.7):
        if shots["S17"]["start"] < tt < shots["S24"]["start"]:
            continue  # birds go quiet when the house wakes up
        place(amb, S["birds"][: int(round(3.0 * SR))], tt, 0.25)
    music = score(tl)[:n]
    if len(music) < n:
        music = np.pad(music, (0, n - len(music)))
    # duck music under dialogue
    hop = SR // 100
    act = np.array([np.max(np.abs(dia[i:i + hop])) if i < n else 0 for i in range(0, n, hop)])
    act = np.convolve(act > 0.02, np.ones(30) / 30, mode="same")
    duck = np.repeat(1 - 0.45 * act, hop)[:n].astype(np.float32)
    for name, arr in (("dialogue", dia), ("sfx", fx), ("ambience", amb), ("music", music)):
        sf.write(os.path.join(AUD, "mix", f"stem_{name}.flac"), arr, SR)
    full = dia * 1.0 + fx * 0.8 + amb * 0.9 + music * duck * 0.75
    sf.write(os.path.join(AUD, "mix", "premix.wav"), full, SR)
    # loudness-normalise to -14 LUFS (social platforms) with true-peak limit
    ff(["-i", os.path.join(AUD, "mix", "premix.wav"), "-af",
        "loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.89", "-ar", str(SR),
        os.path.join(AUD, "mix", "EP01_final_mix.wav")])
    os.remove(os.path.join(AUD, "mix", "premix.wav"))


if __name__ == "__main__":
    kdir = sys.argv[1]
    stage = sys.argv[2] if len(sys.argv) > 2 else "all"
    tl_path = os.path.join(EP, "timeline.json")
    if stage in ("all", "tts"):
        print("TTS:")
        lines = make_tts(kdir)
        tl = build_timeline(lines)
        json.dump(tl, open(tl_path, "w"), indent=1)
        json.dump(lipsync(tl), open(os.path.join(EP, "lipsync.json"), "w"))
        print(f"timeline {tl['duration']:.2f}s, {tl['total_frames']} frames")
    if stage in ("all", "mix"):
        tl = json.load(open(tl_path))
        mix(tl)
        print("mix done")
