"""Typeset the Asia One portrait negative. Run with: python poster.py input.png output.png"""
import argparse
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


def load_face(folder, filename, size, weight=None):
    face = ImageFont.truetype(str(folder / filename), max(1, int(round(size))))
    if weight is not None:
        axes = face.get_variation_axes()
        face.set_variation_by_axes([
            min(axis["maximum"], max(axis["minimum"], weight))
            if axis["name"].lower() == b"weight" else axis["default"]
            for axis in axes
        ])
    return face


def glyph_line(text, face, tracking):
    """Optical centring uses the actual ink of a tracked line, including Latin sidebearings."""
    positions = []
    cursor = 0.
    for letter in text:
        positions.append((cursor, letter))
        cursor += face.getlength(letter) + tracking
    ascent, descent = face.getmetrics()
    inset = int(face.size * .25) + 4
    mask = Image.new("L", (int(cursor + inset*2 + 2), ascent + descent + inset*2))
    draw = ImageDraw.Draw(mask)
    for offset, letter in positions:
        draw.text((inset + round(offset), inset + ascent), letter, font=face, fill=255, anchor="ls")
    return mask.crop(mask.getbbox())


def smooth(t):
    t = max(0., min(1., t))
    return t*t*(3-2*t)


def grade_margins(base):
    width, height = base.size
    strip = Image.new("L", (1,height))
    levels = []
    for y in range(height):
        t = y/max(1,height-1)
        head = 1-smooth(t/.14)
        foot = smooth((t-.755)/.245)
        levels.append(round(255 * (.52*head + .42*foot)))
    strip.putdata(levels)
    veil = Image.new("RGB",base.size,(7,13,17))
    return Image.composite(veil,base,strip.resize((width,height)))


def set_line(base, mask, centre_x, top_y, color, shadow=0):
    x, y = round(centre_x-mask.width*.5), round(top_y)
    if shadow:
        # Paint behind the ink only. Buildings outside the line keep their native contrast.
        pad = max(2, round(shadow*4))
        s = Image.new("L", (mask.width+2*pad,mask.height+2*pad))
        s.paste(mask,(pad,pad))
        s = s.filter(ImageFilter.GaussianBlur(shadow)).point(lambda p: int(p*.8))
        base.paste((9,15,17),(x-pad,y-pad+round(shadow*.55),x-pad+s.width,y-pad+round(shadow*.55)+s.height),s)
    base.paste(color, (x,y,x+mask.width,y+mask.height), mask)


def typeset(input_file, output_file, font_dir):
    with Image.open(input_file) as source:
        icc = source.info.get("icc_profile")
        art = ImageOps.exif_transpose(source).convert("RGB")
    width, height = art.size
    if width >= height:
        raise ValueError("Choose the portrait camera negative for this one-sheet.")
    unit = min(width,height*2/3)
    art = grade_margins(art)
    centre = width*.500
    title_face = load_face(font_dir,"NotoSerifSC-VF.ttf",unit*.117,460)
    era_face = load_face(font_dir,"NotoSansSC-VF.ttf",unit*.0167,470)
    english_face = load_face(font_dir,"NotoSansJP-Regular.ttf",unit*.0214)
    credit_face = load_face(font_dir,"NotoSerifSC-VF.ttf",unit*.0190,470)

    era = glyph_line("掩体纪元11年",era_face,unit*.0046)
    title = glyph_line("亚洲一号",title_face,unit*.0298)
    english = glyph_line("ASIA ONE",english_face,unit*.0099)
    credit = glyph_line("取材自刘慈欣《三体Ⅲ·死神永生》",credit_face,unit*.0012)
    set_line(art,credit,centre,height*.055,(226,225,210),unit*.0023)
    set_line(art,era,centre,height*.772,(219,191,153),unit*.0016)
    set_line(art,title,centre,height*.803,(237,234,219),unit*.0038)
    set_line(art,english,centre,height*.903,(218,225,218),unit*.0018)

    opts = {"dpi":(300,300)}
    if icc:
        opts["icc_profile"]=icc
    ext = output_file.suffix.lower()
    if ext in (".jpg",".jpeg"):
        opts.update(quality=96,subsampling=0,optimize=True)
    elif ext==".png":
        opts["compress_level"]=6
    output_file.parent.mkdir(parents=True,exist_ok=True)
    art.save(output_file,**opts)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--font-dir",type=Path,
                        default=Path(__file__).resolve().parents[1]/"media/fonts",
                        help="Directory containing NotoSerifSC-VF.ttf, NotoSansSC-VF.ttf, and NotoSansJP-Regular.ttf")
    args=parser.parse_args()
    if args.input.resolve()==args.output.resolve():
        parser.error("Choose a separate output path to preserve the clean negative.")
    typeset(args.input,args.output,args.font_dir)
