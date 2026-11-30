"""Exterior unit for Asia One. Coordinates use kilometres and +X to the south."""
import math
import os
import random

import bpy
from mathutils import Matrix, Vector


EXTERIOR = "E | Exterior — Jovian shadow"
CAMERA = "E | Jovian shadow"
AX = Vector((1.0, 0.0, 0.0))
TAU = math.tau


def group(name, parent):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def node(tree, typ):
    return tree.nodes.new(typ)


def swatch(tree, data, stops):
    ramp = node(tree, 'ShaderNodeValToRGB')
    els = ramp.color_ramp.elements
    els.remove(els[1])
    for i, (pos, rgb) in enumerate(stops):
        e = els[0] if i == 0 else els.new(pos)
        e.position = pos
        e.color = (*rgb, 1)
    tree.links.new(data, ramp.inputs[0])
    return ramp.outputs[0]


def scalar(tree, operation, a, b):
    n = node(tree, 'ShaderNodeMath')
    n.operation = operation
    for i, v in enumerate((a, b)):
        if isinstance(v, (float, int)):
            n.inputs[i].default_value = v
        else:
            tree.links.new(v, n.inputs[i])
    return n.outputs[0]


def material(name, rgb, metallic, roughness, emissive=0):
    m = bpy.data.materials.new("E / " + name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    tree = m.node_tree
    p = tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*rgb, 1)
    p.inputs['Metallic'].default_value = metallic
    p.inputs['Roughness'].default_value = roughness
    if emissive:
        p.inputs['Emission Color'].default_value = (*rgb, 1)
        p.inputs['Emission Strength'].default_value = emissive
    else:
        geo = node(tree, 'ShaderNodeNewGeometry')
        noise = node(tree, 'ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 4.7
        noise.inputs['Detail'].default_value = 3
        tree.links.new(geo.outputs['Position'], noise.inputs['Vector'])
        result = swatch(tree, noise.outputs['Fac'], [
            (.23, tuple(.60 * v for v in rgb)),
            (.58, rgb), (.82, tuple(min(1., 1.15*v) for v in rgb))])
        tree.links.new(result, p.inputs['Base Color'])
    return m


def axis(t):
    return Vector((0, math.cos(t), math.sin(t)))


def tangent(t):
    return Vector((0, -math.sin(t), math.cos(t)))


def on_shell(x, t, r):
    return AX*x + axis(t)*r


class MeshBatch:
    """Keep like parts together while retaining face-level editability."""
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.materials = []
        self.indices = []

    def append(self, verts, faces, material):
        base = len(self.vertices)
        self.vertices.extend(verts)
        self.faces.extend(tuple(base + i for i in face) for face in faces)
        if material not in self.materials:
            self.materials.append(material)
        self.indices.extend([self.materials.index(material)]*len(faces))

    def box(self, center, a, b, c, mat):
        verts = [center+a*i+b*j+c*k for i,j,k in (
            (-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
            (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
        self.append(verts, [(3,2,1,0),(4,5,6,7),(0,1,5,4),
                            (1,2,6,5),(2,3,7,6),(3,0,4,7)], mat)

    def plate(self, x0, x1, t0, t1, r0, r1, mat, n=3):
        verts = []
        for j in range(n+1):
            t = t0+(t1-t0)*j/n
            verts.extend([on_shell(x0,t,r0), on_shell(x1,t,r0),
                          on_shell(x0,t,r1), on_shell(x1,t,r1)])
        faces = [(0,1,3,2), (4*n+2,4*n+3,4*n+1,4*n)]
        for j in range(n):
            k=4*j
            faces.extend([(k+2,k+6,k+7,k+3),(k+1,k+5,k+4,k),
                          (k,k+4,k+6,k+2),(k+3,k+7,k+5,k+1)])
        self.append(verts, faces, mat)

    def skinbox(self,x,t,r,l,w,h,mat):
        self.box(on_shell(x,t,r), AX*(l/2), tangent(t)*(w/2), axis(t)*(h/2), mat)

    def strip(self,start,end,width,thick,normal,mat):
        direction = end-start
        if direction.length < .0001:
            return
        trans = normal.cross(direction).normalized()
        self.box((end+start)/2,direction/2,trans*width/2,normal*thick/2,mat)

    def make(self, name, collection, bevel=0):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        for m in self.materials:
            mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index', self.indices)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        if bevel:
            mod = obj.modifiers.new('Machined edges', 'BEVEL')
            mod.width = bevel
            mod.segments = 1
            mod.limit_method = 'ANGLE'
            mod.angle_limit = .50
        return obj


def planet_material():
    m = bpy.data.materials.new('E / Jupiter | belts on unlit hemisphere')
    m.use_nodes = True
    tr = m.node_tree
    tr.nodes.clear()
    co = node(tr,'ShaderNodeTexCoord').outputs['Generated']
    stretched = node(tr,'ShaderNodeVectorMath')
    stretched.operation = 'MULTIPLY'
    tr.links.new(co,stretched.inputs[0])
    stretched.inputs[1].default_value = (6,6,36)
    storms = node(tr,'ShaderNodeTexNoise')
    storms.inputs['Scale'].default_value = 2.2
    storms.inputs['Detail'].default_value = 6
    storms.inputs['Roughness'].default_value = .68
    storms.inputs['Distortion'].default_value = 1.1
    tr.links.new(stretched.outputs[0],storms.inputs[0])
    large = node(tr,'ShaderNodeTexNoise')
    large.inputs['Scale'].default_value=3.75
    large.inputs['Detail'].default_value=4
    large.inputs['Distortion'].default_value=.5
    tr.links.new(co,large.inputs[0])
    xyz = node(tr,'ShaderNodeSeparateXYZ')
    tr.links.new(co,xyz.inputs[0])
    lat = scalar(tr,'ADD',xyz.outputs[2],scalar(tr,'MULTIPLY',large.outputs['Fac'],.065))
    lat = scalar(tr,'ADD',lat,scalar(tr,'MULTIPLY',storms.outputs['Fac'],.018))
    stops = [
        (0.,(.022,.019,.016)),(.14,(.047,.036,.024)),(.18,(.12,.078,.046)),
        (.23,(.043,.029,.019)),(.27,(.13,.092,.063)),(.315,(.18,.135,.087)),
        (.35,(.080,.050,.033)),(.392,(.103,.065,.039)),(.415,(.21,.15,.088)),
        (.47,(.082,.062,.041)),(.498,(.15,.098,.050)),(.532,(.21,.145,.088)),
        (.556,(.087,.054,.034)),(.615,(.17,.114,.068)),(.652,(.058,.037,.025)),
        (.678,(.107,.074,.049)),(.71,(.15,.115,.080)),(.75,(.065,.047,.030)),
        (.83,(.104,.083,.060)),(1.,(.030,.027,.02))]
    belts = swatch(tr,lat,stops)
    # Narrow turbulent jets are layered over the broad planetographic zones.
    ripples=scalar(tr,'MULTIPLY',lat,492)
    waves=scalar(tr,'SINE',ripples,0)
    alt=scalar(tr,'MULTIPLY',scalar(tr,'ADD',waves,1),.50)
    layers=swatch(tr,alt,[(0,(.41,.27,.17)),(.30,(.65,.42,.24)),
                          (.54,(.96,.76,.49)),(.81,(.71,.53,.37)),(1,(.51,.41,.28))])
    jets=node(tr,'ShaderNodeMixRGB')
    jets.blend_type='MULTIPLY'
    jets.inputs[0].default_value=.68
    tr.links.new(belts,jets.inputs[1])
    tr.links.new(layers,jets.inputs[2])
    geo = node(tr,'ShaderNodeNewGeometry')
    d = node(tr,'ShaderNodeVectorMath')
    d.operation='DOT_PRODUCT'
    tr.links.new(geo.outputs['Normal'],d.inputs[0])
    tr.links.new(geo.outputs['Incoming'],d.inputs[1])
    fac=scalar(tr,'ABSOLUTE',d.outputs['Value'],0)
    # Atmospheric scattering across the tangent is intentionally faint in the umbra.
    limb=swatch(tr,fac,[(0,(.56,.48,.37)),(.018,(.27,.205,.135)),
                         (.051,(.101,.074,.043)),(.095,(.04,.026,.013)),
                         (.18,(.009,.006,.003)),(.46,(0,0,0)),(1,(0,0,0))])
    veils=node(tr,'ShaderNodeMixRGB')
    veils.blend_type='MULTIPLY'
    veils.inputs[0].default_value=.44
    tr.links.new(jets.outputs[0],veils.inputs[1])
    tr.links.new(storms.outputs['Fac'],veils.inputs[2])
    radiance=veils.outputs[0]
    # The photographed weather provides geographic detail. The original night radiance
    # and atmospheric tangent are separately editable art direction for this scene.
    texfile=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'media',
                         'Jupiter_PIA07782_NASA_JPL_SSI.jpg')
    if not os.path.isfile(texfile):
        raise FileNotFoundError(texfile)
    im=bpy.data.images.load(texfile,check_existing=True)
    im.name='Cassini PIA07782 • NASA / JPL / Space Science Institute'
    im.pack()
    im.filepath='//../media/Jupiter_PIA07782_NASA_JPL_SSI.jpg'
    env=node(tr,'ShaderNodeTexEnvironment')
    env.image=im
    center=node(tr,'ShaderNodeVectorMath')
    center.operation='SUBTRACT'
    center.inputs[1].default_value=(.5,.5,.5)
    tr.links.new(co,center.inputs[0])
    tr.links.new(center.outputs[0],env.inputs[0])
    val=node(tr,'ShaderNodeRGBToBW')
    tr.links.new(env.outputs[0],val.inputs[0])
    mapped=swatch(tr,val.outputs[0],[(0,(.012,.008,.005)),(.07,(.025,.015,.009)),
                  (.17,(.058,.035,.017)),(.30,(.125,.082,.045)),(.48,(.18,.13,.077)),
                  (.70,(.225,.174,.114)),(1,(.27,.22,.16))])
    plate=node(tr,'ShaderNodeMixRGB')
    plate.inputs[0].default_value=.90
    tr.links.new(veils.outputs[0],plate.inputs[1])
    tr.links.new(mapped,plate.inputs[2])
    radiance=plate.outputs[0]
    m['Cloud map credit']='NASA/JPL/Space Science Institute, Cassini PIA07782 (2000 observations).'
    m['Cloud map source']='https://science.nasa.gov/photojournal/cassinis-best-maps-of-jupiter-cylindrical-map/'
    glow=node(tr,'ShaderNodeMixRGB')
    glow.blend_type='ADD'
    glow.inputs[0].default_value=.85
    tr.links.new(radiance,glow.inputs[1])
    tr.links.new(limb,glow.inputs[2])
    em=node(tr,'ShaderNodeEmission')
    tr.links.new(glow.outputs[0],em.inputs[0])
    em.inputs['Strength'].default_value=.55
    out=node(tr,'ShaderNodeOutputMaterial')
    tr.links.new(em.outputs[0],out.inputs['Surface'])
    return m


def sphere(name, radius, loc, mat, col, seg=96, rings=56):
    import bmesh
    mesh=bpy.data.meshes.new(name)
    bm=bmesh.new()
    bmesh.ops.create_uvsphere(bm,u_segments=seg,v_segments=rings,radius=radius)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    for face in mesh.polygons:
        face.use_smooth=True
    obj=bpy.data.objects.new(name,mesh)
    col.objects.link(obj)
    obj.location=loc
    return obj


def hull_marking(name, caption, loc, normal, along, size, mat, col):
    data=bpy.data.curves.new(name,'FONT')
    data.body=caption
    data.align_x='CENTER'
    data.align_y='CENTER'
    data.size=size
    data.space_character=1.16
    obj=bpy.data.objects.new(name,data)
    col.objects.link(obj)
    obj.location=loc
    obj.rotation_euler=Matrix((along,normal.cross(along),normal)).transposed().to_euler()
    data.materials.append(mat)
    return obj


def runabout(center, direction, side, up, finishes, collection, name):
    """A five-metre two-seat civilian vehicle, with cold gas nozzles and a glazed canopy."""
    metal, primer, graphite, window, bronze, white, ion, light=finishes
    part=MeshBatch()
    def point(x,y,z):
        return center+.001*(direction*x+side*y+up*z)
    def cub(x,y,z,l,w,h,mat):
        part.box(point(x,y,z),direction*l*.0005,side*w*.0005,up*h*.0005,mat)
    stations=[(-2.39,.65,.51,.04),(-2.05,.98,.72,.04),(-1.42,1.08,.81,.025),
              (-.75,1.10,.85,.03),(.11,1.05,.91,.04),(1.03,.94,.83,.075),
              (1.72,.76,.60,.01),(2.26,.47,.38,-.07),(2.48,.20,.17,-.11)]
    for i in range(len(stations)-1):
        x0,w0,h0,z0=stations[i]
        x1,w1,h1,z1=stations[i+1]
        for j in range(16):
            a=j*TAU/16
            b=(j+1)*TAU/16
            coords=[point(x0,w0*math.cos(a),z0+h0*math.sin(a)),
                    point(x0,w0*math.cos(b),z0+h0*math.sin(b)),
                    point(x1,w1*math.cos(b),z1+h1*math.sin(b)),
                    point(x1,w1*math.cos(a),z1+h1*math.sin(a))]
            mat=metal if (i+j)%7 else primer
            if 2<i<7 and 0<=j<=7:
                mat=window if j in (0,1,2,5,6,7) or (i in (4,5) and j in (3,4)) else graphite
            elif j in (8,15) and 0<i<7:
                mat=bronze
            part.append(coords,[(0,1,2,3)],mat)
            if mat==window and i in (4,5):
                p=coords[0].lerp(coords[1],.06)
                q=coords[3].lerp(coords[2],.06)
                part.strip(p+(p-center).normalized()*.000007,q+(q-center).normalized()*.000007,
                           .00003,.000012,(p-center).normalized(),graphite)
    for sign in (-1,1):
        cub(-1.12,sign*.95,-.23,1.80,.46,.56,graphite)
        cub(-1.05,sign*1.00,-.23,1.37,.45,.49,primer)
        cub(-1.73,sign*.92,.11,.46,.38,.18,white)
        cub(-2.12,sign*.77,-.24,.43,.52,.55,graphite)
        for radius,x,mat in ((.265,-2.45,metal),(.203,-2.46,graphite),(.128,-2.47,ion)):
            mid=point(x,sign*.77,-.24)
            ring=[mid+radius*.001*(side*math.cos(TAU*j/20)+up*math.sin(TAU*j/20)) for j in range(20)]
            part.append(ring,[tuple(range(19,-1,-1))],mat)
        cub(1.32,sign*.82,-.02,.18,.06,.11,light)
        cub(-.03,sign*1.056,-.07,.60,.025,.061,white)
    cub(-2.18,0,.32,.48,1.11,.22,graphite)
    cub(-1.42,0,.74,.48,.53,.19,primer)
    cub(-1.15,0,.84,.42,.31,.09,white)
    # Rear pressure bulkhead.
    ring=[point(-2.391,.65*math.cos(TAU*j/24),.04+.51*math.sin(TAU*j/24)) for j in range(24)]
    part.append(ring,[tuple(range(23,-1,-1))],graphite)
    obj=part.make(name,collection)
    obj.data.transform(Matrix.Translation(-center))
    obj.location=center
    return obj


def build_exterior():
    existing=bpy.data.objects.get(CAMERA)
    if existing:
        return existing
    root=group(EXTERIOR,bpy.context.scene.collection)
    ship=group('E.1 | Asia One / radiation shielding & north port',root)
    sky=group('E.2 | Jovian night / distant traffic',root)
    rig=group('E.3 | Exterior camera and light rig',root)
    rand=random.Random(216033)
    hull=[material('Oxide primer %02d'%i,rgb,.48,.55) for i,rgb in enumerate([
        (.17,.196,.197),(.20,.222,.222),(.245,.254,.239),(.13,.158,.160),
        (.285,.295,.28),(.105,.12,.12),(.205,.181,.145)])]
    dark=material('Uncoated graphite ribs',(.033,.046,.051),.53,.47)
    gun=material('Carbon radiator core',(.014,.021,.023),.42,.54)
    rail=material('Bare shield lips',(.195,.216,.212),.71,.38)
    white=material('Ceramic maintenance panels',(.41,.425,.39),.28,.59)
    rust=material('Red oxide ceramic',(.245,.098,.044),.42,.63)
    yellow=material('Aged safety ochre',(.36,.217,.066),.28,.66)
    mark=material('Maintenance paint',(.64,.65,.59),.12,.58)
    glacial=material('White dock lamps',(.71,.89,1.0),.14,.33,3.8)
    amber=material('Sodium berth beacons',(1.0,.41,.095),.1,.34,3)
    red=material('Port warning light',(.92,.046,.012),.08,.43,2.9)
    sea=material('Ion chamber sightglass',(.028,.115,.19),.56,.35,.8)
    skin=MeshBatch()
    seams=MeshBatch()
    heat=MeshBatch()
    lit=MeshBatch()
    parts=MeshBatch()
    equipment=MeshBatch()
    # Kilometre-wide shields are made up of small patch-plated rafts and narrow trenches.
    skin.plate(.018,44.982,0,TAU,4.005,4.03,hull[5],160)
    bounds=[.10,1.45,4.25,8.10,10.65,13.12,16.55,20.88,23.5,26.18,29.60,33.44,
            36.1,38.42,40.22,42.88,44.9]
    nang=36
    for i,(x0,x1) in enumerate(zip(bounds,bounds[1:])):
        for j in range(nang):
            da=TAU/nang
            t=j*da
            r=4.043+rand.uniform(0,.038)
            gap=.0022
            mat=rand.choices(hull,weights=[27,22,11,21,6,9,4])[0]
            skin.plate(x0+.025,x1-.025,t+gap,t+da-gap,4.024,r,mat,4)
            # Fine shield cassettes sit inside the much larger primary repair rafts.
            if rand.random()<.70:
                xcut=x0+rand.uniform(.32,.65)*(x1-x0)
                panel=rand.choice([hull[0],hull[1],hull[2],hull[3]])
                skin.plate(x0+.09,xcut-.015,t+.014,t+da*.48,r+.0005,r+.004,panel,3)
                for k in range(3):
                    xt=xcut+.04+(x1-xcut-.115)*k/3
                    skin.plate(xt,xt+(x1-xcut-.115)/3-.02,t+da*.52,t+da-.012,
                               r+.0005,r+.004,panel if k<2 else mat,3)
            if rand.random()<.87:
                # Offset service hatch and serialized inspection panels.
                xp=rand.uniform(x0+.23,x1-.23)
                w=rand.uniform(.10,.27)
                ta=t+rand.uniform(.045,.125)
                skin.skinbox(xp,ta,r+.012,w*rand.uniform(1.5,3.2),w,.022,
                             rand.choice([dark,hull[1],hull[4],white]))
                if rand.random()<.24:
                    skin.skinbox(xp+.01,ta,r+.024,.10,.024,.014,yellow)
            if (i*7+j*13)%8 in (0,3):
                dx=(x1-x0)*.20
                for n in range(3):
                    skin.skinbox(x0+dx+n*.13,t+da*.27,r+.01,.087,.026,.008,mark)
            if i in (1,5,8,11,14) and j%3!=2:
                mid=(x0+x1)/2
                wid=da*.61
                heat.plate(mid-.54,mid+.54,t+.033,t+.033+wid,r+.005,r+.033,gun,3)
                for n in range(10):
                    heat.skinbox(mid-.47+n*.105,t+.086,r+.054,.041,.37,.065,rail if n%4==0 else dark)
    # Discrete service recesses, vaulted exchanger housings, hose bundles and truss catwalks.
    for si,(xc,tc,length) in enumerate([
            (2.8,2.26,2.1),(6.55,3.14,2.6),(9.9,2.35,2.5),(14.0,2.98,3.7),
            (18.1,1.95,3.9),(22.8,2.69,3.65),(27.7,3.32,2.7),(31.3,2.06,3.4),
            (35.45,2.70,2.0),(38.75,3.07,2.65),(6.7,.74,3.6),(21.,1.15,3.6)]):
        lo,hi=xc-length/2,xc+length/2
        equipment.plate(lo,hi,tc-.062,tc+.062,4.075,4.13,dark,6)
        for b in range(3):
            t=tc+(b-1)*.025
            equipment.skinbox(xc,t,4.155,length-.18,.060,.065,rail if b==1 else hull[1])
        for l in range(6):
            xx=lo+.16+l*(length-.31)/5
            equipment.skinbox(xx,tc,4.190,.065,.44,.075,hull[2])
        for sign in (-1,1):
            ta=tc+sign*.056
            for l in range(5):
                x=lo+l*(length/5)
                st=on_shell(x,ta,4.14)
                en=on_shell(x+length/5,ta,4.36)
                equipment.strip(st,en,.038,.03,tangent(ta),rail)
                equipment.strip(on_shell(x,ta,4.36),on_shell(x+length/5,ta,4.14),
                                .038,.03,tangent(ta),rail)
            equipment.skinbox(xc,ta,4.36,length,.068,.045,rail)
        if si%3==0:
            equipment.skinbox(xc-.25,tc,4.26,.58,.33,.16,white)
            equipment.skinbox(xc-.24,tc,4.346,.18,.28,.022,yellow)
    # Stepped radiator banks and compact masts interrupt only a few portions of the silhouette.
    for xc,tc,length in ((12.3,1.38,2.6),(30.2,1.31,3.2),(4.5,4.15,1.4),(34.8,4.17,2.3)):
        equipment.skinbox(xc,tc,4.19,length,.47,.23,dark)
        for j in range(7):
            x=xc+(j-3)*length/8
            equipment.skinbox(x,tc,4.45,.075,.37,.59,rail if j%3 else dark)
        for edge in (-1,1):
            equipment.skinbox(xc,tc+edge*.043,4.738,length*.86,.040,.046,hull[3])
    for x,tz,h in ((4.9,1.40,.65),(26.8,1.27,.48),(37.5,1.35,.38),(6.8,3.99,.41)):
        equipment.skinbox(x,tz,4.12,.54,.38,.18,hull[4])
        equipment.skinbox(x,tz,4.22+h/2,.065,.065,h,rail)
        equipment.skinbox(x,tz,4.23+h,.24,.043,.057,hull[2])
        lit.skinbox(x,tz,4.283+h,.018,.018,.019,red)
    # Circumferential load bands have service walkways and visible expansion breaks.
    for j,x in enumerate((.15,1.50,8.16,16.63,23.55,33.48,38.55,42.98,44.83)):
        width=.26 if j in (0,1,7,8) else .15
        seams.plate(x-width,x+width,0,TAU,4.026,4.08,dark,160)
        for n in range(64):
            t=n*TAU/64
            seams.plate(x-width*.74,x+width*.74,t+.003,t+TAU/64-.003,
                        4.065,4.128,rail if n%7!=0 else hull[6],3)
        for off in (-width,width):
            seams.plate(x+off-.017,x+off+.017,0,TAU,4.063,4.116,hull[3],160)
    # Three uninterrupted conduits per meridian and equipment bogies along the outer drum.
    for lane in range(8):
        t=TAU*(lane+.32)/8
        for side in (-1,1):
            seams.skinbox(22.4,t+.023*side,4.115,43.2,.054,.063,rail)
        for x in (2.5,6.,12.,19.,27.,31.,35.,41.5):
            parts.skinbox(x,t,4.18,1.35,.36,.22,dark)
            parts.skinbox(x+.09,t,4.31,1.08,.30,.095,hull[2])
            parts.skinbox(x-.34,t,4.361,.22,.212,.035,rust)
            for side in (-1,1):
                lit.skinbox(x+.44,t+side*.028,4.366,.044,.026,.008,amber)
    # Clustered heat rejection banks at the propulsion end; small fins preserve the cylinder silhouette.
    for j in range(12):
        t=TAU*(j+.5)/12
        for x,m in ((39.4,5),(42.0,8)):
            parts.skinbox(x,t,4.15,1.65,.62,.18,dark)
            for k in range(m):
                px=x+(k/(m-1)-.5)*1.55
                heat.skinbox(px,t,4.32,.053,.61,.35,rail if k in (0,m-1) else dark)
    # The habitat proper ends at x=0 and x=45. Entire entrance apron is outside this interval.
    for xstart,sign in ((-.02,-1),(45.02,1)):
        da=TAU/48
        for rad0,rad1 in ((.017,.28),(.29,1.25),(1.26,2.32),(2.33,3.29),(3.3,4.052)):
            for j in range(48):
                t=j*da
                f=xstart+sign*.05
                a,b=sorted((xstart,f))
                parts.plate(a,b,t+.0009,t+da-.0009,rad0,rad1,
                            rand.choices(hull,weights=[23,24,14,19,9,7,4])[0],4)
        for ring in (.32,1.26,2.32,3.30,3.94):
            a,b=sorted((xstart+sign*.04,xstart+sign*.14))
            seams.plate(a,b,0,TAU,ring-.029,ring+.029,rail,160)
        for j in range(32):
            t=j*TAU/32
            a,b=sorted((xstart+sign*.083,xstart+sign*.17))
            parts.plate(a,b,t-.007,t+.007, .29,4.0,dark,2)
            # The radial tracks, berth canopies and apron floodlights.
            for r in (1.2,2.05,2.9,3.58):
                s=on_shell(xstart+sign*.17,t,r)
                parts.box(s, AX*.055,tangent(t)*.085,axis(t)*.21,hull[2])
                if (j+round(r*10))%4!=0:
                    lit.box(s+AX*(sign*.065),AX*.009,tangent(t)*.007,
                            axis(t)*.021,amber if j%5==0 else glacial)
            if j%3!=1 and sign==-1:
                # Lined hardstands with isolated shuttle berths on the transit apron.
                for k in range(3):
                    rr=2.53+k*.21
                    tt=t+.049
                    parts.box(on_shell(-.085,tt,rr),AX*.010,tangent(tt)*.13,axis(tt)*.073,dark)
                    for h in (-1,1):
                        o=on_shell(-.103,tt,rr)+tangent(tt)*.107*h
                        lit.box(o,AX*.003,tangent(tt)*.005,axis(tt)*.033,amber)
        a,b=sorted((xstart+sign*.14,xstart+sign*.22))
        seams.plate(a,b,0,TAU,.024,.29,dark,64)
        # North port exit safety perimeter, radius approximately 100 metres.
        if sign==-1:
            a,b=sorted((xstart+sign*.226,xstart+sign*.23))
            lit.plate(a,b,0,TAU,.099,.104,red,80)
        else:
            for j in range(7):
                t=j*TAU/7
                parts.skinbox(45.22,t,1.02,.33,.39,.45,gun)
                lit.skinbox(45.37,t,1.02,.04,.29,.33,sea)
    for j in range(5):
        t=TAU*(j+.62)/5
        for x in (3.2,10.1,22.4,28.5,37.,43.7):
            lit.skinbox(x,t,4.15,.037,.034,.034,red if j%2 else glacial)
    skin.make('Shield rafts | repair plates, hatches and survey marks',ship)
    seams.make('Hoop girders & paired longitudinal conduits',ship)
    heat.make('Heat sinks | individual louvres and radiator blades',ship)
    parts.make('North airfield and aft machinery | radials, docks & bogies',ship)
    equipment.make('Exposed service trenches | trunking, gantries and telemetry equipment',ship)
    lit.make('Exterior practical lighting | berths, rail markers & exit safety ring',ship)
    t=2.74
    for center,caption,size in ((5.9,'ASIA 01',.41),(6.00,'NORTH BERTH   /   001',.095),
                                (28.2,'01',.43),(35.,'A–1',.27)):
        angle=t if size>.10 else t-.057
        hull_marking('Hull identification | '+caption,caption,on_shell(center,angle,4.104),
                     axis(angle),AX,size,mark,ship)
    # Camera looks from an approaching vessel across the north circular airfield.
    camera=bpy.data.cameras.new(CAMERA)
    cam=bpy.data.objects.new(CAMERA,camera)
    rig.objects.link(cam)
    cam.location=(-31,-47.5,19.1)
    target=Vector((18.,0.,.85))
    forward=(target-cam.location).normalized()
    cam.rotation_euler=forward.to_track_quat('-Z','Y').to_euler()
    camera.lens=48.5
    camera.clip_start=.0015
    camera.clip_end=7000
    camera.passepartout_alpha=.95
    right=cam.rotation_euler.to_matrix()@Vector((1,0,0))
    up=cam.rotation_euler.to_matrix()@Vector((0,1,0))
    cameraloc=Vector(cam.location)
    # Angularly scaled photographic backdrop, kept independent of the 1 km habitat geometry.
    # In full shadow Jupiter is seen primarily through weak indigenous light.
    jup=sphere('Jupiter | thermal night belts and atmospheric tangent',1060,
               cameraloc+forward*850-right*315-up*990,planet_material(),sky,256,160)
    jup.rotation_euler=(up*.39+right*.12+forward*.92).normalized().to_track_quat('Z','Y').to_euler()
    jup['representation']='Angularly scaled night-side backdrop; habitat and its equipment use km units.'
    if hasattr(jup,'visible_shadow'):
        jup.visible_shadow=False
        jup.visible_diffuse=False
        jup.visible_glossy=False
    # Starlight is geometric so it does not require any changes to the interior world settings.
    stars=MeshBatch()
    night=bpy.data.materials.new('E / Interplanetary background')
    night.use_nodes=True
    nt=night.node_tree
    nt.nodes.clear()
    em=node(nt,'ShaderNodeEmission')
    em.inputs[0].default_value=(.00038,.00068,.00102,1.)
    out=node(nt,'ShaderNodeOutputMaterial')
    nt.links.new(em.outputs[0],out.inputs[0])
    black=cameraloc+forward*3100
    stars.append([black-right*2200-up*1200,black-right*2200+up*1200,
                  black+right*2200+up*1200,black+right*2200-up*1200],[(0,1,2,3)],night)
    star_mats=[material('Field star '+str(n),rgb,0,.9,1) for n,rgb in enumerate([
        (.12,.13,.16),(.25,.28,.31),(.47,.51,.57),(.55,.47,.36)])]
    for j in range(240):
        d=2600+rand.uniform(-80,80)
        center=cameraloc+forward*d+right*rand.uniform(-1090,1090)+up*rand.uniform(-510,510)
        r=rand.choices([.18,.28,.43,.69],weights=[40,35,18,7])[0]
        stars.append([center-right*r,center+up*r,center+right*r,center-up*r],
                     [(0,1,2,3)],rand.choice(star_mats))
    star_obj=stars.make('Outer field | sparse distant stars',sky)
    if hasattr(star_obj,'visible_shadow'):
        star_obj.visible_shadow=False
        star_obj.visible_diffuse=False
    # North America One is a 40 km sphere on the neighboring line about 50 km away.
    satellite=Vector((9.,53.,14.))
    sr=20
    sph=sphere('North America One | 40 km diameter pressure sphere',sr,satellite,hull[5],sky,144,80)
    bands=MeshBatch()
    for n in range(21):
        phi=math.radians(-78+7.8*n)
        r=sr*math.cos(phi)
        for k in range(112):
            a=k*TAU/112
            b=(k+1)*TAU/112
            p=satellite+Vector((r*math.cos(a),r*math.sin(a),sr*math.sin(phi)))
            q=satellite+Vector((r*math.cos(b),r*math.sin(b),sr*math.sin(phi)))
            normal=((p+q)/2-satellite).normalized()
            bands.strip(p+.025*normal,q+.025*normal,.043,.035,normal,dark)
            if k%7==n%6 and n%2:
                bands.strip(p+.049*normal,p.lerp(q,.19)+.049*normal,.031,.014,normal,amber)
    naba=bands.make('North America One | pressure bands and port lamps',sky)
    glass=material('Runabout canopy / smoked armoured glazing',(.032,.073,.080),.74,.19,.12)
    ion=material('Indigo tug nozzles',(.10,.49,1),.1,.28,3.6)
    trim=(white,hull[1],dark,glass,yellow,mark,ion,glacial)
    course=(-right*.66+up*.18+forward*.73).normalized()
    stbd=up.cross(course).normalized()
    roof=course.cross(stbd).normalized()
    # A second two-passenger car crosses the camera vessel at a distance of 115 m.
    close_car=cameraloc+forward*.115+right*.0268-up*.0114
    first_car=runabout(close_car,course,stbd,roof,trim,ship,'Crossing civilian runabout | five-metre two-seat transport')
    other_car=runabout(cameraloc+forward*.68-right*.196+up*.023,course,stbd,roof,trim,ship,
                       'Outbound runabout | north port departure lane')
    # Powerful distant sources are receiver-linked to prevent cross-lighting the city interior.
    receivers=group('E.4 | Exterior lighting receivers',root)
    for obj in list(ship.objects)+[sph,naba]:
        receivers.objects.link(obj)
    def lamp(name,loc,energy,color,size):
        data=bpy.data.lights.new(name,'AREA')
        data.energy=energy
        data.color=color
        data.shape='DISK'
        data.size=size
        obj=bpy.data.objects.new(name,data)
        rig.objects.link(obj)
        obj.location=loc
        obj.rotation_euler=(Vector((16,0,0))-obj.location).to_track_quat('-Z','Y').to_euler()
        if hasattr(obj,'light_linking'):
            obj.light_linking.receiver_collection=receivers
        return obj
    lamp('E | Reflected light from port operations',(-27,-18,31),31000,(.75,.85,1.),28)
    lamp('E | Warm grazing light from neighboring city',(32,26,9),21000,(1.,.70,.40),17)
    lamp('E | Low returning light from the night-side disc',(30,-16,-19),9500,(.66,.48,.31),28)
    close_key=lamp('E | Inspection lamp from the camera vessel',close_car+up*.005-right*.006-forward*.012,
                   .0013,(.74,.83,1.),.009)
    close_key.rotation_euler=(close_car-close_key.location).to_track_quat('-Z','Y').to_euler()
    # The approach formation shares the camera vessel's velocity. Drift between the
    # vehicles remains visible against the much slower background parallax.
    bpy.context.view_layer.update()
    for o,drift in [(first_car,-right*.007+up*.0018+forward*.023),
                    (close_key,-right*.007+up*.0018+forward*.023),
                    (other_car,right*.064+up*.017+forward*.09)]:
        o.parent=cam
        o.matrix_parent_inverse=cam.matrix_world.inverted()
        start=o.location.copy()
        o.keyframe_insert(data_path='location',frame=1)
        o.location=start+drift
        o.keyframe_insert(data_path='location',frame=120)
        o.location=start
    root['shot_family']='EXTERIOR'
    return cam


if __name__=='__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.camera=build_exterior()
    sc.render.engine='CYCLES'
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from cycles_device import activate
    activate(sc)
    sc.cycles.samples=int(os.environ.get('ASIA_EXT_SAMPLES','16'))
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=3
    sc.world=bpy.data.worlds.new('Night sky')
    sc.world.color=(.0006,.0007,.0009)
    sc.render.resolution_x=int(os.environ.get('ASIA_EXT_WIDTH','1050'))
    sc.render.resolution_y=2*round(sc.render.resolution_x/2.15/2)
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_depth='16' if sc.render.resolution_x>=2000 else '8'
    sc.render.image_settings.color_mode='RGB'
    sc.view_settings.view_transform='AgX'
    sc.render.filepath=os.environ.get('ASIA_EXT_PROOF',os.path.join(os.path.dirname(os.path.dirname(__file__)),'proofs','e_shadow_v1.png'))
    bpy.ops.render.render(write_still=True)
