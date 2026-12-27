"""
Bordo & İnci (Velour) Cover Generator for @futurity_ai
Automatically adapts to portrait (4:5), square (1:1), and landscape (16:9) photos
while keeping all typography inside Instagram's 3:4 profile grid safe zone.
"""

import math
import os
import random
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


# Curated Velour (Bordo & İnci) palette
BG_CENTER = (50, 19, 28)   # #32131C
BG_MID = (25, 9, 14)       # #19090E
BG_EDGE = (12, 4, 6)       # #0C0406
DUSTY_ROSE = (196, 150, 156)   # #C4969C
WARM_PEARL = (246, 234, 232)   # #F6EAE8
BORDER_ROSE = (217, 174, 179, 110)  # #D9AEB3 @ ~43%
PILL_BG = (27, 10, 16, 175)
PILL_BORDER = (229, 193, 197, 115)


def find_font(candidates, size):
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def get_fonts(scale: float):
    serif_italic_paths = [
        # Windows
        r"C:\Windows\Fonts\georgiai.ttf",
        r"C:\Windows\Fonts\timesi.ttf",
        # Ubuntu / GitHub Actions
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSerifItalic.ttf",
    ]
    sans_paths = [
        # Windows
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        # Ubuntu / GitHub Actions
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    sans_bold_paths = [
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    return {
        "eyebrow": find_font(sans_paths, max(16, int(22 * scale))),
        "title": find_font(serif_italic_paths, max(44, int(74 * scale))),
        "pill": find_font(sans_bold_paths, max(15, int(20 * scale))),
        "footer": find_font(sans_paths, max(16, int(22 * scale))),
    }


def classify_ratio(width: int, height: int):
    ar = width / height
    if ar > 1.20:
        return "16:9", (1440, 810)
    if ar < 0.88:
        return "4:5", (1080, 1350)
    return "1:1", (1080, 1080)


def build_radial_background(w: int, h: int) -> Image.Image:
    # Render gradient at 1/4 resolution for speed, then smoothly upscale
    gw, gh = max(1, w // 4), max(1, h // 4)
    grad = Image.new("RGB", (gw, gh))
    px = grad.load()
    cx, cy = gw * 0.5, gh * 0.28
    max_d = math.hypot(max(cx, gw - cx), max(cy, gh - cy))

    for y in range(gh):
        dy = y - cy
        for x in range(gw):
            t = min(1.0, math.hypot(x - cx, dy) / max_d)
            if t < 0.58:
                u = t / 0.58
                r = int(BG_CENTER[0] + (BG_MID[0] - BG_CENTER[0]) * u)
                g = int(BG_CENTER[1] + (BG_MID[1] - BG_CENTER[1]) * u)
                b = int(BG_CENTER[2] + (BG_MID[2] - BG_CENTER[2]) * u)
            else:
                u = (t - 0.58) / 0.42
                r = int(BG_MID[0] + (BG_EDGE[0] - BG_MID[0]) * u)
                g = int(BG_MID[1] + (BG_EDGE[1] - BG_MID[1]) * u)
                b = int(BG_MID[2] + (BG_EDGE[2] - BG_MID[2]) * u)
            px[x, y] = (r, g, b)

    bg = grad.resize((w, h), Image.Resampling.BICUBIC).convert("RGBA")

    # Subtle deterministic film grain overlay
    rng = random.Random(42)
    grain = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grain)
    for _ in range(int(w * h * 0.0018)):
        gx = rng.randint(0, w - 1)
        gy = rng.randint(0, h - 1)
        gdraw.point((gx, gy), fill=(246, 234, 232, 16))
    return Image.alpha_composite(bg, grain)


def draw_tracked_text(draw, text, cx, y, font, fill, tracking=4, anchor="mm"):
    chars = list(text)
    widths = [draw.textbbox((0, 0), ch, font=font)[2] for ch in chars]
    total_w = sum(widths) + tracking * max(0, len(chars) - 1)
    if anchor == "mm":
        x = cx - total_w / 2
    elif anchor == "lm":
        x = cx
    elif anchor == "rm":
        x = cx - total_w
    else:
        x = cx - total_w / 2

    for ch, cw in zip(chars, widths):
        draw.text((x, y), ch, font=font, fill=fill, anchor="lm")
        x += cw + tracking


def create_vignette(w: int, h: int, strength: int = 125) -> Image.Image:
    vw, vh = max(1, w // 6), max(1, h // 6)
    vig = Image.new("RGBA", (vw, vh), (0, 0, 0, 0))
    px = vig.load()
    cx, cy = vw / 2, vh / 2
    max_d = math.hypot(cx, cy)
    for y in range(vh):
        dy = y - cy
        for x in range(vw):
            d = math.hypot(x - cx, dy) / max_d
            alpha = int(max(0.0, (d - 0.45) / 0.55) ** 1.6 * strength)
            px[x, y] = (10, 4, 6, min(255, alpha))
    return vig.resize((w, h), Image.Resampling.BICUBIC)


def generate_carousel_pair(input_path: Path, out_slide1: Path, out_slide2: Path) -> str:
    """
    Creates Slide 1 (Bordo & İnci Velour blurred cover) and Slide 2 (sharp photo),
    both saved as baseline RGB JPEGs with matching Instagram-compatible dimensions.
    Returns the detected ratio label ('4:5', '1:1', or '16:9').
    """
    src = ImageOps.exif_transpose(Image.open(input_path)).convert("RGB")
    ratio_label, (cw, ch) = classify_ratio(src.width, src.height)

    # Slide 2: exact aspect-matched sharp photo (Instagram requires >= 4:5 and <= 1.91:1)
    slide2 = ImageOps.fit(src, (cw, ch), method=Image.Resampling.LANCZOS)
    out_slide2.parent.mkdir(parents=True, exist_ok=True)
    slide2.save(out_slide2, format="JPEG", quality=93, progressive=False)

    # Slide 1: Bordo & İnci Velour cover
    canvas = build_radial_background(cw, ch)
    draw = ImageDraw.Draw(canvas)

    is_landscape = ratio_label == "16:9"
    is_portrait = ratio_label == "4:5"

    # Typography stays inside Instagram's 3:4 profile grid safe zone
    safe_w = int(cw * (0.46 if is_landscape else (0.76 if ratio_label == "1:1" else 0.88)))
    safe_left = (cw - safe_w) // 2
    safe_right = cw - safe_left

    scale = 0.72 if is_landscape else (0.95 if ratio_label == "1:1" else 1.05)
    fonts = get_fonts(scale)

    # Top header block
    top_pad = int(ch * (0.068 if is_landscape else 0.085))
    eyebrow_y = top_pad
    title_y = top_pad + int(ch * (0.072 if is_landscape else 0.062))

    draw_tracked_text(
        draw,
        "DON'T TRUST YOUR EYES",
        cw / 2,
        eyebrow_y,
        fonts["eyebrow"],
        DUSTY_ROSE,
        tracking=max(2, int(4 * scale)),
        anchor="mm",
    )
    draw.text((cw / 2, title_y), "Made By AI.", font=fonts["title"], fill=WARM_PEARL, anchor="mm")

    # Center blurred preview frame strictly matching real photo orientation
    if is_landscape:
        pw = int(cw * 0.58)
        ph = int(pw * 9 / 16)
    elif is_portrait:
        ph = int(ch * 0.60)
        pw = int(ph * 4 / 5)
    else:
        ph = int(ch * 0.58)
        pw = ph

    px = (cw - pw) // 2
    py = int((ch - ph) / 2 + ch * (0.048 if is_landscape else 0.025))

    # Create blurred preview (slight zoom before blur avoids dark blurred edges)
    zoom_w, zoom_h = int(pw * 1.14), int(ph * 1.14)
    preview = ImageOps.fit(slide2, (zoom_w, zoom_h), method=Image.Resampling.LANCZOS)
    blur_radius = max(18, int(min(pw, ph) * 0.042))
    preview = preview.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    # Crop back to exact (pw, ph)
    left = (zoom_w - pw) // 2
    top = (zoom_h - ph) // 2
    preview = preview.crop((left, top, left + pw, top + ph)).convert("RGBA")

    # Apply subtle inner vignette
    preview = Image.alpha_composite(preview, create_vignette(pw, ph, strength=130))

    # Rounded mask for preview card
    radius = max(12, int(min(pw, ph) * 0.022))
    mask = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, pw - 1, ph - 1), radius=radius, fill=255)

    # Drop shadow behind preview card
    shadow = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        (px + 4, py + 12, px + pw + 4, py + ph + 12),
        radius=radius,
        fill=(0, 0, 0, 120),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=18))
    canvas = Image.alpha_composite(canvas, shadow)

    # Paste rounded blurred preview
    canvas.paste(preview, (px, py), mask)

    # Crisp dusty-rose border around preview card
    border_layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(border_layer)
    bdraw.rounded_rectangle(
        (px, py, px + pw - 1, py + ph - 1),
        radius=radius,
        outline=BORDER_ROSE,
        width=max(2, int(2.5 * scale)),
    )

    # Frosted dark-burgundy center pill: "SWIPE TO REVEAL ->"
    pill_text = "SWIPE TO REVEAL  ->"
    pill_w = int(pw * (0.46 if is_landscape else 0.56))
    pill_h = max(44, int(54 * scale))
    pill_x0 = int(cw / 2 - pill_w / 2)
    pill_y0 = int(py + ph / 2 - pill_h / 2)
    bdraw.rounded_rectangle(
        (pill_x0, pill_y0, pill_x0 + pill_w, pill_y0 + pill_h),
        radius=pill_h // 2,
        fill=PILL_BG,
        outline=PILL_BORDER,
        width=2,
    )
    canvas = Image.alpha_composite(canvas, border_layer)

    draw = ImageDraw.Draw(canvas)
    draw_tracked_text(
        draw,
        pill_text,
        cw / 2,
        py + ph / 2,
        fonts["pill"],
        WARM_PEARL,
        tracking=max(2, int(3 * scale)),
        anchor="mm",
    )

    # Footer inside 3:4 profile grid safe zone
    footer_y = ch - int(ch * (0.075 if is_landscape else 0.068))
    draw_tracked_text(
        draw,
        "@FUTURITY_AI",
        safe_left + int(safe_w * 0.04),
        footer_y,
        fonts["footer"],
        DUSTY_ROSE,
        tracking=max(2, int(3 * scale)),
        anchor="lm",
    )
    draw_tracked_text(
        draw,
        "01 / 02  ->",
        safe_right - int(safe_w * 0.04),
        footer_y,
        fonts["footer"],
        WARM_PEARL,
        tracking=max(2, int(3 * scale)),
        anchor="rm",
    )

    out_slide1.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_slide1, format="JPEG", quality=93, progressive=False)
    return ratio_label


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python cover_generator.py <input_image> <output_dir>")
        sys.exit(1)
    inp = Path(sys.argv[1])
    out_dir = Path(sys.argv[2])
    slug = inp.stem
    r = generate_carousel_pair(inp, out_dir / f"{slug}_slide1.jpg", out_dir / f"{slug}_slide2.jpg")
    print(f"Generated {r} carousel pair for {inp.name} -> {out_dir}")
