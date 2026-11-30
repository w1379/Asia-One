"""The surveyed produce stand, waiting bench and residents at the morning market.

Local drawings are in metres. Replace the six measured Geometry Nodes instances
only in the district edition. The original point positions and masters survive.
"""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

from market_quarter.common import Batch, collection, material

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from production.v2.promendade_finish import Mesh as SoftMesh


def replacement(kind, x, s):
    """Match the recorded point spatially, preserving orientation and point index."""
    emitter = bpy.data.objects['Street placements / ' + kind]
    theta = s / 4
    center = Vector((x, 3.9981*math.cos(theta), 3.9981*math.sin(theta)))
    vertex = min(emitter.data.vertices, key=lambda v: (v.co-center).length_squared)
    if (vertex.co-center).length > .00025:
        raise ValueError('Missing market survey point: ' + kind)
    attrs = emitter.data.attributes
    rotation = Euler(attrs['street orientation'].data[vertex.index].vector).to_matrix()
    matrix = (rotation @ Matrix.Scale(.001, 3)).to_4x4()
    matrix.translation = vertex.co
    attrs['street scale'].data[vertex.index].value = 0
    emitter.data.update()
    return matrix


def palette():
    fields = (
        ('teal', 'kiosk / glazed fern enamel', (.067,.246,.187), .43, .26, .12),
        ('dark', 'kiosk / charcoal green hardware', (.042,.081,.072), .45, .37, 0),
        ('steel', 'kiosk / brushed aluminium', (.44,.48,.455), .38, .69, .035),
        ('brass', 'kiosk / aged brass', (.39,.259,.116), .43, .6, .06),
        ('wood', 'kiosk / oiled elm', (.39,.222,.103), .61, .03, .075),
        ('pale', 'kiosk / crate wood', (.59,.40,.214), .79, .01, .06),
        ('clay', 'kiosk / terracotta pigment', (.42,.145,.067), .64, .03, .05),
        ('linen', 'kiosk / unbleached canvas', (.76,.696,.503), .88, 0, .014),
        ('greencloth', 'kiosk / bottle green canvas', (.103,.286,.205), .87, 0, .018),
        ('thread', 'kiosk / ochre binding', (.63,.367,.139), .73, .04, 0),
        ('ink', 'kiosk / printed charcoal', (.035,.056,.046), .65, .01, 0),
        ('chalk', 'kiosk / eggshell lettering', (.85,.838,.709), .66, .02, 0),
        ('stone', 'market / sawn limestone', (.41,.402,.344), .83, .03, .09),
        ('soil', 'market / potting mix', (.09,.061,.035), .94, .0, .014),
        ('bulb', 'kiosk / under-shelf opal', (.95,.84,.61), .47, .03, 0),
    )
    m = {key:material(name, rgb, rough, metal, grain)
         for key,name,rgb,rough,metal,grain in fields}
    shader = next(n for n in m['bulb'].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs['Emission Color'].default_value = (1,.86,.59,1)
    shader.inputs['Emission Strength'].default_value = 1.8
    return m


def inscription(matrix, name, words, center, right, size, mat, bold=False):
    """Print against a vertical sign. Reading direction sets which side is inked."""
    upright = Vector((0,0,1))
    right = Vector(right).normalized()
    rotation = Matrix((right,upright,right.cross(upright))).transposed().to_4x4()
    rotation.translation = Vector(center)
    data = bpy.data.curves.new('Market signs / ' + name, 'FONT')
    data.font = bpy.data.fonts.load(str(ROOT/'media'/'fonts'/'NotoSansSC-VF.ttf'),check_existing=True)
    data.body = words
    data.size = size
    if bold:
        data.offset = .006*size
    data.align_x = 'CENTER'
    data.align_y = 'CENTER'
    data.resolution_u = 5
    data.materials.append(mat)
    obj = bpy.data.objects.new(data.name, data)
    collection().objects.link(obj)
    obj.matrix_world = matrix @ rotation


def produce_crate(b, p, m, size=(.77,.57,.235)):
    x,y,z = p
    w,d,h = size
    for sx in (-1,1):
        for sy in (-1,1):
            b.box((x+sx*(w/2-.028), y+sy*(d/2-.023), z+h/2), (.052,.047,h), m['pale'])
    b.box((x,y,z+.012), (w-.053,d-.045,.024), m['wood'])
    for tier in range(3):
        zz = z+.04+tier*(h-.076)/2
        for side in (-1,1):
            b.box((x,y+side*d/2,zz), (w,.015,.056), m['pale'])
            b.box((x+side*w/2,y,zz), (.015,d-.025,.056), m['pale'])
    for yy in (y-d*.5-.008,y+d*.5+.008):
        for xx in (x-w*.5+.031,x+w*.5-.031):
            b.box((xx,yy,z+h*.50),(.022,.004,h-.012),m['dark'])


def canopy(b, m):
    width = 4.38
    length = 10
    # Each cloth panel sags between the stitched transverse seams. The curved
    # front and rear hems are modelled on both sides of the shelter.
    for panel in range(length):
        left = -width*.5 + panel*width/length
        cloth = m['greencloth'] if panel % 2 == 0 else m['linen']
        def drape(i,j):
            u = i/5
            y = -1.23+j*2.46/10
            z = 2.96 - .35*abs(y)/1.23 - .044*math.sin(math.pi*u) * (.55+.45*abs(y)/1.23)
            return (left+width*u/length, y, z)
        for i in range(5):
            for j in range(10):
                b.face([drape(i,j), drape(i+1,j), drape(i+1,j+1), drape(i,j+1)],cloth)
        for side in (-1,1):
            j = 0 if side < 0 else 10
            last = None
            for i in range(6):
                x,y,z = drape(i,j)
                lower = (x,y+side*.018,z-.103-.075*math.sin(math.pi*i/5)**.75)
                if last:
                    b.face([last[0],(x,y,z),lower,last[1]],cloth)
                    b.beam(last[1],lower,.0075,m['thread'])
                last = ((x,y,z),lower)
    for x in (-1.90,1.90):
        for y in (-1.045,1.045):
            b.box((x,y,.022),(.18,.16,.044),m['steel'])
            b.beam((x,y,.043),(x,y,2.579),.032,m['teal'],14)
            b.beam((x,y,.05),(x,y,.207),.042,m['steel'],12)
            for side in (-1,1):
                b.beam((x,y,2.19),(x+side*.29,y,2.574),.014,m['steel'])
        for hand in (-1,1):
            b.beam((x,hand*1.17,2.539),(x,0,2.879),.022,m['steel'],12)
    for y,z in ((-1.045,2.574),(0,2.909),(1.045,2.574)):
        b.beam((-2.135,y,z),(2.135,y,z),.024,m['teal'],12)


def kiosk_frame(matrix, m):
    b = Batch()
    # Chamfered toe, slatted barrel sides and inset service doors keep the
    # counter legible from the head-on and right-quarter views.
    b.box((0,0,.039), (4.02,2.22,.078),m['stone'])
    b.box((-.23,.57,.13), (2.99,.76,.11),m['dark'])
    b.box((-.23,.57,.515),(2.98,.76,.70),m['wood'])
    for i in range(24):
        x = -1.66+i*.123
        b.box((x,.958,.519),(.111,.028,.656),m['wood'] if i%5 else m['pale'])
    for side in (-1,1):
        x = -.23+side*1.497
        for i in range(6):
            b.box((x,.269+i*.12,.519),(.021,.113,.656),m['wood'])
    b.box((-.23,.57,.884),(3.062,.853,.067),m['dark'])
    b.box((-.23,.57,.926),(3.108,.873,.038),m['pale'])
    # The narrow rear cabinet leaves a working aisle behind the counter.
    b.box((-.21,-.78,.437),(3.17,.463,.70),m['teal'])
    b.box((-.21,-.78,.81),(3.23,.501,.047),m['pale'])
    for i in range(4):
        x = -1.4+i*.788
        b.box((x,-.538,.472),(.75,.021,.563),m['greencloth'])
        b.beam((x+.219,-.513,.649),(x+.329,-.513,.649),.012,m['brass'],10)
    for x in (-1.68,-.03,1.28):
        b.box((x,-.956,1.30),(.043,.033,.976),m['teal'])
    for z in (1.235,1.625):
        b.box((-.20,-.846,z),(3.07,.30,.034),m['pale'])
        for x in (-1.65,-.03,1.25):
            b.beam((x,-.96,z-.14),(x,-.726,z-.02),.012,m['brass'])
    for i in range(7):
        x = -1.42+i*.174
        for z in (1.252,1.642):
            if z>1.3 and i in (0,2,3,6):
                continue
            b.beam((x,-.83,z),(x,-.83,z+.186),.065,m['clay'] if i%3 else m['teal'],18)
            b.beam((x,-.83,z+.044),(x,-.83,z+.121),.066,m['linen'],18)
            b.beam((x,-.83,z+.179),(x,-.83,z+.204),.066,m['brass'],18)
    for n in range(5):
        b.box((.645,-.839,1.655+.024*n),(.47,.181,.022),m['linen'])
    # A mechanical counter scale, with a dial, pointer, spindle and weighing pan.
    b.box((1.066,.638,1.005),(.35,.343,.115),m['teal'])
    b.beam((1.065,.570,1.167),(1.065,.721,1.167),.136,m['teal'],32)
    b.beam((1.065,.722,1.167),(1.065,.731,1.167),.117,m['linen'],32)
    for i in range(11):
        theta = math.radians(32+i*11.6)
        def tick(r):
            return (1.065+math.cos(theta)*r,.734,1.167+math.sin(theta)*r)
        b.beam(tick(.086),tick(.106),.0025,m['ink'])
    b.beam((1.065,.739,1.167),(1.004,.739,1.230),.004,m['clay'])
    b.beam((1.065,.614,1.27),(1.065,.614,1.347),.029,m['steel'])
    b.box((1.065,.612,1.352),(.35,.31,.021),m['steel'])
    for x in (-1.222,-.362,.502):
        produce_crate(b,(x,.589,.945),m)
    for i in range(2):
        produce_crate(b,(1.61,-.498,.082+i*.281),m,(.48,.62,.275))
    canopy(b,m)
    # Enamel fascia and an end blade are readable down either aisle.
    b.box((-.04,1.021,2.258),(2.134,.051,.377),m['brass'])
    b.box((-.04,1.052,2.258),(2.093,.012,.337),m['teal'])
    for x in (-.84,.755):
        b.beam((x,1.020,2.433),(x,1.020,2.579),.012,m['brass'])
    for y in (-.34,.36):
        b.beam((1.89,y,2.443),(1.89,y,2.757),.012,m['brass'])
    b.box((1.895,.01,2.196),(.041,.87,.526),m['teal'])
    b.box((1.919,.01,1.968),(.014,.817,.019),m['thread'])
    for xx in (-1.20,-.36,.51):
        b.beam((xx,.938,1.102),(xx,.939,1.283),.0065,m['brass'])
        b.box((xx,.948,1.266),(.245,.013,.129),m['linen'])
    # The visible opal strip has a matching physical light aimed into the boxes.
    b.box((-.16,.15,2.708),(2.64,.10,.053),m['dark'])
    b.box((-.16,.15,2.675),(2.50,.073,.016),m['bulb'])
    b.finish('Market 07 / counter, canvas and packing shelves',matrix)
    right = (-1,0,0)
    inscription(matrix,'cooperative','环 城 果 蔬',(-.04,1.062,2.279),right,.641,m['chalk'],True)
    inscription(matrix,'end blade','早 市',(1.919,.01,2.219),(0,1,0),.622,m['chalk'],True)
    for x,word in ((-1.20,'番茄  4.8'),(-.36,'青梨  6.0'),(.51,'蜜橘  5.6')):
        inscription(matrix,'price '+word,word,(x,.957,1.266),right,.121,m['ink'],True)
    data = bpy.data.lights.new('Market 07 / counter light','AREA')
    data.shape = 'RECTANGLE'
    data.size, data.size_y = .00245, .00016
    data.color, data.energy = (1,.81,.61), .00009
    obj = bpy.data.objects.new(data.name,data)
    collection().objects.link(obj)
    pos = matrix @ Vector((-.16,.15,2.652))
    target = matrix @ Vector((-.13,.64,.97))
    obj.location = pos
    obj.rotation_euler = (target-pos).to_track_quat('-Z','Y').to_euler()
    obj.visible_volume_scatter = False


def local_soft(geo, name, matrix, mats):
    obj = geo.finish(name,collection(),None,mats)
    obj.matrix_world = matrix
    return obj


def fruit(matrix, m):
    rng = random.Random(47539)
    forms = SoftMesh()
    tones = []
    # Variation within each harvest stays subtle under the warm task light.
    for name,base,rough in (('tomato',(.57,.087,.035),.47),
                            ('pear',(.36,.46,.114),.58),
                            ('mandarin',(.77,.258,.038),.56)):
        for i,amount in enumerate((.80,.97,1.105)):
            rgb = tuple(c*amount for c in base)
            tones.append(material('harvest / '+name+str(i),rgb,rough,.01,.014))
    tones += [m['wood'], material('harvest / calyx',(.088,.203,.073),.82)]
    for group,cx in enumerate((-1.222,-.362,.502)):
        for layer,cols,rows in ((0,6,4),(1,5,3),(2,4,2)):
            for col in range(cols):
                for row in range(rows):
                    if layer==2 and rng.random() < (.24,.48,.32)[group]:
                        continue
                    step = (.102,.104,.098)[group]
                    x = cx + (col-(cols-1)/2)*step + rng.uniform(-.007,.007)
                    y = .589 + (row-(rows-1)/2)*step + rng.uniform(-.007,.007)
                    r = rng.uniform(.050,.056)
                    z = 1.03+layer*(.080,.106,.078)[group]
                    shade = 3*group+rng.randrange(3)
                    if group==1:
                        profile = ((-.99,.2),(-.82,.63),(-.48,.94),(-.08,1.0),(.34,.84),(.70,.57),(.98,.40),(1.1,.25))
                        height = r*1.33
                    else:
                        profile = ((-.87,.22),(-.73,.61),(-.36,.91),(0,1),(.42,.88),(.72,.64),(.84,.31),(.75,.14))
                        height = r*(.96 if group==0 else 1)
                    phase = rng.random()*math.tau
                    rings = []
                    for dz,extent in profile:
                        ring = []
                        for k in range(12):
                            a = phase+k*math.tau/12
                            radius = r*extent*(1+.033*math.sin(5*a+phase))
                            ring.append((x+radius*math.cos(a), y+radius*math.sin(a), z+dz*height))
                        rings.append(ring)
                    forms.loft(rings,shade)
                    top = z+height*profile[-1][0]
                    if group==1:
                        forms.rod((x,y,top),(x+.004,y+.001,top+.017),.0031,9,.0022,6)
                    elif group==0 and layer>0:
                        for i in range(4):
                            a = phase+i*math.pi/2
                            forms.rod((x,y,top+.001),(x+.023*math.cos(a),y+.023*math.sin(a),top+.004),.0037,10,.0012,5)
    local_soft(forms,'Market 07 / tomatoes, pears and mandarins',matrix,tones)


def bench(matrix, m):
    b = Batch()
    # Seat slats have rounded arrises, free ends and small stainless coach bolts.
    grain = [material('bench / quarter-sawn elm '+str(i),rgb,.60,.01,.064)
             for i,rgb in enumerate(((.39,.251,.131),(.34,.207,.102),(.445,.285,.144)))]
    def slat(y,z,depth,height,mat,tilt=0):
        rad = .008
        points = []
        for x in (-.984,.984):
            for sy,sz,a in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
                for j in range(4):
                    angle = math.radians(a+j*30)
                    ly = sy*(depth*.5-rad)+rad*math.cos(angle)
                    lz = sz*(height*.5-rad)+rad*math.sin(angle)
                    points.append((x, y+ly*math.cos(tilt)-lz*math.sin(tilt),
                                   z+ly*math.sin(tilt)+lz*math.cos(tilt)))
        n = len(points)//2
        loops = [tuple(reversed(range(n))),tuple(range(n,2*n))]
        loops += [(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)]
        b.solid(points,loops,mat)
    for i in range(5):
        y = -.180+i*.090
        slat(y,.472,.082,.039,grain[i%3])
        for x in (-.68,.68):
            b.beam((x,y,.49),(x,y,.492),.007,m['steel'],10)
    for i in range(3):
        slat(-.229-i*.021,.628+i*.093,.039,.084,grain[(i+1)%3],.095)
    for x in (-.68,.68):
        for y in (-.175,.175):
            b.box((x,y,.019),(.115,.089,.038),m['steel'])
            b.beam((x,y,.033),(x,y*.69,.429),.027,m['dark'],12)
        b.beam((x,-.213,.429),(x,.199,.429),.032,m['teal'],12)
        b.beam((x,-.182,.427),(x,-.309,.859),.023,m['teal'],12)
        b.beam((x,-.232,.623),(x,.041,.623),.021,m['teal'],12)
        b.beam((x,.041,.623),(x,.075,.496),.017,m['teal'],12)
    b.finish('Market 07 / elm bench with folded arm rests',matrix)


def courtyard_tree(matrix,m):
    rng = random.Random(6741)
    b = Batch()
    for height,wid,depth,mat in ((.062,1.31,.124,m['dark']),(.286,1.44,.405,m['stone']),(.501,1.48,.039,m['teal'])):
        # Four separate rim stones frame the soil surface.
        for side in (-1,1):
            b.box((0,side*(wid-.11)*.5,height),(wid,.11,depth),mat)
            b.box((side*(wid-.11)*.5,0,height),(.11,wid-.22,depth),mat)
    b.box((0,0,.46),(1.31,1.31,.05),m['soil'])
    bark = material('planter / citrus bark',(.205,.151,.085),.88,0,.026)
    shades = [material('planter / citrus leaves '+str(i),c,.53)
              for i,c in enumerate(((.060,.176,.078),(.103,.233,.099),(.144,.265,.094),(.078,.197,.087)))]
    trunk = ((0,0,.461),(-.037,.012,.85),(.027,.061,1.15),(.004,-.022,1.416))
    for i in range(3):
        b.beam(trunk[i],trunk[i+1],.058-i*.012,bark,12)
    for branch in range(11):
        a = 2.40*branch+rng.uniform(-.25,.25)
        z = .96+branch*.040
        p = Vector((.008,.018,z))
        q = Vector((.25*math.cos(a),.25*math.sin(a),z+.28))
        b.beam(p,q,.028,bark,9)
        for fork in range(5):
            t = a+rng.uniform(-.78,.78)
            r = rng.uniform(.405,.62)
            head = Vector((r*math.cos(t),r*math.sin(t),z+rng.uniform(.47,.82)))
            b.beam(q,head,.011,bark)
            for k in range(13):
                tip = head + Vector((rng.uniform(-.16,.16),rng.uniform(-.16,.16),rng.uniform(-.098,.13)))
                b.beam(head,tip,.003,bark,5)
                angle = rng.random()*math.tau
                length,width = rng.uniform(.089,.151),rng.uniform(.026,.044)
                d = Vector((math.cos(angle),math.sin(angle),rng.uniform(-.59,1)))
                w = Vector((-math.sin(angle),math.cos(angle),0))*width
                mid = tip+d*(length*.49)
                ridge = mid+Vector((0,0,.008))
                end = tip+d*length
                shade = rng.choice(shades)
                b.face([tip,mid+w,ridge],shade)
                b.face([mid+w,end,ridge],shade)
                b.face([ridge,end,mid-w],shade)
                b.face([ridge,mid-w,tip],shade)
    b.finish('Market 07 / citrus planter with grafted crown',matrix)


def face(geom, cap, tied, mats):
    skin,hair = 7,8
    geom.elliptical([(.025,0,1.362,.063,.063),(.032,0,1.445,.055,.054),
                     (.045,0,1.518,.057,.060)],skin,20)
    skull=[(.073,0,1.474,.032,.037),(.064,0,1.499,.059,.059),
           (.043,0,1.533,.089,.077),(.041,0,1.568,.096,.083),
           (.041,0,1.605,.101,.084),(.038,0,1.647,.100,.082),
           (.035,0,1.685,.084,.074),(.031,0,1.714,.049,.047)]
    geom.elliptical(skull,skin,30)
    geom.elliptical([(.142,0,1.548,.004,.010),(.147,0,1.56,.017,.015),
                     (.146,0,1.573,.019,.012),(.141,0,1.596,.009,.009),
                     (.135,0,1.614,.004,.007)],skin,12)
    lip = len(mats)
    mats.append(material('residents / lip and eye crease',(.26,.115,.086),.73))
    for side in (-1,1):
        geom.elliptical([(.029,.082*side,1.545,.011,.005),(.029,.085*side,1.572,.015,.010),
                         (.026,.079*side,1.591,.012,.005)],skin,12)
        geom.rod((.136,side*.017,1.59),(.123,side*.044,1.59),.0028,lip,.0018,8)
        geom.rod((.137,side*.018,1.604),(.124,side*.046,1.607),.0033,hair,.0018,8)
    geom.rod((.131,-.017,1.533),(.135,0,1.532),.0026,lip,.0031,8)
    geom.rod((.135,0,1.532),(.131,.017,1.533),.0031,lip,.0025,8)
    # The scalp follows the forehead high in front and the nape at the back.
    # Curved sideburns leave the ears free.
    rings=[]
    scalp=skull+[(.031,0,1.735,.006,.008)]
    for j in range(6):
        t=j/5
        ring=[]
        for i in range(32):
            a=i*math.tau/32
            bottom=1.572+.061*math.cos(a)+.009*math.sin(2*a+.54)
            z=bottom+(1.734-bottom)*t
            low,high=next((p,q) for p,q in zip(scalp,scalp[1:]) if p[2]<=z<=q[2])
            f=(z-low[2])/(high[2]-low[2])
            cx,rx,ry=[(1-f)*low[n]+f*high[n] for n in (0,3,4)]
            ring.append((cx+(rx+.006)*math.cos(a),(ry+.006)*math.sin(a),z))
        rings.append(ring)
    geom.loft(rings,hair)
    if tied:
        geom.elliptical([(-.053,.009,1.54,.020,.023),(-.067,.012,1.560,.040,.040),
                         (-.069,.012,1.594,.039,.040),(-.058,.010,1.611,.020,.022)],hair,18)
    if cap:
        geom.elliptical([(.035,0,1.649,.109,.089),(.030,0,1.676,.107,.091),
                         (.022,0,1.711,.091,.080),(.025,0,1.738,.046,.051)],9,24)
        geom.elliptical([(.12,0,1.654,.079,.085),(.121,0,1.662,.078,.085)],9,20)


def tailoring(geom,coat,shopper,clerk):
    trousers = 5 if coat in (0,4) else 6
    for side in (-1,1):
        step=(.103 if shopper else .056)*side
        px=step-.026
        y=side*.106
        # A single loft runs through each knee. The trouser cuff and sole are
        # distinct pieces with physical thickness at the original foot contact.
        geom.elliptical([(px,y,.075,.063,.054),(px+.01,y,.143,.058,.051),
                         (px+.011,y,.238,.060,.054),(.02+.072*side,y,.39,.069,.061),
                         (.028+.061*side,y,.469,.073,.067),(.005+.04*side,y*.92,.636,.093,.076),
                         (0,y*.85,.807,.098,.084),(.003,y*.78,.903,.095,.084)],trousers,16)
        geom.elliptical([(px+.030,y,.009,.130,.054),(px+.038,y,.029,.135,.059),
                         (px+.046,y,.055,.126,.059),(px+.017,y,.076,.096,.058),
                         (px-.015,y,.099,.064,.052)],10,18)
        for n in range(3):
            geom.rod((px+.036+n*.016,y-.033,.082-n*.002),
                     (px+.045+n*.016,y+.035,.081-n*.002),.0027,12,n=6)
    hem=.685 if shopper else .814
    geom.elliptical([(-.006,0,hem,.148,.194),(-.006,0,hem+.042,.156,.193),
                     (0,0,.93,.144,.17),(.012,0,1.058,.131,.159),
                     (.021,0,1.177,.145,.181),(.022,0,1.293,.141,.198),
                     (.024,0,1.365,.118,.202),(.022,0,1.395,.10,.17),
                     (.025,0,1.419,.068,.082)],coat,24)
    for side in (-1,1):
        bent = (shopper and side==-1) or (clerk and side==1)
        hand_x = .17 if bent else .048+.036*side
        hand_z = 1.078 if bent else .887
        hand_y = .194 if bent else .218
        elbow_x = .031 if bent else -.043
        geom.elliptical([(hand_x,side*hand_y,hand_z,.047,.045),
                         (hand_x-.006,side*hand_y,hand_z+.038,.049,.046),
                         ((hand_x+elbow_x)*.5,side*.222,1.102,.060,.050),
                         (elbow_x,side*.215,1.151,.064,.058),
                         (elbow_x+.012,side*.201,1.246,.075,.070),
                         (.018,side*.181,1.328,.082,.077),(.017,side*.171,1.373,.065,.064),
                         (.023,side*.160,1.402,.034,.035)],coat,18)
        geom.elliptical([(hand_x+.014,side*hand_y,hand_z-.080,.021,.015),
                         (hand_x+.014,side*hand_y,hand_z-.058,.034,.021),
                         (hand_x,side*hand_y,hand_z-.011,.034,.023),
                         (hand_x-.004,side*hand_y,hand_z+.015,.024,.020)],7,12)
        geom.rod((hand_x+.018,side*(hand_y-.012),hand_z-.011),
                 (hand_x+.040,side*(hand_y-.017),hand_z-.048),.012,7,.008,10)
        k=geom.points([(.107,.036*side,1.405),(.078,.096*side,1.412),
                       (.137,.118*side,1.326),(.147,.066*side,1.348)])
        geom.face(range(k,k+4),coat)
    for z,xx in ((1.306,.164),(1.252,.166),(1.195,.164),(1.132,.155),(1.075,.145),(.991,.148)):
        geom.rod((xx,-.001,z),(xx+.002,-.001,z),.0048,12,n=8)
    # The clerk's bib apron wraps round the torso and hangs away from the thighs.
    if clerk:
        for side in (-1,1):
            geom.rod((.164,side*.075,1.285),(.148,side*.079,1.347),.010,11,n=8)
            geom.rod((.148,side*.079,1.347),(.077,side*.081,1.414),.010,11,n=8)
        apron=[]
        for z,width,cx,depth,radius in ((.66,.136,.017,.168,.201),(.815,.147,.014,.160,.202),
                                         (.93,.144,.015,.156,.192),(1.05,.116,.021,.143,.18),
                                         (1.175,.088,.028,.155,.19),(1.288,.077,.028,.151,.20)):
            for col in range(-3,4):
                y=col*width/3
                xx=cx+depth*math.sqrt(1-(y/radius)**2)
                apron.append((xx,y,z+.007*(col/3)**2))
        k=geom.points(apron)
        for row in range(5):
            for col in range(6):
                i=k+7*row+col
                geom.face((i,i+1,i+8,i+7),11,True)
        geom.rod((.163,-.066,.934),(.175,0,.931),.0031,11,n=8)
        geom.rod((.175,0,.931),(.163,.066,.934),.0031,11,n=8)
    elif shopper:
        for side in (-1,1):
            geom.rod((.030,side*.169,1.34),(.045,side*.202,1.008),.010,11,n=8)
        geom.elliptical([(.026,.227,.764,.070,.035),(.026,.227,.794,.108,.065),
                         (.031,.227,.972,.104,.052),(.035,.227,1.002,.081,.042)],11,16)


def resident(matrix,role,coat,scale,cap=False,shopper=False,clerk=False):
    geom=SoftMesh()
    mats=list(bpy.data.objects['Tea counter / neighbour and stall keeper'].data.materials)
    tailoring(geom,coat,shopper,clerk)
    face(geom,cap,shopper,mats)
    return local_soft(geom,'Market 07 / '+role,matrix @ Matrix.Scale(scale,4),mats)


def build():
    if bpy.data.objects.get('Market 07 / counter, canvas and packing shelves'):
        return
    m = palette()
    matrix = replacement('neighbourhood produce stall',8.061262,1.037651)
    kiosk_frame(matrix,m)
    fruit(matrix,m)
    bench(replacement('sidewalk bench',8.069428,1.038681),m)
    courtyard_tree(replacement('boxwood planter',8.071049,1.034214),m)
    resident(replacement('pedestrian 2',8.063251,1.036022),'resident in ochre',2,1.026)
    resident(replacement('pedestrian 2',8.066752,1.035884),'shopper in plum coat',0,.970,shopper=True)
    resident(replacement('pedestrian 3',8.068716,1.035807),'resident in indigo',4,1.037)
    vendor = matrix @ Matrix.Translation((.50,-.079,.077)) @ Matrix.Rotation(1.44,4,'Z')
    resident(vendor,'produce clerk',1,1.014,cap=True,clerk=True)
