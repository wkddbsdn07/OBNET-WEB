#!/usr/bin/env python3
"""Render five native portrait scenes using the SLASH wordmark and catalog copy."""
import argparse
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import urlencode
from urllib.request import Request
from catalog_http import fetch_json

from PIL import Image, ImageDraw, ImageFont
from generate_short_script import DURATIONS, product_url

WIDTH, HEIGHT = 1080, 1920
DB = "https://bidcctugofnvfilywick.supabase.co"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
WHITE = 255
GRAY = 175
LEFT = 80
TEXT_WIDTH = WIDTH - LEFT * 2
SOCIAL_IMAGE = Path(__file__).resolve().parents[1] / "assets" / "slash-social.png"


@lru_cache(maxsize=1)
def wordmark():
    with Image.open(SOCIAL_IMAGE) as source:
        return source.crop((280, 280, 920, 395)).convert("L")


@lru_cache(maxsize=128)
def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


def get_product(code, key):
    if not re.fullmatch(r"[A-Za-z0-9-]{1,24}", code):
        raise ValueError("Invalid product code")
    if not key.startswith("sb_publishable_"):
        raise ValueError("A public Supabase key is required")
    query = urlencode({"select": "code,name,category,tagline,description,features,is_demo", "code": "eq." + code, "published": "eq.true"})
    url = DB + "/rest/v1/products?" + query
    result = fetch_json(Request(url, headers={"apikey": key, "Accept": "application/json"}), timeout=30)
    if not isinstance(result, list) or len(result) != 1:
        raise ValueError("Published product not found: " + code)
    return result[0]


def text_block(draw, value, y, size, *, lines=2, bold=True, color=WHITE):
    """Wrap in the available width, including long unbroken catalog text."""
    face = font(size, bold)
    remaining = " ".join(str(value).split())
    for row in range(lines):
        if not remaining:
            break
        if face.getlength(remaining) <= TEXT_WIDTH:
            line, remaining = remaining, ""
        else:
            end = 1
            while end < len(remaining) and face.getlength(remaining[:end + 1]) <= TEXT_WIDTH:
                end += 1
            split = remaining.rfind(" ", 0, end + 1)
            cut = split if split > 0 else end
            line, remaining = remaining[:cut], remaining[cut:].lstrip()
            if row == lines - 1:
                while face.getlength(line + "…") > TEXT_WIDTH:
                    line = line[:-1]
                line = line.rstrip() + "…"
        draw.text((LEFT, y), line, font=face, fill=color)
        y += size + 12
    return y


def single_line(draw, value, y, size, *, color=WHITE):
    while font(size, True).getlength(value) > TEXT_WIDTH:
        size -= 1
    draw.text((LEFT, y), value, font=font(size, True), fill=color)


def draw_scene(product, i, caption=None):
    image = Image.new("L", (WIDTH, HEIGHT), 0)
    image.paste(wordmark(), (LEFT, 160))
    draw = ImageDraw.Draw(image)
    code = str(product["code"])
    name = product["name"]

    if i == 0:
        text_block(draw, "Beyond Automation.", 560, 124)
        text_block(draw, name, 985, 56, bold=False, color=GRAY)
    elif i == 1:
        text_block(draw, name, 530, 86, lines=3)
        text_block(draw, product.get("tagline") or product.get("category") or "",
                   950, 56, lines=3, bold=False, color=GRAY)
    elif i == 2:
        text_block(draw, "Catalog details.", 518, 88)
        features = (product.get("features") or [])[:3]
        if product.get("is_demo"):
            features = ["Fictional concept", "Design preview"]
        y = 740
        for feature in features or ["See the catalog entry for details."]:
            y = text_block(draw, feature, y, 48, bold=False) + 28
    elif i == 3:
        text_block(draw, "Find it by code.", 570, 104)
        single_line(draw, code, 910, 144)
    else:
        text_block(draw, "Explore on SLASH.", 550, 112)
        single_line(draw, code, 930, 100)
        single_line(draw, product_url(code), 1120, 33, color=GRAY)

    if caption:
        text_block(draw, caption, 1370, 42, lines=3, bold=False)
    disclosure = "Fictional demo · Not a real product" if product.get("is_demo") else "Check the seller for current details."
    text_block(draw, disclosure, 1650, 34, color=GRAY)
    return image


def render(product, output, plan=None, *, ffmpeg=None):
    if ffmpeg is None:
        from imageio_ffmpeg import get_ffmpeg_exe
        ffmpeg = get_ffmpeg_exe()
    code = str(product["code"])
    folder = output.parent / ("frames-" + code)
    folder.mkdir(parents=True, exist_ok=True)
    frames = []
    for i in range(5):
        path = folder / f"scene-{i + 1}.png"
        caption = plan["segments"][i]["caption"] if plan else None
        draw_scene(product, i, caption).save(path)
        frames.append(path)
    sequence = folder / "frames.txt"
    lines = ["file '" + p.name + "'\nduration " + str(t) + "\n"
             for p, t in zip(frames, DURATIONS)]
    lines.append("file '" + frames[-1].name + "'\n")
    sequence.write_text("".join(lines), encoding="utf-8")
    output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "concat", "-safe", "0", "-i", str(sequence),
        "-vf", "fps=24,format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
        "-movflags", "+faststart", str(output)
    ], check=True)
    print("Rendered original silent 1080x1920 Shorts template:", output)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--code", default="1001")
    parser.add_argument("--out", default="")
    parser.add_argument("--storyboard", default="", help="Narration storyboard JSON for captions")
    args = parser.parse_args()
    key = os.environ.get("OBNOTE_SUPABASE_PUBLIC_KEY", "")
    product = get_product(args.code, key)
    output = Path(args.out or ("dist/obnote-" + args.code + "-short.mp4"))
    plan = None
    if args.storyboard:
        plan = json.loads(Path(args.storyboard).read_text(encoding="utf-8"))
        if str(plan.get("code")) != str(product["code"]) or len(plan.get("segments", [])) != 5:
            raise ValueError("Storyboard must describe this product and exactly five scenes")
    render(product, output, plan)


if __name__ == "__main__":
    main()
