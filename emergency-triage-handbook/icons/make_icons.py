#!/usr/bin/env python3
"""Generate PWA app icons for the Emergency Triage Handbook.

Draws a simple, recognisable medical "cross + ECG pulse" mark on the NSW Health
deep-blue background used throughout the handbook. Produces the icon sizes a PWA
needs (standard + maskable) plus an Apple touch icon and a favicon.
"""
from PIL import Image, ImageDraw

BLUE = (0, 38, 100)      # --blue-01
WHITE = (255, 255, 255)
RED = (215, 21, 58)      # --cat1 accent for the pulse


def draw_icon(size, maskable=False):
    img = Image.new("RGBA", (size, size), BLUE + (255,))
    d = ImageDraw.Draw(img)
    s = size

    # Maskable icons need their content inside a safe zone (~80% center).
    pad = s * 0.18 if maskable else s * 0.12
    inner = s - 2 * pad

    # Rounded background panel for the standard (non-maskable) icon.
    if not maskable:
        r = s * 0.22
        d.rounded_rectangle([0, 0, s, s], radius=r, fill=BLUE + (255,))

    # White medical cross.
    cx, cy = s / 2, s / 2
    arm = inner * 0.34          # length of each arm from centre
    thick = inner * 0.20        # thickness of the cross bars
    d.rounded_rectangle(
        [cx - thick / 2, cy - arm, cx + thick / 2, cy + arm],
        radius=thick * 0.18, fill=WHITE,
    )
    d.rounded_rectangle(
        [cx - arm, cy - thick / 2, cx + arm, cy + thick / 2],
        radius=thick * 0.18, fill=WHITE,
    )

    # Red ECG pulse line running across the horizontal bar.
    lw = max(2, int(s * 0.035))
    bx0, bx1 = cx - arm, cx + arm
    midy = cy
    h = thick * 0.30
    pts = [
        (bx0, midy),
        (bx0 + (bx1 - bx0) * 0.32, midy),
        (bx0 + (bx1 - bx0) * 0.42, midy - h),
        (bx0 + (bx1 - bx0) * 0.52, midy + h),
        (bx0 + (bx1 - bx0) * 0.62, midy),
        (bx1, midy),
    ]
    d.line(pts, fill=RED, width=lw, joint="curve")

    return img


SIZES = [192, 256, 384, 512]
for sz in SIZES:
    draw_icon(sz, maskable=False).save(f"icon-{sz}.png")
    draw_icon(sz, maskable=True).save(f"icon-maskable-{sz}.png")

# Apple touch icon (iOS uses 180x180, no transparency, no rounding — iOS masks it).
apple = draw_icon(180, maskable=False).convert("RGB")
apple.save("apple-touch-icon.png")

# Favicons.
draw_icon(32, maskable=False).save("favicon-32.png")
draw_icon(16, maskable=False).save("favicon-16.png")

print("icons generated")
