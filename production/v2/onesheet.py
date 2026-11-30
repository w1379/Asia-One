"""Typeset the Edition II photographic one-sheet. Uses the bundled OFL fonts.

python production/v2/onesheet.py input.png output.png --font-dir media/fonts

RGB16 PNG negatives retain their original precision, colour tags and Blender
capture metadata. The high-bit-depth path uses the project's local FFmpeg.
Pillow handles type rasterisation, JPEG proofs and ordinary RGB8 originals.
"""
import argparse
from pathlib import Path
import binascii
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

from PIL import Image, ImageOps

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'production'))
from poster import glyph_line, load_face


def ink_plate(size, font_dir):
    width,height=size
    unit=min(width,height*2/3)
    colors=Image.new('RGB',size)
    coverage=Image.new('L',size)
    # Optical left edges follow visible ink, independent of glyph sidebearings.
    # The lettering is entirely below the original stencilled deck address.
    lines=(
        ('ASIA ONE','NotoSansJP-Regular.ttf',.0205,None,.0057,.076,.805,(199,207,200)),
        ('亚洲一号','NotoSerifSC-VF.ttf',.107,530,.0140,.072,.837,(232,230,214)),
        ('掩体纪元11年','NotoSansSC-VF.ttf',.021,460,.0016,.075,.930,(216,192,155)),
        ('取材自刘慈欣《三体Ⅲ·死神永生》','NotoSerifSC-VF.ttf',.021,490,.00055,.075,.956,(199,207,200)),
    )
    for text,font,scale,weight,track,x,y,color in lines:
        face=load_face(font_dir,font,scale*unit,weight)
        ink=glyph_line(text,face,track*unit)
        left,top=round(x*width),round(y*height)
        box=left,top,left+ink.width,top+ink.height
        colors.paste(color,box);coverage.paste(ink,(left,top))
    return colors,coverage


SIGNATURE=b'\x89PNG\r\n\x1a\n'
TAGS={b'iCCP',b'sRGB',b'gAMA',b'cHRM',b'cICP',b'eXIf',b'tEXt',b'zTXt',b'iTXt',b'sBIT'}


def chunk(stream,kind,payload):
    stream.write(struct.pack('>I',len(payload)));stream.write(kind);stream.write(payload)
    stream.write(struct.pack('>I',binascii.crc32(kind+payload)&0xffffffff))


def write_ink16(path,im):
    # v -> (v,v) expands every 8-bit sample to an exact 16-bit v*257.
    # Streaming zlib keeps these mostly empty control plates compact on disk.
    with path.open('wb') as out:
        out.write(SIGNATURE)
        chunk(out,b'IHDR',struct.pack('>IIBBBBB',im.width,im.height,16,2,0,0,0))
        compressor=zlib.compressobj(2)
        for y in range(im.height):
            row=im.crop((0,y,im.width,y+1)).convert('RGB').tobytes()
            line=bytearray(len(row)*2);line[::2]=row;line[1::2]=row
            block=compressor.compress(b'\0'+line)
            if block:chunk(out,b'IDAT',block)
        chunk(out,b'IDAT',compressor.flush());chunk(out,b'IEND',b'')


def capture_tags(source):
    data=[]
    with source.open('rb') as f:
        if f.read(8)!=SIGNATURE:return data
        while head:=f.read(8):
            n,kind=struct.unpack('>I4s',head)
            if kind in TAGS:data.append((kind,f.read(n)))
            else:f.seek(n,1)
            f.read(4)
            if kind==b'IEND':break
    return data


def restore_tags(encoded,staged,source):
    # FFmpeg writes the final physical resolution (300 ppi). The colour
    # profile and capture information are copied unchanged from the negative.
    tags=capture_tags(source)
    with encoded.open('rb') as orig,staged.open('wb') as out:
        out.write(orig.read(8))
        while head:=orig.read(8):
            n,kind=struct.unpack('>I4s',head)
            if kind in TAGS:orig.seek(n+4,1);continue
            out.write(head)
            remaining=n+4
            while remaining:
                part=orig.read(min(remaining,1<<20))
                if not part:raise ValueError('Incomplete encoded print')
                out.write(part);remaining-=len(part)
            if kind==b'IHDR':
                for tag,payload in tags:chunk(out,tag,payload)
            if kind==b'IEND':break


def rgb16(source,output,colors,coverage):
    ffmpeg=shutil.which('ffmpeg')
    if not ffmpeg:raise RuntimeError('16-bit PNG printing requires FFmpeg on PATH.')
    with tempfile.TemporaryDirectory(dir=output.parent) as td:
        work=Path(td);plate=work/'ink.png';mask=work/'coverage.png';raster=work/'print.png';staged=work/'tagged.png'
        write_ink16(plate,colors);write_ink16(mask,coverage)
        filters='[0:v]format=gbrp16le[b];[1:v]format=gbrp16le[f];[2:v]format=gbrp16le[m];[b][f][m]maskedmerge,format=rgb48be'
        subprocess.run([ffmpeg,'-hide_banner','-loglevel','error','-nostdin','-y','-i',str(source),
                        '-i',str(plate),'-i',str(mask),'-filter_complex',filters,'-frames:v','1',
                        '-dpi','300','-pred','mixed','-compression_level','6',str(raster)],check=True)
        restore_tags(raster,staged,source)
        staged.replace(output)


def typeset(input_file,output_file,font_dir=None):
    source=Path(input_file);output=Path(output_file)
    font_dir=Path(font_dir) if font_dir else ROOT/'media'/'fonts'
    if source.resolve()==output.resolve():raise ValueError('Choose a separate file for the printed poster.')
    with Image.open(source) as src:
        icc=src.info.get('icc_profile')
        native=False
        if src.format=='PNG':
            with source.open('rb') as f:head=f.read(26)
            native=head[24:26]==bytes((16,2)) and src.getexif().get(274,1)==1 and output.suffix.lower()=='.png'
        if native:size=src.size
        else:
            art=ImageOps.exif_transpose(src).convert('RGB');size=art.size
    if size[0]>=size[1]:raise ValueError('This plate requires the portrait camera negative.')
    colors,alpha=ink_plate(size,font_dir)
    output.parent.mkdir(parents=True,exist_ok=True)
    if native:rgb16(source,output,colors,alpha)
    else:
        art.paste(colors,(0,0),alpha)
        opts={'dpi':(300,300)}
        if icc:opts['icc_profile']=icc
        if output.suffix.lower() in ('.jpg','.jpeg'):opts.update(quality=96,subsampling=0,optimize=True)
        elif output.suffix.lower()=='.png':opts.update(compress_level=6)
        art.save(output,**opts)
    return output


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input',type=Path);ap.add_argument('output',type=Path)
    ap.add_argument('--font-dir',type=Path,default=ROOT/'media'/'fonts')
    args=ap.parse_args()
    print(typeset(args.input,args.output,args.font_dir))
