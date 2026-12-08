#!/usr/bin/env python3
"""Build reusable transparent two-tier NOCTIMILE title plates."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont


MAC_FONT = Path("/System/Library/Fonts/Avenir Next.ttc")
LINUX_REGULAR = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
LINUX_BOLD = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")


def choose_font(explicit: Path | None, bold: bool) -> tuple[Path, int]:
    if explicit:
        path = explicit.expanduser().resolve()
        if not path.is_file():
            raise SystemExit(f"Font not found: {path}")
        return path, 0
    if MAC_FONT.is_file():
        # Avenir Next TTC: index 3 is Demi Bold Italic, index 7 is Regular.
        # Avoid index 8 (Heavy), which closes counters and hurts thumbnail readability.
        return MAC_FONT, 3 if bold else 7
    fallback = LINUX_BOLD if bold else LINUX_REGULAR
    if fallback.is_file():
        return fallback, 0
    raise SystemExit("No supported font found; pass --font and --bold-font")


def load_font(path: Path, size: int, index: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size, index=index)


def normalize(text: str) -> str:
    return " ".join(text.upper().split())


def split_title(title: str) -> tuple[str, str]:
    words = normalize(title).split()
    if not words:
        raise SystemExit("Title must not be empty")
    if len(words) == 1:
        return "", words[0]
    return " ".join(words[:-1]), words[-1]


def tracked_width(text: str, font: ImageFont.FreeTypeFont, tracking: int) -> float:
    words = normalize(text).split()
    word_gap = max(font.getlength("M") * 0.24, tracking * 2.5)
    width = 0.0
    for word_index, word in enumerate(words):
        width += sum(font.getlength(char) for char in word)
        width += tracking * max(0, len(word) - 1)
        if word_index < len(words) - 1:
            width += word_gap
    return width


def draw_tracked(
    mask: Image.Image,
    text: str,
    font: ImageFont.FreeTypeFont,
    tracking: int,
    center_x: int,
    y: int,
    stroke: int = 0,
) -> None:
    words = normalize(text).split()
    if not words:
        return
    draw = ImageDraw.Draw(mask)
    word_gap = max(font.getlength("M") * 0.24, tracking * 2.5)
    cursor = center_x - tracked_width(text, font, tracking) / 2
    for word_index, word in enumerate(words):
        for char_index, char in enumerate(word):
            draw.text((round(cursor), y), char, font=font, fill=255, stroke_width=stroke, stroke_fill=255)
            cursor += font.getlength(char)
            if char_index < len(word) - 1:
                cursor += tracking
        if word_index < len(words) - 1:
            cursor += word_gap


def horizontal_gradient(
    width: int,
    height: int,
    left: tuple[int, int, int],
    right: tuple[int, int, int],
) -> Image.Image:
    strip = Image.new("RGBA", (width, 1))
    pixels = strip.load()
    for x in range(width):
        mix = x / max(1, width - 1)
        pixels[x, 0] = tuple(round(left[i] * (1 - mix) + right[i] * mix) for i in range(3)) + (255,)
    return strip.resize((width, height))


def apply_mask(canvas: Image.Image, color_layer: Image.Image, mask: Image.Image) -> None:
    layer = color_layer.copy()
    layer.putalpha(mask)
    canvas.alpha_composite(layer)


def fit_font(
    text: str,
    font_path: Path,
    font_index: int,
    start_size: int,
    min_size: int,
    max_width: int,
    tracking: int,
) -> ImageFont.FreeTypeFont:
    for size in range(start_size, min_size - 1, -2):
        font = load_font(font_path, size, font_index)
        if tracked_width(text, font, tracking) <= max_width:
            return font
    return load_font(font_path, min_size, font_index)


def build(
    width: int,
    height: int,
    eyebrow: str,
    hero: str,
    regular: tuple[Path, int],
    bold: tuple[Path, int],
    output: Path,
) -> None:
    portrait = height > width
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    center_x = width // 2
    if portrait:
        eyebrow_size, hero_size = 42, 112
        eyebrow_y, hero_y, rule_y = 152, 198, 348
        eyebrow_tracking, hero_tracking, rule_width = 15, 6, 610
        max_width = int(width * 0.82)
    else:
        eyebrow_size, hero_size = 34, 104
        eyebrow_y, hero_y, rule_y = 72, 98, 224
        eyebrow_tracking, hero_tracking, rule_width = 14, 6, 650
        max_width = int(width * 0.72)

    eyebrow_font = fit_font(eyebrow, *regular, eyebrow_size, 22, max_width, eyebrow_tracking) if eyebrow else None
    hero_font = fit_font(hero, *bold, hero_size, 60, max_width, hero_tracking)
    eyebrow_mask = Image.new("L", (width, height), 0)
    hero_mask = Image.new("L", (width, height), 0)
    if eyebrow_font:
        draw_tracked(eyebrow_mask, eyebrow, eyebrow_font, eyebrow_tracking, center_x, eyebrow_y)
    draw_tracked(hero_mask, hero, hero_font, hero_tracking, center_x, hero_y, stroke=1)

    for radius, alpha, color in [
        (22, 16, (157, 38, 255)),
        (9, 32, (42, 116, 255)),
        (3, 54, (255, 58, 211)),
    ]:
        blurred = hero_mask.filter(ImageFilter.GaussianBlur(radius)).point(lambda value, a=alpha: value * a // 255)
        apply_mask(canvas, Image.new("RGBA", (width, height), (*color, 255)), blurred)

    if eyebrow:
        apply_mask(canvas, horizontal_gradient(width, height, (28, 220, 255), (255, 65, 205)), eyebrow_mask)
    outline = ImageChops.subtract(hero_mask.filter(ImageFilter.MaxFilter(7)), hero_mask)
    apply_mask(canvas, horizontal_gradient(width, height, (24, 210, 255), (255, 56, 210)), outline)
    apply_mask(canvas, horizontal_gradient(width, height, (255, 255, 255), (190, 177, 255)), hero_mask)

    draw = ImageDraw.Draw(canvas)
    x0 = center_x - rule_width // 2
    for offset in range(rule_width):
        mix = offset / max(1, rule_width - 1)
        color = (
            round(0 * (1 - mix) + 255 * mix),
            round(220 * (1 - mix) + 63 * mix),
            round(255 * (1 - mix) + 206 * mix),
            220,
        )
        draw.line((x0 + offset, rule_y, x0 + offset, rule_y + 2), fill=color)
    draw.ellipse((x0 - 8, rule_y - 3, x0 - 2, rule_y + 5), fill=(0, 220, 255, 235))
    draw.ellipse((x0 + rule_width + 2, rule_y - 3, x0 + rule_width + 8, rule_y + 5), fill=(255, 63, 206, 235))
    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output, optimize=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title", required=True)
    parser.add_argument("--eyebrow", help="Override the smaller first tier")
    parser.add_argument("--hero", help="Override the large hero tier")
    parser.add_argument("--font", type=Path)
    parser.add_argument("--bold-font", type=Path)
    parser.add_argument("--landscape-out", type=Path)
    parser.add_argument("--portrait-out", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.landscape_out and not args.portrait_out:
        raise SystemExit("Pass --landscape-out and/or --portrait-out")
    auto_eyebrow, auto_hero = split_title(args.title)
    eyebrow = normalize(args.eyebrow) if args.eyebrow is not None else auto_eyebrow
    hero = normalize(args.hero) if args.hero is not None else auto_hero
    if not hero:
        raise SystemExit("Hero title must not be empty")
    regular = choose_font(args.font, bold=False)
    bold = choose_font(args.bold_font, bold=True)
    if args.landscape_out:
        build(1920, 1080, eyebrow, hero, regular, bold, args.landscape_out.expanduser().resolve())
    if args.portrait_out:
        build(1080, 1920, eyebrow, hero, regular, bold, args.portrait_out.expanduser().resolve())
    print(f"Title plate: eyebrow={eyebrow!r}, hero={hero!r}")


if __name__ == "__main__":
    main()
