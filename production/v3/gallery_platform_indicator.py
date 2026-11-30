"""Refit the existing illuminated operating pedestal beside the docked north lift."""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT / "production"))
sys.path.insert(0,str(ROOT / "production/v3"))
from exterior import MeshBatch
from industrial_quay import shot_visibility
from gallery_tracks import socket


NAME = "Gallery still / north lift docking pedestal"
SOURCE = "Station | mooring jaws, equipment racks and bundled conduits"
CENTER = Vector((11.65,8.20,0))
UP = Vector((0,0,1))
FRONT = Vector((-.85,-.527,0)).normalized()
RIGHT = Vector((-FRONT.y,FRONT.x,0))


def original_specs():
    def key(x,y,zmin,zmax,n):
        return (round(x,4),round(y,4),round(zmin,4),round(zmax,4),n)
    return {
        SOURCE: {key(11.65,8.2,a,b,16) for a,b in ((.004,.08),(.08,2.48),(1.10,1.31),(2.45,2.77),(2.73,2.79))},
        "Pressure-hoop forgings, dock sockets and intercom casing": {key(11.54,8.15,z-.24,z+.24,8) for z in (.34,1.94)},
        "Machined hoop shoulders and replaceable cover plates": {key(11.54,7.958,z-.206,z+.206,8) for z in (.34,1.94)},
        "Glazing gaskets, protected conduits and recessed tracks": {key(11.55,8.047,z-.014,z+.014,8) for z in (1.47,1.55,1.63,1.71)},
        "Threaded fasteners and dark recessed bolt drives": {
            key(11.54+dx,7.9445,z+dz-.014*math.sqrt(3)/2,z+dz+.014*math.sqrt(3)/2,12)
            for z in (.34,1.94) for dz in (-.154,.154) for dx in (-.104,.104)},
        "Status lights and contact switches": {key(11.54+dx,7.935,1.99-.027,1.99+.027,32) for dx in (-.055,.055)},
    }


def original_components(scene):
    """Select the documented local primitives even after other batches have been edited."""
    result = []
    for name, specs in original_specs().items():
        source = scene.objects[name]
        bm = bmesh.new()
        bm.from_mesh(source.data)
        selected, seen, found = [],set(),set()
        for seed in bm.verts:
            if seed in seen:
                continue
            seen.add(seed)
            stack, island = [seed],[]
            while stack:
                vertex=stack.pop()
                island.append(vertex)
                for edge in vertex.link_edges:
                    other=edge.other_vert(vertex)
                    if other not in seen:
                        seen.add(other)
                        stack.append(other)
            xs,ys,zs=zip(*(v.co[:] for v in island))
            signature = (round((max(xs)+min(xs))/2,4),round((max(ys)+min(ys))/2,4),
                         round(min(zs),4),round(max(zs),4),len(island))
            if signature in specs:
                if signature in found:
                    raise ValueError(f"Ambiguous pedestal component in {name}: {signature}")
                found.add(signature)
                selected.extend(island)
        if specs != found:
            bm.free()
            raise ValueError(f"Missing pedestal components in {name}: {sorted(specs-found)}")
        result.append((source,bm,selected))
    return result


def position(u,v,z):
    return CENTER+RIGHT*u+FRONT*v+UP*z


def rounded_outline(width, depth, radius):
    hx,hy=width/2,depth/2
    radius=min(hx,hy,radius)
    out=[]
    for i,(x,y) in enumerate(((hx-radius,hy-radius),(-hx+radius,hy-radius),
                               (-hx+radius,-hy+radius),(hx-radius,-hy+radius))):
        for j in range(9):
            a=(i+j/8)*math.pi/2
            out.append((x+radius*math.cos(a),y+radius*math.sin(a)))
    return out


def loft(batch, levels, mat):
    """Radiused horizontal sections with a machined bevel already built into each rim."""
    verts=[]
    for z,w,d,r in levels:
        verts.extend(position(u,v,z) for u,v in rounded_outline(w,d,r))
    n=len(verts)//len(levels)
    faces=[tuple(range(n)),tuple(reversed(range(len(verts)-n,len(verts))))]
    for i in range(len(levels)-1):
        for j in range(n):
            k=(j+1)%n
            faces.append((i*n+k,i*n+j,(i+1)*n+j,(i+1)*n+k))
    batch.append(verts,faces,mat)


def insert(batch,u,z,w,h,r,v0,v1,mat):
    """Closed gasket, cover or lens on the storefront side of the enclosure."""
    border=rounded_outline(w,h,r)
    n=len(border)
    verts=[position(u+x,v,z+y) for v in (v0,v1) for x,y in border]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
    batch.append(verts,faces,mat)


def disc(batch,u,z,profile,mat,sides=28,angle=0):
    verts=[]
    for v,r in profile:
        for i in range(sides):
            a=i*math.tau/sides+angle
            verts.append(position(u+r*math.cos(a),v,z+r*math.sin(a)))
    faces=[tuple(reversed(range(sides))),tuple(range(len(verts)-sides,len(verts)))]
    for j in range(len(profile)-1):
        for i in range(sides):
            k=(i+1)%sides
            faces.append((j*sides+i,j*sides+k,(j+1)*sides+k,(j+1)*sides+i))
    batch.append(verts,faces,mat)


def alloy(name,c,metal,rough,emission=0):
    m=bpy.data.materials.new("North dock / "+name)
    m.diffuse_color=(*c,1)
    m.use_nodes=True
    p=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value=(*c,1)
    p.inputs["Metallic"].default_value=metal
    p.inputs["Roughness"].default_value=rough
    if emission:
        p.inputs["Emission Color"].default_value=(*c,1)
        p.inputs["Emission Strength"].default_value=emission
    return m


def legend(collection,source,material):
    font=bpy.data.fonts.load(str(ROOT/"media/fonts/NotoSansJP-Bold.ttf"),check_existing=True)
    if not font.packed_file:
        font.pack()
    curve=bpy.data.curves.new("Lens lettering / DOCKED","FONT")
    curve.body="DOCKED"
    curve.font=font
    curve.align_x="CENTER"
    curve.align_y="CENTER"
    curve.size=.128
    curve.resolution_u=5
    curve.materials.append(material)
    obj=bpy.data.objects.new("Gallery still / docking confirmation",curve)
    collection.objects.link(obj)
    obj.parent=source.parent
    obj.location=position(0,.135,1.883)
    obj.rotation_euler=Matrix((RIGHT,UP,FRONT)).transposed().to_euler()
    shot_visibility(obj,source)
    if "visibility_channels" in source:
        obj["visibility_channels"]=source["visibility_channels"]
    return obj


def build(scene):
    if NAME in scene.objects:
        return scene.objects[NAME]
    source=scene.objects[SOURCE]
    collection=source.users_collection[0]
    selected=original_components(scene)
    graphite=bpy.data.materials["V2 North / Graphite / phosphated casting"]
    black=bpy.data.materials["V2 North / Cable jacket and panel seal"]
    alloy_edge=bpy.data.materials["V2 North / Machined aluminium contact face"]
    dark_metal=bpy.data.materials["V2 North / Secondary galvanized members"]
    casing=alloy("cast pearl-grey cabinet",(.315,.368,.353),.49,.39)
    face=alloy("petrol enamel door",(.088,.146,.142),.42,.41)
    glass=alloy("smoked indicator lens",(.019,.037,.036),.14,.27)
    standby=alloy("recessed amber marker",(.71,.34,.097),.03,.34,.21)
    live=alloy("closed-dock indication",(.48,.79,.624),.06,.35,.54)
    batch=MeshBatch()
    # Retain the original floor datum; four expansion bolts fasten the oval plinth.
    loft(batch,[(.003,.391,.329,.10),(.011,.409,.342,.103),(.024,.409,.342,.103)],black)
    loft(batch,[(.021,.407,.340,.102),(.034,.407,.340,.102),(.052,.388,.317,.099),
                (.063,.365,.292,.091)],graphite)
    for u in (-.157,.157):
        for v in (-.077,.077):
            point=position(u,v,0)
            socket(batch,point.x,point.y,.059,.0095,dark_metal,black)
    # A single casting rises from a radiused toe and narrows gradually towards the lamp.
    loft(batch,[(.056,.328,.228,.067),(.085,.346,.246,.068),(.182,.346,.246,.068),
                (.290,.340,.238,.066),(2.27,.340,.238,.066),(2.48,.338,.235,.065),
                (2.58,.334,.228,.061),(2.643,.328,.218,.060)],casing)
    # The height of the original amber cap is retained. A thin hood shades its diffuser.
    loft(batch,[(2.628,.326,.216,.060),(2.647,.330,.220,.060),(2.661,.328,.215,.060)],graphite)
    loft(batch,[(2.655,.314,.201,.054),(2.693,.314,.201,.054),(2.698,.310,.198,.052)],standby)
    loft(batch,[(2.693,.328,.218,.058),(2.701,.343,.233,.061),(2.724,.341,.231,.060),
                (2.736,.325,.216,.058)],dark_metal)
    # The paired leaves and small window cutouts are the closed-door symbol.
    insert(batch,0,1.98,.265,.507,.037,.116,.122,black)
    insert(batch,0,1.98,.249,.491,.030,.121,.125,dark_metal)
    insert(batch,0,1.98,.231,.469,.024,.124,.129,glass)
    for u in (-.044,.044):
        insert(batch,u,2.071,.063,.086,.008,.129,.131,live)
        insert(batch,u,2.087,.034,.026,.004,.131,.132,glass)
    insert(batch,0,2.020,.166,.006,.002,.129,.131,live)
    insert(batch,0,1.965,.181,.004,.0015,.129,.131,dark_metal)
    # Between the upper status and lower service access, retain the capped test socket.
    disc(batch,0,1.237,[(.118,.051),(.123,.054),(.131,.054),(.139,.046)],graphite)
    disc(batch,0,1.237,[(.138,.043),(.147,.043),(.153,.038)],dark_metal)
    insert(batch,0,1.237,.049,.009,.003,.153,.157,graphite)
    # A single sealed access door sits flush to the casting; a captive latch and two
    # flush screws locate its edge in the grazing light.
    insert(batch,0,.688,.239,.800,.030,.117,.120,black)
    insert(batch,0,.688,.231,.789,.025,.119,.122,face)
    disc(batch,0,.371,[(.121,.017),(.125,.016)],dark_metal)
    disc(batch,0,.371,[(.125,.009),(.126,.009)],black,6)
    for u in (-.084,.084):
        disc(batch,u,1.039,[(.121,.010),(.124,.009)],dark_metal)
        disc(batch,u,1.039,[(.124,.0045),(.125,.0045)],black,6)
    for old,bm,vertices in selected:
        bmesh.ops.delete(bm,geom=vertices,context="VERTS")
        bm.to_mesh(old.data)
        old.data.update()
        bm.free()
    obj=batch.make(NAME,collection)
    obj.parent=source.parent
    shot_visibility(obj,source)
    if "visibility_channels" in source:
        obj["visibility_channels"]=source["visibility_channels"]
    obj["Function"]="Operating pedestal beside the north lift: docking confirmation and service connection."
    legend(collection,source,live)
    return obj
