"""Draw the public information display fitted to the axial gallery lectern."""
from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "cache/v3/gallery_4x3_refined/gallery_wayfinder.png"
BACKGROUND = "#172B2B"
PANEL = "#1B3334"
JADE = "#86C2B6"
AMBER = "#EDBC72"
IVORY = "#E1E3CE"
SECONDARY = "#A1B8AE"


def font(size, *, bold=False):
    weight = "Bold" if bold else "Regular"
    return ImageFont.truetype(str(ROOT / "media/fonts" / f"NotoSansJP-{weight}.ttf"), size)


def wayfinder():
    image = Image.new("RGB", (1650, 1000), BACKGROUND)
    d = ImageDraw.Draw(image)

    def label(x, y, text, size, ink, *, bold=False):
        d.text((x, y), text, font=font(size, bold=bold), fill=ink, anchor="lt")

    def ring(x, y, radius, fill, outline, width):
        d.ellipse((x-radius, y-radius, x+radius, y+radius), fill=fill, outline=outline, width=width)

    # A small lift pictogram shares the headline with the station's existing N01 code.
    d.rounded_rectangle((68, 52, 158, 135), radius=10, outline=JADE, width=6)
    d.line([(94, 114), (94, 74), (83, 86)], fill=JADE, width=7)
    d.line([(94, 74), (105, 86)], fill=JADE, width=7)
    d.line([(131, 73), (131, 114), (119, 102)], fill=JADE, width=7)
    d.line([(131, 114), (142, 102)], fill=JADE, width=7)
    label(185, 64, "NORTH TERMINAL", 58, SECONDARY, bold=True)
    label(67, 166, "Axial Gallery", 154, IVORY, bold=True)
    d.rounded_rectangle((1251, 115, 1584, 291), radius=17, fill="#355552")
    label(1290, 151, "N01", 119, IVORY, bold=True)

    # A transverse section localises the gallery on the cylinder axis and the
    # north lift on a radius. The faint receding rings give the section depth.
    d.rectangle((57, 360, 1593, 821), fill=PANEL)
    cx, cy = 325, 602
    rx, ry = 165, 173
    shift = (303, -52)

    def ellipse_at(depth, colour, width):
        x, y = cx + depth*shift[0], cy + depth*shift[1]
        d.ellipse((x-rx, y-ry, x+rx, y+ry), outline=colour, width=width)

    for depth in (1., .75, .5, .25):
        ellipse_at(depth, "#355456", 4)
    for degrees in (0, 48, 90, 145, 218, 270, 315):
        a = degrees*pi/180
        x, y = cx + rx*cos(a), cy + ry*sin(a)
        d.line((x, y, x+shift[0], y+shift[1]), fill="#466764", width=4)
    ellipse_at(0, "#71948A", 11)
    for degrees in range(0, 360, 15):
        a = degrees*pi/180
        d.line((cx+(rx-20)*cos(a), cy+(ry-20)*sin(a),
                cx+(rx-8)*cos(a), cy+(ry-8)*sin(a)), fill="#5D807A", width=4)
    # Crosses terminate the axis centreline. The solid radial segment is the actual lift.
    for x in range(0, shift[0], 29):
        y = cy + x*shift[1]/shift[0]
        d.line((cx+x, y, cx+x+15, y+15*shift[1]/shift[0]), fill="#6C8D85", width=5)
    d.line((cx, cy, cx, cy+ry), fill=JADE, width=20)
    d.line((cx+22, cy-11, 495, 514, 836, 514), fill=AMBER, width=6, joint="curve")
    d.line((cx+17, cy+ry-1, 575, 774, 675, 695, 836, 695), fill=JADE, width=6, joint="curve")
    ring(cx, cy+ry, 19, PANEL, JADE, 9)
    ring(cx, cy, 29, PANEL, AMBER, 9)
    ring(cx, cy, 12, AMBER, AMBER, 1)
    label(869, 471, "You are here", 84, AMBER, bold=True)
    label(869, 662, "Inner wall", 84, IVORY, bold=True)

    # This strip gives the diagram a single useful action at a glance.
    d.line((66, 860, 1584, 860), fill="#52706B", width=4)
    d.line((83, 891, 83, 948, 105, 926), fill=JADE, width=9)
    d.line((83, 948, 61, 926), fill=JADE, width=9)
    label(142, 888, "North lift", 74, IVORY, bold=True)
    d.text((1583, 909), "TO SURFACE", fill=SECONDARY, font=font(46, bold=True), anchor="rt")
    return image


if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    wayfinder().save(OUTPUT)
    print(OUTPUT)
