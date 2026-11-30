"""Furnish and illuminate the perimeter floors behind the ten tower envelopes."""
from math import pi
from random import Random

import bpy
import numpy as np

from river_ward import architecture
from river_ward.common import Batch, mat, point, section


def insulated_glass(original):
    """Keep tint and a low-emissivity coating on a thin, clear insulating unit."""
    name = original.name.replace('RW envelope / IGU', 'Evening / insulated glass')
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    m = bpy.data.materials.new(name)
    m.diffuse_color = original.diffuse_color
    m.use_nodes = True
    tree = m.node_tree
    tree.nodes.clear()
    out = tree.nodes.new('ShaderNodeOutputMaterial')
    clear = tree.nodes.new('ShaderNodeBsdfTransparent')
    tint = tuple(original.diffuse_color[:3])
    clear.inputs[0].default_value = tuple(.81 + .42*c for c in tint) + (1,)
    reflect = tree.nodes.new('ShaderNodeBsdfGlossy')
    reflect.inputs['Roughness'].default_value = .056 + .016*(int(name[-1]) % 3)
    # An insulating unit bows a few millimetres between its supported edges.
    # The reflected street shifts slightly at each joint while the interior
    # remains legible through the thin pane.
    uv = tree.nodes.new('ShaderNodeUVMap')
    uv.uv_map = 'Insulating glass unit'
    axes = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(uv.outputs['UV'],axes.inputs[0])
    bands = []
    for j in range(2):
        phase = tree.nodes.new('ShaderNodeMath')
        phase.operation = 'MULTIPLY'
        phase.inputs[1].default_value = pi
        tree.links.new(axes.outputs[j],phase.inputs[0])
        curve = tree.nodes.new('ShaderNodeMath')
        curve.operation = 'SINE'
        tree.links.new(phase.outputs[0],curve.inputs[0])
        phase.location, curve.location = (-670,-220-j*130),(-460,-220-j*130)
        bands.append(curve.outputs[0])
    height = tree.nodes.new('ShaderNodeMath')
    height.operation = 'MULTIPLY'
    for j,band in enumerate(bands):
        tree.links.new(band,height.inputs[j])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = .0000035
    tree.links.new(height.outputs[0],bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'],reflect.inputs['Normal'])
    uv.location,axes.location,height.location,bump.location = (-1050,-200),(-860,-200),(-260,-240),(-60,-300)
    fresnel = tree.nodes.new('ShaderNodeFresnel')
    fresnel.inputs['IOR'].default_value = 1.5
    coating = tree.nodes.new('ShaderNodeMath')
    coating.operation = 'MULTIPLY_ADD'
    coating.inputs[1].default_value, coating.inputs[2].default_value = .92, .08
    mix = tree.nodes.new('ShaderNodeMixShader')
    tree.links.new(fresnel.outputs[0], coating.inputs[0])
    tree.links.new(coating.outputs[0], mix.inputs[0])
    tree.links.new(clear.outputs[0], mix.inputs[1])
    tree.links.new(reflect.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], out.inputs['Surface'])
    for node, xy in ((clear,(0,50)),(reflect,(0,-90)),(fresnel,(-240,270)),
                     (coating,(0,270)),(mix,(220,120)),(out,(420,120))):
        node.location = xy
    return m


def set_back_core(tower, expected_caps):
    mesh = tower.data
    ink = bpy.data.materials['South Bank / RW architecture / ink']
    caps = [p for p in mesh.polygons if len(p.vertices)==8 and abs(p.normal.z)>.98
            and mesh.materials[p.material_index]==ink and p.area>90]
    if len(caps) != expected_caps:
        raise ValueError(f'Unexpected perimeter core in {tower.name}: {len(caps)} end caps')
    # Each extruded core shares these cap vertices with all eight sides.
    # Recess its solid walls while preserving the outer sills, mullions and shades.
    for cap in caps:
        x, y, _ = cap.center
        for vid in cap.vertices:
            v = mesh.vertices[vid].co
            v.x, v.y = x + (v.x-x)*.48, y + (v.y-y)*.48
    panel_slots = set()
    for idx, material in enumerate(mesh.materials):
        if material.name.startswith('South Bank / RW envelope / IGU '):
            panel_slots.add(idx)
            mesh.materials[idx] = insulated_glass(material)
    uv = mesh.uv_layers.new(name='Insulating glass unit')
    coords = np.zeros((len(mesh.loops),2),dtype=np.float32)
    for poly in mesh.polygons:
        if poly.material_index in panel_slots and len(poly.vertices)==4:
            coords[list(poly.loop_indices)] = ((0,0),(1,0),(1,1),(0,1))
    uv.uv.foreach_set('vector',coords.ravel())
    mesh.update()


def palette():
    linen = mat('Workrooms / woven roller blind', (.48,.42,.33), .91)
    tree = linen.node_tree
    if not tree.nodes.get('Transmitted lamplight'):
        cloth = tree.nodes.new('ShaderNodeBsdfTranslucent')
        cloth.name = 'Transmitted lamplight'
        cloth.inputs[0].default_value = (.76,.71,.58,1)
        mix = tree.nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = .43
        opaque = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        output = next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL')
        tree.links.new(opaque.outputs[0],mix.inputs[1])
        tree.links.new(cloth.outputs[0],mix.inputs[2])
        tree.links.new(mix.outputs[0],output.inputs['Surface'])
    return {
        'linen': linen,
        'plaster': mat('Workrooms / mineral plaster', (.58,.55,.48), .88),
        'felt': mat('Workrooms / acoustic wall', (.23,.28,.26), .93),
        'oak': mat('Workrooms / oak veneer', (.30,.183,.093), .55),
        'walnut': mat('Workrooms / walnut', (.141,.077,.041), .58),
        'ceiling': mat('Workrooms / ceiling tile', (.65,.66,.62), .92),
        'floor': mat('Workrooms / woven floor', (.092,.104,.111), .90),
        'metal': mat('Workrooms / graphite metal', (.044,.052,.054), .47,.37),
        'chair': mat('Workrooms / chair textile', (.082,.105,.098), .84),
        'glass': mat('Workrooms / partition reveal', (.068,.155,.164), .24,.36),
        'paper': mat('Workrooms / archive board', (.54,.48,.35), .86),
        'screen': mat('Workrooms / idle display', (.045,.073,.081), .31,.10,emission=.16),
        'opal': mat('Workrooms / linear luminaire', (1,.82,.60), .42, emission=2.2),
        'neutral': mat('Workrooms / office luminaire', (.90,.94,1), .42, emission=2.3),
    }


def lease_shell(w, lo, hi, z, h, depth, left_corner, right_corner, wall, p):
    # Chamfered tower corners meet at 135 degrees. Mitre the inner return so
    # the rear wall of one orientation cannot run across its neighbour's glass.
    back_l = lo + (.415*depth if left_corner else 0.)
    back_r = hi - (.415*depth if right_corner else 0.)
    if back_r-back_l < .23:
        mid = (back_l+back_r)*.5
        back_l, back_r = mid-.115, mid+.115
    rect = [(lo,.02),(hi,.02),(back_r,-depth),(back_l,-depth)]
    w.b.face([w.at(u,v,z+.055) for u,v in rect],p['floor'])
    w.b.face([w.at(u,v,z+h-.075) for u,v in reversed(rect)],p['ceiling'])
    def wall_face(a,b,finish):
        w.b.face((w.at(*b,z+.04),w.at(*a,z+.04),w.at(*a,z+h-.04),w.at(*b,z+h-.04)),finish)
    wall_face(rect[2], rect[3], wall)
    wall_face(rect[3], rect[0], p['plaster'])
    if right_corner:
        wall_face(rect[1], rect[2], p['plaster'])
    return back_l, back_r


def fit_out(w, lo, hi, z, h, depth, use, rng, p):
    mid, span = (lo+hi)*.5, hi-lo
    if span < 1.35:
        return
    if use == 'archive':
        width = min(span-.28, 4.3)
        for i in range(4):
            w.box(mid,-depth+.33,z+.44+i*.43,width,.43,.045,p['oak'])
            for j in range(max(1,int(width/.43))):
                x = mid-width/2+.24+j*.43
                if rng.random()<.7:
                    w.box(x,-depth+.35,z+.62+i*.43,.33,.28,.30,p['paper' if j%3 else 'felt'])
    else:
        table = min(span-.4, 3.3 if use=='meeting' else 2.25)
        w.box(mid,-depth*.54,z+.77,table,.74,.09,p['oak'])
        for side in (-1,1):
            w.box(mid+side*table*.39,-depth*.54,z+.37,.095,.58,.72,p['metal'])
        for x in ([mid] if table<1.7 else [mid-table*.29,mid+table*.29]):
            w.box(x,-depth*.54+.58,z+.49,.53,.48,.09,p['chair'])
            w.box(x,-depth*.54+.78,z+.80,.51,.065,.54,p['chair'])
            if use=='office':
                w.box(x,-depth*.54-.11,z+1.13,.63,.055,.37,p['metal'])
                w.box(x,-depth*.54-.073,z+1.13,.57,.018,.31,p['screen'])
                w.box(x,-depth*.54-.11,z+.90,.07,.07,.18,p['metal'])
        if span>2.4:
            x = mid + span*.26
            w.box(x,-depth+.055,z+1.69,min(1.55,span*.33),.075,.86,p['glass' if use=='meeting' else 'felt'])


def luminaire(w, u, z, h, depth, span, cool, power, name, p, collection):
    width = min(2.1, max(.55,span*.42))
    w.box(u,-depth*.57,z+h-.16,width,.18,.07,p['metal'])
    w.box(u,-depth*.57,z+h-.207,width-.06,.125,.021,p['neutral' if cool else 'opal'])
    light = bpy.data.lights.new(name, 'AREA')
    light.shape = 'RECTANGLE'
    light.size, light.size_y = width*.001, .00014
    light.energy = power
    light.color = (.90,.92,1.) if cool else (1.,.72,.47)
    obj = bpy.data.objects.new(name,light)
    collection.objects.link(obj)
    origin = point(*w.at(u,-depth*.57,z+h-.23))
    target = point(*w.at(u,-depth+.10,z+1.13))
    obj.location = origin
    obj.rotation_euler = (target-origin).to_track_quat('-Z','Y').to_euler()
    obj.visible_volume_scatter = False


def furnish(tower, lot, seed, p, collection):
    x,y,width,depth,floors,style,_ = architecture.TOWERS[lot.name]
    office = style=='office'
    set_back_core(tower,4 if office else 2)
    step = 3.94 if office else 3.12
    base = (4.95 if lot.style in ('office','civic') else 4.38) + lot.levels*(3.24 if lot.style=='home' else 3.67) + .12
    cut = min(width,depth)*(.14 if office else .052)
    first = floors-max(3,floors//5) if office else floors
    segments = [(width,depth,cut,base,first)]
    if office:
        inset = min(2.2,width*.085)
        segments.append((width-2*inset,depth-2*inset,max(.65,cut-.8),base+first*step+2.35,floors-first))
    b, rng = Batch(), Random(seed)
    total, lit = 0, 0
    for sw,sd,sc,start,count in segments:
        walls = architecture.ring(b,architecture.rectangle(x,y,sw,sd,sc))
        for level in range(count):
            z = start+level*step
            # Contract cleaners, fully occupied departments and floors closed
            # for the evening give the same building several rhythms.
            rate = rng.choice((.08,.18,.27,.38,.48,.69,.82))
            for w in walls:
                bays = max(1,round(w.span/(2.68 if office else 3.65)))
                pitch = w.span/bays
                j = 0
                while j < bays:
                    n = min(bays-j,rng.choice((2,3,3,4,5)) if office else rng.choice((1,2,3)))
                    lo, hi = -w.span*.5+j*pitch, -w.span*.5+(j+n)*pitch
                    reach = min(3.4, max(1.15,w.span*.62))
                    wall = rng.choice((p['plaster'],p['plaster'],p['felt'],p['oak']))
                    left, right = lease_shell(w,lo,hi,z,step,reach,j==0,j+n==bays,wall,p)
                    total += 1
                    if rng.random()<rate:
                        use = rng.choice(('office','office','meeting','archive')) if office else rng.choice(('archive','meeting'))
                        fit_out(w,left,right,z,step,reach,use,rng,p)
                        cool = rng.random() < (.65 if lot.name=='Estuary Clinic' else .31)
                        span = right-left
                        paired = span>7 and use=='office'
                        offsets = (-.245,.245) if paired else (0,)
                        power = rng.uniform(.000047,.000123) / (1.45 if paired else 1.)
                        for k, offset in enumerate(offsets):
                            luminaire(w,(left+right)*.5+span*offset,z,step,reach,span/len(offsets),cool,
                                      power,f'{lot.name} / luminaire {total:03}-{k+1}',p,collection)
                        # Roller fabrics sit behind the glass, gathering warm
                        # light from the room and leaving the mullions in silhouette.
                        if n>=2 and rng.random()<.24:
                            for i in range(rng.randint(1,n)):
                                u = lo+(i+.5)*pitch
                                drop = step*rng.uniform(.24,.72)
                                bottom = z+step-.16-drop
                                w.panel(u,-.18,bottom+drop*.5,pitch-.20,drop,p['linen'])
                                w.box(u,-.18,bottom,pitch-.19,.031,.038,p['metal'])
                        lit += 1
                    j += n
    obj = b.finish(lot.name+' / evening perimeter rooms')
    obj['Suites'], obj['Lit suites'] = total, lit
    return total, lit


def apply_evening_facades():
    collection = section('塔楼室内 / Evening tower floors')
    if collection.get('Lit suites') is not None:
        return
    p = palette()
    results = []
    for index,lot in enumerate(architecture.LOTS):
        if lot.name in architecture.TOWERS:
            tower = bpy.data.objects[lot.name+' / tower']
            results.append(furnish(tower,lot,3611+index*83,p,collection))
    collection['Suites'], collection['Lit suites'] = map(sum,zip(*results))
    print('SOUTH BANK TOWER SUITES',collection['Suites'],collection['Lit suites'],flush=True)
