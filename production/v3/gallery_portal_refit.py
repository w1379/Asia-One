"""Re-form the cabin eave, pressure hoops and landing-side door check for the poster study.

Apply to the editable refined scene in memory. All dimensions are local lift metres.
"""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from exterior import MeshBatch
from v2.transfer import box, sleeve, turned


NAME = 'Gallery study / formed eave and pressure portal'
CAR = 'Car | ceramic and aluminium monocoque'
CAST = 'Pressure-hoop forgings, dock sockets and intercom casing'
CHEEKS = 'Machined hoop shoulders and replaceable cover plates'
SEALS = 'Glazing gaskets, protected conduits and recessed tracks'
METAL = 'Service fittings, translation rails and floor hardware'
BOLTS = 'Threaded fasteners and dark recessed bolt drives'
HOOPS = ((6.46, 8.11, .32), (10.55, 8.29, .48))
X, Y, Z = Vector((1,0,0)), Vector((0,1,0)), Vector((0,0,1))


def remove_donors(scene):
    """Validate each connected island against the V1 roof and V2 hoop dimensions."""
    counts = {CAR:5, CAST:2, CHEEKS:4, SEALS:16, METAL:46, BOLTS:12}
    prepared = []
    try:
        for name, count in counts.items():
            ob = scene.objects[name]
            bm = bmesh.new()
            prepared.append((ob, bm, []))
            bm.from_mesh(ob.data)
            seen = set()
            picked = prepared[-1][2]
            for first in bm.verts:
                if first in seen:
                    continue
                stack, island = [first], []
                seen.add(first)
                while stack:
                    v = stack.pop()
                    island.append(v)
                    for link in v.link_edges:
                        other = link.other_vert(v)
                        if other not in seen:
                            seen.add(other)
                            stack.append(other)
                nv = len(island)
                centre = sum((v.co for v in island), Vector()) / nv
                x, y, z = centre
                mat = ob.data.materials[island[0].link_faces[0].material_index].name
                if name == CAR:
                    found = (nv == 18 and (abs(z-4.125)<.001 or abs(z-4.405)<.001)
                             or nv == 8 and 'Frosted light well' in mat)
                elif name in (CAST, CHEEKS, SEALS) and nv == 100:
                    found = any(abs(x-hx)<w*.5+.04 and hy+.15<y<hy+1.8 for hx,hy,w in HOOPS)
                elif name == SEALS:
                    found = nv == 24 and 9.40 < x < 9.90 and 7.9 < y < 8.25 and .038 < z < .39
                elif name in (METAL, BOLTS):
                    plug = any(abs(y-hy)<.001 and hx-w*.5-.145 < x < hx-w*.5+.01
                               and min(abs(z-h) for h in (.59,1.83,3.03))<.001 for hx,hy,w in HOOPS)
                    rod = nv==48 and abs(y-8.15)<.001 and .21<z<1.73 and abs(x-9.66-(z-.21)*.81/1.52)<.001
                    found = (name==METAL and nv==48 and (plug or rod)) or (name==BOLTS and nv==12 and plug)
                else:
                    found = False
                if found:
                    picked.append(island)
            if len(picked) != count:
                raise ValueError(f'{name}: expected {count} original portal parts, found {len(picked)}')
        for ob, bm, picked in prepared:
            bmesh.ops.delete(bm, geom=[v for part in picked for v in part], context='VERTS')
            ob.data = ob.data.copy()
            bm.to_mesh(ob.data)
            ob.data.update()
    finally:
        for _, bm, _ in prepared:
            bm.free()


def coating(name, rgb, metallic, roughness, emission=0):
    mat = bpy.data.materials.new('Portal study / '+name)
    mat.use_nodes = True
    mat.diffuse_color = (*rgb,1)
    shader = next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for key,value in [('Base Color',(*rgb,1)), ('Metallic',metallic), ('Roughness',roughness),
                      ('Emission Color',(*rgb,1)), ('Emission Strength',emission)]:
        shader.inputs[key].default_value = value
    return mat


def rounded_roof():
    """True tangent fillets shared by cladding and the inset continuous lens."""
    path = [(-19.5,8.5),(8.6,8.5),(11.3,9.45),(12.3,10.48),(12.3,14.0),
            (11.35,14.75),(-19.5,14.75),(-21.1,13.5),(-21.1,9.7)]
    xy = [Vector(p) for p in path]
    result = []
    for j, corner in enumerate(xy):
        prev, nxt = xy[j-1], xy[(j+1)%len(xy)]
        tin, tout = (corner-prev).normalized(), (nxt-corner).normalized()
        turn = math.atan2(tin.x*tout.y-tin.y*tout.x, tin.dot(tout))
        tangent = min(2.75*math.tan(turn/2), .36*(corner-prev).length, .36*(nxt-corner).length)
        r = tangent/math.tan(turn/2)
        p0 = corner-tin*tangent
        n0 = Vector((tin.y,-tin.x))
        centre = p0-n0*r
        theta = math.atan2(n0.y,n0.x)
        steps = max(8, math.ceil(turn/math.radians(2)))
        for k in range(steps+1):
            a = theta+k/steps*turn
            normal = Vector((math.cos(a),math.sin(a)))
            result.append((centre+r*normal, normal))
    return result


def build_roof(col, lift, alloy, graphite, rubber, ivory, opal):
    path = rounded_roof()
    # Reading strip recessed in the roof skin. Both edges follow one curved
    # extrusion around the bow, with a shallow dark return shielding the lens.
    profile = [(3.970,-.02),(3.981,.003),(4.112,.003),(4.129,-.008),
               (4.150,-.008),(4.171,-.008),(4.181,.010),(4.268,.010),
               (4.283,.003),(4.294,.016),(4.508,.016),(4.525,.011),(4.53,-.006)]
    parts = [graphite, graphite, rubber, rubber, opal, alloy, graphite, graphite,
             rubber, ivory, ivory, ivory]
    rings = []
    for z,offset in profile:
        rings.append([((p+n*offset).x,(p+n*offset).y,z) for p,n in path])
    batch = MeshBatch()
    count = len(path)
    batch.append(rings[0],[tuple(reversed(range(count)))],graphite)
    batch.append(rings[-1],[tuple(range(count))],ivory)
    # Adjacent tangents are analytic along the bow. Explicit corner normals
    # keep the 28 m straight span from flattening its neighbouring curved arc.
    custom_normals = [(0,0,-1)]*count + [(0,0,1)]*count
    for j,mat in enumerate(parts):
        for k in range(count):
            nn = (k+1)%count
            face_mat = mat
            if mat==opal and path[k][0].y>13.8:
                face_mat=graphite
            batch.append([rings[j][k],rings[j][nn],rings[j+1][nn],rings[j+1][k]],[(0,1,2,3)],face_mat)
            dz = profile[j+1][0]-profile[j][0]
            dr = profile[j+1][1]-profile[j][1]
            for i in (k,nn,nn,k):
                n=path[i][1]
                custom_normals.append(Vector((n.x*dz,n.y*dz,-dr)).normalized())
    ob=batch.make('Gallery portal / continuous roof lip and recessed lens',col)
    ob.parent=lift
    ob.data.polygons.foreach_set('use_smooth', [False,False]+[True]*(len(ob.data.polygons)-2))
    ob.data.normals_split_custom_set(custom_normals)
    return ob


def hoop_path(y):
    # Start in the retained shoe, curve over the car, continue under its roof.
    path=[(y+.18,.19),(y+.10,.32),(y+.045,.51),(y,.78),(y,3.17)]
    for i in range(1,61):
        theta=i*math.pi/120
        path.append((y+1.20*(1-math.cos(theta)),3.17+1.20*math.sin(theta)))
    # The end stays inside the roof build-up, clear of its outer weather skin.
    path.extend([(y+1.55,4.37),(y+2.40,4.37)])
    return [Vector(p) for p in path]


def build_hoop(col, lift, x, y, w, alloy, graphite, gasket, finish):
    curve=hoop_path(y)
    # Closed rounded rectangular section. Winding faces outwards on both
    # pressure hoops. A mechanical joint in the satin cheek uses a 6 mm seal.
    s=w/2; d=.145; r=.025
    section=[]
    for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for k in range(7):
            a=(i+k/6)*math.pi/2
            section.append((sx*(s-r)+r*math.cos(a),sy*(d-r)+r*math.sin(a)))
        if i==1:
            section.extend([(-s,-.067),(-s+.002,-.073),(-s+.002,-.079),(-s,-.085)])
    ring=[]
    for j,p in enumerate(curve):
        tangent=(curve[min(j+1,len(curve)-1)]-curve[max(j-1,0)]).normalized()
        normal=Vector((-tangent.y,tangent.x))
        ring.append([(x+dx,(p+dn*normal).x,(p+dn*normal).y) for dx,dn in section])
    mesh=bpy.data.meshes.new('Rolled pressure hoop section')
    count=len(section)
    faces=[];indices=[]
    # The section traverses X and the outboard normal; X cross normal is
    # opposite the direction of the sweep. Reversing the lateral winding
    # puts the continuous outer convex radius on its correct optical side.
    for j in range(len(ring)-1):
        for k,(a,b) in enumerate(section):
            nxt=(k+1)%count
            faces.append((j*count+k,(j+1)*count+k,(j+1)*count+nxt,j*count+nxt))
            a1,b1=section[nxt]
            if max(a,a1) < -s+.003 and min(b,b1)>-.0851 and max(b,b1)<-.0669:
                mi=2
            elif max(a,a1)<=-s+r*.55 or min(a,a1)>=s-r*.45:
                mi=0
            elif abs(b)>d-r*.8 and abs(b1)>d-r*.8:
                mi=3
            else:
                mi=1
            indices.append(mi)
    faces.extend([tuple(range(count)),tuple(reversed(range((len(ring)-1)*count,len(ring)*count)))])
    indices.extend((1,1))
    mesh.from_pydata([p for row in ring for p in row],[],faces)
    for mat in (alloy,graphite,gasket,finish):mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',indices)
    mesh.polygons.foreach_set('use_smooth',[True]*(len(faces)-2)+[False,False])
    mesh.update()
    # Split normals in the direction of the section: a broad flat web remains
    # planar, whilst the small formed returns and large roof bend remain round.
    normals=[]
    for j in range(len(ring)-1):
        for k in range(count):
            nxt=(k+1)%count
            for row,idx in ((j,k),(j+1,k),(j+1,nxt),(j,nxt)):
                delta=Vector(section[nxt])-Vector(section[k])
                q=Vector(section[idx])
                # Explicitly preserve each side's planar face/inset seal.
                if abs(delta.x)<.00002 or abs(delta.y)<.00002 or (q.x < -s+.004 and -.086<q.y<-.065):
                    sec_normal=Vector((delta.y,-delta.x)).normalized()
                else:
                    centre=Vector((math.copysign(s-r,q.x),math.copysign(d-r,q.y)))
                    sec_normal=(q-centre).normalized()
                t=(curve[min(row+1,len(curve)-1)]-curve[max(row-1,0)]).normalized()
                normals.append((sec_normal.x,-t.y*sec_normal.y,t.x*sec_normal.y))
    t0=(curve[1]-curve[0]).normalized(); t1=(curve[-1]-curve[-2]).normalized()
    normals.extend([(0,-t0.x,-t0.y)]*count+[(0,t1.x,t1.y)]*count)
    mesh.normals_split_custom_set(normals)
    ob=bpy.data.objects.new(f'Gallery portal / formed pressure hoop {x:.2f}',mesh)
    col.objects.link(ob);ob.parent=lift


def cheek(batch, poly, y, thick, mat):
    # Profile face towards -Y, ordered counter-clockwise in the X/Z plane.
    n=len(poly)
    vs=[(x,y+dy,z) for dy in (-thick/2,thick/2) for x,z in poly]
    ff=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
    ff += [(j,n+j,n+(j+1)%n,(j+1)%n) for j in range(n)]
    batch.append(vs,ff,mat)


def build_hardware(col, lift, alloy, cast, gasket, enamel, steel):
    b=MeshBatch()
    for x,y,w in HOOPS:
        # Two service covers remain on the far hoop; the door check occupies
        # the middle station there. Captive covers sit against a dark O-ring.
        for z in ((.59,3.03) if x>9 else (.59,1.83,3.03)):
            foot=Vector((x-w/2,y,z))
            turned(b,foot+.002*X,foot-.032*X,[(0,.091),(.16,.095),(.38,.093),
                   (.58,.082),(.79,.082),(1,.072)], [gasket,gasket,alloy,steel,steel],32)
            sleeve(b,foot-X*.032,foot-X*.0339,.022,gasket,6)
    lo=Vector((9.62,8.014,.177))
    hi=Vector((10.41,8.014,1.806))
    line=(hi-lo).normalized()
    # Cast the upper fork back into a side mounting flange, and tie the lower
    # fork through its deck shoe. Neither eye nor hose terminates in mid-air.
    box(b,(lo.x,lo.y,.025),(.37,.32,.05),cast)
    for side in (-1,1):
        y=lo.y+side*.060
        cheek(b,[(lo.x-.139,.045),(lo.x+.139,.045),(lo.x+.063,.21),
                 (lo.x+.031,.242),(lo.x-.043,.242),(lo.x-.074,.214)],y,.027,cast)
        y=hi.y+side*.060
        cheek(b,[(hi.x-.072,hi.z-.041),(hi.x-.028,hi.z-.077),(hi.x+.162,hi.z-.065),
                 (hi.x+.162,hi.z+.065),(hi.x-.026,hi.z+.077),(hi.x-.072,hi.z+.042)],y,.027,cast)
    box(b,(hi.x+.152,8.087,hi.z),(.071,.187,.181),cast)
    box(b,(hi.x+.146,8.145,hi.z),(.181,.050,.253),cast)
    for c in (lo,hi):
        sleeve(b,c-Y*.046,c+Y*.046,.069,steel,32)
        sleeve(b,c-Y*.078,c+Y*.078,.033,alloy,32)
        turned(b,c-Y*.072,c-Y*.086,[(0,.047),(.35,.047),(.73,.044),(1,.039)],
               [gasket,alloy,steel],32)
        sleeve(b,c-Y*.086,c-Y*.0874,.014,gasket,6)
    turned(b,lo+line*.042,hi-line*.050,
           [(0,.047),(.050,.047),(.070,.083),(.092,.097),(.120,.097),(.135,.085),
            (.58,.085),(.592,.095),(.621,.095),(.639,.072),(.650,.052),
            (.657,.038),(.925,.038),(.941,.046),(1,.046)],
           [steel,cast,steel,cast,cast,enamel,enamel,alloy,steel,gasket,gasket,alloy,steel,steel],40)
    for sg in (-1,1):
        for dy in (-.108,.108):
            p=lo+Vector((sg*.135,dy,-lo.z+.051))
            sleeve(b,p,p+.009*Z,.022,steel,6)
    ob=b.make('Gallery portal / checked door, fork pins and inspection covers',col,bevel=.0015)
    ob.parent=lift
    ob.modifiers[0].segments=3


def build(scene):
    if NAME in bpy.data.collections:
        return bpy.data.collections[NAME]
    lift=scene.objects[CAR].parent
    remove_donors(scene)
    col=bpy.data.collections.new(NAME)
    lift.users_collection[0].children.link(col)
    alloy=coating('satin machined cheek',(.289,.323,.318),.68,.42)
    cast=coating('graphite cast steel',(.089,.110,.109),.49,.46)
    rubber=coating('bonded seal',(.022,.029,.028),.07,.60)
    enamel=coating('muted teal enamel',(.085,.142,.143),.41,.42)
    steel=coating('stainless pivot',(.38,.405,.394),.71,.36)
    ivory=coating('pearl grey roof shell',(.47,.48,.455),.28,.46)
    lens=coating('frosted opal lens',(.75,.82,.81),.06,.37,1.1)
    build_roof(col,lift,alloy,cast,rubber,ivory,lens)
    for x,y,w in HOOPS:
        build_hoop(col,lift,x,y,w,alloy,cast,rubber,enamel)
    build_hardware(col,lift,alloy,cast,rubber,enamel,steel)
    return col

