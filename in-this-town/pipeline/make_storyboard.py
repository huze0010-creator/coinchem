"""Phase E deliverable: shot-by-shot storyboard (markdown table + thumbnail boards from the render).

python3 make_storyboard.py <frames_dir>
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ep01_blocking as B
from ep01_data import SHOTS

ROOT = os.path.join(HERE, "..")
EP = os.path.join(ROOT, "04_episodes", "ep01")
FON = os.path.join(ROOT, "assets", "fonts")
FR = sys.argv[1]
TL = B.TL
CAMS = B.cameras()
LENS_WORD = lambda f: "ultra-wide" if f < 22 else "wide" if f < 30 else "normal" if f < 45 else "tele/close"
SHOT_TYPE = {
    "S01": "Low-angle establishing, slow push", "S02": "Wide establishing, locked-off + slow drift",
    "S03": "Title card", "S04": "Establishing insert, push-in", "S05": "Side tracking shot (dolly with talent)",
    "S06": "Wide two-shot", "S07": "Close-up (CU), slow push", "S08": "Over-the-shoulder, whip pan along houses",
    "S09": "Medium 3/4 on Mina", "S10": "Low-angle REVEAL, push-in (foreground silhouette)", "S11": "Close-up Theo",
    "S12": "Close-up Mina, slow push", "S13": "Wide from road (Pike enters frame right)", "S14": "Close-up Pike (profile → turns to lens)",
    "S15": "Medium two-shot from lawn", "S16": "Wide pan following Mina", "S17": "INSERT over-the-shoulder (envelope)",
    "S18": "Close-up Theo, over Mina's shoulder", "S19": "Low POV between the kids toward the door, push",
    "S20": "Medium two-shot reverse (from the house)", "S21": "INSERT over-the-shoulder (note), handheld tremble",
    "S22": "Extreme close-up Mina", "S23": "Wide from road, kids exit frame left", "S24": "Medium close-up Pike, slow push",
    "S25": "Low-angle bookend of S01, push → smash cut", "S26": "End card",
}


def ts(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


def main():
    rows = ["| # | Time | Dur | Shot / camera | Lens | Action & performance | Dialogue | Sound |",
            "|---|---|---|---|---|---|---|---|"]
    for s in TL["shots"]:
        sid = s["id"]
        c = CAMS.get(sid)
        lens = ""
        if c:
            f0 = c["lens"](s["start"])
            f1 = c["lens"](s["start"] + s["dur"] - 0.01)
            lens = f"{f0:.0f}mm" + (f"→{f1:.0f}mm" if abs(f1 - f0) > 0.5 else "") + f" ({LENS_WORD(f0)})"
            if c["fstop"]:
                lens += f", f/{c['fstop']}"
        dl = " ".join(f"**{e['speaker'].upper()}:** {e['text']}" for e in TL["lines"] if e["shot"] == sid)
        sfx = ", ".join(sorted(set(x[0].replace("_", " ") for x in s.get("sfx", []))))
        rows.append(f"| {sid} | {ts(s['start'])} | {s['dur']:.1f}s | {SHOT_TYPE[sid]} | {lens} | {s['desc']} | {dl} | {sfx} |")
    md = ["# IN THIS TOWN EP01: Shot-by-shot storyboard", "",
          f"Total runtime **{ts(TL['duration'])}** · {TL['total_frames']} frames @ 30 fps · 1080×1920.",
          "Every camera is defined numerically in `pipeline/ep01_blocking.py::cameras()`; the thumbnails in",
          "`storyboard_board_*.png` are the actual rendered frames (first / middle / last of each shot).", "",
          *rows, ""]
    open(os.path.join(EP, "storyboard", "storyboard.md"), "w").write("\n".join(md))
    # boards: 3 frames per shot, 6 shots per board
    font = ImageFont.truetype(os.path.join(FON, "SpecialElite-Regular.ttf"), 22)
    big = ImageFont.truetype(os.path.join(FON, "BebasNeue-Regular.ttf"), 44)
    tw, th = 216, 384
    shots = TL["shots"]
    per = 6
    for b in range(0, len(shots), per):
        grp = shots[b:b + per]
        im = Image.new("RGB", (3 * tw + 40 + 520, len(grp) * (th + 20) + 20), (24, 26, 32))
        d = ImageDraw.Draw(im)
        for r, s in enumerate(grp):
            y = 10 + r * (th + 20)
            for k, fi in enumerate((0, s["frames"] // 2, s["frames"] - 1)):
                p = os.path.join(FR, s["id"], f"f_{fi:04d}.png")
                if os.path.exists(p):
                    im.paste(Image.open(p).convert("RGB").resize((tw, th)), (10 + k * (tw + 5), y))
            x = 3 * tw + 40
            d.text((x, y), f"{s['id']}  {ts(s['start'])}  ({s['dur']:.1f}s)", font=big, fill=(236, 232, 220))
            d.text((x, y + 55), SHOT_TYPE[s["id"]], font=font, fill=(160, 220, 228))
            words, line, yy = s["desc"].split(), "", y + 95
            for w in words:
                if len(line) + len(w) > 38:
                    d.text((x, yy), line, font=font, fill=(210, 210, 210))
                    yy += 28
                    line = w
                else:
                    line = (line + " " + w).strip()
            d.text((x, yy), line, font=font, fill=(210, 210, 210))
            for e in TL["lines"]:
                if e["shot"] == s["id"]:
                    yy += 34
                    t = f"{e['speaker'].upper()}: {e['text']}"
                    d.text((x, yy), t[:40], font=font, fill=(255, 216, 74))
                    if len(t) > 40:
                        yy += 28
                        d.text((x, yy), t[40:80], font=font, fill=(255, 216, 74))
        im.save(os.path.join(EP, "storyboard", f"storyboard_board_{b // per + 1}.png"))
    print("storyboard done")


if __name__ == "__main__":
    main()
