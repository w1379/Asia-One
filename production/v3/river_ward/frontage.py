"""Inhabited ground floors: separately leased bays, workshops, offices and quay arcades."""
from math import cos, pi, sin

import bpy
from river_ward.common import label, point, section


TITLES={
    'Drapers Guild':('布商会馆','DRAPERS GUILD'), 'Dye Works':('染织厂','DYE WORKS'),
    'Spindle House':('梭园公寓','SPINDLE HOUSE'), 'Navigation Exchange':('航运交易所','NAVIGATION EXCHANGE'),
    'Eastbank Centre':('东岸商务中心','EASTBANK CENTRE'), 'Stone Court':('石庭公寓','STONE COURT'),
    'Kiln Workshops':('原料工坊','KILN WORKSHOPS'), 'Spindle Cooperative':('纺织合作社','SPINDLE COOPERATIVE'),
    'Estuary Clinic':('河口诊所','ESTUARY CLINIC'), 'Canal Hotel':('景河饭店','CANAL HOTEL'),
    'Tidal Studios':('旧堤工艺馆','TIDAL STUDIOS'), 'Harbour Clock House':('河务钟楼','HARBOUR CLOCK HOUSE'),
    'Tide Exchange':('航运公所','TIDE EXCHANGE'), 'River Reading Rooms':('堤岸阅览馆','RIVER READING ROOMS'),
    'Lock Offices':('船务联营楼','LOCK OFFICES'), 'Tide Gauge Hall':('水文陈列馆','TIDE GAUGE HALL'),
}


# A row is a real frontage tenancy with doors, returns and fixtures. Gentle
# changes in paint, lease width, shutters and depth make each block read apart.
USE={
    'home':('住户门厅','RESIDENTS','green','lobby'),
    'office':('商务门厅','OFFICE LOBBY','blue','lobby'),
    'hotel':('景河饭店','CANAL HOTEL','green','lobby'),
    'clinic':('河口诊疗','ESTUARY CLINIC','green','clinic'),
    'chemist':('海棠药房','HAITANG PHARMACY','green','shelf'),
    'gallery':('河岸陈列厅','QUAY GALLERY','green','gallery'),
    'clock':('河务公署','HARBOUR OFFICE','green','lobby'),
    'exchange':('航运公所','TIDE EXCHANGE','brass','lobby'),
    'library':('堤岸阅览馆','READING ROOMS','green','books'),
    'cafe':('潮生咖啡','TIDE ROASTERS','oxide','cafe'),
    'coffee':('岸线咖啡','SHORE COFFEE','green','cafe'),
    'canteen':('河工食堂','RIVER CANTEEN','blue','cafe'),
    'noodles':('一川面家','YICHUAN NOODLES','red','cafe'),
    'tea':('山岚茶室','SHANLAN TEA','green','tea'),
    'bread':('晨渡面包','FIRST FERRY BAKERY','oxide','bread'),
    'makers':('工艺合作社','WORKSHOP','blue','maker'),
    'repair':('修理所','BENCH REPAIRS','green','maker'),
    'ceramics':('青窑器作','KILN & GLAZE','oxide','pots'),
    'cloth':('边城布行','CLOTH FACTORS','green','textile'),
    'books':('弧光书局','ARC BOOKS','oxide','books'),
    'pantry':('邻里粮行','GRAIN MERCHANT','green','shelf'),
    'stationer':('机务文具','EXCHANGE STATIONERS','blue','books'),
    'flowers':('青叶花房','LEAF & STEM','green','flowers'),
    'service':('后勤入口','GOODS IN','steel','service'),
}
COMPANIONS={
    'tea':('tea','bread','cloth'), 'gallery':('gallery','books','gallery'),
    'cafe':('cafe','flowers','cafe'), 'makers':('makers','cloth','repair'),
    'bread':('bread','tea','bread'), 'pantry':('pantry','bread','cloth'),
    'ceramics':('ceramics','makers','gallery'), 'chemist':('chemist','clinic','chemist'),
    'noodles':('noodles','bread','tea'), 'repair':('repair','makers','repair'),
    'books':('books','stationer','books'), 'stationer':('stationer','coffee','books'),
    'coffee':('coffee','gallery','coffee'), 'canteen':('canteen','tea','canteen'),
}


def words(side,body,u,v,z,sz,p,role):
    name=role+' / '+body
    label(name,body,side.at(u,v,z),sz,(side.nx,side.ny,0),p)


def local_lamp(w,u,z,power,width):
    d=bpy.data.lights.new('Leasehold / display strip','AREA')
    d.energy=power*.000001
    d.color=(1,.76,.50)
    d.shape='RECTANGLE'
    d.size=width/1000
    d.size_y=.00046
    o=bpy.data.objects.new(d.name,d)
    section().objects.link(o)
    o.location=point(*w.at(u,-1.23,z))
    target=point(*w.at(u,-2.67,1.30))
    o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
    o.visible_volume_scatter=False


def blade(w,uc,z,chars,trim,p):
    center=1.05
    ht=.99*len(chars)+.76
    low=z-ht/2
    for zz in (low+.40,low+ht-.40):
        w.box(uc,.53,zz,.11,1.19,.13,p['brass'])
        w.box(uc,.00,zz,.36,.15,.43,p['steel'])
    # Thin bevelled all-round enamel box mounted at right angles to the facade.
    panel=[(-.52,low),(.52,low),(.62,low+.10),(.62,low+ht-.10),
           (.52,low+ht),(-.52,low+ht),(-.62,low+ht-.10),(-.62,low+.10)]
    verts=[w.at(uc+u,center+v,zz) for u in (-.105,.105) for v,zz in panel]
    faces=[tuple(reversed(range(8))),tuple(range(8,16))]
    faces.extend((i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8))
    w.b.solid(verts,faces,p[trim])
    for side in (-1,1):
        for j,char in enumerate(chars):
            zz=low+ht-.72-j*.99
            label('Enamel blade / '+chars+' / '+str(j),char,w.at(uc+side*.130,center,zz),1.69,
                  (w.ux*side,w.uy*side,0),p['letter'])
        for end in (-1,1):
            w.box(uc+side*.111,center+(end*.54),z,.019,.025,ht-.32,p['brass'])
        w.box(uc+side*.115,center,low+.27,.022,.61,.052,p['brass'])


BLADES={
    ('Spindle House',2):('山岚茶室','green'),
    ('Navigation Exchange',2):('航运交易所','blue'),
    ('Kiln Workshops',0):('工艺合作社','oxide'),
    ('Canal Hotel',2):('一川面家','red'),
    ('Estuary Clinic',2):('海棠药房','green'),
    ('River Reading Rooms',0):('弧光书局','oxide'),
    ('Tidal Studios',0):('工艺馆','green'),
    ('Tide Exchange',2):('航运公所','blue'),
}


def stone_arcade(w,u,step,head,p):
    """Voussoirs, keystone and deep soffit with circular intrados."""
    r=min((step-.80)*.5,(head-2.36)*.88)
    spring=head-.39-r
    n=17
    for j in range(n):
        a=j*pi/n+.003
        b=(j+1)*pi/n-.003
        outer=r+(.36 if j==n//2 else .235)
        face=[(u+r*cos(a),spring+r*sin(a)),(u+outer*cos(a),spring+outer*sin(a)),
              (u+outer*cos(b),spring+outer*sin(b)),(u+r*cos(b),spring+r*sin(b))]
        pts=[w.at(xx,v,zz) for v in (-.60,.19 if j==n//2 else .12) for xx,zz in face]
        w.b.solid(pts,((0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)),
                  p['bone' if j%3 else 'chalk'])
        # Flat masonry fills the arc up to the first-floor string course.
        z1,z2=spring+outer*sin(a),spring+outer*sin(b)
        top=head+.045
        xx,x2=u+outer*cos(a),u+outer*cos(b)
        if min(z1,z2)<top-.02:
            w.b.face([w.at(xx,.04,z1),w.at(x2,.04,z2),w.at(x2,.04,top),w.at(xx,.04,top)],p['sand'])
    for side in (-1,1):
        xx=u+side*(r+.125)
        w.box(xx,-.23,spring*.5,.23,.67,spring,p['bone'])
        w.box(xx,-.22,spring-.08,.43,.85,.18,p['chalk'])


def quay_column(w,u,h,p):
    w.box(u,-.19,.18,.90,.99,.36,p['sill'])
    w.box(u,-.19,.44,.77,.86,.16,p['chalk'])
    w.rod((u,-.19,.48),(u,-.19,h-.65),.314,p['bone'],20)
    for j in range(12):
        a=2*pi*j/12
        du,dv=cos(a)*.291,sin(a)*.291
        w.rod((u+du,-.19+dv,.60),(u+du,-.19+dv,h-.72),.029,p['chalk'],6)
    for z,wid,th in ((h-.58,.72,.16),(h-.41,.82,.19),(h-.21,.96,.18)):
        w.box(u,-.19,z,wid,wid+.08,th,p['bone'])


def workshop_contents(w,u,z,kind,avail,p,rng):
    """Fixtures occupy the rear and flanks. Keep the shop threshold clear."""
    width=min(avail-.55,3.5)
    if width<1.0:
        return
    # Local fixed rear reveal, real side jambs and contact between counter legs
    # and floor. The long wall at v=-3.24 belongs to each building service core.
    v=-2.41
    if kind in ('tea','cafe','bread','maker','pots','textile','shelf','books','flowers'):
        w.box(u,v,z+.96,width,.61,.11,p['wood'])
        for sign in (-1,1):
            w.box(u+sign*(width/2-.13),v,z+.48,.083,.52,.94,p['green'])
        w.box(u,v-.025,z+.28,width-.12,.52,.057,p['wood'])
    if kind in ('lobby','clinic'):
        w.box(u,-2.79,z+1.57,width-.20,.19,1.72,p['wood' if kind=='lobby' else 'celadon'])
        for i in range(3):
            w.box(u,-2.665,z+2.03-i*.34,width*.67,.063,.046,p['paper'])
        # A stone bench shares the waiting room's back wall; its seat is
        # supported on feet and its clear side is visible through the glazing.
        w.box(u,-2.20,z+.48,width*.86,.57,.14,p['sand'])
        for sign in (-1,1):
            w.box(u+sign*width*.30,-2.20,z+.21,.18,.39,.42,p['steel'])
    elif kind in ('shelf','books','tea','bread'):
        for level in range(3):
            h=1.36+level*.49
            w.box(u,-2.91,z+h,width,.43,.063,p['wood'])
            pos=-width*.46
            while pos<width*.42:
                dx=rng.uniform(.07,.14) if kind=='books' else rng.uniform(.13,.28)
                height=rng.uniform(.20,.37) if kind!='bread' else rng.uniform(.10,.20)
                clr=rng.choice(('paper','green','red','blue','sand') if kind!='bread' else ('wood','sand','bone'))
                if kind=='tea':
                    w.rod((u+pos,-2.81,z+h+.039),(u+pos,-2.81,z+h+height),dx*.28,p[clr],10)
                else:
                    w.box(u+pos,-2.82,z+h+.04+height*.5,dx-.018,.19,height,p[clr])
                pos+=dx+.026
    elif kind in ('pots','flowers'):
        for j in range(5):
            xx=u+width*(j-2)*.174
            height=rng.uniform(.17,.40)
            w.rod((xx,v,z+1.02),(xx,v,z+1.02+height),.13,p['celadon' if j%2 else 'rose'],14)
            w.rod((xx,v,z+1.01+height),(xx,v,z+1.05+height),.149,p['brass'],14)
            if kind=='flowers':
                for k in range(4):
                    tip=(xx+rng.uniform(-.15,.15),v+rng.uniform(-.11,.11),z+1.15+height+rng.uniform(.17,.43))
                    w.rod((xx,v,z+1.0+height),tip,.011,p['green'],6)
                    w.rod(tip,(tip[0]+.041,tip[1]+.031,tip[2]+.065),.050,p['paper' if j%2 else 'red'],8)
    elif kind in ('maker','textile'):
        for j in range(5):
            xx=u+width*(j-2)*.17
            h=rng.uniform(.29,.45)
            w.rod((xx,v,z+1.03),(xx,v,z+1.03+h),.12,p[('celadon','paper','blue','red','sand')[j]],12)
            w.rod((xx,v,z+1.01+h),(xx,v,z+1.06+h),.145,p['wood'],12)
        w.box(u,-2.89,z+2.13,width,.13,.55,p['wood'])
        for j in range(6):
            xx=u+(j-2.5)*width*.14
            w.rod((xx,-2.78,z+2.23),(xx-.06,-2.78,z+1.78),.022,p['steel'])
    elif kind=='cafe':
        w.box(u+.22,v,z+1.28,.62,.43,.48,p['steel'])
        w.box(u+.22,v+.22,z+1.35,.52,.065,.14,p['ink'])
        for j in (-1,0,1):
            xx=u+.22+j*.15
            w.rod((xx,v+.18,z+1.04),(xx,v+.18,z+1.16),.050,p['paper'],10)
        for xpos in (-.48,-.74):
            w.rod((u+xpos,v,z+1.02),(u+xpos,v,z+1.32),.079,p['green'],12)
    elif kind=='gallery':
        w.box(u,-2.84,z+1.85,width*.79,.16,1.85,p['brass'])
        w.box(u,-2.73,z+1.85,width*.75,.063,1.73,p['paper'])
        for j in range(6):
            xx=u-width*.29+j*width*.10
            h=.32+.20*cos(j*1.9)
            w.box(xx,-2.683,z+1.56+h*.5,width*.08,.021,h,p['green' if j%2 else 'oxide'])


def entry(w,u,v,width,p):
    wid=min(1.70,width-.42)
    for side in (-1,1):
        x=u+side*wid*.5
        w.box(x,v+.023,1.31,.079,.13,2.59,p['steel'])
    w.box(u,v+.021,2.59,wid+.09,.14,.095,p['steel'])
    for sign in (-1,1):
        xx=u+sign*wid*.25
        w.panel(xx,v+.036,1.30,wid*.5-.037,2.50,p['clear'])
        w.box(xx,v+.055,.17,wid*.5-.045,.062,.18,p['steel'])
        xx=u+sign*.105
        w.rod((xx,v+.165,.90),(xx,v+.165,1.40),.020,p['brass'])
        for z in (.92,1.38):
            w.rod((xx,v+.04,z),(xx,v+.166,z),.018,p['brass'])
    # Frame flanking fixed glass/transoms. Real horizontal safety decals at
    # eye height break the broad reflection, with a gap around the handles.
    w.box(u,v+.055,1.32,.033,.09,2.48,p['steel'])
    for sign in (-1,1):
        xx=u+sign*(wid*.5+(width-wid)*.25)
        ww=(width-wid)*.5-.065
        if ww>.06:
            w.panel(xx,v,1.45,ww,2.87,p['clear'])


def shutter(w,u,v,wid,h,p):
    h=min(3.02,h)
    w.box(u,v,h*.5,wid,.10,h,p['steel'])
    for j in range(23):
        w.box(u,v+.061,.08+j*(h-.12)/22,wid-.065,.034,.027,p['ink'])
    for sign in (-1,1):
        w.box(u+sign*wid*.5,v+.06,h*.5,.097,.15,h,p['green'])
    w.box(u,v+.10,h+.15,wid+.25,.34,.31,p['steel'])


def floor_face(w,lot,index,ground,p,rng):
    use=lot.uses[index]
    quay=lot.y>-42
    arcade=quay and index==2
    civic=use in ('clock','exchange','library','office','clinic','hotel','home')
    facing=p[lot.skin]
    if lot.skin in ('rose','clay','oxide'):
        facing=p['brickwork']
    elif lot.skin in ('bone','chalk','sand'):
        facing=p['ashlar']
    step_target=5.6 if arcade else (4.25 if use in ('service','makers') else 3.88)
    bays=max(3,round(w.span/step_target))
    step=w.span/bays
    floor=.055
    glassv=-1.59 if arcade else -.48
    count=1 if civic or use=='service' else min(3,max(1,round(w.span/15)))
    bounds=[round(i*bays/count) for i in range(count+1)]
    title,english=TITLES[lot.name]
    unit=0
    for k in range(bays+1):
        u=-w.span*.5+k*step
        if arcade:
            if lot.name in ('Tide Exchange','Harbour Clock House','Lock Offices'):
                quay_column(w,u,ground-.12,p)
            else:
                w.box(u,-.27,ground*.5,.59,.75,ground,p['chalk'])
                w.box(u,-.25,.25,.81,.91,.50,p['sill'])
                w.box(u,-.25,ground-.24,.82,.95,.39,p['bone'])
        else:
            w.box(u,-.19,ground*.5,.37,.45,ground,facing)
            w.box(u,-.16,.29,.49,.56,.58,p['sill'])
        if k in bounds:
            w.box(u,-1.66,ground*.5,.158,3.23,ground,p['bone'])
        if k==bays:
            break
        if k==bounds[unit+1]:
            unit+=1
        lease=COMPANIONS.get(use,(use,))[unit%len(COMPANIONS.get(use,(use,)))]
        zh,en,trim,kind=USE[lease]
        aisle=(bounds[unit]+bounds[unit+1]-1)//2
        cu=u+step*.5
        door=k==aisle
        if arcade and lot.name in ('Tide Exchange','Harbour Clock House','Tidal Studios'):
            stone_arcade(w,cu,step,ground-.135,p)
        elif not arcade:
            w.box(cu,-.13,ground-.39,step-.18,.51,.74,facing)
        w.box(cu,glassv+.03,3.06,step-.26,.13,.095,p['steel'])
        if kind=='service':
            if k%4==1 or door:
                shutter(w,cu,glassv,step-.53,3.04,p)
            else:
                w.box(cu,glassv,ground*.5,step-.27,.16,ground-.16,p['sand'])
                w.box(cu,glassv+.11,2.60,step*.55,.17,.68,p['ink'])
                for j in range(5):
                    w.box(cu,glassv+.225,2.33+j*.13,step*.52,.18,.044,p['steel'])
            continue
        if door:
            entry(w,cu,glassv,step-.38,p)
        else:
            w.panel(cu,glassv,1.56,step-.35,2.93,p['clear'])
            w.box(cu,glassv+.052,1.52,.057,.11,2.96,p['steel'])
            w.box(cu,glassv+.006,.17,step-.26,.20,.31,p['sill'])
            workshop_contents(w,cu,floor,kind,step-.25,p,rng)
        w.panel(cu,glassv,(3.12+ground-.39)*.5,step-.34,ground-.39-3.12,p['clear'])
        if k%2==1:
            w.box(cu,-2.21,ground-.20,1.35,.14,.084,p['warm'])
        if not arcade and use not in ('office','home','hotel','clinic') and k%3!=0:
            # Shallow tapered awning, a hinged tube and a contrasting stitched
            # valance. The neighbouring lease can have a different fabric.
            awn=p[trim] if unit%2==0 else p['paper']
            pts=[w.at(cu+a*(step-.48)*.5,depth,z) for depth,z in ((.01,3.57),(.96,3.23)) for a in (-1,1)]
            w.b.face([pts[0],pts[1],pts[3],pts[2]],awn)
            w.box(cu,.945,3.155,step-.48,.045,.15,awn)
            for side in (-1,1):
                xx=cu+side*(step-.70)*.5
                w.rod((xx,-.012,2.99),(xx,.915,3.21),.022,p['steel'])
        if door:
            if civic:
                zh,en=title,english
            if arcade:
                # Large inscription centered on the entablature, the smaller
                # label sits on a different plane at the entrance itself.
                words(w,zh,cu,.431,ground+.40,.85,p['brass'],'Quay inscription')
                words(w,en,cu,glassv+.149,3.32,.284,p['letter'],'Quay entry')
                w.box(cu,glassv+.062,3.31,step-.41,.068,.46,p[trim])
            else:
                wid=min(step-.35,max(len(zh)*.62,2.95))
                w.box(cu,.104,3.89,wid,.19,.65,p[trim])
                words(w,zh,cu,.240,3.99,.78,p['letter'],'Tenant fascia')
                words(w,en,cu,.240,3.69,.205,p['letter'],'Tenant trade')
            # Distinct address just inside the jamb at standing eye height.
            addr=str(12+int(abs(lot.x))%58+unit*2+index)
            x=cu-step*.5+.27
            w.box(x,glassv+.095,1.66,.28,.044,.263,p['blue'])
            words(w,addr,x,glassv+.145,1.66,.192,p['letter'],'Enamel address')
            # A real luminaire lights the wall and adjacent display; longer
            # tenancies retain the darker partition between two shop interiors.
            litbay=cu+(step if k+1<bounds[unit+1] else -step)
            local_lamp(w,litbay,ground-.24,210 if civic else 165,min(step-1,3.1))
    if arcade:
        for z,projection,th,shade in ((ground-.10,.35,.24,'sand'),(ground+.16,.48,.24,'chalk'),
                                      (ground+.38,.42,.37,'bone'),(ground+.65,.58,.17,'chalk')):
            w.box(0,projection*.5-.025,z,w.span+.10,projection,th,p[shade])
        # Bronze letters should sit proud of the stone frieze.
        # Faces centered at z=ground+.38 reach v=.395.
    spec=BLADES.get((lot.name,index))
    if spec:
        char,trim=spec
        blade(w,-w.span*.5+step*.94,3.46+(.99*len(char)+.76)*.5,char,trim,p)


def build(b,lot,outline,h,p,ring,rng):
    strips=max(2,round(lot.d/6))
    for i in range(strips):
        cy=lot.y-lot.d*.5+(i+.5)*lot.d/strips
        b.box((lot.x,cy,-.095),(lot.w+.11,lot.d/strips+.018,.28),p['sill'])
    # Store rooms, lift cores and back walls stop at the leased rooms. Behind
    # each exterior glass sheet there is over two metres of viewable depth.
    b.box((lot.x,lot.y,h*.5),(lot.w-6.40,lot.d-6.40,h),p['bone'])
    b.box((lot.x,lot.y,h-.075),(lot.w+.15,lot.d+.15,.17),p['sill'])
    for i,side in enumerate(ring(b,outline)):
        floor_face(side,lot,i,h,p,rng)
