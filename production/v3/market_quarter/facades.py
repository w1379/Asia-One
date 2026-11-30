"""The shopfronts and occupied upper elevations of four existing market towers.

The source buildings are a single Ed. III city mesh. Each addition is fitted to
the actual four vertices of its wall, including the narrowing of a tall tower
as its floors approach the cylinder axis. All modelling dimensions are metres.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

from market_quarter.common import Batch, collection, material


class Wall:
    def __init__(self, source, index):
        polygon = source.data.polygons[index]
        low_a, low_b, high_b, high_a = (
            source.matrix_world @ source.data.vertices[i].co for i in polygon.vertices)
        bottom = (low_a + low_b) / 2
        top = (high_a + high_b) / 2
        along = (low_a-low_b).normalized()
        vertical = (top-bottom).normalized()
        outward = vertical.cross(along).normalized()
        self.matrix = Matrix([v * .001 for v in (along, outward, vertical)]).transposed().to_4x4()
        self.matrix.translation = bottom
        self.lo = (low_a-low_b).length * 1000
        self.hi = (high_a-high_b).length * 1000
        self.height = (top-bottom).length * 1000
        if polygon.normal.dot(outward) < .99:
            raise ValueError(f'Expected an outward-facing tower wall at polygon {index}')

    def span(self, z):
        return self.lo + (self.hi-self.lo)*z/self.height


def palette():
    p = {}
    for key, name, color, rough, metal, grain in (
        ('limestone', 'shell limestone', (.49,.45,.36), .74, .01, .26),
        ('tile', 'smoke green fired ceramic', (.138,.231,.192), .32, .08, .10),
        ('copper', 'anodised red bronze', (.40,.205,.116), .37, .65, .14),
        ('metal', 'satin champagne alloy', (.42,.405,.315), .36, .72, .18),
        ('green', 'bottle green powder coat', (.066,.145,.126), .43, .36, .16),
        ('dark', 'manganese window frames', (.056,.067,.063), .39, .57, 0),
        ('oak', 'oiled ash casework', (.49,.31,.15), .60, .04, .14),
        ('felt', 'ochre acoustic backing', (.46,.245,.113), .83, 0, .11),
        ('linen', 'linen wall panels', (.65,.59,.47), .77, .02, .09),
        ('jacket', 'green book cloth', (.14,.278,.219), .70, .02, 0),
        ('red', 'vermilion book cloth', (.47,.143,.097), .65, .03, 0),
        ('navy', 'indigo book cloth', (.079,.144,.195), .72, .01, 0),
        ('pages', 'book paper edges', (.65,.58,.42), .76, .01, 0),
        ('leaf', 'evergreen leaves', (.11,.206,.106), .65, .02, .07),
        ('leaf_tip', 'new leaf tips', (.20,.283,.141), .63, .03, .09),
    ):
        p[key] = material(name, color, rough, metal, grain)
    for key, color, strength in (
        ('strip', (.96,.76,.48), 4.0), ('opal', (.90,.78,.60), 1.05),
        ('ink', (.82,.79,.64), .36),
    ):
        mat = material('shop ' + key, color, .38, .05)
        shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        shader.inputs['Emission Color'].default_value = (*color, 1)
        shader.inputs['Emission Strength'].default_value = strength
        p[key] = mat
    # A single laminated sheet preserves parallax into each projecting shop.
    # Fresnel controls the stronger skyline reflection at a grazing angle.
    glass = material('shopfront clear laminate', (.67,.78,.75), .1, .04)
    nodes, links = glass.node_tree.nodes, glass.node_tree.links
    if not nodes.get('Glazing Fresnel'):
        output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
        fresnel = nodes.new('ShaderNodeFresnel')
        fresnel.name = 'Glazing Fresnel'
        fresnel.inputs['IOR'].default_value = 1.50
        reflection = nodes.new('ShaderNodeBsdfGlossy')
        reflection.inputs['Roughness'].default_value = .085
        clear = nodes.new('ShaderNodeBsdfTransparent')
        clear.inputs['Color'].default_value = (.95,.979,.967,1)
        mix = nodes.new('ShaderNodeMixShader')
        links.new(fresnel.outputs[0],mix.inputs[0])
        links.new(clear.outputs[0],mix.inputs[1])
        links.new(reflection.outputs[0],mix.inputs[2])
        links.new(mix.outputs[0],output.inputs['Surface'])
    p['glass'] = glass
    return p


def inscription(wall, text, pos, size, ink):
    curve = bpy.data.curves.new(text, 'FONT')
    curve.body = text
    curve.font = bpy.data.fonts['Noto Sans JP Bold']
    curve.size = size
    curve.space_character = 1.10
    curve.resolution_u = 5
    curve.align_x = 'CENTER'
    curve.align_y = 'CENTER'
    curve.materials.append(ink)
    obj = bpy.data.objects.new('Market lettering / ' + text, curve)
    collection().objects.link(obj)
    # From outside, the wall's positive U points to the viewer's left.
    orientation = Matrix(((-1,0,0),(0,0,1),(0,1,0))).to_4x4()
    obj.matrix_world = wall.matrix @ Matrix.Translation(pos) @ orientation


def wash(wall, pos, width, power):
    light = bpy.data.lights.new('Shop concealed ceiling wash', 'AREA')
    light.shape = 'RECTANGLE'
    light.size = .001*width
    light.size_y = .0011
    light.energy = power*.000001
    light.color = (1.0,.83,.65)
    obj = bpy.data.objects.new(light.name, light)
    collection().objects.link(obj)
    # Light dimensions above are in scene kilometres. Only the rotation and
    # translated position are inherited from the metre-scaled facade frame.
    obj.rotation_euler = wall.matrix.to_quaternion().to_euler()
    obj.location = wall.matrix @ Vector(pos)


def bookcase(b, x, width, p, rng):
    b.box((x,.46,1.65), (width,.39,2.66), p['oak'])
    for shelf in range(4):
        z = .40+shelf*.63
        b.box((x,.72,z), (width,.61,.065), p['dark'])
        current = x-width*.5+.08
        limit = x+width*.5-.08
        while current+.16 < limit:
            # Group volumes by series with the occasional larger face-out jacket.
            color = rng.choice(('jacket','red','navy','felt','linen','green'))
            faceout = rng.random() < .15
            stop = 1 if faceout else rng.randint(3,9)
            thickness = rng.uniform(.048,.084)
            height = rng.uniform(.27,.46)
            for _ in range(stop):
                w = rng.uniform(.22,.31) if faceout else thickness
                if current+w >= limit:
                    break
                h = height*rng.uniform(.93,1.04)
                y = .82+rng.uniform(-.014,.014)
                b.box((current+w/2,y,z+.035+h/2),
                      (w-.004,.095 if faceout else .256,h),p[color])
                if faceout:
                    b.box((current+w/2,y+.049,z+.035+h*.61),(w*.67,.007,.024),p['pages'])
                elif thickness>.061 and color in ('jacket','navy','red'):
                    for ratio in (.20,.74):
                        b.box((current+w/2,y+.129,z+.035+h*ratio),
                              (w*.71,.004,.008),p['pages'])
                current += w
            current += rng.uniform(.014,.085)


def book_window(b, wall, cx, spacing, ground, p, print_show):
    """Two window tables with original printed matter for a pedestrian's eye."""
    front=2.02
    def box(x,y,z,w,d,h,mat):
        b.box((cx+x,y,ground+z),(w,d,h),p[mat])
    def label(text,x,y,z,size,mat):
        inscription(wall,text,(cx+x,y,ground+z),size,p[mat])
    table=spacing*.76
    box(0,front,1.02,table,.89,.083,'oak')
    box(0,front-.02,.39,table-.12,.65,.052,'green')
    for x in (-table*.45,table*.45):
        for y in (front-.32,front+.32):
            box(x,y,.53,.058,.066,1.0,'dark')
    def print_face(xc,y,base,w,h,pts,mat,offset=0):
        b.face([(cx+xc+(u-.5)*w,y+offset,ground+base+v*h) for u,v in pts],p[mat])
    def book(xc,y,w,h,color,title,pattern):
        base=1.075
        box(xc,y-.027,base+h/2,w+.018,.084,h+.015,'pages')
        box(xc,y+.022,base+h/2,w+.032,.016,h+.026,color)
        box(xc,y-.078,base+h/2,w+.032,.014,h+.026,color)
        box(xc+w*.50,y-.026,base+h/2,.025,.119,h+.028,color)
        # Powder-coated wire easel seen from either side of the glass.
        for dx in (-w*.29,w*.29):
            b.beam((cx+xc+dx,y-.27,ground+base),(cx+xc+dx,y-.07,ground+base+h*.65),
                   .008,p['metal'])
        face=y+.034
        for j in range(3):
            d=.24+j*.068
            print_face(xc,face,base,w,h,((.15,d),(.67,d+.14*pattern),
                       (.85,d+.12*pattern),(.33,d-.024)), 'oak' if j%2 else 'pages',j*.003)
        label(title,xc,face+.013,base+h*.79,h*.15,'linen')
    if print_show:
        # A hinged floor easel displays a two-colour woodcut. Its title is
        # above the skyline and legible from the opposite pavement.
        u = -.48
        y = 1.65
        base = 1.17
        w,h = 1.10,1.51
        for dx in (-.38,.38):
            b.beam((cx+u+dx,y+.02,ground+1.07),(cx+u+dx*.46,y-.24,ground+2.71),.029,p['oak'])
        b.beam((cx+u,y-.54,ground+1.07),(cx+u,y-.23,ground+2.63),.029,p['oak'])
        box(u,y,base+h*.50,w+.06,.058,h+.06,'oak')
        box(u,y+.043,base+h*.50,w,.023,h,'pages')
        v=y+.061
        def poster(pts,mat,k):
            print_face(u,v,base,w,h,pts,mat,k*.003)
        poster(((.09,.19),(.91,.19),(.91,.71),(.09,.71)),'jacket',1)
        poster([(.64+.15*math.cos(i*math.tau/44),.53+.109*math.sin(i*math.tau/44))
                for i in range(44)],'felt',2)
        for k,(a,height) in enumerate(((.09,.22),(.26,.34),(.42,.18),(.60,.27),(.76,.15))):
            poster(((a,.19),(a,.19+height),(a+.12,.215+height),
                    (a+.12,.19)), 'navy' if k%2 else 'green',3+k)
        for k in range(4):
            base_y=.204+k*.013
            poster(((.11,base_y),(.88,base_y+.101),(.88,base_y+.111),(.11,base_y+.010)),
                   'pages',8+k)
        label('弧城版画展',u,v+.026,base+h*.845,.199,'navy')
        label('THE CURVED CITY',u,v+.026,base+h*.753,.087,'navy')
        label('Paper Works  /  Market Books',u,v+.038,base+h*.108,.051,'navy')
        book(.64,2.13,.34,.49,'red','印本',1)
    else:
        book(-.89,1.92,.37,.52,'navy','水岸',1)
        book(.88,1.79,.38,.54,'jacket','南岸',-1)
        # The centre folio is opened across a shallow sloping cradle. Each
        # leaf rises over the binding and curls down toward the fore-edge.
        def page(side,u,v,layer=0):
            crown=.044*math.sin(math.pi*u)-.078*u
            return (cx+side*(.011+u*.42),2.40-v*.42,
                    ground+1.27+v*.29+crown+layer)
        for side in (-1,1):
            corners=[page(side,u,v) for u,v in ((0,0),(1,0),(1,1),(0,1))]
            b.solid([tuple(Vector(q)-Vector((0,0,.037))) for q in corners]+corners,
                    ((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)),p['felt'])
            for segment in range(12):
                a,bb=segment/12,(segment+1)/12
                b.face([page(side,a,0),page(side,bb,0),page(side,bb,1),page(side,a,1)],p['pages'])
            for row in range(10):
                v=.17+row*.057
                a=.11
                end=.55 if row%4==1 else .83
                if side==1 and row>3:
                    continue
                b.face([page(side,a,v,.003),page(side,end,v,.003),
                        page(side,end,v+.009,.003),page(side,a,v+.009,.003)],p['navy'])
            if side==1:
                for k in range(4):
                    u=.19+k*.145
                    b.face([page(1,u,.42,.004),page(1,u+.10,.42,.004),
                            page(1,u+.10,.56+.05*k,.004),page(1,u,.56+.05*k,.004)],
                           p['jacket'] if k%2 else p['felt'])
        for dx in (-.22,.22):
            b.beam((cx+dx,1.99,ground+1.079),(cx+dx,1.99,ground+1.50),.015,p['metal'])
            b.beam((cx+dx,2.40,ground+1.079),(cx+dx,2.40,ground+1.20),.015,p['metal'])
    # A stack of matching catalogues with visible paper edges under the tabletop.
    for j in range(5):
        box(-.58+j*.009,front-.012*j,.423+.049*j,.37,.29,.042,'pages')
        box(-.58+j*.009,front-.012*j,.446+.049*j,.39,.30,.009,'navy')


def planter(b, x, y, z, width, p, rng):
    b.box((x,y,z+.29),(width,.73,.58),p['green'])
    b.box((x,y,z+.56),(width-.13,.61,.085),p['dark'])
    for k in range(max(3,round(width*2.7))):
        xx = x - width*.45 + k*width*.9/max(1,round(width*2.7)-1)
        high = rng.uniform(.40, .80)
        for j in range(5):
            a = j*math.tau/5 + rng.uniform(-.27,.27)
            dx,dy = math.cos(a),math.sin(a)
            tip = (xx+dx*.26, y+dy*.22, z+.62+high*rng.uniform(.70,1.0))
            root = (xx, y, z+.54)
            mid = (xx+dx*.20, y+dy*.16, z+.65+high*.40)
            w = rng.uniform(.08,.15)
            b.face([root,(mid[0]+dy*w,mid[1]-dx*w,mid[2]),tip,mid],p['leaf'])
            b.face([root,mid,tip,(mid[0]-dy*w,mid[1]+dx*w,mid[2])],p['leaf_tip'])


def display_case(b, x, width, p, rng):
    # Low, glass-fronted bakery case: individual trays, loaves and labels.
    b.box((x,1.38,.43),(width,1.01,.82),p['tile'])
    b.box((x,1.41,.87),(width+.08,1.08,.12),p['metal'])
    b.box((x,1.41,1.50),(width+.10,1.10,.075),p['oak'])
    b.face([(x-width/2,1.93,.94),(x+width/2,1.93,.94),
            (x+width/2,1.93,1.46),(x-width/2,1.93,1.46)],p['glass'])
    count = max(2,round(width/.85))
    for side in (-1,1):
        b.box((x+side*width*.50,1.93,1.20),(.037,.040,.59),p['metal'])
    for i in range(count):
        cx = x + (i+.5-count/2)*width/count
        b.box((cx,1.41,.956),(width/count-.075,.75,.045),p['dark'])
        for j in range(4):
            xx = cx+(.18 if j%2 else -.18)
            yy = 1.40+(.18 if j//2 else -.18)
            # Four longitudinal rings model the domed, tapered end of each loaf.
            pts=[]
            for offset, scale in ((-.16,.25),(-.10,.92),(.09,1.0),(.16,.30)):
                for k in range(8):
                    a = math.pi*k/7
                    pts.append((xx+offset,yy+.11*scale*math.cos(a),.98+.13*scale*math.sin(a)))
            loops=[tuple(reversed(range(8))),tuple(range(24,32))]
            loops.extend((8*r+k,8*(r+1)+k,8*(r+1)+k+1,8*r+k+1)
                         for r in range(3) for k in range(7))
            b.solid(pts,loops,p[rng.choice(('oak','felt'))])
        b.box((cx,1.84,1.01),(.19,.025,.094),p['linen'])


def shop(wall, name, kind, offset, sidewalk, p):
    b = Batch()
    rng = random.Random(name)
    width = min(30.0, wall.lo*.67)
    depth = 2.90
    # The source podium starts at 1.60 m. The stone foundation reaches the
    # plaza surface, including the lower paving on the circumferential side.
    ground = sidewalk
    shop_floor = ground+.12
    x = offset
    tint = p['green'] if kind in ('books','lobby') else p['copper']
    b.box((x,depth/2,shop_floor-.18),(width+.35,depth+.48,.36),p['limestone'])
    b.box((x,.16,shop_floor+2.1),(width,.28,4.20),p['linen'] if kind!='food' else p['felt'])
    b.box((x,depth/2,shop_floor+4.12),(width+.36,depth+.52,.30),p['oak'])
    for sign in (-1,1):
        b.box((x+sign*(width*.50-.11),depth*.50,shop_floor+2.06),
              (.22,depth,4.10),p['tile'])
    # The entry sits 0.8 m behind the shop windows; two glass returns enclose it.
    bays = 7
    spacing = (width-.45)/bays
    entry = 2 if kind in ('books','atelier') else 4
    front = depth-.055
    for i in range(bays):
        cx = x+(i+.5-bays/2)*spacing
        cy = front-.78 if i==entry else front
        for end in (-1,1):
            xx = cx+end*(spacing/2-.014)
            b.box((xx,cy,shop_floor+2.0),(.084,.15,4.0),p['dark'])
            if i==entry:
                b.face([(xx,cy,shop_floor+.08),(xx,front,shop_floor+.08),
                        (xx,front,shop_floor+3.96),(xx,cy,shop_floor+3.96)],p['glass'])
        b.face([(cx-spacing*.5,cy,shop_floor+.10),(cx+spacing*.5,cy,shop_floor+.10),
                (cx+spacing*.5,cy,shop_floor+3.94),(cx-spacing*.5,cy,shop_floor+3.94)],p['glass'])
        b.box((cx,cy,shop_floor+2.91),(spacing,.11,.09),p['metal'])
        if i == entry:
            for door in (-1,1):
                xx = cx+door*.092
                b.box((xx,cy+.14,shop_floor+1.14),(.031,.045,.62),p['metal'])
                for zz in (.90,1.37):
                    b.box((xx,cy+.083,shop_floor+zz),(.037,.132,.036),p['metal'])
            b.box((cx,cy,shop_floor+1.46),(.065,.13,2.90),p['dark'])
            b.box((cx,cy,shop_floor+.065),(spacing,.13,.10),p['metal'])
            # A second set of doors closes the vestibule at the structural
            # wall; its sight windows and push bars read through the outer glazing.
            b.box((cx,.334,shop_floor+1.45),(spacing*.78,.14,2.90),p['dark'])
            for side in (-1,1):
                xx=cx+side*spacing*.19
                b.box((xx,.42,shop_floor+1.44),(spacing*.368,.072,2.77),tint)
                b.box((xx,.472,shop_floor+1.82),(spacing*.274,.045,1.35),p['dark'])
                b.box((xx,.501,shop_floor+1.82),(spacing*.25,.025,1.27),p['opal'] if kind=='books' else p['tile'])
                b.box((xx,.55,shop_floor+1.02),(spacing*.29,.088,.052),p['metal'])
        elif kind == 'books':
            bookcase(b,cx,spacing*.80,p,rng)
            if i in (1,3):
                book_window(b,wall,cx,spacing,shop_floor,p,i==1)
            elif i in (0,4,6):
                b.box((cx,1.81,shop_floor+.85),(spacing*.69,.70,.10),p['oak'])
                for side in (-1,1):
                    b.box((cx+side*spacing*.24,1.81,shop_floor+.44),(.09,.52,.81),p['dark'])
                    b.box((cx+side*.40,1.83,shop_floor+.93),(.31,.38,.063),p[rng.choice(('navy','jacket','red'))])
        elif kind == 'food':
            display_case(b,cx,spacing*.79,p,rng)
            for level in (2.03,2.64):
                b.box((cx,.42,level),(spacing*.78,.66,.09),p['oak'])
                for n in range(6):
                    h = rng.uniform(.21,.44)
                    b.box((cx+(n-2.5)*spacing*.11,.47,level+.045+h/2),(.18,.20,h),
                          p[rng.choice(('linen','jacket','red','oak'))])
        elif kind == 'atelier':
            # Backlit frames and timber stretching tables in a print workshop.
            t = .70 if i%2 else .54
            b.box((cx,.35,2.05),(spacing*t,.12,1.96),p['dark'])
            b.box((cx,.423,2.05),(spacing*t-.14,.035,1.80),p['linen'])
            for j in range(3):
                b.box((cx+(j-1)*.25,.45,2.0+math.sin(i+j)*.17),(.19,.026,.65+j*.22),
                      p[('felt','jacket','navy')[j]])
        elif i in (0,3,6):
            planter(b,cx,1.13,shop_floor,spacing*.62,p,rng)
        if i != entry:
            b.box((cx,.95,shop_floor+3.91),(spacing*.76,.15,.065),p['strip'])
    for k in range(3):
        cx = x+(k-1)*width*.30
        wash(wall,(cx,1.48,shop_floor+3.84),width*.24,130 if kind=='books' else 103)
    # The awning covers the entry and one side bay. Cantilever rods return to
    # concrete above the fascia instead of terminating in empty space.
    door_x = x+(entry+.5-bays/2)*spacing
    awning = spacing*2.70
    b.box((door_x,front+.57,shop_floor+3.54),(awning,2.26,.17),tint)
    b.box((door_x,front+1.68,shop_floor+3.53),(awning,.095,.23),p['metal'])
    b.box((door_x,front+1.37,shop_floor+3.445),(awning*.86,.087,.04),p['strip'])
    for xx in (door_x-awning*.41,door_x+awning*.41):
        b.beam((xx,.15,shop_floor+5.36),(xx,front+1.48,shop_floor+3.64),.047,p['dark'])
        b.box((xx,.10,shop_floor+5.37),(.23,.18,.35),p['metal'])
    b.box((x,front-.01,shop_floor+4.62),(width+.31,.35,.90),tint)
    b.box((x,front+.18,shop_floor+5.045),(width+.35,.09,.085),p['metal'])
    inscription(wall,name,(x,front+.176,shop_floor+4.58),.86,p['ink'])
    b.finish('Market / ' + name + ' / shop fittings',wall.matrix)


def podium_return(wall, p, tint):
    """Secondary, quieter elevation beside each principal entrance."""
    b = Batch()
    w = wall.lo
    for sign in (-1,1):
        x = sign*w*.31
        b.box((x, .20, 3.91),(w*.22,.43,6.95),p['limestone'])
        b.box((x, .49, 3.82),(w*.17,.21,5.85),p['dark'])
        for slat in range(13):
            xx = x + (slat-6)*w*.0127
            b.box((xx,.66,3.81),(.135,.29,5.72),p[tint])
        b.box((x,.56,.99),(w*.188,.66,.17),p['metal'])
    b.finish('Market / podium return and ventilation screens',wall.matrix)


def terrace(b, x, z, width, depth, p, rng):
    b.box((x,depth*.48,z),(width,depth,.31),p['limestone'])
    b.box((x,depth-.13,z+.03),(width,.18,.36),p['metal'])
    # Individual glazing panels have a 7 cm gap and slender joint posts.
    count = max(3, round(width/2.25))
    for k in range(count):
        cx=x+(k+.5-count/2)*width/count
        b.face([(cx-width/count*.5+.035,depth-.12,z+.24),
                (cx+width/count*.5-.035,depth-.12,z+.24),
                (cx+width/count*.5-.035,depth-.12,z+1.18),
                (cx-width/count*.5+.035,depth-.12,z+1.18)],p['glass'])
        b.box((cx-width/count/2,depth-.12,z+.74),(.055,.077,1.16),p['dark'])
    for side in (-1,1):
        xx=x+side*(width/2-.045)
        b.box((xx,depth*.5,z+1.26),(.083,depth,.09),p['metal'])
        b.box((xx,depth-.12,z+.70),(.092,.10,1.14),p['dark'])
    b.box((x,depth-.12,z+1.26),(width+.04,.10,.09),p['metal'])
    planter(b,x+width*.23,depth*.65,z+.16,min(2.65,width*.28),p,rng)


def print_terrace(b, wall, x, z, width, depth, p):
    """Paper Works' east proofing gallery, seen from both sides of the glazing."""
    rng = random.Random(42502)
    left, right = -width*.5, width*.5
    deck = .20
    def box(u,v,h,w,d,t,mat):
        b.box((x+u,v,z+h),(w,d,t),mat)
    def rod(start,end,r,mat,n=8):
        b.beam((x+start[0],start[1],z+start[2]),
               (x+end[0],end[1],z+end[2]),r,mat,n)
    def pane(u1,u2,v,h1,h2,mat):
        b.face([(x+u1,v,z+h1),(x+u1,v,z+h2),
                (x+u2,v,z+h2),(x+u2,v,z+h1)],mat)
    def flat_print(u,v,h,w,design):
        # Two limited-colour architectural prints: terraces and a winter
        # garden under the inner sun. The unprinted margins remain visible.
        height = w*1.25
        box(u,v-.03,h,w+.09,.07,height+.09,p['oak'])
        pane(u-w/2,u+w/2,v+.006,h-height/2,h+height/2,p['pages'])
        def polygon(pts,layer,mat):
            b.face([(x+u+(a-.5)*w,v+.012+layer*.0018,z+h+(c-.5)*height)
                    for a,c in pts],mat)
        polygon(((.095,.16),(.905,.16),(.905,.90),(.095,.90)),0,p['felt'] if design else p['jacket'])
        sunx,suny = ((.69,.69) if design else (.32,.71))
        polygon([(sunx+.148*math.cos(j*math.tau/48),suny+.118*math.sin(j*math.tau/48))
                 for j in range(48)],1,p['pages'])
        if design:
            polygon(((.095,.16),(.095,.46),(.24,.51),(.24,.58),(.40,.62),
                     (.40,.69),(.53,.72),(.53,.16)),2,p['navy'])
            polygon(((.40,.16),(.40,.37),(.67,.44),(.67,.54),(.905,.60),(.905,.16)),3,p['jacket'])
            for j in range(6):
                y=.19+j*.025
                polygon(((.48,y),(.88,y+.10),(.88,y+.109),(.48,y+.009)),4,p['pages'])
        else:
            for j in range(4):
                low=.19-j*.011
                polygon(((.10+j*.03,low),(.40+j*.13,.42+j*.058),(.46+j*.13,.38+j*.058),
                         (.17+j*.03,low)),2+j,p['navy'] if j%2==0 else p['leaf'])
            for j in range(7):
                y=.21+j*.032
                polygon(((.095,y),(.40,y+.047),(.40,y+.057),(.095,y+.010)),7,p['linen'])
        for j in range(3):
            box(u+w*(-.32+j*.083),v+.019,h-height*.407,.052,.003,.013,
                (p['jacket'],p['felt'],p['navy'])[j])

    # Sawn paving and a narrow, removable slot channel at the perimeter.
    tiles = [material('print balcony / honed slab %d'%i,
                      tuple(c*t for c in (.339,.317,.274)),.72,.015,.052)
             for i,t in enumerate((.87,.96,1.0,1.045))]
    gap=.012
    for row in range(8):
        v0=depth*row/8
        v1=depth*(row+1)/8
        u=left
        while u<right-.007:
            end=min(right,u+(.55 if u==left and row%2 else 1.10))
            box((u+end)/2,(v0+v1)/2,deck-.019,end-u-gap,v1-v0-gap,.038,rng.choice(tiles))
            u=end
    for k in range(10):
        ww=width/10
        u=left+ww*(k+.5)
        box(u,depth-.32,deck+.004,ww-.013,.079,.012,p['metal'])
        box(u,depth-.32,deck+.011,ww-.053,.023,.004,p['dark'])
    # Retrofit covers and gaskets where the old balustrade enters the slab.
    count=max(3,round(width/2.25))
    for k in range(count+1):
        u=left+k*width/count
        box(u,depth-.12,deck+.045,.145,.16,.084,p['dark'])
        for a in (-.05,.05):
            rod((u+a,depth-.164,deck+.084),(u+a,depth-.164,deck+.102),.012,p['metal'],6)
    for end in (left+.05,right-.05):
        for j in range(2):
            v0=.28+j*(depth-.51)/2
            v1=v0+(depth-.51)/2-.06
            b.face([(x+end,v0,z+.30),(x+end,v1,z+.30),
                    (x+end,v1,z+1.17),(x+end,v0,z+1.17)],p['glass'])
            box(end,v0, .75,.05,.055,1.02,p['metal'])
    # A 1.65 m deep workshop vitrine projects beyond the retained structural
    # wall. A full-height reveal and sliding entrance break the glazed plane.
    wall_end=width*.45
    box(0,.16,2.0,wall_end*2,.28,3.66,p['linen'])
    box(0,.84,.26,wall_end*2+.09,1.69,.13,p['oak'])
    box(0,.86,3.76,wall_end*2+.16,1.76,.13,p['linen'])
    for end in (-wall_end,wall_end):
        box(end,.85,2.03,.155,1.74,3.42,p['green'])
    bay=2*wall_end/5
    for i in range(5):
        u=(i-2)*bay
        front=1.08 if i==1 else 1.66
        for k in (-1,1):
            at=u+k*bay*.5
            box(at,front,1.99,.060,.095,3.52,p['dark'])
            if i==1:
                b.face([(x+at,front,z+.32),(x+at,1.66,z+.32),
                        (x+at,1.66,z+3.71),(x+at,front,z+3.71)],p['glass'])
        pane(u-bay/2,u+bay/2,front,.33,3.70,p['glass'])
        box(u,front,.36,bay,.083,.10,p['dark'])
        box(u,front,2.88,bay,.09,.060,p['dark'])
        if i==1:
            box(u,front,1.59,.069,.095,2.48,p['green'])
            box(u,front-.005,2.79,bay,.13,.122,p['metal'])
            for off in (-.105,.105):
                rod((u+off,front+.13,1.08),(u+off,front+.13,1.70),.017,p['metal'])
                for high in (1.13,1.65):
                    rod((u+off,front+.025,high),(u+off,front+.13,high),.014,p['dark'])
            box(u,front+.06,.327,bay-.15,.19,.018,p['metal'])
            box(u,.32,2.40,.69,.05,.25,p['green'])
            inscription(wall,'Print room',(x+u,.351,z+2.40),.142,p['ink'])
        else:
            flat_print(u,.326,2.08,1.08 if i%2 else .93,i%2)
            if i in (0,3,4):
                # Ash workbench with inked plate, a rubber brayer and stacked
                # proofs fanned at different depths on the drying surface.
                box(u,.86,1.14,bay*.74,.79,.103,p['oak'])
                for k in (-1,1):
                    box(u+k*bay*.29,.86,.718,.075,.59,.74,p['dark'])
                box(u-.16,.86,1.198,.56,.43,.012,p['green'])
                for sheet in range(5):
                    box(u+.24+.015*sheet,.83+.017*sheet,1.199+.006*sheet,
                        .41,.31,.006,p['pages'])
                rod((u-.30,.88,1.256),(u-.13,.88,1.256),.045,p['navy'],14)
                for dx in (-.312,-.116):
                    rod((u+dx,.88,1.256),(u+dx,.99,1.302),.009,p['metal'])
                rod((u-.31,.99,1.302),(u-.12,.99,1.302),.009,p['metal'])
                rod((u-.215,.99,1.302),(u-.215,1.14,1.335),.025,p['oak'])
        box(u,1.01,3.65,bay*.70,.081,.042,p['strip'])
    wash(wall,(x-width*.25,1.18,z+3.57),3.1,65)
    wash(wall,(x+width*.25,1.18,z+3.57),3.1,65)
    # Cast anchorage, green fascias, exposed ash soffit and two recessed strips.
    # The outer metre of balcony is open to the cylinder overhead.
    roof=3.94
    box(0,1.56,roof,width+.16,3.18,.15,p['green'])
    box(0,3.10,roof-.07,width+.14,.13,.25,p['metal'])
    for j in range(29):
        u=left+(j+.5)*width/29
        box(u,1.56,roof-.103,width/29-.042,2.92,.075,p['oak'])
    for u in (-width*.28,width*.28):
        box(u,2.25,roof-.163,2.24,.142,.058,p['dark'])
        box(u,2.25,roof-.194,2.13,.075,.015,p['opal'])
    for k in (-1,1):
        u=k*(width*.5-.31)
        box(u,.12,4.16,.28,.25,1.03,p['dark'])
        rod((u,.21,4.57),(u,2.90,4.03),.043,p['metal'])
        for zz in (3.90,4.51):
            for uu in (-.073,.073):
                rod((u+uu,.247,zz),(u+uu,.28,zz),.020,p['metal'],6)
    # Place a folded local workshop notice beside the doors, at eye height.
    u=left+.46
    box(u,1.79,1.58,.59,.10,.79,p['green'])
    box(u,1.85,1.56,.48,.028,.66,p['pages'])
    inscription(wall,'Proofs',(x+u,1.87,z+1.72),.120,p['dark'])
    for j in range(5):
        box(u-.018,1.869,1.60-j*.052,.33 if j in (0,3) else .26,.009,.010,p['jacket'])


def fin(b, wall, frac, lo, hi, depth, width, p):
    # In the circumferential direction real upper floors are shorter. The
    # tip and foot of each folded blade follow their respective floor plates.
    pts = []
    for z in (lo,hi):
        x=frac*wall.span(z)
        pts.extend([(x-width/2,-.04,z),(x+width/2,-.04,z),
                    (x+width*.23,depth-.10,z),(x-width*.12,depth,z)])
    b.solid(pts,((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                 (2,3,7,6),(3,0,4,7)),p)


def upper(wall, design, p, variant):
    b = Batch()
    rng = random.Random(design+str(variant))
    h = wall.height
    if design == 'reading':
        # Champagne fins alternate deep and shallow. In the upper band they
        # break away from the wall in a taller, closely spaced solar screen.
        for i in range(9):
            frac = (i-4)*.106
            for za, zb in ((.017,.28),(.287,.59),(.598,.867),(.873,.995)):
                fin(b,wall,frac,h*za,h*zb,.78 if i%3 else 1.49,.31,p['metal'])
        for i in range(13):
            z=h*(.882+i*.0076)
            b.box((0,.48,z),(wall.span(z)*.92,1.08,.21),p['metal'])
    elif design == 'archive':
        # Three paired ribs concentrate at the ends of the broad facade. The
        # recess between each pair stays dark even from the roof across the lane.
        for side in (-1,1):
            for i in range(3):
                frac=side*(.302+i*.065)
                for za, zb in ((.013,.31),(.317,.636),(.643,.902),(.908,.993-i*.019)):
                    fin(b,wall,frac,h*za,h*zb,.86+i*.35,.39,p['copper'])
        for ratio in (.315,.638,.906,.971):
            z=h*ratio
            for offset in (-.53,.38):
                b.box((0,.64,z+offset),(wall.span(z)*.94,1.48,.31),p['metal'])
    elif design == 'atelier':
        # Double-height planted loggias occupy staggered corners rather than
        # forming a continuous belt around all four faces.
        for k in range(8):
            z=11+k*(h-22)/7
            side = -1 if (k//2+variant)%2 else 1
            width=wall.span(z)*(.46 if k%3 else .63)
            x=side*(wall.span(z)*.44-width/2)
            depth = 4.45 if variant==1 and k==2 else (2.7 if k%3 else 3.1)
            terrace(b,x,z,width,depth,p,rng)
            if variant==1 and k==2:
                print_terrace(b,wall,x,z,width,depth,p)
            b.box((x,.9,z+6.53),(width,1.99,.24),p['green'])
            for sign in (-1,1):
                b.box((x+sign*(width/2-.18),1.32,z+3.31),(.19,.29,6.30),p['copper'])
        for x in (-.46,.46):
            fin(b,wall,x,.8,h-.64,.84,.34,p['metal'])
    else:
        for side in (-1,1):
            for k in range(4):
                fin(b,wall,side*(.30+k*.050),1.1,h*(.995-k*.016),
                    .52+.19*k,.23,p['green'])
        for ratio in (.18,.47,.76,.895):
            z=h*ratio
            width = wall.span(z)*.50
            b.box((0,.32,z+1.83),(width,.59,3.7),p['dark'])
            for j in range(7):
                b.box((0,.76,z+.25+j*.50),(width,.62,.14),p['metal'])
            b.box((0,1.06,z-.19),(width+.37,2.23,.29),p['limestone'])
    b.finish('Market / ' + design + ' tower / external envelope',wall.matrix)


def build():
    source = next(obj for obj in bpy.context.scene.objects if obj.name.startswith('Interchange cores /'))
    p = palette()
    # First side, then return, then the four long upper walls. These IDs are
    # read from the original Edition III mesh; dimensions provide a guard
    # against fitting decoration to a different generation of city geometry.
    buildings = (
        ('Market Books','books',4178,4180,(4183,4185,4187,4189),'reading',54.61,-.21,-4.2),
        ('Loaf & Grain','food',4304,4298,(4307,4309,4311,4313),'grain',51.89,-.10,.4),
        ('Meridian Hall','lobby',4113,4111,(4118,4120,4122,4124),'archive',62.66,-.14,5.3),
        ('Paper Works','atelier',4239,4241,(4248,4250,4252,4254),'atelier',46.33,-.06,1.1),
    )
    for name,kind,front,side,uppers,design,width,sidewalk,offset in buildings:
        wall=Wall(source,front)
        if abs(wall.lo-width)>.30 or not 8.2 < wall.height < 8.6:
            raise ValueError(f'Footprint changed at {name}: {wall.lo:.2f} × {wall.height:.2f} m')
        shop(wall,name,kind,offset,sidewalk,p)
        podium_return(Wall(source,side),p,'copper' if kind in ('food','atelier') else 'green')
        for i,index in enumerate(uppers):
            upper(Wall(source,index),design,p,i)
