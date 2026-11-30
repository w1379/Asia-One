"""Editable window finishes for the habitat's silver residential neighbourhoods.

Replaces the synthetic occupied-window atlases still in use and fits a daylight
reflection / tenant-occupancy response to the existing photographic office glass.
Architecture and survey UVs remain in their physically authored metres.
"""
import math
import random

import bpy
import numpy as np


PREFIX = 'Inhabited rooms / '
FINISHES = (
    'Loggias and anodised rails', 'Pearl precast and bronze casements',
    'Gallery windows and zinc fins', 'Brushed alloy and inset sash',
)


def packed_image(name, pixels):
    h, w, _ = pixels.shape
    im = bpy.data.images.new(PREFIX + name, width=w, height=h, alpha=True)
    im.colorspace_settings.name = 'Non-Color'
    im.alpha_mode = 'CHANNEL_PACKED'
    im.pixels.foreach_set(np.clip(pixels, 0., 1.).astype(np.float32).ravel())
    im.update()
    im.pack()
    return im


def occupancy(r, floors, bays, office=False):
    """Neighbouring casements share a suite, neighbours share a floor plate."""
    field = np.zeros((floors, bays))
    for f in range(floors):
        j = 0
        while j < bays:
            n = r.choice((2, 2, 3, 3, 4, 5) if not office else (3, 4, 5, 6, 8))
            zone = .5 + .21 * math.sin(f * .51 + j * .17) + .16 * math.cos(f * .19 - j * .33)
            lit = r.random() < (.20 + .41 * zone if office else .11 + .37 * zone)
            brightness = r.uniform(.44, 1.0) ** 1.5 if lit else r.uniform(.0, .052)
            for k in range(j, min(j+n, bays)):
                field[f, k] = brightness * (r.uniform(.62, 1) if r.random() < .85 else r.uniform(.08, .30))
            j += n
    return field


def residential(style):
    # 108–155 m per tile, individual storeys 3.3–3.55 m. The 36 px bay is
    # intentionally wide enough to preserve thin wire rails in a close crop.
    r = random.Random(6109 + 101 * style)
    n = 1152
    cell = 32
    count = n // cell
    state = occupancy(r, count, count)
    resin = np.array(((.335,.356,.354),(.400,.387,.347),(.260,.302,.302),(.322,.352,.358))[style])
    glass = np.array(((.083,.132,.151),(.105,.143,.151),(.080,.121,.138),(.091,.142,.157))[style])
    # RGB = reflectance; alpha = how much light leaves the room. The second
    # plate describes roughness, metalness and millimetre-scale external joints.
    surface = np.zeros((n,n,4), np.float32)
    relief = np.zeros((n,n,4), np.float32)
    relief[:,:,3] = 1.
    def strip(x, y, w, h, color, lum=0., rgh=.55, metal=.19, height=.64):
        x, y, w, h = int(x), int(y), int(w), int(h)
        if w <= 0 or h <= 0:return
        s = np.s_[y:y+h,x:x+w]
        surface[s] = (*color,lum)
        relief[s] = (rgh,metal,height,1)
    for row in range(count):
        y = row * cell
        for b in range(count):
            x = b * cell
            section = .94 + .04*math.sin((b//3)*1.85) + .025*math.cos(row*.5)
            clad = resin * section * r.uniform(.96,1.05)
            strip(x,y,cell,cell,clad,rgh=.55 if style==1 else .39,metal=.30 if style==1 else .48)
            # Riser below sill; weather stains collect at the fold of the slab.
            strip(x,y,cell,1,clad*.56,rgh=.67,metal=.2,height=.3)
            if style in (0,2) or b%3==1:
                strip(x,y+2,cell,1,clad*1.10,rgh=.39,height=.77)
            if b%3 == 0 or style==2:
                strip(x,y+1,1,cell-1,clad*.64,rgh=.58,height=.34)
            if style == 0:
                l,w,bt,hi = 3,26,7,21
            elif style == 1:
                l,w,bt,hi = (3,25,9,19) if b%4<2 else (5,22,9,18)
            elif style == 2:
                l,w,bt,hi = (2,28,11,15) if b%4!=0 else (5,20,11,15)
            else:
                l,w,bt,hi = (4,23,8,18) if b%3 else (5,18,8,17)
            xx=x+l; yy=y+bt
            strip(xx-1,yy-1,w+2,hi+2,clad*.32,rgh=.42,metal=.37,height=.26)
            ys,xs=np.mgrid[:hi,:w]
            u=xs/max(1,w-1);v=ys/max(1,hi-1)
            warmth=np.array(r.choice(((.47,.276,.140),(.39,.300,.213),(.46,.365,.240),
                                      (.34,.355,.303),(.39,.235,.120),(.31,.28,.225))))
            active=state[row,b]
            cutoff=r.uniform(.15,.32)
            corner=(.47+.53*np.clip((u-cutoff)*10.,0.,1.)) if b%2 else (.52+.48*np.clip((.92-u)*12.,0.,1.))
            # The ceiling and a small side wall catch the most light. The bottom
            # is the occluded floor, interrupted by the actual sash / furniture.
            a = 1.-np.clip((v - (.74-.17*u))*4,0,1)
            ceiling=np.exp(-((v-.80)/.24)**2)*(.78+.22*np.sin(u*3))
            daylight=glass*(r.uniform(.70,1.26)+.07*math.sin(b*.93+row*.34))
            reflect=(.75+.30*v+.09*np.cos(u*4+row*.7))[:,:,None]*daylight
            power=(.20+.46*ceiling+.22*a)*corner*active
            interior=reflect+power[:,:,None]*warmth
            vignette=np.minimum(np.minimum(np.clip(u*8+.56,.56,1),np.clip((1-u)*9+.64,.64,1)),
                               np.clip(v*7+.60,.60,1))
            surface[yy:yy+hi,xx:xx+w,:3]=interior*vignette[:,:,None]
            surface[yy:yy+hi,xx:xx+w,3]=power*.82
            relief[yy:yy+hi,xx:xx+w,:]=(r.uniform(.185,.255),.42,.20,1)
            # Blinds stop at different heights. Some have a narrow line of light
            # underneath, others are closed over a lamp and become translucent.
            shade=r.random()
            if shade<.57:
                drop=r.randint(3,hi-2)
                linen=np.array(r.choice(((.258,.261,.238),(.330,.294,.231),(.181,.220,.214),(.190,.177,.166))))
                for q in range(drop):
                    line=.82+.13*math.cos(q*1.92) if shade<.36 else .87
                    strip(xx,yy+hi-q-1,w,1,linen*line+warmth*(active*.13),active*.085,.60,.04,.29)
            elif shade<.83:
                curtain=r.randint(3,max(3,int(w*.44)))
                for q in range(curtain):
                    folded=.72+.22*math.cos((q+.6)*1.7)
                    c=(clad*.53+warmth*active*.19)*folded
                    strip(xx+q,yy,1,hi,c,active*.10*folded,.63,.05,.29)
            # Objects appear behind glazing, never in front of its thin mullion.
            if r.random()<.42:
                chairw=r.randint(3,7);chairh=r.randint(3,5); pos=r.randint(1,max(1,w-chairw-1))
                strip(xx+pos,yy,chairw,chairh,daylight*.72+warmth*(active*.09),active*.04,.37,.20,.24)
            if active>.24 and r.random()<.44 and shade>.30:
                bar=r.randint(3,max(4,int(w*.57)))
                strip(xx+r.randint(1,max(1,w-bar-1)),yy+hi-r.randint(3,5),bar,1,
                      warmth*(.80+active*.64),.51+active*.43,.4,.04,.24)
            # Separately opening sash and a ventilating light. Most entire suites
            # have continuous glass, some with a transom over the kitchen.
            if style in (0,2) or b%4!=2:
                strip(xx+(w*2//3 if b%2 else w//2),yy,1,hi,clad*.45,rgh=.35,metal=.60,height=.50)
            if (b+row)%5==0:
                strip(xx,yy+hi-4,w,1,clad*.52,rgh=.37,metal=.6,height=.48)
            if style==0:
                # Open loggia lower infill and folding rail; spaced posts let
                # curtains behind remain visible from the bridge's shallow angle.
                strip(x+1,yy-2,cell-2,5,clad*.77,rgh=.50,metal=.36,height=.72)
                for sx in range(3,cell-2,6):
                    strip(x+sx,yy+3,1,5,clad*.51,rgh=.35,metal=.62,height=.81)
                strip(x+1,yy+7,cell-2,1,clad*1.16,rgh=.32,metal=.68,height=.88)
            elif style==2 and b%4 in (0,1):
                for sx in range(l+3,l+w,6):
                    strip(x+sx,yy,1,hi,clad*.84,rgh=.32,metal=.65,height=.86)
            else:
                strip(xx-1,yy-2,w+2,1,clad*1.15,rgh=.40,metal=.42,height=.90)
            if (b+3*row)%11==2:
                tint=clad*.79
                strip(x+cell-7,y+3,5,4,tint,rgh=.53,metal=.48,height=.80)
                strip(x+cell-6,y+4,4,1,tint*.44,rgh=.49,height=.77)
    return (packed_image(FINISHES[style]+' / finish and occupancy',surface),
            packed_image(FINISHES[style]+' / roughness, metal and reveals',relief[::2,::2].copy()))


def node(tree, kind, name, x, y):
    n=tree.nodes.new(kind);n.name=name;n.label=name;n.location=(x,y)
    return n


def take(tree, source, into):
    tree.links.new(source, into)


def multiply(tree, src, factor, label, x, y):
    n=node(tree,'ShaderNodeMath',label,x,y);n.operation='MULTIPLY'
    take(tree,src,n.inputs[0])
    if isinstance(factor,(int,float)):n.inputs[1].default_value=factor
    else:take(tree,factor,n.inputs[1])
    return n.outputs[0]


def residential_group(style, plates):
    g=bpy.data.node_groups.new(PREFIX+FINISHES[style],'ShaderNodeTree')
    g.interface.new_socket(name='Building surface',in_out='OUTPUT',socket_type='NodeSocketShader')
    out=node(g,'NodeGroupOutput','Building surface',720,100)
    g.interface.new_socket(name='Surveyed facade UV',in_out='INPUT',socket_type='NodeSocketVector')
    uv=node(g,'NodeGroupInput','Building-local facade UV',-975,350)
    scaling=node(g,'ShaderNodeVectorMath','Three original facade spans',-800,350)
    scaling.operation='MULTIPLY';scaling.inputs[1].default_value=(1/3,1/3,1.)
    take(g,uv.outputs[0],scaling.inputs[0])
    fn,phys=plates
    def image(im,label,y):
        t=node(g,'ShaderNodeTexImage',label,-590,y);t.image=im
        take(g,scaling.outputs[0],t.inputs[0]);return t
    base=image(fn,'Cladding, casements and occupied suites',430)
    info=image(phys,'Metalwork, glass and shadow joints',-95)
    split=node(g,'ShaderNodeSeparateColor','Physical channels',-310,-30);take(g,info.outputs[0],split.inputs[0])
    p=node(g,'ShaderNodeBsdfPrincipled','Apartments and weathered alloy',360,370)
    take(g,base.outputs[0],p.inputs['Base Color']);take(g,split.outputs[0],p.inputs['Roughness']);take(g,split.outputs[1],p.inputs['Metallic'])
    bump=node(g,'ShaderNodeBump','Shallow rebate at sash',-45,-140);bump.inputs['Distance'].default_value=.00010
    bump.inputs['Strength'].default_value=.26
    take(g,split.outputs[2],bump.inputs['Height']);take(g,bump.outputs[0],p.inputs['Normal'])
    source=node(g,'ShaderNodeMixRGB','Lamplight behind a blue-grey casement',0,570)
    source.inputs[0].default_value=(.50,.57,.45,.54)[style]
    source.inputs[2].default_value=((.72,.45,.235,1),(.79,.50,.26,1),
                                    (.63,.51,.35,1),(.70,.48,.29,1))[style]
    take(g,base.outputs[0],source.inputs[1]);take(g,source.outputs[0],p.inputs['Emission Color'])
    # The same flats become visible over the course of the sunset.
    v=node(g,'ShaderNodeValue','Interior light after dusk',-300,550)
    # A finished cut can be graded in place; when freshly assembled, the
    # editor remaps these native negative frames to the same five-shot timing.
    frames=(1,224,330,425,720) if bpy.context.scene.frame_end == 720 else (1,227,275,334,576)
    for f,val in zip(frames,(.47,.93,3.35,4.10,4.10)):
        v.outputs[0].default_value=val
        v.outputs[0].keyframe_insert(data_path='default_value',frame=f)
    lum=multiply(g,base.outputs[1],v.outputs[0],'Glass transmission × occupied room',25,400)
    take(g,lum,p.inputs['Emission Strength']);take(g,p.outputs[0],out.inputs[0])
    g['Dimensions']='36 floors and 36 facade bays / physically registered to original lot UVs'
    return g


def photographed():
    # UV-projected stock office textures: permanent lit interiors also appear in
    # the photographic diffuse channels, so changing only emission leaves white
    # checks in daylight. Recover their reflections underneath the occupied rooms.
    r=random.Random(402011)
    a=occupancy(r,108,120,True)
    loss=np.ones((108,120,4),np.float32)
    for ch in range(3):loss[:,:,ch]=.11+a*.89
    tenants=packed_image('Let office suites / tenant leases by floor',loss)
    count=0
    for key in ('Facade010','Facade014','Facade018A','Facade020B'):
        g=bpy.data.node_groups.get('Cladding / '+key)
        if g is None:continue
        p=next(n for n in g.nodes if n.type=='BSDF_PRINCIPLED')
        uv=next(n for n in g.nodes if n.type=='GROUP_INPUT')
        ex=p.inputs['Emission Color']
        if not ex.is_linked:continue
        source=ex.links[0].from_socket
        scale=node(g,'ShaderNodeVectorMath','Four measured office blocks',-660,-540)
        scale.operation='MULTIPLY';scale.inputs[1].default_value=(.25,.25,1.0)
        take(g,uv.outputs[0],scale.inputs[0])
        room=node(g,'ShaderNodeTexImage','Occupied suites, linked rooms',-400,-510);room.image=tenants;room.interpolation='Closest'
        take(g,scale.outputs[0],room.inputs[0])
        tx=node(g,'ShaderNodeMixRGB','Light behind the glazing',50,0);tx.blend_type='MULTIPLY';tx.inputs[0].default_value=1.
        take(g,source,tx.inputs[1]);take(g,room.outputs[0],tx.inputs[2])
        energy=node(g,'ShaderNodeVectorMath','Interior light through tint',265,-20)
        energy.operation='SCALE';energy.inputs['Scale'].default_value=(.56 if key=='Facade010' else .64)
        take(g,tx.outputs[0],energy.inputs[0]);take(g,energy.outputs[0],ex)
        if key=='Facade010':
            orig=p.inputs['Base Color'].links[0].from_socket
            thin=node(g,'ShaderNodeVectorMath','Filtered room photograph',-90,610)
            thin.operation='MULTIPLY';take(g,orig,thin.inputs[0]);take(g,room.outputs[0],thin.inputs[1])
            gl=node(g,'ShaderNodeMixRGB','Neutral low-iron grey blue',140,550)
            gl.inputs[0].default_value=.35;gl.inputs[1].default_value=(.085,.118,.133,1)
            take(g,thin.outputs[0],gl.inputs[2]);take(g,gl.outputs[0],p.inputs['Base Color'])
            p.inputs['Metallic'].default_value=.50
        count+=1
    return count


def build():
    s=bpy.context.scene
    if s.get('Revision / occupied rooms'):return
    materials=(('District / Aluminium loggias',0),('District / Porcelain and champagne bronze',1),
               ('District / Perforated zinc bays',2),('District / Recessed oxidised steel',2),
               ('City / Brushed silver housing',3),('City / Steel cassette housing',2),('City / Pearl ceramic apartments',1),
               ('City / Warm aluminium terraces',0),('City / Smoked glass civic tower',2),('City / Curtain-wall offices',3))
    groups={}
    cnt=0
    for name,style in materials:
        m=bpy.data.materials.get(name)
        if not m:continue
        g=m.node_tree
        out=next(n for n in g.nodes if n.type=='OUTPUT_MATERIAL')
        sock=out.inputs['Surface']
        while sock.is_linked and sock.links[0].from_node.type=='ADD_SHADER':
            sock=sock.links[0].from_node.inputs[0]
        if not sock.is_linked or sock.links[0].from_node.type!='BSDF_PRINCIPLED':continue
        if style not in groups:groups[style]=residential_group(style,residential(style))
        uv=node(g,'ShaderNodeUVMap','Real-scale architecture UV',-280,500)
        rs=node(g,'ShaderNodeGroup',FINISHES[style],10,430);rs.node_tree=groups[style]
        take(g,uv.outputs[0],rs.inputs[0]);take(g,rs.outputs[0],sock)
        cnt+=1
    photos=photographed()
    s['Revision / occupied rooms']=1
    print('OCCUPIED ROOMS:',cnt,'residential materials and',photos,'photographic cladding systems;',len(groups)*1296,'authored room bays.',flush=True)
