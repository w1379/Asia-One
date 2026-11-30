"""The planted court between the market and the print workshop, visible from above."""
import math
import random

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from market_quarter.common import Batch, collection, material
from market_quarter.square import DATUM


class Grade:
    """Read the uppermost original civic ground plane under each planting strip."""
    def __init__(self):
        inv = DATUM.inverted()
        vertices, faces = [], []
        for obj in bpy.context.scene.objects:
            if not obj.name.startswith(('Interchange cores /','Road and walking network  /  06')):
                continue
            local = inv @ obj.matrix_world
            for p in obj.data.polygons:
                x,y,z = local @ p.center
                if abs(x)>220 or abs(y)>155 or abs(z)>3:
                    continue
                if 'ground' not in obj.material_slots[p.material_index].name.lower():
                    continue
                start=len(vertices)
                vertices.extend(local @ obj.data.vertices[i].co for i in p.vertices)
                faces.append(tuple(range(start,len(vertices))))
        self.bvh=BVHTree.FromPolygons(vertices,faces)

    def __call__(self,x,y):
        p,_,_,_=self.bvh.ray_cast((x,y,5),(0,0,-1),12)
        if p is None:
            raise ValueError(f'No surface under planting at {(x,y)}')
        return p.z


def plant_point(x, mid):
    # The two borders slowly turn toward the door of the bakery. Widths are
    # asymmetric and end in semicircular tips rather than pointed pavement islands.
    return mid + 2.65*math.sin((x+32)*.075)+.058*x


def garden_strip(b, foliage, floor, mid, lo, hi, mats, seed):
    rng=random.Random(seed)
    soil,kerb,cap,grasses,flowers=mats
    n=40
    last=None
    for i in range(n+1):
        t=i/n
        x=lo+(hi-lo)*t
        center=plant_point(x,mid)
        width=.16+2.35*math.sin(math.pi*t)**.58
        yy=(center-width,center+width)
        g=[floor(x,y) for y in yy]
        points=[(x,y,z) for y,z in zip(yy,g)]
        if last:
            a,c=last
            d,e=points
            def up(p,h): return (p[0],p[1],p[2]+h)
            b.face([up(a,.36),up(d,.36),up(e,.36),up(c,.36)],soil)
            for k,(start,end) in enumerate(((a,d),(c,e))):
                dy=(-1 if not k else 1)*.21
                outside=lambda p,h:(p[0],p[1]+dy,p[2]+h)
                b.face((outside(start,-.02),outside(end,-.02),outside(end,.43),outside(start,.43)),kerb)
                b.face((up(start,.43),up(end,.43),outside(end,.43),outside(start,.43)),cap)
        last=points
    for _ in range(int((hi-lo)*6.4)):
        t=rng.uniform(.018,.982)
        x=lo+(hi-lo)*t
        w=2.25*math.sin(math.pi*t)**.58
        y=plant_point(x,mid)+rng.uniform(-w,w)
        z=floor(x,y)+.352
        radius=rng.uniform(.23,.42)
        tall=rng.uniform(.30,.83)
        for j in range(rng.randint(11,20)):
            a=rng.uniform(0,math.tau)
            dx,dy=math.cos(a),math.sin(a)
            r=radius*rng.uniform(.65,1.3)
            h=tall*rng.uniform(.72,1.18)
            wide=rng.uniform(.012,.030)
            base=(x+dx*.04,y+dy*.04,z)
            knee=(x+dx*r*.43,y+dy*r*.43,z+h*.90)
            tip=(x+r*dx,y+r*dy,z+h)
            foliage.face([base,(knee[0]-dy*wide,knee[1]+dx*wide,knee[2]),
                          tip,(knee[0]+dy*wide,knee[1]-dx*wide,knee[2]-.017)],rng.choice(grasses))
            if j<2 and rng.random()<.50:
                foliage.beam(tip,(tip[0]+dx*.028,tip[1]+dy*.028,tip[2]+.124),.013,
                             rng.choice(flowers),5)


def build():
    grade=Grade()
    b,plants=Batch(),Batch()
    soil=material('court / moisture-retaining loam',(.078,.061,.039),.95,grain=.071)
    kerb=material('court / rammed aggregate',(.28,.286,.232),.83,grain=.075)
    cap=material('court / limestone coping',(.46,.438,.352),.72,grain=.028)
    grass=[material('court / sedge '+str(i),c,.76) for i,c in enumerate(
        ((.139,.225,.089),(.19,.263,.087),(.259,.293,.112),(.115,.170,.078),(.30,.27,.097)))]
    heads=[material('court / seed heads '+str(i),c,.84) for i,c in enumerate(
        ((.49,.449,.26),(.38,.296,.168)))]
    sand=material('court / compacted gravel',(.288,.278,.225),.90,grain=.037)
    field=material('court / open-joint granite',(.246,.242,.200),.83,grain=.038)
    bronze=material('court / green steel',(.087,.15,.135),.54,.47)
    wood=material('court / sun-bleached larch',(.39,.277,.152),.66,grain=.064)
    # A gridded base follows both the bend in the cylinder and the original
    # district podium, including its low drop toward the western intersection.
    for i in range(17):
        x=-62+i*5.05
        for j in range(8):
            y=18.25+j*4.7
            pts=[(xx,yy,grade(xx,yy)+.026) for xx,yy in
                 ((x,y),(x+5.05,y),(x+5.05,y+4.7),(x,y+4.7))]
            b.face(pts,sand)
    # Continuous light paving skirts the beds. The porch is aligned to this route.
    for x in range(-62,24,2):
        c,d=plant_point(x,32),plant_point(x+1.987,32)
        pts=[(xx,yy,grade(xx,yy)+.049) for xx,yy in
             ((x,c-1.42),(x+1.987,d-1.42),(x+1.987,d+1.42),(x,c+1.42))]
        b.face(pts,field)
    pal=(soil,kerb,cap,grass,heads)
    garden_strip(b,plants,grade,26,-53,-30,pal,139)
    garden_strip(b,plants,grade,26,-24,14,pal,142)
    garden_strip(b,plants,grade,38,-47,5,pal,236)
    garden_strip(b,plants,grade,47,-8,19,pal,94)
    for x in (-27,17):
        for j in range(8):
            def entry(xx,step):
                t=step/8
                yy=18.18+t*(plant_point(xx,32)-18.18)
                h=(1-t)*.038+t*(grade(xx,yy)+.049)
                return xx,yy,h
            pts=(entry(x-1.72,j),entry(x+1.72,j),entry(x+1.72,j+1),entry(x-1.72,j+1))
            b.face(pts,cap if j in (0,7) else field)
    # Reuse the botanical meshes, varying rotation and mature height between pits.
    trees=[o for o in collection().objects if o.name.startswith('Square / serviceberry')]
    for i,(x,y,scale) in enumerate(((-44,26,1.16),(-33,39,1.24),(-22,27,1.23),
                                     (-11,38,1.10),(-2,25,1.28),(11,46,1.16))):
        yy=plant_point(x,y)
        obj=bpy.data.objects.new('Court / serviceberry cluster',trees[i%len(trees)].data)
        collection().objects.link(obj)
        obj.matrix_world=(DATUM @ Matrix.Translation((x,yy,grade(x,yy)+.35))
                          @ Matrix.Rotation(i*1.63,4,'Z') @ Matrix.Diagonal((scale,scale,scale,1)))
    # A covered waiting bench gives the west end a recognisable silhouette. The
    # thin slats cast individual shadows in oblique sun without concealing the trees.
    x,y=-53.4,34.8
    z=max(grade(x+dx,y+dy) for dx in (-4.4,4.4) for dy in (-1.65,1.65))
    b.box((x,y,z+.035),(9.3,3.45,.11),cap)
    for dx in (-4.1,0,4.1):
        for dy in (-1.48,1.48):
            b.box((x+dx,y+dy,z+1.57),(.095,.095,3.12),bronze)
    for dy in (-1.48,1.48):
        b.box((x,y+dy,z+3.14),(9.0,.13,.22),bronze)
    for k in range(41):
        b.box((x-4.54+k*.227,y,z+3.33),(.111,3.78,.20),wood)
    for h in range(2):
        for j in range(5):
            b.box((x+(h-.5)*4.2,y+.74+j*.081,z+.525),(3.83,.067,.065),wood)
        for dx in (-1.55,1.55):
            b.box((x+(h-.5)*4.2+dx,y+.9,z+.291),(.125,.44,.42),bronze)
    b.finish('Court / planted terraces, reading walk and timber shelter',DATUM)
    plants.finish('Court / massed sedges and seed heads',DATUM)


def avenue_trees():
    from market_quarter import crossing_street as road
    iron=material('junction / cast tree surround',(.103,.119,.115),.54,.57)
    mulch=material('junction / loose bark',(.085,.068,.046),.89,grain=.053)
    for i,(a,n) in enumerate(((-28,-19),(-39,-19),(34,19),(39,-19))):
        x,y=road.xy(a,n)
        pose=road.local(x,y,road.road_z(x,y)+.144)
        b=Batch()
        b.box((0,0,.015),(1.55,1.55,.024),mulch)
        for side in (-1,1):
            b.box((side*.78,0,.034),(.051,1.61,.042),iron)
            b.box((0,side*.78,.034),(1.53,.051,.042),iron)
        for j in range(14):
            theta=math.tau*j/14
            dx,dy=math.cos(theta),math.sin(theta)
            outer=.75/max(abs(dx),abs(dy))
            for r in (.36,.55):
                angle=theta+math.tau/14
                b.beam((dx*r,dy*r,.037),(math.cos(angle)*r,math.sin(angle)*r,.037),.012,iron,7)
            b.beam((dx*.24,dy*.24,.043),(dx*outer,dy*outer,.043),.014,iron,7)
        b.finish('Junction / flush radial tree grate',pose)
        source=next(o for o in bpy.data.objects if o.name.startswith('Square / serviceberry %02d'%(i+1)))
        obj=bpy.data.objects.new('Junction / narrow avenue tree',source.data)
        collection().objects.link(obj)
        obj.matrix_world=(pose @ Matrix.Rotation(i*2.08+.48,4,'Z')
                          @ Matrix.Diagonal((.89,.86,1.11,1)))
