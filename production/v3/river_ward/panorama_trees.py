"""Replace low-detail reservoir planting in the five panorama sightlines."""
from math import atan2, cos, hypot, pi, sin, tau
from random import Random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from market_quarter.common import Batch
from river_ward import approach
from river_ward.common import HEIGHT, ROOT, S0, X0, far, mat, point, section, survey_matrix


LEGACY = 'Luyin / riparian planting and street trees'
STAND = '两岸乔木 / River arboriculture'
UP = Vector((0, 0, 1))


def along(path, fraction):
    distance = max(0., min(1., fraction))*(len(path)-1)
    index = min(int(distance), len(path)-2)
    return path[index].lerp(path[index+1],distance-index)


def lathe(branch, path, radii, sides, bark, flare=False):
    """Shared rings with a transported radial frame follow each stem through its forks."""
    rings = []
    side = (path[1]-path[0]).orthogonal().normalized()
    for i, (p, radius) in enumerate(zip(path, radii)):
        tangent = (path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
        side = (side-tangent*tangent.dot(side)).normalized()
        front = tangent.cross(side)
        for j in range(sides):
            a = j*tau/sides
            fluting = 1+.047*sin(3*a+.27*i)+.025*cos(5*a-.1*i)
            if flare:
                fluting += max(0,1-i/2)*.43*max(0,cos(5*a+.2))**3
            rings.append(p+radius*fluting*(side*cos(a)+front*sin(a)))
    faces = [(i*sides+j, i*sides+(j+1)%sides, (i+1)*sides+(j+1)%sides, (i+1)*sides+j)
             for i in range(len(path)-1) for j in range(sides)]
    faces.append(tuple(range(len(rings)-sides,len(rings))))
    branch.solid(rings, faces, bark)


def stained_bark(species, color):
    bark = mat('Arborist / '+species+' mature bark',color,.82)
    tree = bark.node_tree
    if tree.nodes.get('Cambium and bark plates'):
        return bark
    uv = tree.nodes.new('ShaderNodeTexCoord')
    stretch = tree.nodes.new('ShaderNodeVectorMath')
    stretch.operation = 'MULTIPLY'
    plane = species == 'plane'
    stretch.inputs[1].default_value = (1.5,1.5,1.) if plane else (3.6,3.6,.54)
    tree.links.new(uv.outputs['Object'],stretch.inputs[0])
    tex = tree.nodes.new('ShaderNodeTexNoise')
    tex.name = 'Cambium and bark plates'
    tex.inputs['Scale'].default_value = 4.2 if plane else 5.8
    tex.inputs['Detail'].default_value = 4.
    tex.inputs['Roughness'].default_value = .69
    tree.links.new(stretch.outputs[0],tex.inputs[0])
    ramp = tree.nodes.new('ShaderNodeValToRGB')
    vals = ((.29,(.125,.131,.086)),(.47,(.219,.227,.155)),(.53,(.383,.354,.25)),
            (.63,(.515,.473,.337)),(.78,(.609,.56,.411))) if plane else (
            (.29,(.073,.066,.050)),(.49,(.194,.166,.116)),(.66,(.282,.265,.194)))
    ends = ramp.color_ramp.elements
    ends.remove(ends[1])
    for i,(value,c) in enumerate(vals):
        stop = ends[0] if i==0 else ends.new(value)
        stop.position=value
        stop.color=(*c,1.)
    ramp.color_ramp.interpolation = 'CONSTANT' if plane else 'EASE'
    bs = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    tree.links.new(tex.outputs['Fac'],ramp.inputs[0])
    tree.links.new(ramp.outputs[0],bs.inputs['Base Color'])
    bump=tree.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value=.000002
    bump.inputs['Strength'].default_value=.23
    tree.links.new(tex.outputs['Fac'],bump.inputs['Height'])
    tree.links.new(bump.outputs[0],bs.inputs['Normal'])
    return bark


def lamina(material):
    """Diffuse transmission lights downward-facing blades through the canopy."""
    nt=material.node_tree
    if nt.nodes.get('Thin leaf transmission'):
        return
    surface=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    color=tuple(surface.inputs['Base Color'].default_value)
    trans=nt.nodes.new('ShaderNodeBsdfTranslucent')
    trans.name='Thin leaf transmission'
    trans.inputs['Color'].default_value=(min(.83,color[0]*1.46+.042),
        min(.87,color[1]*1.58+.055),min(.57,color[2]*1.12+.018),1)
    blend=nt.nodes.new('ShaderNodeMixShader')
    blend.inputs[0].default_value=.24
    nt.links.new(surface.outputs[0],blend.inputs[1])
    nt.links.new(trans.outputs[0],blend.inputs[2])
    nt.links.new(blend.outputs[0],out.inputs['Surface'])


def specimen(kind,seed):
    rng=Random(seed)
    b=Batch()
    plane=kind=='plane'
    willow=kind=='willow'
    bark=stained_bark(kind,(.30,.267,.183) if plane else (.21,.166,.111))
    twig=mat('Arborist / one-year olive shoots',(.189,.144,.061),.77)
    rgb=((.086,.159,.044),(.123,.222,.052),(.182,.264,.071),(.247,.307,.087),(.270,.237,.088)) if plane else (
          (.062,.141,.052),(.089,.183,.075),(.127,.226,.079),(.164,.247,.086),(.229,.260,.098))
    if willow:
        rgb=((.095,.175,.080),(.132,.217,.103),(.192,.265,.122),(.239,.307,.143),(.302,.339,.158))
    greens=[mat(f'Arborist / {kind} sun and shade {i}',c,.59+.025*i) for i,c in enumerate(rgb)]
    for m in greens:
        lamina(m)
    lean=Vector((rng.uniform(-.39,.39),rng.uniform(-.39,.39),0))
    leader=[UP*z+lean*factor for z,factor in ((-.10,0),(.13,.02),(.59,.07),(1.7,.27),
                                              (2.85,.57),(3.71,1.),(5.06,1.18),(6.53,1.44),(7.84,1.7))]
    lathe(b,leader,[.39,.31,.274,.244,.211,.183,.153,.09,.045],16,bark,True)
    golden=2.399963
    for j in range(14):
        a=j*golden+rng.uniform(-.29,.29)
        h=Vector((cos(a),sin(a),0)); side=UP.cross(h)
        t=j/13
        start=along(leader[3:-1],.12+.86*t)
        reach=(4.60 if willow else 4.55 if plane else 3.92)*(1-.51*t)*rng.uniform(.86,1.12)
        rise=(2.6 if plane or willow else 3.32)*(1-.17*t)*rng.uniform(.81,1.13)
        bend=rng.uniform(-.47,.47)
        shoulder=start+h*reach*.18+side*bend*.55+UP*rise*.46
        elbow=start+h*reach*.53+side*bend+UP*rise*.69
        knuckle=start+h*reach*.80+side*bend*.65+UP*rise*.82
        end=start+h*reach+side*bend*.55+UP*rise
        lathe(b,[start,shoulder,elbow,knuckle,end],
              [.128*(1-.42*t),.103*(1-.42*t),.075,.044,.017],9,bark)
        for k in range(7):
            f=.22+.71*k/6
            root=along((shoulder,elbow,knuckle,end),f)
            al=a+(-1 if k%2 else 1)*rng.uniform(.46,1.26)
            u=Vector((cos(al),sin(al),0)); v=UP.cross(u)
            extension=rng.uniform(1.04,1.83)*(1-.24*f)
            dz=rng.uniform(.72,1.39)
            mid=root+u*extension*.50+UP*dz*.65+v*rng.uniform(-.17,.17)
            tip=root+u*extension+UP*dz
            lathe(b,[root,mid,tip],[.054,.032,.012],7,bark)
            for g in range(5):
                w=rng.uniform(.36,.57) if g==0 else (.38+.14*g)
                p=along((root,mid,tip),w)
                th=al+(g-2)*.48+rng.uniform(-.33,.33)
                rad=Vector((cos(th),sin(th),0)); cross=UP.cross(rad)
                du=rng.uniform(.56,1.07); vert=rng.uniform(.10,.82)
                node=p+rad*(du*.59)+cross*rng.uniform(-.12,.12)+UP*(vert*.62)
                top=p+rad*du+UP*vert
                lathe(b,[p,node,top],[.020,.012,.005],5,twig)
                # Leafy lateral shoots follow alternate nodes along the branch.
                # A cluster occupies real depth and changes pitch as twigs droop.
                shoots=9 if willow else 7
                for q in range(shoots):
                    s=along((p,node,top),.21+.77*q/(shoots-1))
                    theta=th+(-1 if q%2 else 1)*rng.uniform(.2,1.19)
                    run=Vector((cos(theta),sin(theta),0)); side_leaf=UP.cross(run)
                    length=rng.uniform(.28,.73) if willow else rng.uniform(.35,.67)
                    crest=rng.uniform(.09,.29)
                    dz=rng.uniform(-1.83,-.43) if willow else rng.uniform(-.31,.18)
                    def rachis(t):
                        if willow:
                            return s+run*(length*t*(1.3-.43*t))+UP*(dz*t*t+crest*sin(pi*t))
                        return s+run*(length*t)+UP*(dz*t+crest*sin(pi*t))
                    twig_path=[s,rachis(.33),rachis(.67),rachis(1.)]
                    lathe(b,twig_path,[.006,.0045,.0028,.0012],4,twig)
                    tone=rng.choices(range(4),weights=(3,6,5,2))[0]
                    blades=17 if willow else 10
                    for m in range(blades):
                        base=along(twig_path,(m+.74)/(blades+1))
                        sign=1 if m%2 else -1
                        axis=(run*rng.uniform(.09,.78)+side_leaf*sign+UP*rng.uniform(-.72,.49)).normalized()
                        wid=(UP.cross(axis)+UP*rng.uniform(-.75,.75)).normalized()
                        norm=axis.cross(wid).normalized()
                        h=rng.uniform(.125,.229) if plane else rng.uniform(.115,.197)
                        rw=h*rng.uniform(.44,.59) if plane else h*rng.uniform(.29,.40)
                        if willow:
                            axis=(axis-UP*rng.uniform(.26,.67)).normalized()
                            norm=axis.cross(wid).normalized()
                            h=rng.uniform(.145,.24)
                            rw=h*rng.uniform(.135,.23)
                        pigment=greens[tone] if rng.random()<.82 else rng.choice(greens)
                        def blade(d,c,camber):
                            return base+axis*(d*h)+wid*(c*rw)+norm*(h*camber)
                        keel=blade(.48,0,.125)
                        if plane:
                            shape=[(0,0),(.14,-.34),(.27,-.77),(.39,-.55),(.55,-1.),
                                   (.61,-.45),(1,0),(.58,.52),(.57,.94),(.37,.62),(.27,.85),(.15,.31)]
                        else:
                            shape=[(0,0),(.24,-.74),(.54,-1.),(.80,-.50),(1,0),(.77,.58),(.43,.94),(.19,.54)]
                        # Two side panels meet a raised midrib. Outline vertices
                        # retain each species' margin in silhouette without alpha.
                        half=6 if plane else 4
                        vs=[blade(d,c,-.032*abs(c)) for d,c in shape]+[keel]
                        n=len(shape)
                        b.solid(vs, [tuple(range(half+1))+(n,),tuple(range(half,n))+(0,n)],pigment)
    mesh=bpy.data.meshes.new(f'River arboretum / {kind} {seed}')
    mesh.from_pydata(b.vertices,[],b.faces)
    for m in b.slots:
        mesh.materials.append(m)
    material_ids=np.asarray(b.indices,dtype='i')
    mesh.polygons.foreach_set('material_index',material_ids)
    mesh.polygons.foreach_set('use_smooth',material_ids<=1)
    mesh.update()
    mesh['Root at local origin']=True
    return mesh


def vertices(mesh):
    xyz=np.empty(len(mesh.vertices)*3,dtype=np.float32)
    mesh.vertices.foreach_get('co',xyz)
    return xyz.reshape(-1,3)


def survey(world):
    x,y,z=world
    arc=4000*((atan2(z,y)-S0/4+pi)%tau-pi)
    return (x-X0)*1000,arc,4000-HEIGHT-1000*hypot(y,z)


def original_stand():
    """Recover intact crown membership even at earlier, partially cut parcel edges."""
    old=bpy.data.objects[LEGACY]
    scene_file=ROOT/'scenes/Asia One - City Districts.blend'
    with bpy.data.libraries.load(str(scene_file),link=True) as (_,data):
        data.meshes=[LEGACY]
    reference=data.meshes[0]
    ref=vertices(reference)
    # See production/city.py: a trunk and 13 limbs carrying five tufts each.
    grouped=ref.reshape(-1,660,3)
    living=vertices(old.data).view('V12').ravel()
    keys=ref.view('V12').ravel()
    alive=np.isin(keys,living).reshape(-1,660).sum(axis=1)
    root=grouped[:,:5].astype(np.float64).mean(axis=1)
    picked=[]
    positions=[]
    for i in np.flatnonzero(alive):
        x,y,z=survey(root[i])
        if not (-540<x<440 and -275<y<735):
            continue
        picked.append(i)
        if alive[i]<330:
            continue
        crown=grouped[i].astype(np.float64)
        height=(4000-HEIGHT-1000*np.hypot(crown[:,1],crown[:,2])).max()-z
        positions.append((int(i),x,y,z,float(height)))
    selected=np.flatnonzero(np.isin(living,grouped[picked].view('V12').ravel()))
    if len(selected)!=sum(alive[picked]):
        raise ValueError('Duplicated tree vertices in the matched stand')
    bpy.data.libraries.remove(reference.library)
    bm=bmesh.new()
    bm.from_mesh(old.data)
    bm.verts.ensure_lookup_table()
    dead=[bm.verts[int(i)] for i in selected]
    bmesh.ops.delete(bm,geom=dead,context='VERTS')
    bm.to_mesh(old.data)
    bm.free()
    old.data.update()
    return positions,len(selected)


def specimens():
    return {kind:specimen(kind,seed) for kind,seed in (('plane',8123),('zelkova',14663),('willow',6217))}


def mesh_height(mesh):
    return float(vertices(mesh)[:,2].max())


def existing_grove():
    entries=[]
    centers={}
    for o in bpy.context.scene.objects:
        if o.type!='MESH' or not o.name.startswith('Park tree /'):
            continue
        if o.data not in centers:
            coords=vertices(o.data)
            root=coords[coords[:,2]<coords[:,2].min()+.006].mean(axis=0)
            root[2]+=.16
            centers[o.data]=(Vector(root),float(coords[:,2].max()-root[2]))
        root,height=centers[o.data]
        x,y,z=survey(o.matrix_world @ root)
        entries.append((o,x,y,z,height*o.matrix_world.to_scale().z*1000))
    return entries


def apply_panorama_trees(occupied=None):
    from river_ward.north_bank_buildings import occupies_ground
    if bpy.context.scene.get('Panorama river trees'):
        return
    coll=section(STAND)
    original,retired=original_stand()
    catalogue=specimens()
    heights={k:mesh_height(v) for k,v in catalogue.items()}
    groves=existing_grove()
    used=[(x,y) for _,x,y,_,_ in groves]
    old_blocks=[(o,o.matrix_world.inverted()) for o in bpy.context.scene.objects
                if o.type=='MESH' and o.name.startswith(('Luyin / apartments','Luyin / renovated inhabited'))]
    # Shade leaves get indirect colour through the upper blade, including on the
    # close hackberries whose existing form already frames the approved camera.
    for m in bpy.data.materials:
        if m.name.startswith(tuple(f'South Bank / {kind} leaf /' for kind in ('hackberry','willow','tallow'))):
            lamina(m)

    def plant(ob,kind,x,y,z,height,rng):
        scale=height/heights[kind]
        spread=rng.uniform(.85,1.05)
        size=Matrix.Diagonal((scale*spread,scale*rng.uniform(.90,1.05),scale,1.))
        ob.data=catalogue[kind]
        ob.matrix_world=survey_matrix(x,y,z,rng.random()*tau) @ size

    refurbished=0
    for i,(ob,x,y,z,height) in enumerate(groves):
        # Maintain sightlines across the esplanade. Replace some specimens within
        # the subtended foreground with broad crowns and open pendulous willows.
        if (y<100 and i%3==1) or (y>100 and (80<x<156 or i%3==0)):
            kind=('plane' if i%2 else 'zelkova') if y<100 else ('willow','zelkova','willow','plane')[i%4]
            plant(ob,kind,x,y,z,height*(.91 if y<100 else .89),Random(6391+i))
            refurbished+=1

    def site(x,y):
        if occupies_ground(x,y,4) or occupied and occupied(x,y,4):
            return False
        if approach.START<y<approach.END and abs(x-approach.axis(y)) < sum(approach.widths(y))+5.5:
            return False
        if y>110 and y<far(x)+16.5:
            return False
        if -163<x<159 and -197<y<55:
            return False
        # Further west the inherited roof overhangs are outside the new plots.
        # Four of the original coarse crowns had actually grown through an old
        # civic building. Give the replacement stems an open patch of ground.
        for dx,dy in ((0,0),(2.4,0),(-2.4,0),(0,2.4),(0,-2.4)):
            upper,lower=point(x+dx,y+dy,100),point(x+dx,y+dy,-1.5)
            for building,inv in old_blocks:
                start=inv@upper
                ray=inv@lower-start
                if building.ray_cast(start,ray.normalized(),distance=ray.length)[0]:
                    return False
        return all(hypot(x-xx,y-yy)>=7.5 for xx,yy in used)

    count,moved,thinned=0,0,0
    for i,x,y,z,height in original:
        rng=Random(91783+i)
        destination=(x,y) if site(x,y) else None
        if destination is None:
            # Retain discrete groups. A tree displaced by a new waterfront block
            # can move inland or along a bank, clear of the waterside walkway.
            angles=[rng.random()*tau+j*2.4 for j in range(7)]
            for radius in (11,18,26):
                options=[(x+radius*cos(a),y+radius*sin(a)) for a in angles]
                destination=next(((xx,yy) for xx,yy in options if site(xx,yy)
                                  and (y>100 and yy>far(xx)+25 or y<=100 and yy<32)),None)
                if destination:
                    moved+=1
                    break
        if destination is None:
            thinned+=1
            continue
        x,y=destination
        # Legacy roots are on the level municipal meadow at datum -3.30.
        # The reshaped park edges rise locally. Inspect just the graded surfaces,
        # excluding newly built roofs, trees and upper parts of the furniture.
        start,end=point(x,y,2.),point(x,y,-4.5)
        for name in ('North shore / planted shelves at reservoir waterline',
                     '南埠滨水大街 / flagstone quay, park paths and complete street furniture',
                     'Street works / connected street bed and nine raised blocks'):
            terrain=bpy.data.objects[name]
            inv=terrain.matrix_world.inverted()
            a,b=inv@start,inv@end
            hit,p,_,idx=terrain.ray_cast(a,(b-a).normalized(),distance=(b-a).length)
            if hit:
                mat_name=terrain.data.materials[terrain.data.polygons[idx].material_index].name.lower()
                if any(k in mat_name for k in ('grass','meadow','batter','park','soil','loam')):
                    z=max(z,survey(terrain.matrix_world@p)[2])
        kind='plane' if i%4 in (0,3) else 'zelkova'
        if y>110 and y<far(x)+55 and i%3==0:
            kind='willow'
        name='River planting / '+kind+' %03d'%i
        ob=bpy.data.objects.new(name,catalogue[kind])
        coll.objects.link(ob)
        plant(ob,kind,x,y,z-.035,height*rng.uniform(.80,.99),rng)
        ob['Survey root m']=(round(x,3),round(y,3),round(z,3))
        used.append((x,y))
        count+=1
    bpy.context.scene['Panorama river trees']=count
    coll['Replaced old tree vertices']=retired
    coll['Relocated trees']=moved
    coll['Crowded locations thinned']=thinned
    coll['Refitted park specimens']=refurbished
    print('RIVER ARBORICULTURE',count,'replanted,',moved,'relocated,',refurbished,
          'existing park trees refitted,',retired,'legacy vertices removed',flush=True)
