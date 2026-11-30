"""Surface logistics in the Jovian umbra. All dimensions in kilometres."""
import math
import random
import bpy
from mathutils import Vector
from exterior import MeshBatch, axis, tangent, on_shell


def build():
    ship=next(c for c in bpy.data.collections if c.name.startswith('E.1 | Asia One'))
    receivers=next(c for c in bpy.data.collections if c.name.startswith('E.4 |'))
    sky=next(c for c in bpy.data.collections if c.name.startswith('E.2 |'))
    spin=next(o for o in ship.objects if o.name.startswith('Habitat rotation'))
    rng=random.Random(1128)
    m=lambda name:bpy.data.materials['E / '+name]
    shell=[m('Oxide primer %02d'%i) for i in range(7)]
    dark=m('Uncoated graphite ribs');rail=m('Bare shield lips')
    red=m('Red oxide ceramic');ivory=m('Ceramic maintenance panels')
    marker=m('White dock lamps');gold=m('Sodium berth beacons')
    panel=m('Carbon radiator core');xaxis=Vector((1,0,0))
    docks=MeshBatch();steel=MeshBatch();fittings=MeshBatch()
    def register(mesh,name,group,parent):
        o=mesh.make(name,group)
        o.parent=parent
        receivers.objects.link(o)
        o['cutaway_family']='EXTERIOR'
        for frame,hidden in ((1,False),(120,False),(121,True),(576,True)):
            o.hide_render=hidden;o.keyframe_insert(data_path='hide_render',frame=frame)
        return o
    def tube(mesh,points,r,mat,sides=8):
        for p,q in zip(points,points[1:]):
            d=(q-p).normalized()
            ref=xaxis if abs(d.x)<.85 else Vector((0,0,1))
            a=d.cross(ref).normalized(); b=d.cross(a).normalized()
            ring=[r*(a*math.cos(math.tau*j/sides)+b*math.sin(math.tau*j/sides)) for j in range(sides)]
            mesh.append([p+v for v in ring]+[q+v for v in ring],
                        [(j,(j+1)%sides,(j+1)%sides+sides,j+sides) for j in range(sides)],mat)
    # Open maintenance berths. Between two frames each one has a pressure
    # vestibule, segmented umbilical spine and an unoccupied mooring cradle.
    for n,(xc,t,length) in enumerate(((6.75,2.83,2.8),(18.9,3.10,4.0),(29.6,2.92,2.5),
                                       (9.8,1.27,2.05),(34.7,1.24,2.7),(38.,3.56,2.15))):
        lo=xc-length/2;hi=xc+length/2
        for side in (-1,1):
            tt=t+side*.052
            docks.skinbox(xc,tt,4.16,length,.041,.145,shell[1])
            docks.skinbox(xc,tt,4.38,length+.1,.034,.047,ivory)
            for k in range(7):
                x=lo+(hi-lo)*k/7
                steel.strip(on_shell(x,tt,4.22),on_shell(x+length/7,tt,4.38),
                            .017,.026,tangent(tt),rail)
                steel.strip(on_shell(x,tt,4.38),on_shell(x+length/7,tt,4.22),
                            .017,.026,tangent(tt),rail)
                fittings.skinbox(x,tt,4.405,.038,.014,.014,gold if side==1 else marker)
        for k in (0,1):
            x=lo+.16 if k==0 else hi-.16
            docks.skinbox(x,t,4.21,.23,.31,.17,shell[(n+k)%7])
            docks.skinbox(x-.045,t,4.327,.11,.22,.068,ivory)
            for s in (-1,1):
                steel.strip(on_shell(x,t+s*.048,4.31),on_shell(x+.08,t+s*.018,4.52),
                            .022,.027,xaxis,dark)
        for k in range(5):
            x=lo+.22+(length-.44)*k/4
            docks.skinbox(x,t,4.145,.069,.32,.045,panel)
        # Cargo lighters in three occupied slips, identifiable by the
        # transverse cargo canisters, dark front glass and docking restraints.
        if n in (0,2,4):
            docks.skinbox(xc,t,4.255,.69,.155,.12,shell[0])
            for k in range(5):
                docks.skinbox(xc-.26+k*.098,t,4.335,.090,.178,.095,ivory if k%3 else red)
            docks.skinbox(xc+.29,t,4.32,.115,.14,.079,panel)
            fittings.skinbox(xc+.36,t+.010,4.31,.03,.011,.010,marker)
    # Long district service mains jog around pressure divisions. Paired metal
    # trunks and periodic expansion boxes create a readable hierarchy at 4K.
    for n,(lo,hi,t) in enumerate(((2.18,7.92,3.08),(9.1,15.85,3.64),(17.1,23.24,2.45),
                                  (25.,32.,3.53),(34.2,38.0,2.50),(39.6,42.,3.05))):
        for k in (-1,1):
            a=t+k*.006
            points=[on_shell(x,a+off,4.135) for x,off in (
                    (lo,0),(lo+.38,0),(lo+.56,.028),(hi-.76,.028),(hi-.58,.007),(hi,.007))]
            tube(fittings,points,.018 if k==1 else .013,rail if k==1 else shell[6],9)
        for j in range(int((hi-lo)/.27)):
            x=lo+.13+j*.27
            docks.skinbox(x,t+.027,4.128,.029,.107,.041,dark)
        for j in (0,1):
            docks.skinbox(lo+.2+j*(hi-lo-.4),t,4.14,.19,.21,.12,shell[2])
    # Service sub-panels follow the existing shield rather than coating every
    # square metre with equal detail. Most rafts remain quiet.
    for cx,ct,spread,dc in ((4.6,3.20,2.2,.20),(11.3,2.60,2.55,.22),(21.4,2.85,1.9,.26),
                             (28.5,3.15,2.9,.17),(37.7,2.53,2.35,.22)):
        for n in range(82):
            x=cx+rng.uniform(-spread,spread); t=ct+rng.uniform(-dc,dc)
            r=rng.uniform(4.105,4.130)
            l=rng.uniform(.045,.225);w=rng.uniform(.025,.119)
            docks.skinbox(x,t,r,l,w,.019,dark)
            docks.skinbox(x,t,r+.012,l*.82,w*.81,.012,rng.choice(shell))
            if n%9==0:
                fittings.skinbox(x-.019,t,r+.021,l*.36,w*.18,.004,ivory)
    register(docks,'Port authority / six freight berths, cradles and lifting cassettes',ship,spin)
    register(steel,'Port authority / open gantries and mooring arms',ship,spin)
    register(fittings,'Thermal services / bus lines, expansion joints, inspection lighting',ship,spin)
    # North America One is a separate working city. At this distance clusters
    # of loading doors in deep recessed basins and ring transit remain visible.
    sphere=next(o for o in sky.objects if o.name.startswith('North America One | 40 km'))
    ball=MeshBatch();c=sphere.location
    for n in range(26):
        phi=rng.uniform(-1.22,1.24); th=rng.uniform(0,math.tau)
        for q in range(rng.randint(55,129)):
            p=phi+rng.gauss(0,.041); t=th+rng.gauss(0,.078)
            normal=Vector((math.cos(p)*math.cos(t),math.cos(p)*math.sin(t),math.sin(p)))
            h=Vector((-math.sin(t),math.cos(t),0));v=normal.cross(h)
            loc=c+normal*20.024
            w=rng.uniform(.020,.12); lng=rng.uniform(.035,.18)
            ball.box(loc,h*lng,v*w,normal*.020,rng.choice((shell[4],dark,shell[0],shell[2],ivory)))
            if q%6==1:ball.box(loc+normal*.023,h*lng*.67,v*w*.14,normal*.006,gold)
    register(ball,'North America One / orbital cargo ports and work lights',sky,None)
    # Patchy, low luminance is closer to the book's nightside phosphorescence.
    # Cassini supplies geographical weather structure beneath the emission mask.
    material=next(a for a in bpy.data.materials if a.name.startswith('E / Jupiter |'))
    nt=material.node_tree;em=next(a for a in nt.nodes if a.type=='EMISSION')
    tex=next(a for a in nt.nodes if a.type=='TEX_COORD')
    noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=6.8
    noise.inputs['Detail'].default_value=3.8; noise.inputs['Distortion'].default_value=.86
    nt.links.new(tex.outputs['Generated'],noise.inputs['Vector'])
    density=nt.nodes.new('ShaderNodeValToRGB'); density.label='Weak localised phosphorescence'
    for e,pos,col in zip(density.color_ramp.elements,(.26,.78),((.07,.12,.17,1),(.50,.46,.41,1))):
        e.position=pos;e.color=col
    nt.links.new(noise.outputs['Fac'],density.inputs[0])
    original=em.inputs[0].links[0].from_socket
    mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
    nt.links.new(original,mix.inputs[1]);nt.links.new(density.outputs[0],mix.inputs[2])
    nt.links.new(mix.outputs[0],em.inputs[0])
    em.inputs['Strength'].default_value=.62
    # Colour the limning of the giant pressure shell with reflected city light.
    for lamp in bpy.data.lights:
        if lamp.name.startswith('E | Reflected light from port'):
            lamp.energy*=.86; lamp.color=(.68,.82,1.)
        if lamp.name.startswith('E | Low returning light'):
            lamp.energy*=.72; lamp.color=(.68,.60,.54)
