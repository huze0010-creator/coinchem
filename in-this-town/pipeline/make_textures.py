"""Prop textures for EP01: the envelope and the note (PIL)."""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "..", "assets", "textures")
FON = os.path.join(HERE, "..", "assets", "fonts")
os.makedirs(TEX, exist_ok=True)
R = random.Random(303)


def paper(w, h, base=(244, 236, 214)):
    im = Image.new("RGB", (w, h), base)
    px = im.load()
    for y in range(h):
        for x in range(w):
            n = R.randint(-6, 6)
            px[x, y] = tuple(max(0, min(255, c + n)) for c in base)
    return im.filter(ImageFilter.GaussianBlur(0.6))


def wobble_text(d, xy, txt, font, fill, jitter=2.0, rot=0.0):
    x, y = xy
    for ch in txt:
        d.text((x + R.uniform(-jitter, jitter) * 0.4, y + R.uniform(-jitter, jitter)), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) * R.uniform(0.96, 1.05)
    return x


def envelope():
    W, H = 1600, 1000
    im = paper(W, H, (236, 226, 200))
    d = ImageDraw.Draw(im)
    hand = ImageFont.truetype(os.path.join(FON, "Caveat.ttf"), 112)
    small = ImageFont.truetype(os.path.join(FON, "SpecialElite-Regular.ttf"), 44)
    ink = (28, 36, 70)
    wobble_text(d, (380, 430), "Mina Okafor", hand, ink)
    wobble_text(d, (380, 560), "7½ Larkspur Lane", hand, ink)
    wobble_text(d, (380, 690), "Wrenfield", hand, ink)
    # stamp: a little clock at 3:03
    sx, sy, sw, sh = 1270, 70, 250, 300
    d.rectangle([sx, sy, sx + sw, sy + sh], fill=(170, 58, 58))
    for k in range(0, sw, 18):
        d.ellipse([sx + k - 6, sy - 6, sx + k + 6, sy + 6], fill=(236, 226, 200))
        d.ellipse([sx + k - 6, sy + sh - 6, sx + k + 6, sy + sh + 6], fill=(236, 226, 200))
    for k in range(0, sh, 18):
        d.ellipse([sx - 6, sy + k - 6, sx + 6, sy + k + 6], fill=(236, 226, 200))
        d.ellipse([sx + sw - 6, sy + k - 6, sx + sw + 6, sy + k + 6], fill=(236, 226, 200))
    cx, cy, r = sx + sw // 2, sy + 130, 80
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(245, 236, 210), outline=(40, 20, 20), width=6)
    for i in range(12):
        a = i * math.pi / 6
        d.line([cx + 0.8 * r * math.sin(a), cy - 0.8 * r * math.cos(a), cx + 0.95 * r * math.sin(a), cy - 0.95 * r * math.cos(a)], fill=(40, 20, 20), width=4)
    am = 3 * 6 * math.pi / 180
    ah = (3 * 30 + 1.5) * math.pi / 180
    d.line([cx, cy, cx + 0.75 * r * math.sin(am), cy - 0.75 * r * math.cos(am)], fill=(20, 10, 10), width=6)
    d.line([cx, cy, cx + 0.5 * r * math.sin(ah), cy - 0.5 * r * math.cos(ah)], fill=(20, 10, 10), width=9)
    d.text((sx + 40, sy + 228), "WRENFIELD", font=ImageFont.truetype(os.path.join(FON, "SpecialElite-Regular.ttf"), 34), fill=(245, 236, 210))
    # postmark rings over the stamp edge
    for rr in (120, 135):
        d.ellipse([1100 - rr, 220 - rr, 1100 + rr, 220 + rr], outline=(60, 60, 80), width=4)
    d.text((1010, 190), "NOV 14", font=small, fill=(60, 60, 80))
    im.filter(ImageFilter.GaussianBlur(0.8)).save(os.path.join(TEX, "envelope_mina.png"))


def note():
    W, H = 1000, 1300
    im = paper(W, H, (247, 243, 230))
    d = ImageDraw.Draw(im)
    for y in range(220, H - 60, 92):  # ruled lines like a notebook page
        d.line([60, y, W - 60, y], fill=(170, 195, 225), width=3)
    d.line([140, 0, 140, H], fill=(225, 140, 140), width=3)
    big = ImageFont.truetype(os.path.join(FON, "Caveat.ttf"), 150)
    mid = ImageFont.truetype(os.path.join(FON, "Caveat.ttf"), 98)
    ink = (22, 26, 48)
    wobble_text(d, (180, 160), "STOP", big, ink, 3)
    wobble_text(d, (180, 310), "COUNTING.", big, ink, 3)
    wobble_text(d, (180, 560), "You did this", mid, ink, 2.5)
    wobble_text(d, (180, 680), "last time too.", mid, ink, 2.5)
    wobble_text(d, (560, 900), "— M.", mid, ink, 2)
    # underline under STOP COUNTING, scratchy
    for k in range(3):
        d.line([180, 470 + k * 6, 860, 462 + k * 7], fill=ink, width=4)
        im.filter(ImageFilter.GaussianBlur(0.7)).save(os.path.join(TEX, "note_stop_counting.png"))
    # handwriting sample sheet (series reference: Mina's handwriting, from her notebook)
    im2 = paper(1000, 400, (247, 243, 230))
    d2 = ImageDraw.Draw(im2)
    wobble_text(d2, (60, 120), "Larkspur Ln: 1 2 3 4 5 6 7 8", mid, ink, 2.5)
    im2.save(os.path.join(TEX, "mina_handwriting_ref.png"))


if __name__ == "__main__":
    envelope()
    note()
    print("textures ->", TEX)
