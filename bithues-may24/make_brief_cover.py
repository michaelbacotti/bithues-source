#!/usr/bin/env python3
"""Generate Bithues Books weekly-brief cover images.

House style: 1536x1024, warm dark ground (amber-brown over near-black),
cream serif headline set in the lower third, small letterspaced eyebrow
above it and the issue date below. Output goes to the build tree's
content-images/ so the standard rsync carries it to the deploy repo.

Usage: python3 make_brief_cover.py <newsletter.md> [<newsletter.md> ...]
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1536, 1024
OUT_DIR = Path(__file__).resolve().parent / "content-images"

# House palette sampled from existing deployed covers.
CREAM = (253, 243, 181)
AMBER = (201, 150, 82)
EYEBROW = (196, 160, 104)

TOP = (46, 30, 15)
MID = (34, 22, 12)
LOW = (12, 7, 5)
GLOW = (126, 82, 36)


def load_font(candidates, size):
    for name in candidates:
        path = Path("/System/Library/Fonts/Supplemental") / name
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                continue
    return ImageFont.load_default()


def wrap(draw, text, font, max_width):
    words, lines, current = text.split(), [], ""
    for word in words:
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=font) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def read_frontmatter(md_path):
    text = md_path.read_text(encoding="utf-8")
    block = text.split("---", 2)[1]
    meta = {}
    for key in ("title", "date", "slug", "genre_label"):
        m = re.search(rf'^{key}:\s*"?([^"\n]+)"?\s*$', block, re.M)
        if m:
            meta[key] = m.group(1).strip().strip('"')
    return meta


def main():
    out_dir = OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    for md_arg in sys.argv[1:]:
        md_path = Path(md_arg).resolve()
        meta = read_frontmatter(md_path)
        title = meta.get("title", md_path.stem)
        date = meta.get("date", "")
        slug = meta.get("slug") or md_path.stem

        # Warm ground: vertical gradient, brighter band low in the frame.
        img = Image.new("RGB", (W, H), LOW)
        draw = ImageDraw.Draw(img)
        for y in range(H):
            f = y / H
            if f < 0.58:
                t = f / 0.58
                col = tuple(int(TOP[i] + (MID[i] - TOP[i]) * t) for i in range(3))
            else:
                t = (f - 0.58) / 0.42
                col = tuple(int(MID[i] + (LOW[i] - MID[i]) * t) for i in range(3))
            draw.line([(0, y), (W, y)], fill=col)

        # Soft amber glow behind the text block.
        glow = Image.new("L", (W, H), 0)
        gd = ImageDraw.Draw(glow)
        gd.ellipse([-260, 560, W + 260, H + 320], fill=120)
        glow = glow.filter(ImageFilter.GaussianBlur(170))
        img = Image.composite(Image.new("RGB", (W, H), GLOW), img, glow)
        draw = ImageDraw.Draw(img)

        # Fine grain so the ground does not read as a flat gradient.
        grain = Image.effect_noise((W, H), 13).convert("L")
        img = Image.blend(img, Image.merge("RGB", (grain, grain, grain)).point(
            lambda v: v), 0.055)
        draw = ImageDraw.Draw(img)

        title_font = load_font(["Baskerville.ttc", "Georgia Bold.ttf",
                                "Times New Roman Bold.ttf"], 78)
        small_font = load_font(["Georgia.ttf", "Baskerville.ttc"], 26)

        margin = 130
        lines = wrap(draw, title, title_font, W - 2 * margin)
        if len(lines) > 3:
            for size in (62, 52, 44):
                title_font = load_font(["Baskerville.ttc", "Georgia Bold.ttf",
                                        "Times New Roman Bold.ttf"], size)
                lines = wrap(draw, title, title_font, W - 2 * margin)
                if len(lines) <= 4:
                    break

        line_h = int(title_font.size * 1.18)
        block_h = len(lines) * line_h
        block_top = H - 190 - block_h

        eyebrow = "BITHUES BOOKS  \u00b7  WEEKLY READING BRIEF"
        eb_w = draw.textlength(eyebrow, font=small_font)
        eb_x = (W - eb_w) / 2
        draw.text((eb_x, block_top - 92), eyebrow, font=small_font, fill=EYEBROW)

        for i, line in enumerate(lines):
            tw = draw.textlength(line, font=title_font)
            draw.text(((W - tw) / 2, block_top + i * line_h), line,
                      font=title_font, fill=CREAM)

        rule_y = block_top + len(lines) * line_h + 24
        draw.line([(margin, rule_y), (W - margin, rule_y)], fill=AMBER, width=2)

        if date:
            y, m, d = date.split("-")
            months = ["January", "February", "March", "April", "May", "June",
                      "July", "August", "September", "October", "November",
                      "December"]
            label = f"{int(d)} {months[int(m) - 1]} {y}"
            lw = draw.textlength(label, font=small_font)
            draw.text(((W - lw) / 2, rule_y + 26), label, font=small_font,
                      fill=AMBER)

        out_path = out_dir / f"{slug}.jpg"
        img.save(out_path, "JPEG", quality=88, optimize=True)
        print(f"  wrote {out_path.name}  ({out_path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
