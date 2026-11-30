"""Residents and visitors at the South Bank Exchange, bridge and embankment.

Small linked casts use a tailored silhouette, individually posed extremities and
a turned head. Their locations are specified by activity and walkable surface.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

from market_quarter.stalls import face
from production.v2.promendade_finish import Mesh
from river_ward.common import mat, near, section, survey_matrix


def wardrobe(i, vendor):
    coats=[
        (.049,.094,.365),(.553,.135,.064),(.113,.278,.360),(.724,.641,.449),
        (.308,.064,.116),(.037,.258,.222),(.263,.167,.282),(.748,.729,.627),
        (.177,.173,.126),(.414,.134,.157),(.210,.296,.099),(.300,.425,.539),
    ]
    denims=[(.072,.096,.125),(.143,.133,.113),(.091,.118,.107),(.207,.187,.155)]
    complexions=[(.56,.33,.211),(.62,.40,.285),(.368,.21,.137),
                 (.65,.466,.331),(.437,.278,.178),(.518,.379,.286)]
    hairs=[(.052,.034,.028),(.104,.066,.044),(.029,.030,.033),(.115,.110,.101)]
    coat=coats[i%len(coats)]
    pants=denims[(i*3)%len(denims)]
    binding=tuple(c*.59 for c in coat)
    twill=tuple(min(.9,c*1.20+.025) for c in coat)
    shoe=[(.091,.057,.033),(.045,.045,.048),(.151,.113,.078),(.091,.112,.096)][i%4]
    colors=[coat,binding,twill,(.739,.696,.576),tuple(v*.55 for v in pants),pants,pants,complexions[(i*5)%6],hairs[(i+1)%4],
            (.102,.255,.192) if vendor else (.116,.176,.248),shoe,
            (.13,.261,.211) if vendor else (.337,.204,.134),(.485,.447,.344),
            (.316,.284,.20),(.66,.56,.37)]
    return [mat(f"Residents / {k}-{','.join(str(round(v,3)) for v in c)}",c,
                .56 if k==7 else .73, .16 if k==12 else .009) for k,c in enumerate(colors)]


def make_person(i, pose):
    from math import cos,sin
    b=Mesh()
    child=pose=="child"
    if child:pose="walk"
    vendor=pose=="serve"
    p=wardrobe(i,vendor)
    scale_width=[.84,1.02,.93,1.06,1.03,.88,1.10][i%7]
    lean=.036 if vendor else .012 if pose=="walk" else -.008
    stride=(.169 if pose=="walk" else .052 if pose=="wait" else .070)*(-1 if i%2 else 1)
    # Each shoe and cuff follows its own projected ankle. A single continuous
    # trouser loft passes around thigh, knee fold, calf and ankle with no seam.
    for side in (-1,1):
        aa=.343+.035*side if pose=="sit" else -side*stride
        ankle=(aa,side*.099)
        knee=(aa*.42+.043,side*.094)
        hip=(-.005,side*.082)
        rows=[(ankle[0]-.024,ankle[1],.082,.058,.049),
              (ankle[0]-.020,ankle[1],.119,.059,.051),
              (ankle[0]-.019,ankle[1],.159,.054,.047),
              (aa*.82,side*.099,.275,.066,.057),(knee[0]-.011,knee[1],.397,.069,.060),
              (knee[0]+.010,knee[1],.442,.068,.063),(knee[0],knee[1],.484,.074,.068),
              (aa*.18+.019,side*.082,.633,.089,.077),(hip[0],hip[1],.829,.096,.085),
              (hip[0],hip[1],.91,.081,.070)]
        if pose=="sit":
            b.elliptical([(aa,ankle[1],.079,.057,.051),(aa+.012,ankle[1],.155,.063,.051),
                          (aa+.024,ankle[1],.30,.070,.054),(aa+.054,ankle[1],.432,.079,.061),
                          (aa+.022,ankle[1],.498,.075,.067)],5,16)
            # Transverse ellipse sections define the bent thigh resting on the
            # seat. The underside follows its 0.48 m top without passing through.
            rings=[]
            for xx,zz,ry,rz in ((.387,.493,.069,.067),(.353,.504,.078,.069),
                                 (.20,.527,.088,.077),(.065,.547,.090,.079),(-.045,.566,.093,.079)):
                rings.append([(xx,side*.086+ry*math.cos(t),zz+rz*math.sin(t))
                              for t in (j*math.tau/16 for j in range(16))])
            b.loft(rings,5)
        else:
            # Trouser twill breaks diagonally across knee, cuff and back of
            # ankle. Different warp and weft directions catch raking daylight.
            rings=[]
            for j,(px,py,zz,rx,ry) in enumerate(rows):
                ring=[]
                for k in range(20):
                    a=math.tau*k/20
                    fold=(.011 if j in (1,2,4,5) else .003)*sin(3*a+1.15*j)*(.75+.25*cos(a))
                    ring.append((px+(rx+fold)*cos(a),py+(ry+fold*.63)*sin(a),
                                 zz+.009*sin(a+side*.83) if j>0 else zz))
                rings.append(ring)
            b.loft(rings,5)
            for j in range(1,len(rows)-2):
                k=5 if side>0 else 15
                b.rod(rings[j][k],rings[j+1][k],.0018,4,n=6)
            b.elliptical([(aa-.024,ankle[1],.094,.060,.052),
                          (aa-.023,ankle[1],.102,.061,.053),
                          (aa-.022,ankle[1],.111,.059,.051)],4,18)
        b.elliptical([(aa+.031,ankle[1],.004,.124,.048),
                      (aa+.036,ankle[1],.021,.130,.054),
                      (aa+.039,ankle[1],.047,.124,.054),
                      (aa+.019,ankle[1],.069,.104,.055),
                      (aa-.019,ankle[1],.098,.059,.052)],10,18)
        # Contrasting crepe outsole with a foxing band and heel pull.
        b.elliptical([(aa+.032,ankle[1],.006,.126,.052),
                      (aa+.038,ankle[1],.015,.132,.056),
                      (aa+.039,ankle[1],.025,.130,.056)],13 if i%3 else 3,18)
        b.rod((aa-.078,ankle[1],.065),(aa-.081,ankle[1],.094),.0058,13,n=6)
        for k in range(3):
            b.rod((aa+.048+k*.015,ankle[1]-.031,.074-.002*k),
                  (aa+.054+k*.015,ankle[1]+.031,.074-.002*k),.0031,12,n=6)
    torso_start=len(b.v)
    hem=.875 if pose=="sit" else .702 if i%4==0 else .85 if vendor else .905 if i%3 else .795
    waist=.149 if i%4==0 else .152
    body=[(0,0,hem,.151,.18*scale_width),(-.002,0,hem+.021,.154,.182*scale_width),
                  (.002,0,.960,.139,.164*scale_width),(.008,0,1.078,.123,waist*scale_width),
                  (.012+lean*.5,0,1.208,.141,.183*scale_width),(.014+lean,0,1.32,.139,.196*scale_width),
                  (.012+lean,0,1.368,.121,.193*scale_width),(.016+lean,0,1.397,.095,.152*scale_width),
                  (.026+lean,0,1.414,.066,.079)]
    rings=[]
    for row,(xx,yy,zz,rx,ry) in enumerate(body):
        ring=[]
        for k in range(36):
            a=math.tau*k/36
            # Shallow ease folds around the hem, shoulder blades and diagonally
            # under each arm. The garment hangs asymmetrically over one hip.
            fold=(.008 if row<4 else .004)*sin(6*a+row*.69+i*.51)+.004*cos(3*a-row*.45)
            ring.append((xx+(rx+fold)*cos(a),yy+(ry+fold)*sin(a),
                         zz+(.014 if row<2 else .005)*cos(a+i*.31)+.005*sin(2*a)))
        rings.append(ring)
    b.loft(rings,0)
    def seam(points,r,material):
        for a,e in zip(points,points[1:]):b.rod(a,e,r,material,n=7)
    # Topstitched hem, centre placket and a shaped back yoke. The rear of the
    # coat is as resolved as its front for the walking figures in the market.
    seam(rings[1]+[rings[1][0]],.0041,1)
    seam([r[0] for r in rings[1:]],.0052,1)
    seam([rings[5][k] for k in range(9,28)],.0036,1)
    for sy in (-1,1):
        k1,k2=(5,7) if sy>0 else (31,29)
        seam([rings[2][k1],rings[2][k2],rings[3][k2]],.0051,1)
        # Angled pocket lips at hand level on both flanks.
        seam([rings[2][k1],rings[3][k2]],.0071,2)
    if i%4 in (1,3):
        # A detachable contrasting knit collar wraps behind the neck.
        b.elliptical([(.026+lean,0,1.397,.078,.083),(.034+lean,0,1.415,.071,.077),
                      (.035+lean,0,1.43,.064,.066)],1,24)
    if i%4!=0 and not vendor:
        # Visible waistband and front fly below the jacket hem.
        b.elliptical([(0,0,.850,.101,.147*scale_width),(0,0,.874,.106,.148*scale_width)],
                     4,26)
        b.rod((.083,-.013,.789),(.099,-.012,.863),.005,4,n=6)
    for side in (-1,1):
        shoulder=(.020+lean,side*.176*scale_width,1.333)
        if vendor:
            active=side==(1 if i%2 else -1)
            elbow=(.148 if active else .040,side*(.214 if active else .193),1.09)
            hand=(.352 if active else .134,side*(.128 if active else .175),1.017 if active else .996)
        elif pose=="read" and side==1:
            elbow=(.055,.218,1.091); hand=(.255,.116,1.213)
        elif pose=="talk" and side==1:
            elbow=(.082,.222,1.11); hand=(.285,.18,1.256)
        elif pose=="carry" and side==-1:
            elbow=(.12,-.233,1.097); hand=(.191,-.192,1.08)
        elif pose=="walk":
            elbow=(-.024+side*stride*.41,side*.211,1.108)
            hand=(.033+side*stride*.81,side*.216,.877+(.027 if stride*side>0 else 0))
        elif pose=="sit":
            elbow=(.075,side*.222,1.091); hand=(.270,side*.14,.966)
        else:
            elbow=(-.039,side*.211,1.091); hand=(.033,side*.217,.875)
        # Elliptical limb lofts with an elbow gathered under the shoulder seam.
        # A high bent hand may sit above its elbow; the loft's profile follows
        # the direction of its bones rather than stacking along global height.
        s,e,h=map(Vector,(shoulder,elbow,hand))
        path=[(s+Vector((0,-side*.035,.035)),.059),(s,.078),(s.lerp(e,.48),.075),
              (s.lerp(e,.87),.064),(e,.062),(e.lerp(h,.20),.059),
              (e.lerp(h,.89),.046),(h,.044)]
        rings=[]
        short=(vendor and i%3!=1) or (not vendor and i%5==1)
        for k,(cp,rad) in enumerate(path):
            tangent=(path[min(len(path)-1,k+1)][0]-path[max(0,k-1)][0]).normalized()
            lateral=Vector((0,1,0)); fore=tangent.cross(lateral).normalized()
            across=fore.cross(tangent).normalized()
            rad*=scale_width*(.83 if short and k>3 else 1)
            rings.append([cp+fore*(rad*cos(a))+across*(rad*.95*sin(a))
                          for a in (j*2*math.pi/16 for j in range(16))])
        if short:
            b.loft(rings[:5],0)
            b.loft(rings[4:],7)
            # Short sleeves finish with a visibly folded cuff; hand and
            # forearm carry their own skin, with a slight ridge at the wrist.
            b.rod(e-(e-s).normalized()*.031,e,.066*scale_width,2,.065*scale_width,16)
        else:
            b.loft(rings,0)
            b.rod(h-(h-e).normalized()*.040,h,.047*scale_width,1,.044*scale_width,16)
        seam([rings[k][4] for k in range(1,4)],.0028,1)
        direction=(h-e).normalized()
        b.rod(h,h+direction*.048,.030*scale_width,7,.033*scale_width,14)
        palm=h+direction*.047
        for finger in range(4):
            offset=Vector(((finger-1.5)*.008,side*(finger-1.5)*.004,0))
            b.rod(palm+offset,palm+offset+direction*(.037-.005*abs(finger-1)),.008,7,.0055,8)
        thumb=h+direction*.043+Vector((.021,-side*.016,.006))
        b.rod(h+Vector((.012,-side*.014,0)),thumb,.010,7,.008,8)
        if pose=="read" and side==1:
            b.box(h.x+.041,h.y-.016,h.z+.038,.071,.113,.014,10,-.10)
        if pose=="carry" and side==-1:
            for dy in (-.045,.045):
                b.rod((h.x,h.y,h.z-.043),(h.x+.016,h.y+dy,h.z-.20),.010,11,n=8)
            b.elliptical([(h.x+.015,h.y,h.z-.51,.100,.060),
                          (h.x+.017,h.y,h.z-.46,.128,.071),
                          (h.x+.016,h.y,h.z-.22,.111,.061),
                          (h.x+.016,h.y,h.z-.20,.098,.048)],11,16)
        b.rod((.087+lean,side*.071,1.402),(.148+lean,side*.066,1.329),.011,0,n=8)
    for z,xx in ((1.283,.154+lean),(1.202,.153+lean*.5),(1.113,.144),(1.037,.144),(.959,.145)):
        b.rod((xx,-.008,z),(xx+.003,-.008,z),.0049,12,n=7)
    if vendor:
        for sy in (-1,1):
            b.rod((.164,sy*.085,1.259),(.083,sy*.070,1.403),.009,11,n=8)
        rows=[]
        for z,w,depth in ((.656,.149,.165),(.823,.152,.164),(.932,.15,.153),
                          (1.054,.121,.148),(1.167,.091,.160),(1.267,.084,.162)):
            rows.append([(.015+lean+depth*math.sqrt(1-(w*t/4/.208)**2),w*t/4,z+.006*(t/4)**2)
                         for t in range(-4,5)])
        ix=b.points(sum(rows,[]))
        for j in range(len(rows)-1):
            for k in range(8):
                n=ix+9*j+k; b.face((n,n+1,n+10,n+9),11,True)
        for sy in (-1,1):
            b.rod((.121+lean,sy*.125,.960),(.105+lean,sy*.118,1.078),.0051,2,n=7)
        b.rod((.147+lean,-.087,.948),(.177+lean,0,.942),.005,2,n=7)
        b.rod((.177+lean,0,.942),(.147+lean,.087,.948),.005,2,n=7)
    elif pose=="walk" and i%3:
        # Commuter packs and canvas satchels sit on the shoulder blades;
        # straps wrap over the shoulders and back to their lower anchors.
        b.elliptical([(-.152,0,.853,.038,.099),(-.165,0,.89,.072,.133),
                      (-.168,0,1.057,.086,.147),(-.15,0,1.243,.067,.139),
                      (-.128,0,1.285,.048,.106)],11,18)
        b.rod((-.183,-.089,1.185),(-.221,0,1.192),.007,12,n=7)
        b.rod((-.221,0,1.192),(-.183,.089,1.185),.007,12,n=7)
        for sy in (-1,1):
            for a,e in (((-.129,sy*.102,1.231),(-.048,sy*.107,1.392)),
                        ((-.048,sy*.107,1.392),(.084,sy*.099,1.388)),
                        ((.084,sy*.099,1.388),(.146,sy*.105,1.240)),
                        ((.146,sy*.105,1.240),(.078,sy*.155,.993)),
                        ((.078,sy*.155,.993),(-.128,sy*.119,.909))):
                b.rod(a,e,.0158,11,n=8)
    elif i%3==1:
        # A pale collar and a clipped transport pass break the wide coat front.
        for sy in (-1,1):
            k=b.points([(.099+lean,.042*sy,1.409),(.097+lean,.090*sy,1.388),
                        (.135+lean,.081*sy,1.337),(.148+lean,.043*sy,1.354)])
            b.face(range(k,k+4),14)
        b.box(.150+lean,-.073,1.276,.009,.053,.077,14,-.04)
    old=len(b.v)
    cap=i%6==0 or (vendor and i%3!=1)
    face(b,cap,False,p)
    if not cap and i%4 in (1,3):
        # A wedge-cut bob wraps around the ear with an asymmetrical side part.
        # Longer arcs stay behind the cheekbones, leaving the eye region free.
        hair=[]
        for step in range(6):
            t=step/5
            for j in range(29):
                a=.91+4.61*j/28
                low=1.467+.058*(.5+.5*cos(a))+.022*sin(2*a+i)
                z=low+(1.686-low)*t
                rx=.097*(.94+.14*sin(math.pi*t))
                ry=.084*(.96+.16*sin(math.pi*t))
                hair.append((.033+rx*cos(a),ry*sin(a),z))
        k=b.points(hair)
        for r in range(5):
            for j in range(28):
                n=k+29*r+j; b.face((n,n+1,n+30,n+29),8,True)
        if i%4==3:
            b.elliptical([(-.071,.006,1.395,.016,.022),(-.071,.006,1.445,.031,.031),
                          (-.078,.007,1.511,.037,.034),(-.061,.005,1.582,.027,.031)],8,16)
    if not cap and i%5==2:
        for sy in (-1,1):
            ring=[(.137-.017*(.5+.5*cos(a)),sy*(.033+.022*cos(a)),1.588+.017*sin(a))
                  for a in (j*math.tau/16 for j in range(17))]
            seam(ring,.0025,10)
            b.rod((.118,sy*.053,1.587),(.041,sy*.082,1.577),.0025,10,n=6)
        b.rod((.136,-.013,1.59),(.136,.013,1.59),.0025,10,n=6)
    # Heads turn toward a customer, companion, phone or a storefront.
    yaw=math.radians((-15,16,-6,9,-4,21,-20)[i%7])
    pitch=math.radians(11 if pose=="read" else 6 if vendor else -2 if pose=="talk" else 0)
    cy,sy=math.cos(yaw),math.sin(yaw); cp,sp=math.cos(pitch),math.sin(pitch)
    for j in range(old,len(b.v)):
        x,y,z=b.v[j]; x-=.035; z-=1.416
        if child:z*=1.18; x*=1.16; y*=1.18
        x,z=x*cp+z*sp,-x*sp+z*cp
        b.v[j]=(.035+lean+x*cy-y*sy,x*sy+y*cy,z+1.416)
    if pose=="sit":
        for j in range(torso_start,len(b.v)):
            x,y,z=b.v[j]
            b.v[j]=(x+.068*(z-.90),y,z-.357)
    mesh=bpy.data.meshes.new(f"Exchange residents / {'child' if child else pose} {i:02d}")
    mesh.from_pydata(b.v,[],b.f,shade_flat=True)
    for material in p: mesh.materials.append(material)
    mesh.polygons.foreach_set('material_index',b.mi)
    mesh.polygons.foreach_set('use_smooth',b.smooth)
    mesh.update()
    return mesh


def populate():
    from river_ward.cameras import VIEWS
    from river_ward.waterfront import bridge_z
    rng=random.Random(55703)
    templates={}
    cast=[]
    eyes=[tuple(eye) for eye,_,_ in VIEWS.values()]
    eyes.extend([(33,-78,1.65),(14,-112,1.65)])
    def add(role,pose,x,y,z,heading,i=None,height=None):
        if any(math.dist((x,y,z+.90),eye)<7 for eye in eyes):
            return
        if math.dist((x,y,z+.90),VIEWS['07 Trading floor'][0])<10.0:
            return
        i=rng.randrange(20) if i is None else i
        key=i,pose
        if key not in templates:
            templates[key]=make_person(i,pose)
        scale=height if height else rng.uniform(.91,1.08)
        ob=bpy.data.objects.new(f"South Bank / {role}",templates[key])
        section().objects.link(ob)
        ob.matrix_world=survey_matrix(x,y,z,math.radians(heading)) @ Matrix.Scale(scale,4)
        cast.append((x,y))
    # Proximity at these counters implies an actual transaction. Keep clear
    # both the opening cross-aisle and the passages between the stall banks.
    for i,cx in enumerate((-58.6,-51.8,-45.,-38.2,-31.4,-17.8,-11.,-4.2,2.6)):
        add("food hall / tenant","serve",cx+(1 if i%2 else -1)*.64,-101.77,.016,-95+(i%3)*5,i)
        if i not in (1,6):
            add("food hall / customer","carry" if i%2==1 else "read",cx+.8,-104.0,.016,87+i%3*7)
        if i%2==1:
            add("visitors inside the hall","walk",cx,-95.0,.016,3 if i%4==1 else 174)
        if i%3:
            add("second aisle / server","serve",cx+.17,-85.33,.016,-92,(i+4)%12)
            add("second aisle / customer","wait",cx+.58,-87.6,.016,90)
    # Loose groups, singly moving commuters, conversations in the sheltered
    # loggia, and a pair waiting in the receiving area for their cargo.
    groups=[
        ("commuters","walk",-48.95,-108.10,27),("commuters","carry",-46.4,-109.30,12),
        ("walking with a colleague","talk",-37.4,-108.4,165),("walking with a colleague","wait",-38.42,-108.23,-6),
        ("market visitors","walk",-25.1,-102.9,90),("market visitors","carry",-23.62,-101.9,101),
        ("office lunch break","walk",-12.34,-110.34,-15),("office lunch break","talk",-10.3,-108.91,36),
        ("dining room entrance","read",20.1,-106.61,112),("dining room entrance","walk",20.7,-95.2,94),
        ("porter","wait",-46.6,-69.8,150),("receiving clerk","talk",-47.5,-69.1,-41),
        ("commuter","walk",-52.4,-64.95,13),("commuter","read",-25.8,-65.1,70),
        ("on the avenue","walk",-33.9,-63.05,184),("on the avenue","walk",-35.1,-62.55,179),
        ("on the avenue","walk",-8.3,-63.12,5),("on the avenue","carry",14.1,-64.2,177),
        ("on Bridge Road","walk",26.1,-69.5,81),("on Bridge Road","walk",26.81,-70.6,73),
        ("on Bridge Road","read",27.15,-96.5,-35),("on Bridge Road","walk",26.5,-83.6,-91),
        ("on Bridge Road","walk",52.6,-96.8,92),("on Bridge Road","walk",53.6,-95.8,95),
        ("office colleagues","talk",53.7,-69.9,36),("office colleagues","wait",54.5,-69.2,-136),
        ("side street","carry",-64.9,-80.8,96),("side street","walk",-65.2,-92.7,85),
        ("market lane","walk",3.3,-109.6,179),("market lane","read",1.3,-108.9,32),
    ]
    for name,pose,x,y,heading in groups:
        add(name,pose,x,y,.019,heading)
    # Cross-traffic upon leaving the kitchens, and a queue at the steamers.
    # The child walks beside the adult, facing the opposite market row.
    add("shopping together","carry",-6.17,-91.74,.016,193,5,.96)
    add("shopping together / child","child",-6.90,-90.92,.016,210,2,.68)
    add("picking up lunch","read",-11.77,-88.36,.016,83,7,1.025)
    add("picking up lunch","talk",-10.88,-89.15,.016,129,0,.945)
    add("from the canteen","walk",.65,-92.06,.016,164,1,1.026)
    # Lunch-hour groups cluster near their destinations; the protected
    # crosswalk over the quiet quay road has a small stream in each direction.
    city=[
        ("waiting for the circulator","sit",-28.39,-41.48,-91),
        ("waiting for the circulator","sit",-24.37,-41.48,-89),
        ("bus shelter","read",-26.47,-42.91,-72),("bus shelter","wait",-22.7,-42.70,-94),
        ("bus shelter","carry",-29.8,-43.05,-74),("comparing the timetable","read",-30.27,-42.56,89),
        ("heading to the exchange","walk",-35.7,-39.91,11),("heading to the exchange","talk",-34.57,-39.56,16),
        ("heading to the exchange","walk",-33.43,-40.00,4),("office visitor","carry",-48.20,-39.63,174),
        ("office lobby","talk",-53.47,-40.16,39),("office lobby","wait",-52.43,-39.43,-138),
        ("office lobby","read",-6.5,-40.23,162),("library lunch break","walk",4.40,-40.07,8),
        ("library lunch break","carry",5.46,-39.56,11),("reading rooms","walk",16.4,-38.87,169),
        ("incoming staff","walk",69.63,-39.53,174),("incoming staff","talk",68.55,-39.24,169),
        ("bank visitors","walk",82.39,-40.17,7),("bank visitors","carry",83.61,-39.89,6),
        ("returning to hotel","walk",110.9,-40.51,173),("returning to hotel","read",112.3,-40.4,184),
        ("market lane south","walk",-60.84,-124.14,12),("market lane south","talk",-59.79,-123.73,8),
        ("market lane south","walk",-34.12,-124.28,174),("market lane south","carry",-35.18,-123.85,178),
        ("market lane south","read",-5.33,-125.02,52),("stationer","walk",7.31,-123.65,174),
        ("stationer","carry",8.52,-123.78,175),("arriving on Market Lane","walk",29.57,-123.81,-158),
        ("hotel arcade","walk",67.23,-110.63,6),("hotel arcade","talk",68.44,-110.15,16),
        ("hotel arcade","walk",93.2,-108.42,174),("hotel arcade","carry",92.1,-108.71,175),
        ("going to the gallery","walk",-117.08,-1.37,13),("going to the gallery","talk",-115.89,-1.10,8),
        ("talking after work","talk",-90.12,-1.64,35),("talking after work","wait",-89.20,-.97,-144),
        ("clock house","read",-81.35,-1.28,112),("from the exchange","walk",-44.69,-1.70,3),
        ("from the exchange","carry",-43.4,-1.49,6),("the river reading rooms","walk",8.50,-1.26,-4),
        ("the river reading rooms","talk",9.79,-1.19,2),("the river reading rooms","read",16.3,-2.06,84),
        ("from Lock Offices","walk",58.3,-1.85,179),("from Lock Offices","walk",59.79,-1.56,182),
        ("river gallery","carry",117.71,-2.08,174),("river gallery","walk",116.30,-1.49,181),
    ]
    for name,pose,x,y,bearing in city:
        add(name,pose,x,y,.006,bearing,height=1.06 if pose=="sit" else None)
    # Seats along the pedestrian-only granite lane share a lowered datum.
    # The straight-backed seated template requires a 0.48 m seat-to-ground.
    for x,side,variant in ((-34,-1,7),(-34,1,12),(-13,-1,14),(-8,1,2)):
        add("terrace cafe / lunch","sit",x+side*.91,-118.50,-.129,
            180 if side>0 else 0,variant,.96)
    add("news kiosk / seller","serve",-45.8,-118.64,.017,92,15)
    add("news kiosk / buying a paper","carry",-45.87,-116.65,-.124,-87,10)
    # Lunch hour traffic fans out from the public cross-aisle to the adjoining
    # offices. The central lane is pedestrian priority through this block.
    for x,y,pose,bearing,wardrobe_id in (
        (-37.2,-114.10,'walk',23,4),(-36.18,-114.53,'walk',20,12),
        (-29.6,-112.97,'carry',68,14),(-22.13,-115.84,'walk',-69,15),
        (-20.95,-115.62,'talk',-63,6),(-16.32,-117.22,'carry',166,2),
        (-8.13,-112.91,'walk',158,16),(1.4,-115.91,'walk',37,9),
        (2.31,-116.23,'carry',32,7),(11.75,-113.55,'walk',8,1),
        (22.10,-116.84,'walk',-27,10),(62.11,-115.87,'carry',103,17),
        (73.46,-114.70,'walk',85,13),(74.47,-114.95,'talk',75,4),
        (91.77,-112.98,'walk',172,8)):
        add('midday exchange',pose,x,y,-.129,bearing,wardrobe_id)
    for x,y,angle,i in ((-73.22,-40.62,0,10),(-71.35,-40.23,-8,4),(39.25,-41.11,8,3)):
        add('crossing with the avenue','walk',x,y,-.139,angle,i)
    add('research wing / colleagues','walk',74.34,-118.73,8.705,92,0)
    add('research wing / colleagues','carry',74.06,-116.64,8.705,83,3)
    # Service delivered surface points for the landscape and bridge.
    for i,x in enumerate((-87,-85.92,-48,-15,70,71.22,98,126)):
        add("reservoir walk",("walk","talk","read","carry")[i%4],x,near(x)-9.0+.14*(i%2),.32,19 if i%3 else 185)
    for x,y,angle in ((48.1,110,91),(32.1,140,-87),(32.04,139.10,-99)):
        add("on the bridge","walk",x,y,bridge_z(y)+.14,angle)
    for x,dy,who,angle,i in ((-74.8,-1.85,'read',91,10),(-75.95,-2.27,'talk',66,7),
                            (-57.45,-7.0,'walk',17,1),(-36.75,-5.14,'carry',170,9),
                            (-16.51,-2.21,'wait',87,14),(8.62,-6.73,'walk',-120,6)):
        add('lunchtime along the water',who,x,near(x)+dy,.32,angle,i)
    return cast
