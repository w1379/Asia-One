"""Fit the Liangtan workshop fronts and reconstruct the pedestrian bridge lighting.

All dimensions in site functions are real metres. The source mesh stores the
developed wall coordinates in kilometres, with +height toward the cylinder axis.
Run apply(scene) on Edition II; the canonical asset is never written by this module.
"""
import math
import random
import bpy
from mathutils import Vector


def survey(v):
    return (v.x*1000,4000*(math.atan2(v.z,v.y)%math.tau),4000-1000*math.hypot(v.y,v.z))


def world(x,s,h):
    a=s/4000
    return Vector((x*.001,(4-h*.001)*math.cos(a),(4-h*.001)*math.sin(a)))


def shot_visibility(target,source):
    target.hide_render=source.hide_render
    target.hide_viewport=source.hide_viewport
    if source.animation_data and source.animation_data.action:
        target.animation_data_create()
        target.animation_data.action=source.animation_data.action
        target.animation_data.action_slot=source.animation_data.action_slot


def paint(label,c,rough=.56,metal=.22,glow=0):
    m=bpy.data.materials.new('Liangtan works / '+label)
    m.diffuse_color=(*c,1);m.use_nodes=True
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for key,value in (('Base Color',(*c,1)),('Roughness',rough),('Metallic',metal),
                      ('Emission Color',(*c,1)),('Emission Strength',glow)):
        p.inputs[key].default_value=value
    return m


def palette():
    return {
        'alloy':paint('pearl-grey ribbed steel',(.32,.356,.353),.52,.53,.035),
        'zinc':paint('weathered blue zinc',(.176,.226,.238),.59,.46,.03),
        'ochre':paint('faded brown-red primer',(.28,.185,.123),.61,.31),
        'frame':paint('dark galvanised steel',(.079,.111,.119),.47,.58),
        'gasket':paint('dock seal and flashing',(.029,.039,.039),.66,.12),
        'stone':paint('broomed precast',(.297,.314,.295),.78,.035),
        'asphalt':paint('aggregate loading apron',(.117,.128,.126),.85,.024),
        'paint':paint('faded cream line paint',(.466,.430,.308),.79,.05),
        'door':paint('slate roller shutter',(.172,.223,.230),.50,.4),
        'blue':paint('faded green enamel',(.087,.197,.190),.51,.41),
        'wood':paint('bundled timber edges',(.315,.208,.122),.78,.02),
        'glass':paint('smoky wired glass',(.101,.158,.166),.30,.35,.07),
        'dim':paint('factory glazing in shade',(.257,.292,.238),.37,.27,.23),
        'lit':paint('lit reeded workroom glass',(.585,.498,.338),.39,.20,.47),
        'opal':paint('warm white shielded diffuser',(.80,.68,.485),.40,.14,1.65),
        'indicator':paint('dock status lamp',(.268,.473,.329),.39,.18,.87),
        'safe':paint('rubbed yellow bollard enamel',(.50,.345,.108),.58,.25)
    }


class Site:
    def __init__(self,p0,p1):
        self.x,self.s=p0[:2]
        self.w=math.dist(p0[:2],p1[:2])
        self.dx=(p1[0]-self.x)/self.w; self.ds=(p1[1]-self.s)/self.w

    def point(self,u,v,h):
        return world(self.x+u*self.dx-v*self.ds,self.s+u*self.ds+v*self.dx,h)

    def floor(self,u,v,ground):
        a=self.point(u,v,7.)
        ray=Vector((0,a.y,a.z)).normalized()
        hits=[]
        for ob in ground:
            yes,p,_,_=ob.ray_cast(a,ray,distance=.016)
            if yes:hits.append(survey(p)[2])
        return max(hits,default=.5)


class Fabric:
    def __init__(self,palette):
        self.palette=palette
        self.colors=list(palette.values())
        self.slot={name:i for i,name in enumerate(palette)}
        self.vertices=[]; self.faces=[]; self.assign=[]

    def face(self,points,m):
        i=len(self.vertices);self.vertices.extend(points)
        self.faces.append(tuple(range(i,i+len(points))));self.assign.append(self.slot[m])

    def box(self,site,x,y,z,w,d,h,m):
        self.block([site.point(x+a*w/2,y+b*d/2,z+c*h/2)
                   for c in (-1,1) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))],m)

    def block(self,points,m):
        i=len(self.vertices);self.vertices.extend(points)
        for face in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.faces.append(tuple(i+j for j in face));self.assign.append(self.slot[m])

    def beam(self,p,q,w,h,m,radial):
        p,q=Vector(p),Vector(q)
        along=(q-p).normalized()
        side=along.cross(radial)
        if side.length<.01:side=along.cross(Vector((1,0,0)))
        side.normalize();up=side.cross(along).normalized()
        self.block([o+a*w*.0005*side+b*h*.0005*up
                    for b in (-1,1) for o,a in ((p,-1),(p,1),(q,1),(q,-1))],m)

    def finish(self,name,collection,reference):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices,[],self.faces)
        for m in self.colors:mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',self.assign);mesh.update()
        obj=bpy.data.objects.new(name,mesh);collection.objects.link(obj)
        shot_visibility(obj,reference)
        return obj


def work_light(site,u,v,h,collection,reference):
    lamp=bpy.data.lights.new('Loading bay / downward work light','AREA')
    lamp.shape='RECTANGLE';lamp.size=.00128;lamp.size_y=.00034
    lamp.energy=.000075;lamp.color=(1,.805,.60)
    o=bpy.data.objects.new(lamp.name,lamp);collection.objects.link(o)
    o.location=site.point(u,v,h)
    o.rotation_euler=(site.point(u,v-.93,h-4.8)-o.location).to_track_quat('-Z','Y').to_euler()
    shot_visibility(o,reference)


def facade(batch,site,depth,eave,port,grade,seed,collection,original,hero):
    rng=random.Random(seed);w=site.w
    def box(x,y,z,wx,wy,wz,m):batch.box(site,x,y,z,wx,wy,wz,m)
    dock=grade+1.18
    bays=max(4,round(w/10.8));bw=w/bays
    beamheight=grade+6.8
    for i in range(bays):
        x=(i+.5)*bw
        # Individual jointed metal cassettes and the upper ribbon of clerestories.
        pane=min(eave*.15,2.28);zmid=eave-.86-pane*.5
        for edge in (i*bw,(i+1)*bw if i==bays-1 else None):
            if edge is not None:box(edge,-.101,(eave+grade)*.5,.18,.18,eave-grade,'zinc')
        box(x,-.111,zmid,bw-.54,.26,pane+.28,'frame')
        n=max(3,round(bw/2.18));step=(bw-.92)/n
        glazed=rng.choices(['lit','dim','glass'],weights=(31,29,40))[0]
        for j in range(n):
            gx=x-(bw-.92)*.5+(j+.5)*step
            box(gx,-.261,zmid,step-.11,.067,pane,rng.choice((glazed,glazed,'dim')) if j==n-1 else glazed)
        box(x,-.332,zmid+.22,bw-.54,.10,.104,'frame')
        # Every bay below the high windows has a real operating purpose.
        if i in range(1,bays-1):
            opening=min(5.2,bw*.59)
            shade='blue' if i%4==2 else 'door'
            box(x,-.163,dock+2.14,opening+.73,.36,4.69,'gasket')
            box(x,-.385,dock+2.16,opening,.124,4.20,shade)
            for k in range(1,13):box(x,-.459,dock+.13+k*.306,opening-.15,.042,.036,'frame')
            for k in range(3):
                gx=x+(k-1)*.85
                box(gx,-.469,dock+2.98,.65,.026,.344,'gasket')
                box(gx,-.491,dock+2.98,.54,.025,.22,'dim' if i%3==0 else 'glass')
            for side in (-1,1):
                gx=x+side*(opening*.5+.19)
                box(gx,-.375,dock+2.05,.35,.57,4.22,'gasket')
                box(gx,-.73,dock-.11,.52,.44,.44,'gasket')
            box(x,-1.10,(dock+grade)*.5,opening+1.76,2.30,dock-grade,'stone')
            box(x,-1.22,dock+.025,opening+.45,1.83,.060,'door')
            # Short gap between two modules reads as a real expansion joint.
            if i%4!=3:
                box(x,-2.37,beamheight,bw-.32,4.78,.35,'zinc')
                box(x,-4.71,beamheight-.10,bw-.32,.21,.49,'alloy')
                rad=Vector((0,-math.cos(site.s/4000),-math.sin(site.s/4000)))
                for gx in (x-bw*.35,x+bw*.35):
                    batch.beam(site.point(gx,-.25,beamheight-1.61),site.point(gx,-3.3,beamheight-.22),.14,.185,'frame',rad)
                box(x,-2.91,beamheight-.233,1.44,.32,.092,'gasket')
                box(x,-2.91,beamheight-.291,1.15,.219,.04,'opal')
                if hero and i%3==1:work_light(site,x,-2.91,beamheight-.33,collection,original)
            box(x+opening*.5+.77,-.43,dock+2.41,.33,.20,.49,'frame')
            box(x+opening*.5+.77,-.549,dock+2.48,.132,.028,.124,'indicator')
        else:
            box(x,-.15,grade+1.24,1.32,.31,2.49,'frame')
            box(x,-.34,grade+1.22,1.11,.09,2.29,'blue')
            box(x,-.403,grade+1.87,.65,.036,.50,'glass')
            box(x-.37,-.405,grade+1.18,.08,.033,.21,'alloy')
            for j in range(3):box(x-2.79,-.21,grade+2.35+j*.16,1.47,.29,.075,'frame')
        if i%3==0 or i==bays-1:
            box(x+bw*.43,-.19,(grade+eave)*.5,.20,.21,eave-grade,'frame')
    box(w*.5,-.21,eave-.12,w+.23,.41,.28,'zinc')
    # Side elevations have a lower office band near the street and upper
    # production lights. Their glass is deliberately quieter than the loading bays.
    for side in (0,w):
        sg=-1 if side==0 else 1
        count=max(3,round(depth/8.9))
        for k in range(count):
            y=(k+.5)*depth/count
            box(side+sg*.12,y,eave-2.07,.26,depth/count-.37,2.52,'frame')
            for j in range(4):
                step=(depth/count-.73)/4
                yy=y+(j-1.5)*step
                shade='dim' if (k+j//3+seed)%6 in (0,3) else 'glass'
                box(side+sg*.261,yy,eave-2.07,.06,step-.125,2.13,shade)
            box(side+sg*.111,y-depth/count*.5,(grade+eave)*.5,.15,.21,eave-grade,'zinc')
            if k%5 in (0,1):
                box(side+sg*.114,y,grade+2.87,.27,4.4,2.08,'frame')
                for j in (-1,0,1):box(side+sg*.26,y+j*1.38,grade+2.87,.06,1.28,1.78,'dim')
    if not hero:return
    # The west service elevation houses heat recovery, a louvred intake and two
    # silenced exhaust risers. The finish on the outer side reads across the cut.
    y=depth*.24
    box(-1.55,y,grade+1.96,3.17,7.62,3.84,'zinc')
    box(-1.59,y,grade+3.96,3.31,7.90,.21,'alloy')
    box(-3.17,y,grade+2.12,.14,6.85,2.5,'frame')
    for k in range(9):box(-3.265,y,grade+1.12+k*.25,.15,6.47,.105,'alloy')
    for k in (-1,1):
        cy=y+k*2.33
        box(-1.30,cy,(eave+grade+4.04)*.50,1.45,1.40,eave-grade-3.80,'alloy')
        for band in (grade+6.58,grade+9.20,grade+11.74):
            if band<eave:box(-1.30,cy,band,1.49,1.44,.17,'zinc')
        box(-1.30,cy,eave+.47,1.69,1.63,.21,'frame')
        box(-1.20,cy,eave+.72,1.77,1.72,.27,'alloy')
    # Array of concrete dock aprons, drainage channels and faded vehicle guides.
    # The close terrain flanks curve by centimetres across each patch.
    for i in range(bays):
        a=i*bw+.055;b=(i+1)*bw-.055
        pts=[]
        for gx,vy in ((a,-.2),(a,-11.2),(b,-11.2),(b,-.2)):
            zz=site.floor(gx,vy,port)+.085
            pts.append(site.point(gx,vy,zz))
        batch.face(pts,'asphalt' if i%6==0 else 'stone')
        if 1<=i<bays-1:
            for sign in (-1,1):
                gx=(i+.5)*bw+sign*3.04
                for k in range(2):
                    vy=-6.3-2.71*k
                    box(gx,vy,site.floor(gx,vy,port)+.12,.11,1.64,.022,'paint')
                gx=(i+.5)*bw+sign*3.24
                z=site.floor(gx,-2.31,port)
                box(gx,-2.66,z+.405,.20,.20,.81,'safe')
            box((i+.5)*bw,-10.75,site.floor((i+.5)*bw,-10.75,port)+.122,bw-.30,.193,.026,'frame')
    # Two low, strapped crate bundles at the service end.
    for j in range(2):
        gx=w-2.1-.20*j;vy=-3.5-1.52*j
        z=site.floor(gx,vy,port)+.13
        box(gx,vy,z+.15,2.36,1.04,.27,'wood')
        box(gx,vy,z+.72,2.21,.98,.92,'door')
        for sign in (-1,1):box(gx+sign*.60,vy,z+1.193,.042,1.02,.034,'frame')

def northlights(batch,site,d,h,cycles):
    pitch=site.w/cycles
    rise=min(6.4,pitch*.35)
    for j in range(cycles):
        u=(j+1)*pitch
        # Strut and bronze sill on the actual vertical face at the high side.
        for z in (h+.24,h+rise*.49,h+rise-.13):
            batch.box(site,u+.12,d*.50,z,.23,d+.14,.17,'frame')
        count=max(6,round(d/3.14))
        for k in range(count+1):
            batch.box(site,u+.12,d*k/count,h+rise*.50,.22,.136,rise,'frame')
        # Tapered end-wall cladding runs under the saw gable, staying entirely
        # on its own zinc plane. The individual panels expose the size of a bay.
        for k in range(1,6):
            f=k/6;z=rise*f
            for end,normal in ((0,-1),(d,1)):
                batch.box(site,u-pitch+pitch*f,end+.08*normal,h+z*.5,.113,.121,z,'zinc')
        for end in (0,d):
            batch.beam(site.point(u-pitch-.05,end,h),site.point(u+.05,end,h+rise),
                       .23,.23,'alloy',Vector((0,-math.cos(site.s/4000),-math.sin(site.s/4000))))
        # Service ventilators are attached to the inclined roof, cast a shadow
        # and break the otherwise diagrammatic unbroken metal silhouette.
        if j%2==0:
            for vy in (d*.31,d*.68):
                x=u-pitch*.59;zz=h+rise*.41
                batch.box(site,x,vy,zz+.33,2.12,3.30,1.52,'zinc')
                batch.box(site,x,vy,zz+1.13,2.31,3.49,.20,'alloy')
                for m in range(6):
                    batch.box(site,x-1.079,vy-1.22+m*.47,zz+.64,.063,.218,.39,'frame')


def access_tower(b,site,at,sg):
    # The walking bridge originally ended above grade. A pair of lifts and a
    # return-flight stair land at the deck on each bank. Keep the uprights slim.
    base=2.65;top=17.03;side=-3.75
    def box(x,y,z,w,d,h,m):b.box(site,x,y,z,w,d,h,m)
    cx=at+sg*2.18
    box(cx,side,(base+top+3.64)*.5,4.18,3.40,top+3.64-base,'zinc')
    box(cx,side,top+3.73,4.51,3.72,.21,'alloy')
    for z in (base+2.58,top-4.,top+1.20):
        box(cx,side-1.73,z,2.57,.14,1.88,'frame')
        for k in range(3):box(cx+(k-1)*.79,side-1.82,z,.72,.08,1.60,'dim' if z>top else 'glass')
    # Actual switchbacks on the side of each shaft.
    sy=1.05;span=6.31
    for floor in range(4):
        lo=base+(top-base)*floor/4;hi=base+(top-base)*(floor+1)/4
        reverse=sg if floor%2==0 else -sg
        y=sy+(floor%2)*2.04
        for k in range(15):
            f=(k+.5)/15
            x=at+sg*span*.5+reverse*(f-.5)*span
            box(x,y,lo+f*(hi-lo)-.095,span/15+.024,1.96,.21,'stone')
        x=at+sg*span*(1 if reverse==sg else 0)
        box(x,y+(-1 if floor%2 else 1),hi-.13,1.30,3.95,.26,'stone')
    for end in (0,1):
        x=at+sg*(span*end+.035)
        for y in (sy-1.04,sy+3.10):box(x,y,(base+top)*.5,.23,.23,top-base+.5,'frame')
    for level in (base+2.38,base+5.97,base+9.56,top-.20):
        box(at+sg*span*.5,sy+3.22,level,span+.39,.12,1.09,'zinc')
    box(at+sg*span*.5,sy+1.03,top+.33,span+.57,4.49,.21,'alloy')


def crossing(original,batch,palette):
    me=original.data
    strip=range(1029,1043)
    if any('Metro lamps / warm sodium' not in me.materials[me.polygons[i].material_index].name for i in strip):
        raise RuntimeError('The original pedestrian deck changed its lamp indices.')
    # Bottom the redundant 900-mm self-lit strip below the deck surface and
    # remove its emitter material. Keep its polygons for the original city's UVs.
    vset={j for i in strip for j in me.polygons[i].vertices}
    me.materials.append(palette['asphalt']);mute=len(me.materials)-1
    for i in strip:me.polygons[i].material_index=mute
    for i in vset:
        v=me.vertices[i];q=survey(v.co);v.co=world(q[0],q[1],16.92)
    me.update()
    spans=[]
    for idx in range(1015,1029):
        p=me.polygons[idx];coords=[survey(me.vertices[i].co) for i in p.vertices]
        if len(coords)!=4 or not all(16.97<q[2]<17.02 for q in coords):raise ValueError('Crossing deck level')
        def mid(a,b):return [(coords[a][i]+coords[b][i])*.5 for i in range(3)]
        s=Site(mid(0,3),mid(1,2));w=s.w
        spans.append(s)
        for sign in (-1,1):
            # Twin plate-girders and an expansion joint preserve the deck outline.
            batch.box(s,w*.5,sign*5.03,16.29,w+.055,.34,1.40,'frame')
            batch.box(s,w*.5,sign*5.03,15.65,w+.055,.66,.15,'zinc')
            batch.box(s,w*.5,sign*5.68,17.18,w+.045,.41,.40,'stone')
            batch.box(s,w*.5,sign*5.70,18.21,w+.08,.117,.116,'alloy')
            batch.box(s,w*.5,sign*5.70,17.71,w+.08,.077,.072,'frame')
            n=max(5,round(w/2.55))
            for k in range(n):
                batch.box(s,w*k/n,sign*5.70,17.76,.092,.092,.86,'frame')
            # Inward-facing shielded luminaires. Each serves its own pool instead
            # of presenting an uninterrupted luminous rail to the neighbourhood.
            if (idx+sign)%2==0:
                for gx in (w*.2,w*.78):
                    batch.box(s,gx,sign*5.60,17.80,.65,.20,.14,'frame')
                    batch.box(s,gx,sign*5.48,17.77,.48,.035,.075,'opal')
        batch.box(s,w*.5,0,16.34,.27,10.40,.55,'zinc')
    access_tower(batch,spans[0],0,-1)
    access_tower(batch,spans[-1],spans[-1].w,1)


def _known_workshops(mesh):
    # Read the shape grammar: five wall faces (the final one closes the seam),
    # a five-corner eave, and a sequence of saw roofs with triangular end walls.
    # Both public-edit problem buildings are exact matches to this signature.
    hits=[]
    for i in range(len(mesh.polygons)-9):
        p=mesh.polygons[i]
        if len(p.vertices)!=4 or len(mesh.polygons[i+5].vertices)!=5 or len(mesh.polygons[i+8].vertices)!=3:
            continue
        if 'Recessed oxidised steel' not in mesh.materials[p.material_index].name:continue
        q=[survey(mesh.vertices[k].co) for k in p.vertices]
        if not (7810<q[0][0]<8540 and 14100<q[0][1]<15885 and abs(q[0][2])<.1 and q[2][2]>5):continue
        if len(mesh.polygons[i+6].vertices)!=4 or len(mesh.polygons[i+7].vertices)!=4:continue
        corner=survey(mesh.vertices[mesh.polygons[i+1].vertices[1]].co)
        site=Site(q[0],q[1]);depth=math.dist(corner[:2],q[1][:2])
        cycles=0
        while i+9+4*cycles<len(mesh.polygons):
            rp=mesh.polygons[i+6+cycles*4]
            a=mesh.polygons[i+8+cycles*4];b=mesh.polygons[i+9+cycles*4]
            if len(rp.vertices)!=4 or len(a.vertices)!=3 or len(b.vertices)!=3:break
            cycles+=1
        if 2<=cycles<=6 and depth>20:hits.append((i,site,depth,q[2][2],cycles))
    return hits


def apply(scene):
    if bpy.data.collections.get('Edition III / Liangtan works'):return
    o=next(obj for obj in bpy.data.objects if obj.name.startswith('Renewed city blocks') and '06–10' in obj.name)
    bridge=bpy.data.objects['Express tramways / crossing viaducts, station islands and bridges']
    ground=[next(obj for obj in bpy.data.objects if obj.name.startswith('Road and walking network') and '06–10' in obj.name),
            bpy.data.objects['Streets / curb lines, sidewalks and service courts']]
    section=bpy.data.collections.new('Edition III / Liangtan works')
    bpy.data.collections['V2 / Inhabited precincts'].children.link(section)
    colors=palette()
    shell=Fabric(colors);canal=Fabric(colors)
    lots=_known_workshops(o.data)
    if not {64128,51183}.issubset({row[0] for row in lots}):raise ValueError('Two hero workshops missing')
    new_slots={}
    for k,m in colors.items():
        o.data.materials.append(m);new_slots[k]=len(o.data.materials)-1
    for idx,site,depth,h,cycles in lots:
        hero=idx in (64128,51183)
        # The old projected city light image covered entire vertical steel faces
        # with one sodium spot. Limit this physical finish to the workshop lots.
        alloy='alloy' if idx==64128 or idx%4 in (0,1) else 'zinc'
        for k in range(5):o.data.polygons[idx+k].material_index=new_slots[alloy]
        for j in range(cycles):
            u=idx+6+j*4
            o.data.polygons[u].material_index=new_slots['zinc' if (idx+j)%3 else 'alloy']
            o.data.polygons[u+1].material_index=new_slots['dim' if j%3==1 else 'glass']
            for k in (2,3):o.data.polygons[u+k].material_index=new_slots[alloy]
        # Retract the old 0.9-m-thick canopy into the enclosed building on
        # the few lots that had one. Existing mesh/UV/face references stay valid.
        start=idx+6+4*cycles
        first=o.data.polygons[start]
        if 'Anodised bronze / shop canopy' in o.data.materials[first.material_index].name:
            old={v for j in range(start,start+6) for v in o.data.polygons[j].vertices}
            for j in old:
                vertex=o.data.vertices[j];x,ss,z=survey(vertex.co)
                vertex.co=world(x-4.25*site.ds,ss+4.25*site.dx,z)
        grade=site.floor(site.w*.43,-4,ground) if hero else 1.24
        facade(shell,site,depth,h,ground,grade,idx,section,o,hero)
        northlights(shell,site,depth,h,cycles)
    o.data.update()
    crossing(bridge,canal,colors)
    shell.finish('Liangtan / working yards, northlights and loading docks',section,o)
    canal.finish('Liangtan / river footbridge girders, shielded lights and access stairs',section,bridge)
    section['Retrofitted sawtooth workshops']=len(lots)
    section['Retired uninterrupted sodium ribbon (m)']=287
    print('Industrial quay:',len(lots),'workshops;',len(shell.faces)+len(canal.faces),'new faces.',flush=True)
