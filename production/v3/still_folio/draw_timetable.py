"""Original municipal transit leaflet, printed in two inks on warm white stock."""
import argparse
from pathlib import Path
import math
import random
from PIL import Image, ImageDraw, ImageFont

folder = Path(__file__).resolve().parent
root = folder.parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--font', type=Path, default=root/'media/fonts/NotoSansJP-Bold.ttf')
parser.add_argument('--output', type=Path, default=root/'proofs/v3/still_folio/timetable-redraw.png')
args = parser.parse_args()
size = (1152, 782)
rng = random.Random(785)
paper = Image.new('RGB', size, (226, 221, 194))
draw = ImageDraw.Draw(paper)
ink = (40,71,66)
jade = (38,118,106)
clay = (172,76,52)
def font(n):
    return ImageFont.truetype(str(args.font),n)

for _ in range(38000):
    x,y = rng.randrange(size[0]),rng.randrange(size[1])
    val = rng.randrange(-11, 8)
    draw.point((x,y),fill=(226+val,221+val,194+val))
draw.rectangle((0,0,1152,151),fill=jade)
draw.text((50,23),'LIANGTAN   /   TRANSIT',font=font(67),fill=(244,239,211))
draw.text((53,106),'WEST COURT    /    EVENING SERVICES',font=font(25),fill=(237,228,195))
draw.text((938,37),'02',font=font(83),fill=(231,221,184))
draw.line((48,185,1104,185),fill=ink,width=5)
routes=[([(48,486),(208,486),(335,358),(622,358),(739,242),(879,242)],clay),
        ([(60,295),(240,295),(339,394),(594,394),(732,532),(1083,532)],jade),
        ([(443,590),(443,472),(551,364),(688,364),(817,493),(1090,493)],(80,97,88))]
for pts,c in routes:
    draw.line(pts,fill=c,width=16,joint='curve')
    for a,b in zip(pts,pts[1:]):
        for t in (.26,.73):
            x,y=a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t
            draw.ellipse((x-7,y-7,x+7,y+7),fill=(230,224,200),outline=c,width=3)
for x,y,n in [(184,486,'Pier 02'),(419,358,'West Court'),(745,532,'Exchange')]:
    draw.ellipse((x-10,y-10,x+10,y+10),fill=(240,232,201),outline=ink,width=4)
    draw.text((x-10,y+16),n,fill=ink,font=font(20))
draw.rectangle((46,625,1106,631),fill=jade)
for i,text in enumerate(('18:10','18:25','18:40','18:55','19:10','19:25')):
    x=50+i*177; draw.text((x,650),text,font=font(39),fill=ink)
    draw.text((x,707),'PIER  02',font=font(19),fill=jade)
for x in range(34,1118,82):
    draw.line((x,759,x+41,759),fill=(167,159,130),width=1)
args.output.parent.mkdir(parents=True, exist_ok=True)
paper.save(args.output)
print(args.output)
