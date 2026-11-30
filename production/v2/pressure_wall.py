"""South transfer works: tension fans, staggered service decks and freight halls."""
import math
import random
import bpy
from mathutils import Vector
from exterior import MeshBatch, axis, tangent, on_shell


def build():
    rng=random.Random(4511)
    parent=next(c for c in bpy.data.collections if c.name.startswith("03  |  Pressure"))
    collection=bpy.data.collections.new("South wall / Engine exchanges and radial freight works")
    parent.children.link(collection)
    shell=[bpy.data.materials.get('Bulkhead / '+str(i)) for i in range(5)]
    amber=bpy.data.materials['South / utility lamps']
    blue=bpy.data.materials['Endcap / civic white strip']
    xaxis=Vector((1,0,0))
    def material(name,color,metal,rough,emission=0.):
        m=bpy.data.materials.new('South works / '+name)
        m.diffuse_color=(*color,1);m.use_nodes=True
        p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        for key,val in (('Base Color',(*color,1)),('Metallic',metal),
                         ('Roughness',rough),('Emission Color',(*color,1)),
                         ('Emission Strength',emission)):
            p.inputs[key].default_value=val
        return m
    enamel=material('warm aluminium cladding',(.39,.39,.335),.56,.37,.035)
    oxide=material('inorganic ochre primer',(.285,.13,.061),.45,.46,.021)
    rib=material('graphite manganese steel',(.073,.09,.099),.73,.35,.018)
    mica=material('linear skylight glass',(.19,.27,.286),.50,.25,.16)
    lantern=material('light through hangar glazing',(.85,.54,.29),.13,.44,1.65)
    rim=MeshBatch(); works=MeshBatch(); steel=MeshBatch(); glow=MeshBatch()
    # The visible end of the cylinder has a structural hierarchy. In front of
    # the flat closure, outer rings step forward; deep cutbacks admit rail lines.
    for idx,(radius,depth,width,count) in enumerate([
            (.56,.38,.075,16),(1.29,.15,.095,28),(2.43,.18,.16,47),
            (3.18,.25,.145,68),(3.75,.33,.21,86)]):
        for j in range(count):
            a=math.tau*j/count; b=math.tau*(j+1)/count
            cut=.062 if ((j+idx*3)%13 in (0,1)) else 0.
            front=44.80-depth+cut
            rim.plate(front,44.88,a+.0009,b-.0009,radius-width,radius+width,
                      rng.choice((shell[0],shell[2],shell[2],shell[1])),3)
            rim.plate(front-.016,front,a+.001,b-.001,radius+width*.66,radius+width*.91,enamel,3)
            # A recessed strip broken by dark elevator cores and service wings.
            lamp=amber if (idx+j//7)%3 else blue
            for k in range(3):
                start=a+(b-a)*(k/3+.03)
                stop=start+(b-a)*(.12 if (k+j)%7==0 else .24)
                glow.plate(front-.004,front-.002,start,stop,radius-width*.37,radius-width*.29,lamp,2)
            if j%4!=0:
                rad=radius+rng.choice((-1,1))*width*.38
                works.skinbox(front-.027,(a+b)*.5,rad,.048,(b-a)*radius*.59,width*.31,shell[1])
    # Twelve buttresses split at the base of the upper decks and meet at a
    # common pin. Gussets and cross ties read as actual depth under grazing light.
    for j in range(12):
        t=math.tau*(j+.14)/12
        for inner,outer,x1,x2,angle in ((.70,2.39,44.47,44.54,.042),
                                         (2.53,3.91,44.52,44.23,.064)):
            A=on_shell(x1,t,inner)
            for s in (-1,1):
                B=on_shell(x2,t+s*angle,outer)
                steel.strip(A,B,.050 if inner<1 else .077,.10,tangent(t),rib)
                steel.strip(A-xaxis*.045,B-xaxis*.045,.013,.031,tangent(t),enamel)
                for k in (0.16,.38,.60,.82):
                    p=A.lerp(B,k)
                    steel.box(p,xaxis*.052,tangent(t)*.032,axis(t)*.008,shell[2])
            for k in (.25,.50,.73,.91):
                e=on_shell(x2,t-angle,outer); f=on_shell(x2,t+angle,outer)
                steel.strip(A.lerp(e,k),A.lerp(f,k),.019,.034,xaxis,shell[0])
        for q in range(4):
            a=t+.082+q*.048
            rad=2.84 if j%4!=1 else 1.86
            depth=rng.uniform(.12,.28)
            front=44.79-depth
            # Three projecting high bays, each with a coffered loading door,
            # clerestory, service bridges and projecting crane tracks.
            works.skinbox(front+.08,a,rad,.16,.10,.36,enamel if q==0 else shell[0])
            works.skinbox(front-.002,a,rad-.012,.008,.077,.214,rib)
            for k in range(6):
                works.skinbox(front-.008,a,rad-.10+.033*k,.005,.071,.026,
                              shell[2] if k<4 else mica)
            glow.skinbox(front-.012,a,rad+.094,.006,.075,.007,lantern)
            for s in (-1,1):
                works.skinbox(front-.017,a+s*.048/rad,rad,.034,.007,.32,oxide)
    for j in range(28):
        t=j*math.tau/28
        # Separate thrust-vault shields rake inwards toward a recessed centre.
        P=[]
        for x,r,off in [(44.25,.52,-.082),(44.25,.52,.082),
                        (44.60,.18,.058),(44.60,.18,-.058)]:
            P.append(on_shell(x,t+off,r))
        works.append(P,[(0,1,2,3)],shell[0] if j%4 else enamel)
        steel.strip(P[0],P[3],.010,.014,xaxis,rib)
    for batch,name in ((rim,'Engine wall / stepped transfer terraces'),
                       (works,'Maintenance aprons, loading doors and thrust shields'),
                       (steel,'Tension fans / main chords, ties and gussets'),
                       (glow,'Endcap / occupied galleries and freight beacons')):
        batch.make(name,collection)
    return collection
