"""Luyin river ward. Parcel-scale, full-round construction in local metres."""
from dataclasses import dataclass
from math import cos, hypot, pi, sin
from random import Random

from river_ward.common import Batch, mat
from river_ward import frontage, research_link


def palette():
    specs = {
        'bone': ((.56,.49,.38),.67,.03,.10), 'chalk': ((.67,.65,.53),.64,.04,.10),
        'sand': ((.405,.323,.221),.68,.04,.12), 'clay': ((.33,.104,.061),.61,.04,.09),
        'rose': ((.46,.205,.128),.61,.05,.10), 'oxide': ((.275,.075,.046),.48,.28,.11),
        'green': ((.053,.151,.124),.39,.45,.13), 'celadon': ((.186,.338,.271),.40,.22,.08),
        'ink': ((.035,.046,.047),.49,.35,.06), 'steel': ((.224,.258,.25),.37,.72,.09),
        'brass': ((.433,.318,.172),.39,.62,.09), 'sill': ((.32,.318,.276),.57,.20,.09),
        'wood': ((.34,.184,.076),.52,.03,.10), 'paper': ((.72,.63,.46),.79,0,.08),
        'blue': ((.041,.117,.168),.48,.28,.09), 'red': ((.50,.103,.053),.54,.05,.06),
        'shade': ((.45,.412,.314),.77,.02,.05), 'coal': ((.067,.078,.075),.82,.03,.15),
        'leaf': ((.085,.173,.054),.73,0,.08), 'sage': ((.161,.258,.107),.67,0,.08),
    }
    p = {k:mat('RW architecture / '+k,*args) for k,args in specs.items()}
    for i, col in enumerate(((.085,.147,.154),(.118,.195,.198),(.160,.203,.188),
                             (.179,.217,.212),(.210,.246,.232),(.104,.157,.179),
                             (.226,.252,.220),(.197,.208,.177))):
        p['pane'+str(i)] = mat('RW envelope / IGU '+str(i),col,.17+(i%3)*.025,.48)
    p['warm'] = mat('RW fittings / opal warm',(.97,.74,.43),.42,.05,emission=1.8)
    p['milk'] = mat('RW fittings / opal white',(.85,.87,.75),.37,.06,emission=.83)
    p['letter'] = mat('RW signs / warm opal lettering',(.98,.83,.55),.39,.04,emission=.93)
    p['brickwork']=coursed('fired brick',(.32,.105,.063),(.40,.142,.078),(.20,.157,.127),.258,.084,.0048)
    p['ashlar']=coursed('quarry stone',(.50,.443,.343),(.60,.536,.419),(.37,.329,.269),1.03,.39,.006)
    glass = mat('RW shop windows / laminated sheet',(.71,.80,.76),.11,.01)
    tree = glass.node_tree
    if not tree.nodes.get('Street glazing'):
        fresnel = tree.nodes.new('ShaderNodeFresnel')
        fresnel.name = 'Street glazing'
        fresnel.inputs['IOR'].default_value = 1.48
        trans = tree.nodes.new('ShaderNodeBsdfTransparent')
        trans.inputs[0].default_value = (.964,.978,.967,1)
        refl = tree.nodes.new('ShaderNodeBsdfGlossy')
        refl.inputs['Roughness'].default_value = .085
        mix = tree.nodes.new('ShaderNodeMixShader')
        out = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL')
        for socket, inp in ((fresnel.outputs[0],mix.inputs[0]),(trans.outputs[0],mix.inputs[1]),
                            (refl.outputs[0],mix.inputs[2]),(mix.outputs[0],out.inputs['Surface'])):
            tree.links.new(socket,inp)
    p['clear']=glass
    return p


def coursed(name,a,b,joint,width,height,gap):
    """Running bond at physical scale on both orthogonal wall directions."""
    m=mat('RW masonry / '+name,a,.70,.04)
    tree=m.node_tree
    if tree.nodes.get('Physical bond'):
        return m
    tex=tree.nodes.new('ShaderNodeTexCoord')
    xyz=tree.nodes.new('ShaderNodeSeparateXYZ')
    add=tree.nodes.new('ShaderNodeMath')
    add.operation='ADD'
    xy=tree.nodes.new('ShaderNodeCombineXYZ')
    brick=tree.nodes.new('ShaderNodeTexBrick')
    brick.name='Physical bond'
    for key,val in (('Color1',(*a,1)),('Color2',(*b,1)),('Mortar',(*joint,1)),('Scale',1),
                    ('Mortar Size',gap),('Brick Width',width),('Row Height',height)):
        brick.inputs[key].default_value=val
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    relief=tree.nodes.new('ShaderNodeBump')
    relief.inputs['Strength'].default_value=.24
    relief.inputs['Distance'].default_value=.0000017
    relief.invert=True
    for src,dest in ((tex.outputs['Object'],xyz.inputs[0]),(xyz.outputs['X'],add.inputs[0]),
                     (xyz.outputs['Y'],add.inputs[1]),(add.outputs[0],xy.inputs['X']),
                     (xyz.outputs['Z'],xy.inputs['Y']),(xy.outputs[0],brick.inputs['Vector']),
                     (brick.outputs['Color'],bs.inputs['Base Color']),(brick.outputs['Fac'],relief.inputs['Height']),
                     (relief.outputs[0],bs.inputs['Normal'])):
        tree.links.new(src,dest)
    return m


def extrusion(b, outline, base, top, material):
    n=len(outline)
    pts=[(x,y,z) for z in (base,top) for x,y in outline]
    faces=[tuple(reversed(range(n))),tuple(range(n,n*2))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    b.solid(pts,faces,material)


class Elevation:
    """One facade in metres. U reads left to right from outside, V faces out."""
    def __init__(self,b,a,c):
        self.b = b
        dx,dy = c[0]-a[0],c[1]-a[1]
        self.span = hypot(dx,dy)
        self.ux,self.uy = dx/self.span,dy/self.span
        self.nx,self.ny = self.uy,-self.ux
        self.x,self.y = (a[0]+c[0])*.5,(a[1]+c[1])*.5

    def at(self,u,v,z):
        return (self.x+self.ux*u+self.nx*v,self.y+self.uy*u+self.ny*v,z)

    def box(self,u,v,z,w,d,h,m):
        if abs(self.ux)<1e-6 or abs(self.uy)<1e-6:
            self.b.box(self.at(u,v,z),(w,d,h) if abs(self.uy)<1e-6 else (d,w,h),m)
        else:
            xy=[self.at(u+i*w*.5,v+j*d*.5,0)[:2] for i,j in ((-1,1),(1,1),(1,-1),(-1,-1))]
            extrusion(self.b,xy,z-h*.5,z+h*.5,m)

    def panel(self,u,v,z,w,h,m):
        self.b.face([self.at(u+i*w*.5,v,z+j*h*.5) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],m)

    def rod(self,a,c,r,m,sides=8):
        self.b.beam(self.at(*a),self.at(*c),r,m,sides)


def ring(b,outline):
    return [Elevation(b,outline[i],outline[(i+1)%len(outline)]) for i in range(len(outline))]


def rectangle(cx,cy,w,d,cut=0):
    x,X,y,Y=cx-w/2,cx+w/2,cy-d/2,cy+d/2
    if not cut:
        return [(x,y),(X,y),(X,Y),(x,Y)]
    return [(x+cut,y),(X-cut,y),(X,y+cut),(X,Y-cut),(X-cut,Y),(x+cut,Y),(x,Y-cut),(x,y+cut)]


def window_material(p,rng,style,base):
    # IGUs tend to be bought in one batch. More variation comes from interior
    # blinds and reflected structures than from arbitrarily tinted panels.
    if style=='office':
        tone=base if rng.random()<.80 else min(7,max(0,base+rng.choice((-1,1))))
    else:
        tone=rng.choice((2,2,3,3,4,6))
    return p['pane'+str(tone)]


def planter(side,u,v,z,w,p,seed):
    rng=Random(seed)
    side.box(u,v,z+.22,w,.69,.44,p['celadon'])
    side.box(u,v,z+.448,w-.08,.60,.027,p['coal'])
    for i in range(max(3,round(w*2.0))):
        c=u-w/2+.14+(w-.28)*rng.random()
        off=v+rng.uniform(-.16,.16)
        ht=rng.uniform(.18,.44)
        for j in range(6):
            a=(j+rng.random()*.45)*pi/3
            reach=rng.uniform(.12,.23)
            b=side.at(c,off,z+.44)
            stem=(c+cos(a)*reach,off+sin(a)*reach)
            mid=(c+cos(a)*reach*.65,off+sin(a)*reach*.65)
            normal=(-sin(a)*.040,cos(a)*.040)
            pts=[b,side.at(mid[0]+normal[0],mid[1]+normal[1],z+.44+ht*.75),
                 side.at(*stem,z+.44+ht),side.at(mid[0]-normal[0],mid[1]-normal[1],z+.44+ht*.75)]
            side.b.face(pts,p['leaf' if j%3 else 'sage'])


def balcony(wall,u,z,w,p,seed):
    proj=1.14
    wall.box(u,proj*.46,z+.11,w,proj+.14,.22,p['bone'])
    wall.box(u,proj,z+.44,w,.12,.59,p['sand'])
    wall.box(u,proj,z+1.23,w+.07,.055,.055,p['steel'])
    for i in range(max(3,round(w/.74))+1):
        xx=u-w/2+i*w/max(3,round(w/.74))
        wall.box(xx,proj,z+.91,.043,.052,.59,p['steel'])
    for end in (-1,1):
        xx=u+end*w*.5
        wall.box(xx,proj*.5,z+.61,.09,proj,1.0,p['sill'])
        wall.box(xx,proj*.5,z+1.23,.056,proj,.055,p['steel'])
    if seed%8==0:
        planter(wall,u-.18,.70,z+.23,min(1.4,w*.6),p,seed)


def interior_bay(w,u,z,step,bw,style,p,rng):
    """Place reading tables, drafting workstations or shelving behind real glass."""
    mode=rng.randrange(5)
    if mode in (0,1) or style=='civic':
        w.box(u,-1.34,z+.83,bw*.69,.61,.082,p['wood'])
        for sign in (-1,1):
            w.box(u+sign*bw*.27,-1.34,z+.41,.077,.48,.79,p['steel'])
        if mode==0:
            w.box(u+.18,-1.40,z+1.14,.59,.071,.40,p['ink'])
            w.box(u+.18,-1.35,z+1.14,.51,.035,.32,p['pane5'])
            w.box(u+.18,-1.40,z+.91,.062,.11,.14,p['ink'])
        else:
            for j in range(3):
                w.box(u-.43+rng.uniform(-.04,.04),-1.36,z+.90+j*.055,.41,.31,.042,p['paper'])
    elif mode==2:
        w.box(u,-1.73,z+1.36,bw*.60,.22,1.86,p['wood'])
        for j in range(4):
            w.box(u,-1.53,z+.54+j*.45,bw*.63,.38,.062,p['paper'])
            for k in range(5):
                w.box(u+(k-2)*bw*.105,-1.51,z+.73+j*.45,bw*.076,.15,.29,
                      p[('green','sand','blue','sill','paper')[(j+k)%5]])
    elif mode==3:
        w.box(u,-1.71,z+1.65,bw*.57,.10,1.31,p['brass'])
        w.box(u,-1.636,z+1.65,bw*.54,.043,1.17,p['celadon'])
    if rng.random()<.32:
        w.box(u,-1.09,z+step-.14,min(1.72,bw*.58),.16,.07,p['warm'])


def occupied_storeys(b,outline,z0,floors,step,style,skin,p,rng,seed,rooms=False,entry=None):
    """Set real cladding, reveal depth, slabs, window frames and balcony rails."""
    top=z0+floors*step
    if rooms:
        x,y=outline[0]
        X,Y=outline[2]
        if entry:
            research_link.core(b,outline,z0,top,step,p,entry)
        else:
            b.box(((x+X)/2,(y+Y)/2,(top+z0)/2),(X-x-4.8,Y-y-4.8,top-z0),p['paper'])
        for h in range(floors+1):
            b.box(((x+X)/2,(y+Y)/2,z0+h*step),(X-x,Y-y,.17),p['sill'])
    else:
        extrusion(b,outline,z0,top,p['ink'])
    for index,w in enumerate(ring(b,outline)):
        off=.075
        diagonal=abs(w.ux*w.uy)>.001
        pitch={'loft':3.45,'home':3.65,'office':2.68,'civic':4.65}[style]
        bays=max(1,round(w.span/pitch))
        bw=w.span/bays
        pier={'loft':.42,'home':.37,'office':.10,'civic':.39}[style]
        masonry=p[skin]
        if rooms and skin in ('rose','clay','oxide'):
            masonry=p['brickwork']
        elif rooms and skin in ('bone','chalk','sand'):
            masonry=p['ashlar']
        glassheight={'loft':.69,'home':.67,'office':.89,'civic':.76}[style]*step
        for j in range(bays+1):
            u=-w.span/2+j*bw
            w.box(u,.16,(z0+top)/2,pier,.36,top-z0,masonry if style!='office' else p['steel'])
            if style=='office' and not diagonal and j%3==0:
                w.box(u,.37,(z0+top)/2,.16,.58,top-z0,p[skin])
        for f in range(floors):
            z=z0+step*f
            sill=(step-glassheight)*.65
            ctr=z+sill+glassheight*.5
            linklevel=entry and index==entry.side and f==1
            if linklevel:
                mid=-w.span/2+(entry.bay+.5)*bw
                assert abs(w.at(mid,0,0)[0]-entry.x)<.001
                research_link.split_sill(w,mid,.122,z+sill*.5,.28,sill,masonry)
                research_link.split_sill(w,mid,.244,z+sill,.14,.096,p['sill'])
            else:
                w.box(0,.122,z+sill*.5,w.span,.28,sill,masonry)
                w.box(0,.244,z+sill,w.span,.14,.096,p['sill'])
            w.box(0,.124,z+step-(step-sill-glassheight)*.5,w.span,.28,
                  max(.06,step-sill-glassheight),masonry)
            for j in range(bays):
                u=-w.span/2+(j+.5)*bw
                frame=bw-pier
                if linklevel and j==entry.bay:
                    research_link.doors(w,u,frame,z,step,sill,glassheight,p)
                    continue
                if rooms:
                    w.panel(u,off,ctr,frame,glassheight,p['clear'])
                    if j%2==0:
                        w.box(u-bw*.48,-1.15,z+step/2,.12,2.31,step,p['bone'])
                    if j not in (0,bays-1):
                        interior_bay(w,u,z,step,bw,style,p,rng)
                else:
                    w.panel(u,off,ctr,frame,glassheight,window_material(p,rng,style,(1,2,3,5)[seed%4]))
                if diagonal:
                    continue
                if style in ('loft','civic') or (style=='home' and j%2):
                    w.box(u+.10*frame,.135,ctr,.063,.12,glassheight,p['ink'])
                    w.box(u,.138,ctr+glassheight*.22,frame,.11,.065,p['ink'])
                if rng.random()<(.070 if style=='office' else .22):
                    drop=glassheight*rng.uniform(.23,.68)
                    w.panel(u-.014,-.08 if rooms else .091,ctr+(glassheight-drop)*.5,frame-.085,drop,p['shade'])
                    if rng.random()<.30:
                        w.box(u-.014,.113,ctr+glassheight*.5-drop,frame-.09,.041,.044,p['steel'])
                if style=='home' and j%3==(index+seed)%3 and not (f%8==6):
                    balcony(w,u,z+.055,frame-.06,p,(seed*71+j*13+f*11+index))
            if style=='civic' or (style=='loft' and f%2==1):
                w.box(0,.29,z+step-.06,w.span+.09,.60,.18,p['brass' if style=='civic' else 'sill'])
        w.box(0,.125,top+.10,w.span+.17,.38,.20,p['sill'])
    return top


def roof(b,x,y,w,d,z,p,seed,plant=True):
    rng=Random(seed)
    for wall in ring(b,rectangle(x,y,w-.15,d-.15)):
        wall.box(0,.01,z+.31,wall.span,.16,.62,p['sill'])
        wall.box(0,.014,z+.63,wall.span+.08,.21,.05,p['brass'])
    if not plant:
        return
    headw=min(w*.33,6.6)
    headd=min(d*.40,5.8)
    b.box((x,y,z+1.44),(headw,headd,2.88),p['sand'])
    b.box((x,y,z+2.98),(headw+.4,headd+.40,.22),p['sill'])
    b.box((x,y-headd*.5-.027,z+1.09),(1.02,.06,2.13),p['green'])
    for i in range(3):
        xx=x-w*.5+(i+1)*w*.16
        yy=y+d*.27
        b.box((xx,yy,z+.56),(1.9,1.04,1.03),p['steel'])
        for l in range(5):
            b.box((xx,yy-.54,z+.27+l*.15),(1.66,.075,.05),p['ink'])
        b.beam((xx,yy,z+1.07),(xx,yy,z+1.16),.37,p['ink'],16)
        b.beam((xx,yy,z+1.15),(xx,yy,z+1.17),.12,p['steel'],12)
    for j in range(2):
        hh=rng.uniform(1.1,2.1)
        xx=x+w*.29+j*.44
        b.beam((xx,y+.75,z),(xx,y+.75,z+hh),.13,p['steel'],10)
        b.beam((xx,y+.75,z+hh),(xx,y+.75,z+hh+.10),.215,p['sill'],12)


@dataclass(frozen=True)
class Lot:
    name: str
    x: float
    y: float
    w: float
    d: float
    levels: int
    skin: str
    style: str
    # Active shop front sides, in south / east / north / west order.
    uses: tuple


# Multiple buildings per block give each street a rhythm of actual party walls,
# narrow passages, residential vestibules and side windows onto service courts.
# The central market parcel is built independently by the market department.
LOTS=(
    Lot('Drapers Guild',-135,-156,29,53,4,'rose','loft',('office','service','pantry','service')),
    Lot('Dye Works',-100.6,-157,36.6,51,3,'clay','loft',('service','makers','cloth','service')),
    Lot('Spindle House',-45,-155,35,54,5,'sand','home',('home','service','tea','repair')),
    Lot('Navigation Exchange',-.6,-155.4,46,54.8,3,'bone','office',('office','office','stationer','service')),
    Lot('Eastbank Centre',80,-154,46,56,4,'green','office',('service','office','cafe','office')),
    Lot('Stone Court',123.6,-155.2,38,53,5,'chalk','home',('home','service','flowers','service')),
    Lot('Kiln Workshops',-130,-85.8,39,37.8,3,'rose','loft',('makers','service','ceramics','service')),
    Lot('Spindle Cooperative',-95,-85.8,25.2,37.8,4,'celadon','loft',('pantry','office','tea','service')),
    Lot('Estuary Clinic',74,-85.6,34,38.5,3,'bone','civic',('clinic','service','chemist','clinic')),
    Lot('Canal Hotel',120,-86,46,37.5,5,'clay','home',('hotel','service','noodles','service')),
    Lot('Tidal Studios',-127.5,-21,44,32.5,3,'sand','loft',('makers','service','gallery','service')),
    Lot('Harbour Clock House',-92.7,-20.8,20.7,32.8,3,'chalk','civic',('office','bread','clock','service')),
    Lot('Tide Exchange',-44.5,-20.8,36.4,33,4,'sand','civic',('tea','service','exchange','repair')),
    Lot('River Reading Rooms',1.6,-20.8,39.6,32.8,2,'bone','civic',('books','library','library','service')),
    Lot('Lock Offices',79,-20.8,45.5,33,3,'green','office',('office','service','coffee','office')),
    Lot('Tide Gauge Hall',123.6,-23.2,38,29.7,2,'rose','loft',('canteen','service','gallery','service')),
)


# Footprints and lifts chosen per plot. A portion of the lower quay remains
# between 15 and 30 m; towers are staggered about the approach to the bridge.
TOWERS={
    'Drapers Guild':(-136,-151,20,29,17,'office','bone'),
    'Dye Works':(-99,-163,22,29,18,'office','oxide'),
    'Spindle House':(-44.8,-154,26,30,24,'home','sand'),
    'Navigation Exchange':(-1,-158,30,37,32,'office','brass'),
    'Eastbank Centre':(78.5,-153,32,34,38,'office','celadon'),
    'Stone Court':(125,-151.5,25,37,25,'home','sill'),
    'Spindle Cooperative':(-96,-84.8,19,26,18,'office','celadon'),
    'Estuary Clinic':(74,-88.5,24,25,22,'office','chalk'),
    'Canal Hotel':(124,-88.2,32.5,25,16,'home','rose'),
    'Lock Offices':(84,-24,26,19,12,'office','green'),
}


def tower(lot,base,p,seed):
    x,y,w,d,floors,style,skin=TOWERS[lot.name]
    b=Batch()
    rng=Random(seed)
    tall=style=='office'
    step=3.94 if tall else 3.12
    cut=min(w,d)*(.14 if tall else .052)
    outline=rectangle(x,y,w,d,cut)
    first=floors if not tall else floors-max(3,floors//5)
    top=occupied_storeys(b,outline,base,first,step,style,skin,p,rng,seed)
    if lot.name=='Estuary Clinic':
        climate_frame(b,outline,base,first,step,p)
    if lot.name=='Spindle Cooperative':
        for wall in ring(b,outline):
            if wall.span<8:
                continue
            for r in (-.36,-.12,.12,.36):
                xx=wall.span*r
                wall.box(xx,.55,(base+top)/2,.21,.83,top-base,p['brass'])
    if tall:
        # Setback environmental plant floor, enclosed by individually spaced
        # vertical louvers. A narrower glazed lantern rises out of it.
        for side in ring(b,outline):
            side.box(0,.10,top+1.09,side.span,.34,2.18,p['ink'])
            blades=max(2,round(side.span/.73))
            for i in range(blades):
                u=-side.span*.5+(i+.5)*side.span/blades
                side.box(u,.34,top+1.10,.18,.46,2.05,p[skin])
        extrusion(b,outline,top+2.10,top+2.35,p['sill'])
        inset=min(2.2,w*.085)
        w-=inset*2
        d-=inset*2
        outline=rectangle(x,y,w,d,max(.65,cut-.8))
        top=occupied_storeys(b,outline,top+2.35,floors-first,step,'office',skin,p,rng,seed+13)
        for side in ring(b,outline):
            side.box(0,.17,top+.83,side.span,.30,1.66,p[skin])
            side.box(0,.36,top+1.63,side.span+.18,.32,.16,p['brass'])
        # Keep mechanical plant inside the crown's chamfered corners.
        roof(b,x,y,w*.72,d*.74,top+.08,p,seed)
        if lot.name=='Eastbank Centre':
            lantern(b,x,y,w,d,top,p)
        if lot.name=='Navigation Exchange':
            exchange_beacon(b,x,y,w,d,top,p)
    else:
        roof(b,x,y,w-2*cut,d-2*cut,top+.10,p,seed)
    obj=b.finish(lot.name+' / tower')
    obj['occupied floors above podium']=floors


def lantern(b,x,y,w,d,z,p):
    """Eastbank's four splayed ribs rise out of the perimeter megacolumns.

    An oblique open crown vents the upper plant level. The bronze wind frame
    catches the daytime habitat light as the bank turns the corner.
    """
    upper=[]
    lower=[]
    for a,bb in ((-1,-1),(1,-1),(1,1),(-1,1)):
        low=(x+a*(w*.43),y+bb*(d*.43),z+.12)
        high=(x+a*w*.32,y+bb*d*.34,z+17.5+a*5.8+bb*2.6)
        b.beam(low,high,.74,p['celadon'],8)
        upper.append(high)
        lower.append(low)
    for i,hi in enumerate(upper):
        hi2=upper[(i+1)%4]
        lo,lo2=lower[i],lower[(i+1)%4]
        b.beam(hi,hi2,.52,p['brass'],8)
        for j in range(1,8):
            t=j/8
            a=tuple(lo[k]*(1-t)+lo2[k]*t for k in range(3))
            c=tuple(hi[k]*(1-t)+hi2[k]*t for k in range(3))
            b.beam(a,c,.065,p['steel'],6)
        b.beam(lo,hi2,.19,p['green'],8)
    # A narrow weather mast and lightning conductor attach to the higher rib.
    high=max(upper,key=lambda v:v[2])
    b.beam(high,(high[0],high[1],high[2]+5.7),.092,p['brass'],10)


def climate_frame(b,outline,z0,levels,step,p):
    """The clinic tower's external triangulated frame defines patient terraces.

    Its braces join at deep transfer girders, which support maintenance decks
    and two shaded, planted patient galleries. All members bear on perimeter
    plinths at podium roof level and meet beneath the setback service storey.
    """
    ztop=z0+levels*step
    seq=(z0,z0+6*step,z0+12*step,ztop)
    for w in ring(b,outline):
        if w.span<8:
            continue
        half=w.span*.5-.50
        for sign in (-1,1):
            w.box(sign*half,.66,(ztop+z0)/2,.56,.84,ztop-z0,p['chalk'])
            w.box(sign*half,.55,z0+.58,1.25,1.7,1.16,p['sill'])
        for j,(low,high) in enumerate(zip(seq,seq[1:])):
            halfheight=(low+high)/2
            for sign in (-1,1):
                w.rod((sign*half,.80,low+.10),(0,.80,halfheight),.34,p['chalk'],10)
                w.rod((0,.80,halfheight),(sign*half,.80,high-.10),.34,p['chalk'],10)
                w.rod((sign*half,.74,halfheight-.38),(sign*half,.74,halfheight+.38),.49,p['brass'],12)
            w.rod((0,.80,halfheight-.31),(0,.80,halfheight+.31),.50,p['brass'],12)
            if j==2:
                continue
            # The west/east galleries step just beyond the diagonal exoskeleton.
            eastwest=abs(w.nx)>.9
            depth=2.34 if eastwest else .77
            w.box(0,depth*.43,high-.21,w.span,depth,.55,p['sill'])
            w.box(0,depth-.05,high+.39,w.span,.14,.64,p['celadon'])
            w.box(0,depth-.05,high+1.20,w.span,.075,.071,p['brass'])
            for k in range(10):
                xx=(k/9-.5)*w.span
                w.box(xx,depth-.05,high+.87,.070,.086,.63,p['steel'])
            if eastwest:
                for k in (-1,1):
                    planter(w,w.span*.25*k,1.47,high+.07,w.span*.27,p,111+j*7+k)


def exchange_beacon(b,x,y,w,d,z,p):
    for width,depth,h,clr in ((w*.66,d*.64,2.4,'sill'),(w*.56,d*.54,4.4,'brass'),
                              (w*.42,d*.39,3.6,'green'),(w*.28,d*.25,2.6,'brass')):
        outline=rectangle(x,y,width,depth,min(width,depth)*.18)
        extrusion(b,outline,z,z+h,p[clr])
        z+=h
    for rad,h in ((1.55,2.1),(.55,2.6),(.19,8.2)):
        b.beam((x,y,z),(x,y,z+h),rad,p['brass'],16)
        z+=h


def clerestory(b,lot,z,p):
    """Three north-light ceiling monitors project above the library reading hall."""
    for j in range(3):
        x=lot.x-11+j*10.5
        y=lot.y+.7
        span=19
        profile=[(x-3.8,z),(x+3.8,z),(x+3.8,z+3.9),(x+2.9,z+4.06)]
        pts=[(xx,y+off*span*.5,zz) for off in (-1,1) for xx,zz in profile]
        b.solid(pts,((3,2,1,0),(4,5,6,7),(0,1,5,4),(2,3,7,6),(3,0,4,7)),p['green'])
        for k in range(8):
            yy=y-span*.5+(k+.5)*span/8
            b.box((x+3.795,yy,z+1.93),(.065,span/8-.11,3.61),p['pane4'])
        b.box((x+3.82,y,z+1.91),(.15,span,.072),p['brass'])


def clock_tower(b,lot,z,p):
    """Four fitted brass clock faces on a stepped square campanile and copper dome."""
    x,y=lot.x,lot.y+6
    for width,height,color,cut in ((12.1,1.0,'sill',.50),(11.0,5.9,'chalk',.54),
                                  (11.4,.49,'sand',.55),(9.5,8.4,'bone',.76),
                                  (10.05,.50,'brass',.72),(8.9,1.1,'chalk',.70)):
        outline=rectangle(x,y,width,width,cut)
        extrusion(b,outline,z,z+height,p[color])
        if height>4:
            for wall in ring(b,outline)[::2]:
                if height<6:
                    for i in (-1,0,1):
                        wall.box(i*1.58,.074,z+height*.54,1.14,.16,3.8,p['ink'])
                        for slat in range(8):
                            wall.box(i*1.58,.193,z+1.60+slat*.40,1.02,.22,.11,p['green'])
                    continue
                cz=z+4.4
                wall.rod((0,.005,cz),(0,.35,cz),3.02,p['brass'],64)
                wall.rod((0,.34,cz),(0,.41,cz),2.83,p['ink'],64)
                wall.rod((0,.40,cz),(0,.43,cz),2.72,p['paper'],64)
                for tick in range(60):
                    a=tick*2*pi/60
                    r=2.28 if tick%5==0 else 2.53
                    wall.rod((r*sin(a),.456,cz+r*cos(a)),(2.64*sin(a),.456,cz+2.64*cos(a)),
                             .060 if tick%5==0 else .025,p['ink'],6)
                for a,h,r in ((2*pi*(4+37/60)/12,1.45,.12),(2*pi*37/60,2.12,.077)):
                    wall.rod((-.26*sin(a),.55,cz-.26*cos(a)),(h*sin(a),.55,cz+h*cos(a)),r,p['green'])
                wall.rod((0,.42,cz),(0,.65,cz),.18,p['brass'],16)
        z+=height
    shape=[(0,4.64),(.35,4.75),(.68,4.44),(1.15,4.22),(2.1,3.95),(3.45,3.33),
           (4.55,2.56),(5.48,1.60),(5.86,1.14),(6.00,1.10)]
    rings=[]
    for dz,r in shape:
        rings.append([(x+cos(a*pi/12)*r,y+sin(a*pi/12)*r,z+dz) for a in range(24)])
    for k,(low,high) in enumerate(zip(rings,rings[1:])):
        for j in range(24):
            j2=(j+1)%24
            b.face((low[j],low[j2],high[j2],high[j]),p['green'])
            if j%3==0:
                b.beam(low[j],high[j],.054,p['brass'])
    b.beam((x,y,z+5.95),(x,y,z+7.3),.78,p['green'],16)
    b.beam((x,y,z+7.25),(x,y,z+7.53),.98,p['brass'],16)
    b.beam((x,y,z+7.47),(x,y,z+9.7),.095,p['brass'],12)


def portico(w,ground,p):
    """Two-storey exchange portico. Steps are confined to the two flanks;
    the centre remains flush with the arcade and the pavement."""
    eave=ground+3.70
    for j in range(6):
        u=(j-2.5)*4.06
        w.box(u,1.49,.185,1.24,1.20,.37,p['sill'])
        for z,r,h in ((.42,.62,.13),(.56,.54,.15),(.68,.48,.12)):
            w.rod((u,1.49,z-h/2),(u,1.49,z+h/2),r,p['bone'],24)
        w.rod((u,1.49,.69),(u,1.49,eave-.77),.445,p['chalk'],24)
        for k in range(16):
            a=k*pi/8
            xx,yy=u+.424*cos(a),1.49+.424*sin(a)
            w.rod((xx,yy,.75),(xx,yy,eave-.87),.030,p['bone'],6)
        for z,r,h in ((eave-.72,.48,.18),(eave-.53,.59,.24)):
            w.rod((u,1.49,z-h/2),(u,1.49,z+h/2),r,p['chalk'],24)
        w.box(u,1.49,eave-.22,1.31,1.27,.43,p['bone'])
    for z,wid,d,ht,color in ((eave+.20,22.95,2.60,.43,'sand'),(eave+.55,23.34,2.85,.30,'chalk'),
                              (eave+.88,23.55,3.05,.55,'bone'),(eave+1.25,23.90,3.15,.19,'chalk')):
        w.box(0,.80,z,wid,d,ht,p[color])
    for j in range(44):
        w.box((j-21.5)*.54,2.30,eave+1.05,.25,.30,.25,p['chalk'])
    base=eave+1.34
    triangle=((-11.95,base),(11.95,base),(0,base+3.05))
    pts=[w.at(u,v,z) for v in (-.71,2.26) for u,z in triangle]
    w.b.solid(pts,((0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)),p['bone'])
    for sign in (-1,1):
        w.rod((sign*12.12,2.37,base),(0,2.37,base+3.14),.161,p['chalk'])
    # Bas-relief escutcheon. Wheat leaves and the three river marks are
    # attached to the tympanum, readable in raking light from the bridge.
    cz=base+1.27
    w.rod((0,2.255,cz),(0,2.39,cz),1.06,p['sand'],40)
    w.rod((0,2.39,cz),(0,2.405,cz),.91,p['bone'],40)
    for j in range(3):
        cz1=cz-.34+j*.28
        for k in range(8):
            u=-.65+k*.165
            w.rod((u,2.44,cz1+.08*sin(k*pi/4)),(u+.165,2.44,cz1+.08*sin((k+1)*pi/4)),
                  .044,p['brass'])
    for sign in (-1,1):
        w.rod((sign*.95,2.34,cz-.63),(sign*3.72,2.34,cz-.19),.053,p['sand'])
        for j in range(5):
            xx=sign*(1.45+j*.44)
            zz=cz-.29+j*.04
            w.rod((xx-sign*.26,2.33,zz-.21),(xx+sign*.23,2.33,zz+.18),.13,p['sand'])


def river_elevation(b,lot,outline,base,top,p):
    front=ring(b,outline)[2]
    if lot.name=='Tide Exchange':
        portico(front,base,p)
    if lot.name in ('Tidal Studios','Tide Exchange','Harbour Clock House','Tide Gauge Hall'):
        # Horizontal cornices turn the corners and frame single bays in relief.
        for side in ring(b,outline):
            for z,depth,h,color in ((top-.72,.51,.20,'bone'),(top-.35,.69,.14,'sill'),
                                    (top+.04,.84,.23,'chalk'),(top+.31,.52,.21,'bone')):
                side.box(0,.17,z,side.span+.42,depth,h,p[color])
            if lot.name=='Tide Exchange':
                n=max(2,round(side.span/1.25))
                for i in range(n):
                    u=(i+.5)*side.span/n-side.span*.5
                    side.box(u,.39,top-.53,.31,.25,.24,p['bone'])
    if lot.name=='River Reading Rooms':
        # Continuous winter reading gallery in bronze, with alternating opaque
        # ventilators, deep timber bookshelves and a glazed front wall.
        z=base+3.67+.24
        front.box(0,.61,z,front.span-.70,1.45,.27,p['brass'])
        front.box(0,.59,z+2.61,front.span-.66,1.49,.19,p['green'])
        for k in range(13):
            width=(front.span-1.02)/12
            u=-front.span*.5+.51+k*width
            front.box(u,1.17,z+1.34,.129,.34,2.65,p['brass'])
            if k==12:
                continue
            front.panel(u+width*.5,1.20,z+1.43,width-.13,2.12,p['clear'])
            front.box(u+width*.5,1.16,z+.31,width-.12,.20,.43,p['green'])
            if k%3==2:
                for j in range(9):
                    front.box(u+width*.5,1.25,z+.53+j*.20,width-.13,.19,.075,p['brass'])
        for sign in (-1,1):
            front.box(sign*(front.span*.5-.50),.69,z+1.45,.11,1.33,2.31,p['green'])


def mansard(b,x,y,w,d,z,h,p,dormers):
    """Standing-seam hipped zinc roof behind a retained masonry parapet."""
    lower=rectangle(x,y,w,d,.58)
    upper=rectangle(x,y,w-6.0,d-6.0,.38)
    for i,(a,c) in enumerate(zip(lower,upper)):
        j=(i+1)%len(lower)
        a2,c2=lower[j],upper[j]
        lo=(a[0],a[1],z)
        hi=(c[0],c[1],z+h)
        lo2=(a2[0],a2[1],z)
        hi2=(c2[0],c2[1],z+h)
        b.face((lo,lo2,hi2,hi),p['green'])
        n=max(2,round(hypot(a2[0]-a[0],a2[1]-a[1])/.84))
        for k in range(n):
            t=k/n
            A=tuple(lo[a]*(1-t)+lo2[a]*t for a in range(3))
            B=tuple(hi[a]*(1-t)+hi2[a]*t for a in range(3))
            b.beam(A,B,.040,p['steel'],6)
    extrusion(b,upper,z+h,z+h+.12,p['coal'])
    if dormers:
        for side in ring(b,rectangle(x,y,w,d)):
            count=max(2,round(side.span/7.6))
            for j in range(count):
                u=((j+.5)/count-.50)*side.span
                side.box(u,-1.89,z+1.94,1.92,2.45,2.72,p['sill'])
                side.box(u,-.614,z+2.17,1.46,.14,1.58,p['ink'])
                side.box(u,-.527,z+2.17,1.35,.065,1.46,p['pane3'])
                side.box(u,-.47,z+2.17,.085,.088,1.46,p['brass'])
                side.box(u,-1.82,z+3.35,2.21,2.65,.20,p['green'])


def quay_roof(b,lot,z,p):
    x,y,w,d=lot.x,lot.y,lot.w,lot.d
    if lot.name=='Tide Exchange':
        mansard(b,x,y,w-.7,d-.7,z+.42,4.45,p,True)
        # Long ridge lantern lighting the trading room. Louvered returns
        # and green cap are visible between chimney stacks from the bridge.
        b.box((x,y,z+5.78),(w*.53,4.14,1.87),p['pane3'])
        for j in range(9):
            xx=x+(j-4)*w*.53/8
            for v in (-1,1):
                b.box((xx,y+v*2.11,z+5.78),(.105,.12,1.84),p['brass'])
        b.box((x,y,z+6.79),(w*.54,4.62,.20),p['green'])
        for sign in (-1,1):
            b.box((x+sign*w*.31,y-d*.22,z+5.39),(1.8,1.45,1.70),p['clay'])
            b.box((x+sign*w*.31,y-d*.22,z+6.26),(2.06,1.70,.20),p['bone'])
    elif lot.name=='Harbour Clock House':
        mansard(b,x,y-5.9,w-.7,d*.57,z+.36,2.38,p,False)
    elif lot.name=='Tidal Studios':
        # The pottery hall occupies a converted freight shed. Three parallel
        # vaulted workshops illuminate its deep plan with long rooflights.
        for j in range(3):
            xx=x+(j-1)*w*.286
            span=w*.267
            length=d*.75
            base=z+.63
            for k in range(14):
                a0,a1=pi*k/14,pi*(k+1)/14
                x0,x1=xx+cos(a0)*span/2,xx+cos(a1)*span/2
                h0,h1=base+2.85*sin(a0),base+2.85*sin(a1)
                for sign in (-1,1):
                    yy=y+sign*length*.5
                    b.face(((x0,yy,base),(x0,yy,h0),(x1,yy,h1),(x1,yy,base)),p['rose'])
                c=p['pane4'] if k in (3,4,5) else p['green']
                b.face(((x0,y-length*.5,h0),(x0,y+length*.5,h0),(x1,y+length*.5,h1),(x1,y-length*.5,h1)),c)
                for l in range(7):
                    yy=y+(l/6-.5)*length
                    b.beam((x0,yy,h0),(x1,yy,h1),.068,p['brass'],6)
    elif lot.name=='Tide Gauge Hall':
        # Screened hydrography apparatus survives above the public galleries.
        mansard(b,x,y,w*.87,d*.77,z+.42,2.63,p,False)
        for j in (0,1):
            xx=x-4.2+j*8.4
            r=2.32 if not j else 1.76
            b.beam((xx,y,z+3.06),(xx,y,z+6.20),r,p['celadon'],24)
            for h in (3.23,4.72,6.16):
                b.beam((xx,y,z+h),(xx,y,z+h+.14),r+.12,p['steel'],24)
            b.beam((xx,y,z+6.18),(xx,y,z+6.72),r*.59,p['green'],24)
        b.beam((x-4.2,y,z+6.48),(x+4.2,y,z+6.48),.19,p['brass'],12)


def podium_terrace(b,lot,z,p,seed):
    """A shared roof room sits beside the tower on the widest available strip."""
    tx,ty,tw,td,*_=TOWERS[lot.name]
    bounds=rectangle(lot.x,lot.y,lot.w,lot.d)
    sides=ring(b,bounds)
    gaps=(ty-td/2-bounds[0][1],bounds[1][0]-tx-tw/2,
          bounds[2][1]-ty-td/2,tx-tw/2-bounds[0][0])
    idx=max(range(4),key=lambda i:gaps[i]*min(29,sides[i].span))
    w=sides[idx]
    gap=gaps[idx]
    if gap<3.9:
        return
    depth=min(gap-1.25,8.0)
    length=min(w.span-3,28)
    mid=-.86-depth/2
    for i in range(round(depth/.22)):
        n=round(depth/.22)
        w.box(0,-.86-(i+.5)*depth/n,z+.16,length,depth/n-.018,.106,p['wood'])
    for side in sides:
        divisions=max(3,round(side.span/2.55))
        side.box(0,-.09,z+1.16,side.span,.062,.062,p['steel'])
        for j in range(divisions+1):
            side.box((j/divisions-.5)*side.span,-.09,z+.86,.053,.075,.57,p['steel'])
    pergola=length*.34
    center=-length*.255
    width=min(3.65,depth-1.10)
    for a in (-1,1):
        for c in (-1,1):
            w.box(center+a*(pergola*.5-.15),mid+c*(width*.5-.12),z+1.54,.14,.14,2.70,p['brass'])
        w.box(center,mid+a*width*.5,z+2.91,pergola,.19,.29,p['green'])
    for j in range(max(7,round(pergola/.36))):
        n=max(7,round(pergola/.36))
        w.box(center+(j/(n-1)-.5)*pergola,mid,z+3.09,.12,width+.32,.17,p['wood'])
    for j in range(2):
        u=-length*.34+length*j*.19
        w.box(u,mid,z+.65,1.96,.58,.13,p['wood'])
        for a in (-1,1):
            w.box(u+a*.72,mid,z+.43,.15,.41,.43,p['steel'])
    u=length*.32
    w.box(u,mid,z+1.66,3.15,min(3.61,depth-.5),3.30,p['sand'])
    w.box(u,mid,z+3.38,3.45,min(3.85,depth-.30),.21,p['green'])
    w.box(u-1.59,mid,z+1.29,.060,1.12,2.22,p['green'])
    w.box(u-1.635,mid,z+1.63,.041,.76,.79,p['pane4'])
    planter(w,length*.02,-1.45,z+.22,min(4.7,length*.18),p,seed)
    planter(w,-length*.32,-1.45,z+.22,min(3.4,length*.14),p,seed+7)


def build():
    p=palette()
    for i,lot in enumerate(LOTS):
        seed=287+i*29
        b=Batch()
        rng=Random(seed)
        outline=rectangle(lot.x,lot.y,lot.w,lot.d)
        ground=4.95 if lot.style in ('office','civic') else 4.38
        frontage.build(b,lot,outline,ground,p,ring,rng)
        top=occupied_storeys(b,outline,ground,lot.levels,3.67 if lot.style!='home' else 3.24,
                             lot.style,lot.skin,p,rng,seed,rooms=True,entry=research_link.ENTRIES.get(lot.name))
        roof(b,lot.x,lot.y,lot.w,lot.d,top,p,seed,plant=lot.name not in TOWERS and lot.y < -42)
        if lot.name=='River Reading Rooms':
            clerestory(b,lot,top+.15,p)
        if lot.name=='Harbour Clock House':
            clock_tower(b,lot,top+.12,p)
        if lot.y>-42:
            quay_roof(b,lot,top,p)
            river_elevation(b,lot,outline,ground,top,p)
        if lot.name in TOWERS:
            podium_terrace(b,lot,top+.03,p,seed)
        obj=b.finish(lot.name+' / street building')
        obj['local plot metres']=(lot.x-lot.w*.5,lot.x+lot.w*.5,lot.y-lot.d*.5,lot.y+lot.d*.5)
        obj['street uses · S E N W']=' / '.join(lot.uses)
        if lot.name in TOWERS:
            tower(lot,top+.12,p,seed)
    research_link.build(p)
