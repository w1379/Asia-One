"""Riverbank planting. Geometric branch forks, leaf sprays and emergent plants."""
from math import cos, sin, tau
from random import Random

import bpy
from mathutils import Matrix, Vector

from river_ward.common import Batch, mat, section, survey_matrix


def materials():
    greens = {
        'hackberry': ((.044,.120,.047),(.086,.190,.064),(.176,.280,.083),(.229,.327,.100)),
        'tallow': ((.079,.131,.065),(.145,.221,.077),(.278,.316,.097),(.368,.208,.076)),
        'willow': ((.068,.143,.095),(.113,.218,.120),(.187,.280,.142),(.271,.335,.161)),
    }
    leaf = {k: [mat(f'{k} leaf / {i}', c,.73) for i,c in enumerate(v)] for k,v in greens.items()}
    bark = [mat('riparian bark '+n,c,.88,grain=.05) for n,c in (
        ('ash',(.241,.221,.172)),('deep fissures',(.120,.106,.075)),('young twigs',(.226,.182,.102)))]
    return leaf, bark


def tapered(b, a, d, r, r2, m, sides=7):
    direction=(d-a).normalized()
    u=direction.orthogonal().normalized()
    v=direction.cross(u)
    circle=[u*cos(tau*j/sides)+v*sin(tau*j/sides) for j in range(sides)]
    rings=[a+r*q for q in circle]+[d+r2*q for q in circle]
    b.solid(rings,[tuple(range(sides-1,-1,-1)),tuple(range(sides,2*sides))]+[
        (j,(j+1)%sides,(j+1)%sides+sides,j+sides) for j in range(sides)],m)


def tree(species, seed, pal):
    """Forking lateral limbs end in loose clusters of curved, keeled leaves."""
    rng=Random(seed)
    leaves,bark=pal
    b=Batch()
    is_willow=species=='willow'
    tall=1.13 if species=='tallow' else 1
    # True flared root collar, with the outer buttress toes passing below soil.
    # Consecutive ring profiles merge into the stem instead of leaving tube caps.
    shoulder=Vector((rng.uniform(-.28,.28),rng.uniform(-.28,.28),2.42*tall))
    rings=[]
    for z,average,flare in ((-.16,.49,.30),(.00,.43,.27),(.17,.36,.14),(.54,.31,.045),(1.22,.275,.018),(shoulder.z,.223,.008)):
        ring=[]
        for i in range(28):
            a=tau*i/28
            r=average+flare*(.5+.5*cos(a*6+.4*sin(3*a)))**2+.017*cos(a*3+.8)
            ring.append((shoulder.x*z/shoulder.z+r*cos(a),shoulder.y*z/shoulder.z+r*sin(a),z))
        rings.append(ring)
    for i,(bottom,top) in enumerate(zip(rings,rings[1:])):
        for j in range(28):
            k=(j+1)%28
            b.face((bottom[j],bottom[k],top[k],top[j]),bark[0])
    # Broken, shallow longitudinal ridges catch oblique light close to the trunk.
    for i in range(34):
        a=tau*i/34+rng.uniform(-.035,.035);z=rng.uniform(.35,1.39)
        h=rng.uniform(.28,1.4)
        def ridge(zz,angle):
            radius=.31+(.223-.31)*max(0,min(1,(zz-.54)/(shoulder.z-.54)))+.017*cos(3*angle+.8)+.005
            return (shoulder.x*zz/shoulder.z+radius*cos(angle),shoulder.y*zz/shoulder.z+radius*sin(angle),zz)
        b.face((ridge(z,a),ridge(z+.4*h,a-.015),ridge(z+h,a+.024),ridge(z+.65*h,a+.025)),bark[1])
    leader=[shoulder]
    for i in range(4):
        leader.append(leader[-1]+Vector((rng.uniform(-.28,.34),rng.uniform(-.25,.26),.76*tall)))
        tapered(b,leader[-2],leader[-1],.22-i*.035,.18-i*.035,bark[0],12)
    for j in range(9):
        a=j*tau*.382+rng.uniform(-.25,.25)
        u=Vector((cos(a),sin(a),0))
        v=Vector((-u.y,u.x,0))
        extent=rng.uniform(2.45,3.83)*(1.16 if is_willow else 1.)*(1-.026*j)
        ht=(2.27+.17*j)*tall
        start=leader[j//2].copy()
        lower=start+u*(extent*.38)+v*rng.uniform(-.4,.4)+Vector((0,0,ht*.50))
        crotch=start+u*(extent*.68)+Vector((0,0,ht))
        tapered(b,start,lower,.18-.006*j,.124,bark[0],10)
        tapered(b,lower,crotch,.127,.077,bark[0],8)
        for k in range(5):
            angle=a+rng.uniform(-1.12,1.12)
            h=Vector((cos(angle),sin(angle),0))
            side=Vector((-h.y,h.x,0))
            arm=crotch+h*rng.uniform(.65,1.49)+Vector((0,0,rng.uniform(.42,1.25)))
            tapered(b,crotch,arm,.067,.034,bark[1])
            for t in range(4):
                tip=arm+h*rng.uniform(.30,1.23)+side*rng.uniform(-.89,.89)+Vector((0,0,rng.uniform(.20,.93)))
                tapered(b,arm,tip,.031,.013,bark[2],5)
                for _ in range(15):
                    ang=rng.uniform(0,tau)
                    stem=Vector((cos(ang),sin(ang),0))
                    lateral=Vector((-stem.y,stem.x,0))
                    base=tip+stem*rng.uniform(-.41,.41)+lateral*rng.uniform(-.48,.48)+Vector((0,0,rng.uniform(-.40,.40)))
                    length=rng.uniform(.32,.72)*(1.4 if is_willow else 1)
                    twig=stem*length+Vector((0,0,rng.uniform(-.96,-.4) if is_willow else rng.uniform(-.24,.29)))
                    # Bark-coloured midrib physically joins opposite leaves to the twig.
                    b.face((base-.009*lateral,base+.009*lateral,base+twig),bark[2])
                    choice=rng.choices(leaves[species],weights=(2,5,4,1))[0]
                    for n in range(1,6):
                        p=base+twig*n/6
                        for sign in (-1,1):
                            wide=rng.uniform(.035,.073)*(.54 if is_willow else 1)
                            direction=stem*rng.uniform(.06,.15)+lateral*sign*rng.uniform(.10,.24)
                            tip_leaf=p+direction+Vector((0,0,rng.uniform(-.13,.10)))
                            mid=p*.48+tip_leaf*.52
                            cross=Vector((-direction.y,direction.x,0)).normalized()*wide
                            keel=mid+Vector((0,0,.022))
                            b.solid((p,mid-cross,tip_leaf,mid+cross,keel),((0,1,2,4),(2,3,0,4)),choice)
    obj=b.finish('Park tree / '+species+' specimen '+str(seed))
    bark_indices={i for i,m in enumerate(obj.data.materials) if m in bark}
    obj.data.polygons.foreach_set('use_smooth',[q.material_index in bark_indices and len(q.vertices)==4 for q in obj.data.polygons])
    return obj


def grove(positions):
    leaf_bark=materials()
    refs={}
    for i,(x,y,z,species,scale) in enumerate(positions):
        key=(species,i%2)
        if key not in refs:
            ob=tree(species,71+i%2+9*('hackberry','tallow','willow').index(species),leaf_bark)
            local=survey_matrix(0,0,0).inverted() @ ob.matrix_world
            refs[key]=(ob.data,local)
        else:
            data,local=refs[key]
            ob=bpy.data.objects.new('Park tree / '+species,data)
            section().objects.link(ob)
        ob.matrix_world=survey_matrix(x,y,z) @ Matrix.Rotation(i*2.399,4,'Z') @ Matrix.Scale(scale,4) @ local


def sedge(b,rng,x,y,z,h,leaves,heads,flower=False):
    """Splayed blades with a folded midrib; only a few stems carry an inflorescence."""
    for j in range(rng.randrange(8,14)):
        a=rng.random()*tau; dx,dy=cos(a),sin(a)
        rise=h*rng.uniform(.62,1.17)
        reach=h*rng.uniform(.28,.84); w=rng.uniform(.012,.027)*max(.75,h)
        p=Vector((x+dx*.04,y+dy*.04,z))
        shoulder=p+Vector((dx*reach*.39,dy*reach*.39,rise*.82))
        tip=p+Vector((dx*reach,dy*reach,rise*rng.uniform(.74,1.05)))
        cross=Vector((-dy*w,dx*w,0))
        b.face((p,shoulder-cross,tip,shoulder+cross),rng.choice(leaves))
        if j in (1,3) and flower:
            top=p+Vector((dx*reach*.33,dy*reach*.33,rise*1.47))
            b.beam(p,top,.010,leaves[1],4)
            b.beam(top,top+Vector((dx*.035,dy*.035,.11*h)),.021,heads[j%len(heads)],5)

def shrub(b,rng,x,y,z,radius,height,leaves,flowers):
    """Low branched spiraea with sprays of broad leaves and terminal flower heads."""
    for j in range(11):
        a=j*2.399+rng.uniform(-.45,.45);dx,dy=cos(a),sin(a)
        d=radius*rng.uniform(.62,1.1)
        h=height*rng.uniform(.65,1.05)
        start=Vector((x+.15*dx,y+.15*dy,z))
        tip=Vector((x+dx*d,y+dy*d,z+h))
        b.beam(start,tip,.012,leaves[0],4)
        for k in range(4,12):
            q=start.lerp(tip,k/11)
            for sign in (-1,1):
                w=rng.uniform(.025,.043)*max(1,radius)
                length=rng.uniform(.09,.19)*max(1,radius)
                vec=Vector((dx*.28-sign*dy*.90,dy*.28+sign*dx*.90,rng.uniform(.1,.66)))*length
                cross=Vector((-vec.y,vec.x,0)).normalized()*w
                mid=q+vec*.48
                b.face((q,mid-cross,q+vec,mid+cross),rng.choice(leaves))
        if flowers and j%2==0:
            for k in range(6):
                a=k*tau/6+rng.uniform(-.2,.2)
                c=tip+Vector((.064*cos(a),.064*sin(a),rng.uniform(-.02,.04)))
                s=rng.uniform(.017,.032)
                b.face([(c.x+s*cos(tau*i/5),c.y+s*sin(tau*i/5),c.z+.007*(i%2)) for i in range(5)],rng.choice(flowers))


def groundcover(b,rng,x,y,z,radius,h,mats):
    # Overlapping heart-shaped leaves cover the root zone. A dark underside and
    # several levels leave small gaps through which last year's mulch shows.
    for i in range(16):
        a=i*2.399+rng.uniform(-.24,.24)
        r=radius*rng.uniform(.22,1.01)
        dx,dy=cos(a),sin(a)
        centre=Vector((x+dx*r*.35,y+dy*r*.35,z+h*rng.uniform(.22,.71)))
        w=rng.uniform(.042,.089)*max(.85,radius)
        end=centre+Vector((dx*r*.57,dy*r*.57,rng.uniform(-.012,.073)))
        mid=centre*.57+end*.43+Vector((0,0,.027))
        v=Vector((-dy*w,dx*w,0))
        b.solid((centre,mid-v,end,mid+v,mid+Vector((0,0,.018))),((0,1,2,4),(2,3,0,4)),rng.choice(mats))
