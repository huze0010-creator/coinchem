"""Phase H/I — edit, grade, subtitle and export IN THIS TOWN EP01.

python3 edit_ep01.py <frames_dir>
 - builds title/end-card frames (PIL), grades + upscales each rendered shot,
 - writes SRT + styled ASS subtitles,
 - concatenates, burns subtitles, muxes the final mix -> MP4 (1080x1920, 30 fps, H.264/AAC).
"""
import json, math, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
EP = os.path.join(ROOT, "04_episodes", "ep01")
FON = os.path.join(ROOT, "assets", "fonts")
TL = json.load(open(os.path.join(EP, "timeline.json")))
W, H, FPS = 1080, 1920, 30
FR = sys.argv[1] if len(sys.argv) > 1 else "/tmp/frames"
WORK = os.path.join(FR, "_edit")
os.makedirs(WORK, exist_ok=True)


def ff(args):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + args, check=True)


# ------------------------------------------------------------------ cards
def glitch(img, amt, rnd):
    if amt <= 0:
        return img
    r, g, b = img.split()
    o = int(28 * amt)
    r = ImageChops.offset(r, o, 0)
    b = ImageChops.offset(b, -o, int(4 * amt))
    out = Image.merge("RGB", (r, g, b))
    px = out.copy()
    for _ in range(int(10 * amt)):
        y = rnd.randint(0, H - 60)
        h = rnd.randint(8, 70)
        dx = rnd.randint(-90, 90)
        band = px.crop((0, y, W, y + h))
        out.paste(band, (dx, y))
    return out


def card_frames(sid, kind):
    s = [x for x in TL["shots"] if x["id"] == sid][0]
    od = os.path.join(FR, sid)
    os.makedirs(od, exist_ok=True)
    bebas = lambda n: ImageFont.truetype(os.path.join(FON, "BebasNeue-Regular.ttf"), n)
    elite = lambda n: ImageFont.truetype(os.path.join(FON, "SpecialElite-Regular.ttf"), n)
    rnd = random.Random(7)
    for i in range(s["frames"]):
        t = i / FPS
        im = Image.new("RGB", (W, H), (6, 8, 12))
        d = ImageDraw.Draw(im)
        # faint scanlines
        for y in range(0, H, 6):
            d.line([0, y, W, y], fill=(10, 12, 18))
        if kind == "title":
            a = min(1, t / 0.25)
            col = tuple(int(c * a) for c in (236, 232, 220))
            d.text((W / 2, 860), "IN THIS", font=bebas(230), fill=col, anchor="mm")
            d.text((W / 2, 1070), "TOWN", font=bebas(330), fill=col, anchor="mm")
            d.line([300, 1240, 780, 1240], fill=(120, 230, 240) if t > 0.4 else (0, 0, 0), width=4)
            if t > 0.55:
                d.text((W / 2, 1310), "EPISODE 01  ·  SEVEN AND A HALF", font=elite(40), fill=(170, 220, 228), anchor="mm")
            g = 1.0 if t < 0.35 else (0.6 if 1.2 < t < 1.3 else (0.25 if (i % 23 == 0) else 0.0))
            im = glitch(im, g, rnd)
        else:  # end card
            a = min(1, t / 0.4)
            col = tuple(int(c * a) for c in (236, 232, 220))
            d.text((W / 2, 700), "IN THIS TOWN", font=bebas(170), fill=col, anchor="mm")
            if t > 0.6:
                d.text((W / 2, 900), "NEXT  —  EPISODE 02", font=elite(46), fill=(170, 220, 228), anchor="mm")
                d.text((W / 2, 990), "“The Fourteenth Time”", font=elite(64), fill=(236, 232, 220), anchor="mm")
            if t > 1.4:
                # the clock stamp motif: 3:03
                cx, cy, r = W // 2, 1260, 110
                d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(236, 232, 220), width=6)
                for k in range(12):
                    an = k * math.pi / 6
                    d.line([cx + 0.82 * r * math.sin(an), cy - 0.82 * r * math.cos(an), cx + 0.95 * r * math.sin(an),
                            cy - 0.95 * r * math.cos(an)], fill=(236, 232, 220), width=4)
                d.line([cx, cy, cx + 0.8 * r * math.sin(math.radians(18)), cy - 0.8 * r * math.cos(math.radians(18))], fill=(236, 232, 220), width=6)
                d.line([cx, cy, cx + 0.5 * r * math.sin(math.radians(91.5)), cy - 0.5 * r * math.cos(math.radians(91.5))], fill=(236, 232, 220), width=9)
            if t > 2.0:
                d.text((W / 2, 1500), "Did you count the houses?", font=elite(40), fill=(150, 150, 150), anchor="mm")
            im = glitch(im, 0.8 if t < 0.15 else (0.3 if i % 31 == 0 else 0.0), rnd)
        im.save(os.path.join(od, f"f_{i:04d}.png"))


# ------------------------------------------------------------------ grade
GRADE = {
    "night": "eq=contrast=1.08:saturation=0.85:brightness=-0.01,colorbalance=bs=0.10:bm=0.05:rh=-0.04",
    "day": "eq=contrast=1.06:saturation=1.12:gamma=0.98,colorbalance=rs=-0.02:bs=0.03:rh=0.03:bh=-0.03",
    # the house wakes up: colder, flatter
    "tense": "eq=contrast=1.10:saturation=0.86:gamma=0.97,colorbalance=bs=0.06:bm=0.03:rh=-0.02",
    "card": "null",
}
TENSE = {"S17", "S18", "S19", "S20", "S21", "S22", "S23", "S24", "S25"}


def shot_clip(s):
    sid = s["id"]
    src = os.path.join(FR, sid, "f_%04d.png")
    n = len([f for f in os.listdir(os.path.join(FR, sid)) if f.endswith(".png")])
    assert n >= s["frames"], f"{sid}: {n}/{s['frames']} frames"
    g = "card" if s["set"] == "card" else ("tense" if sid in TENSE else s["set"])
    chain = []
    if s["set"] != "card":
        chain += [f"scale={W}:{H}:flags=lanczos", "unsharp=5:5:0.6:5:5:0.0", GRADE[g],
                  "vignette=angle=PI/4.6", "noise=alls=5:allf=t"]
    else:
        chain += ["noise=alls=7:allf=t"]
    if sid == "S25":  # smash to black on the bell
        chain += [f"fade=t=out:st={s['dur'] - 0.12:.3f}:d=0.08"]
    if sid == "S04":
        chain += ["fade=t=in:st=0:d=0.35"]
    out = os.path.join(WORK, f"{sid}.mp4")
    ff(["-framerate", str(FPS), "-i", src, "-frames:v", str(s["frames"]), "-vf", ",".join(chain),
        "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", out])
    return out


# ------------------------------------------------------------------ subtitles
COL = {"mina": "&H004AD8FF", "theo": "&H008BE38B", "pike": "&H00FFC79C", "radio": "&H00FFC79C"}


def wrap(text, n=26):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    if len(lines) > 2:  # rebalance into two lines
        mid = len(words) // 2
        lines = [" ".join(words[:mid]), " ".join(words[mid:])]
    return lines


def ts_srt(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def ts_ass(t):
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def subtitles():
    sd = os.path.join(EP, "subtitles")
    os.makedirs(sd, exist_ok=True)
    ev = sorted(TL["lines"], key=lambda e: e["start"])
    # hold each caption until the next one (max +0.6 s) so it is readable
    srt, ass = [], []
    for i, e in enumerate(ev):
        end = e["end"] + 0.35
        if i + 1 < len(ev):
            end = min(end, ev[i + 1]["start"] - 0.03)
        e["_end"] = max(end, e["start"] + 0.7)
    for i, e in enumerate(ev, 1):
        lines = wrap(e["text"])
        srt.append(f"{i}\n{ts_srt(e['start'])} --> {ts_srt(e['_end'])}\n" + "\n".join(lines) + "\n")
        style = "Radio" if e["speaker"] == "radio" else "Dialogue"
        ass.append(f"Dialogue: 0,{ts_ass(e['start'])},{ts_ass(e['_end'])},{style},{e['speaker'].upper()},0,0,0,,"
                   + "{\\c" + COL[e["speaker"]] + "&}" + "\\N".join(lines))
    sh = {s["id"]: s for s in TL["shots"]}
    # location/time slates
    ass.append(f"Dialogue: 1,{ts_ass(sh['S01']['start'] + 0.2)},{ts_ass(sh['S02']['start'] + 2.0)},Slate,,0,0,0,,WRENFIELD  ·  3:03 AM")
    ass.append(f"Dialogue: 1,{ts_ass(sh['S04']['start'] + 0.3)},{ts_ass(sh['S04']['start'] + 3.2)},Slate,,0,0,0,,7:58 AM")
    ass.append(f"Dialogue: 1,{ts_ass(sh['S24']['start'] + 0.2)},{ts_ass(sh['S24']['start'] + 2.4)},Slate,,0,0,0,,MEANWHILE  ·  END OF LARKSPUR LANE")
    open(os.path.join(sd, "EP01_en.srt"), "w").write("\n".join(srt))
    head = f"""[Script Info]
Title: IN THIS TOWN - EP01 Seven and a Half
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Dialogue,Inter ExtraBold,68,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,2,90,90,560,1
Style: Radio,Inter ExtraBold,68,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,-1,-1,0,0,100,100,0,0,1,5,2,2,90,90,560,1
Style: Slate,Special Elite,46,&H00E8F4F6,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,2,0,1,2,0,8,80,80,260,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    p = os.path.join(sd, "EP01_en_styled.ass")
    open(p, "w").write(head + "\n".join(ass) + "\n")
    return p


if __name__ == "__main__":
    card_frames("S03", "title")
    card_frames("S26", "end")
    clips = [shot_clip(s) for s in TL["shots"]]
    lst = os.path.join(WORK, "list.txt")
    open(lst, "w").write("".join(f"file '{c}'\n" for c in clips))
    picture = os.path.join(WORK, "picture.mp4")
    ff(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", picture])
    ass = subtitles()
    final = os.path.join(EP, "IN_THIS_TOWN_EP01_Seven_and_a_Half.mp4")
    clean = os.path.join(EP, "project", "EP01_textless_master.mp4")
    mix = os.path.join(EP, "audio", "mix", "EP01_final_mix.wav")
    ff(["-i", picture, "-i", mix, "-vf", f"subtitles={ass}:fontsdir={FON}", "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-shortest", "-movflags", "+faststart", final])
    ff(["-i", picture, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", clean])
    print("FINAL:", final)
