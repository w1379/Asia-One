"""English public wayfinding and a scalp-fitted short haircut for the gallery observer.

Run apply(scene) on the open Edition II. All sign copy remains native, editable
Blender text. The two project Noto files are packed into the working scene.
"""
from pathlib import Path
import math
import random
import bpy
import bmesh
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
TAU=math.tau


def _inherit(target, model):
    for coll in model.users_collection:coll.objects.link(target)
    target.parent=model.parent
    target.matrix_parent_inverse=model.matrix_parent_inverse
    target.hide_render=model.hide_render;target.hide_viewport=model.hide_viewport
    if model.animation_data and model.animation_data.action:
        src=model.animation_data;dst=target.animation_data_create()
        dst.action=src.action;dst.action_slot=src.action_slot
    if 'visibility_channels' in model:target['visibility_channels']=model['visibility_channels']


def _mat(name,color,metal=0.,rough=.49,light=0.):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*color,1)
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for k,val in (('Base Color',(*color,1)),('Metallic',metal),('Roughness',rough),
                  ('Emission Color',(*color,1)),('Emission Strength',light)):
        p.inputs[k].default_value=val
    return m


class TypeShop:
    def __init__(self,scene):
        self.scene=scene
        self.fonts=[]
        for file in ('NotoSansJP-Regular.ttf','NotoSansJP-Bold.ttf'):
            path=ROOT/'media'/'fonts'/file
            if not path.is_file():raise FileNotFoundError(path)
            f=next((v for v in bpy.data.fonts if v.filepath and Path(bpy.path.abspath(v.filepath)).name==file),None)
            if not f:f=bpy.data.fonts.load(str(path),check_existing=True)
            if not f.packed_file:f.pack()
            f.filepath='//../media/fonts/'+file
            self.fonts.append(f)
        self.new=[];self.old=[]

    def line(self,old,body,height,width,*,offset=(0,0,0),position=None,anchor='center',bold=False,tracking=1.0,material=None):
        # Old lettering can have a non-unit fitting scale. Derive the new type
        # from the actual substrate's metres, keeping the old normal and origin.
        mat=material or old.data.materials[0]
        unit=1 if old.parent else .001
        curve=bpy.data.curves.new('Transit lettering / '+body,'FONT');curve.body=body
        curve.font=self.fonts[int(bold)];curve.space_character=tracking;curve.resolution_u=9
        curve.materials.append(mat)
        obj=bpy.data.objects.new('Lettering / '+body,curve);_inherit(obj,old)
        obj.rotation_mode=old.rotation_mode;obj.rotation_euler=old.rotation_euler
        bpy.context.view_layer.update()
        eva=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh=eva.to_mesh()
        try:
            x=[v.co.x for v in mesh.vertices];y=[v.co.y for v in mesh.vertices]
        finally:eva.to_mesh_clear()
        scale=unit*min(height/(max(y)-min(y)),width/(max(x)-min(x)))
        curve.size=scale
        hanchor=min(x) if anchor=='left' else max(x) if anchor=='right' else .5*(min(x)+max(x))
        vcentre=.5*(max(y)+min(y))
        correction=Vector((offset[0]*unit-hanchor*scale,offset[1]*unit-vcentre*scale,offset[2]*unit))
        obj.location=(Vector(position) if position is not None else old.location)+old.rotation_euler.to_matrix()@correction
        obj['Copy']=body;obj['Typeface']='Noto Sans';obj['Ink height (mm)']=round((max(y)-min(y))*scale/unit*1000,2)
        self.new.append(obj)
        if old not in self.old:self.old.append(old)
        return obj

    def retire(self):
        for ob in self.old:
            me=ob.data
            bpy.data.objects.remove(ob,do_unlink=True)
            if me.users==0:
                if isinstance(me,bpy.types.Mesh):bpy.data.meshes.remove(me)
                elif isinstance(me,bpy.types.Curve):bpy.data.curves.remove(me)


def _signs(scene):
    shop=TypeShop(scene);O=bpy.data.objects
    ink=_mat('V3 / screened ivory',(.83,.862,.784),.05,.41,.36)
    dark=_mat('V3 / marine charcoal ink',(.024,.053,.052),.04,.59)
    amber=_mat('V3 / amber locator enamel',(.845,.456,.109),.09,.44,.24)
    sea=_mat('V3 / route map jade',(.038,.125,.122),.16,.47)
    mx=15.8;my=-35+12*math.sin((4.826+15.8/1000-4.6)*4.2)-4.7
    front=Vector((-.915,-.403)).normalized();right=Vector((-front.y,front.x))
    def place(u,v,z):
        xy=Vector((mx,my))+u*right+v*front
        a=xy.y/4000
        return Vector((xy.x,(4000-z)*math.sin(a),4000-(4000-z)*math.cos(a)))
    def old(n):return O['Luyin 02 / sign / '+n]
    route=old('ferry timetable')
    shop.line(old('boarding 02'),'Pier 02',.211,.94,position=place(0,.118,8.075),bold=True,material=ink)
    shop.line(route,'Luyin Ferry',.127,.98,position=place(0,.118,7.669),bold=True,material=ink)
    shop.line(old('pier letterboard'),'Step-free boarding',.050,.84,position=place(0,.118,6.013),material=ink)
    # The original lower part of the map contained six separate bars posing as
    # type. Remove only these bars on the front of the printed ceramic insert.
    marker=next(o for o in O if o.name.startswith('Luyin 02 / passenger wayfinding /'))
    bm=bmesh.new();bm.from_mesh(marker.data);delverts=[]
    for pt in bm.verts:
        x,y,z=pt.co;s=4000*math.atan2(y,4000-z);h=4000-math.hypot(y,4000-z)
        delta=Vector((x-mx,s-my));u=delta.dot(right);v=delta.dot(front)
        if -.385<u<.286 and .148<v<.155 and 6.306<h<6.491:delverts.append(pt)
    if len(delverts)!=48:
        bm.free();raise ValueError('Unexpected printed ferry timetable topology: '+str(len(delverts)))
    bmesh.ops.delete(bm,geom=delverts,context='VERTS');bm.to_mesh(marker.data);bm.free();marker.data.update()
    shop.line(route,'You are here',.051,.68,position=place(-.302,.142,6.432),anchor='left',bold=True,material=dark)
    shop.line(route,'Other piers',.049,.66,position=place(-.302,.142,6.321),anchor='left',material=dark)
    shape_v=[];shape_f=[];mids=[]
    def ring(cx,cz,inner,outer,depth,mi):
        k=len(shape_v)
        if inner==0:
            shape_v.append(place(cx,depth,cz))
            for j in range(32):
                a=j*TAU/32;shape_v.append(place(cx+math.cos(a)*outer,depth,cz+math.sin(a)*outer))
            for j in range(32):shape_f.append((k,k+1+j,k+1+(j+1)%32));mids.append(mi)
        else:
            for r in (inner,outer):
                for j in range(32):
                    a=j*TAU/32;shape_v.append(place(cx+math.cos(a)*r,depth,cz+math.sin(a)*r))
            for j in range(32):
                d=(j+1)%32;shape_f.append((k+j,k+32+j,k+32+d,k+d));mids.append(mi)
    ring(-.17,6.89,.038,.054,.173,1)
    ring(-.391,6.432,0,.031,.142,0);ring(-.391,6.432,.020,.032,.144,1)
    ring(-.391,6.321,.017,.027,.142,0)
    me=bpy.data.meshes.new('Ferry / locator rings and legend');me.from_pydata(shape_v,[],shape_f)
    for m in (sea,amber):me.materials.append(m)
    me.polygons.foreach_set('material_index',mids);me.update()
    mobj=bpy.data.objects.new('Ferry / screenprinted route key',me);_inherit(mobj,marker)
    shop.line(old('service name'),'Ferry landing',.166,1.80,bold=True)
    shop.line(old('shuttle sign'),'Pier 02',.091,.83,tracking=1.03)
    shop.line(old('tea station'),'Tea Room',.177,1.22,bold=True)
    # The doorway casting occludes the outer left edge from the movie camera.
    # Centre the main name in the opening and align a separate bay code to the
    # right-hand fixing. Lettering remains 5–7 mm in front of the metal skin.
    lintel=O['Public wayfinding / Axial transfer']
    shop.line(lintel,'Axial Transfer',.131,1.516,offset=(.065,.002,0),bold=True,material=ink)
    shop.line(lintel,'N01',.084,.301,offset=(1.026,.002,0),tracking=1.075,material=ink)
    code=O['Station name | 轴心换乘']
    shop.line(code,'Axial Gallery',.177,1.57,anchor='left',bold=True)
    shop.line(O['Legend | AXIAL GALLERY   /   NORTH'],'North terminal',.080,1.30,anchor='left')
    # Text planes here are native km rather than children of the metre datum.
    for o in list(O):
        if o.name.startswith(('Wayfinding / LIANGTAN','Wayfinding / EASTBANK')):
            label='Liangtan' if 'LIANGTAN' in o.name else 'Eastbank'
            shop.line(o,label,.178,2.03,bold=True)
    shop.line(O['Wayfinding / QUAYSIDE'],'Promenade',.097,.84,bold=True)
    shop.line(O['Wayfinding / LIBRARY'],'Library  →',.072,.78)
    shop.line(O['Wayfinding / READING ROOM'],'Waterfront Reading Room',.283,6.47,bold=True)
    # Both lines sit on the same fixed North Ring blade. Its original text was
    # anchored to the centreline, wasting half of the available black enamel.
    shop.line(O['Station identifier / North Ring'],'North Ring',.328,3.43,offset=(0,.080,0),bold=True)
    shop.line(O['Station identifier / NORTH RING  /  PLATFORM 2'],'Platform 2',.139,2.60,offset=(-.020,.011,0))
    shop.retire()
    return len(shop.new)
def _remove_old_hair(figure):
    bm=bmesh.new()
    bm.from_mesh(figure.data)
    slot=next(i for i,m in enumerate(figure.data.materials) if m.name=='LIFT · Dark hair')
    remaining={v for f in bm.faces if f.material_index==slot for v in f.verts}
    removed=[]
    while remaining:
        first=remaining.pop()
        component={first}
        stack=[first]
        while stack:
            for edge in stack.pop().link_edges:
                for neighbour in edge.verts:
                    if neighbour in remaining:
                        remaining.remove(neighbour)
                        component.add(neighbour)
                        stack.append(neighbour)
        height=max(v.co.z for v in component)-min(v.co.z for v in component)
        if len(component)>100 and height>.10:
            removed.append(component)
    if len(removed)!=2:
        bm.free()
        raise ValueError('Expected the original two scalp meshes.')
    for component in removed:
        bmesh.ops.delete(bm,geom=list(component),context='VERTS')
    bm.to_mesh(figure.data)
    bm.free()
    figure.data.update()


def _hair(scene):
    fig=bpy.data.objects['Traveller | anchored observer, woven jacket and shoe loops']
    _remove_old_hair(fig)
    # Cross-sections measured on this passenger's native head mesh, expanded
    # above the occiput/top and narrowed at the nape. All dimensions are metres.
    profile=[
        (1.493,.052,.043,.019),(1.513,.066,.052,.029),(1.530,.086,.072,.024),
        (1.565,.099,.082,.016),(1.613,.116,.094,.002),(1.658,.119,.099,-.002),
        (1.702,.117,.102,-.006),(1.732,.109,.097,-.010),(1.748,.097,.091,-.012),
        (1.761,.084,.078,-.014),(1.772,.069,.066,-.016),(1.781,.054,.053,-.018),
        (1.787,.041,.041,-.020),(1.791,.029,.028,-.021),(1.7935,.017,.016,-.021),
        (1.795,0,0,-.021)]
    gaze=math.atan2(-9.,7.)
    cs,sn=math.cos(gaze),math.sin(gaze)
    def to_figure(p):
        x,y,z=p
        return (10.75+x*cs-y*sn,3.33+x*sn+y*cs,z)
    def hairline(a):
        side=abs(math.atan2(math.sin(a),math.cos(a)))
        return (1.606+.089*math.cos(a)+.012*math.cos(2*a)
                +.044*math.exp(-((side-1.73)/.30)**2)
                -.018*math.exp(-((side-1.27)/.16)**2)
                +.005*math.sin(3*a+.4)+.0016*math.sin(13*a-1.2))
    def surface(a,t,offset=0.):
        z0=hairline(a)
        z=z0+(profile[-1][0]-z0)*(1-(1-t)**1.38)
        k=1
        while k<len(profile)-1 and z>profile[k][0]:k+=1
        p,q=profile[k-1:k+1]
        d=max(0,min(1,(z-p[0])/(q[0]-p[0])))
        rx,ry,xc=[p[i]+(q[i]-p[i])*d for i in (1,2,3)]
        # The forelock gets a modest rise and brush to one side. Individual
        # locks follow this same flow along the scalp; their tips taper freely.
        angle=a + .47*t+.12*math.sin(a-.26)*math.sin(t*math.pi)
        lift=1+.032*math.sin(angle-.7)*math.sin(t*math.pi)+.014*math.sin(5*a+2*t)*math.sin(t*math.pi)
        n=Vector((math.cos(angle)*(1-t),math.sin(angle)*(1-t),t*1.7+.05)).normalized()
        return Vector((xc+rx*math.cos(angle)*lift,ry*math.sin(angle)*lift,z))+n*offset

    verts=[];faces=[];indices=[]
    def face(points,mi):
        faces.append(points);indices.append(mi)
    seg=112
    rings=38
    for j in range(rings):
        t=j/rings
        for i in range(seg):
            verts.append(to_figure(surface(i*TAU/seg,t)))
    for j in range(rings-1):
        for i in range(seg):
            q=(i+1)%seg
            face((j*seg+i,j*seg+q,(j+1)*seg+q,(j+1)*seg+i),0)
    idx=len(verts)
    verts.append(to_figure(surface(0,1)))
    for i in range(seg):
        face(((rings-1)*seg+i,(rings-1)*seg+(i+1)%seg,idx),0)
    base=len(verts)
    for i in range(seg):
        p=surface(i*TAU/seg,0,-.0045);p.z+=.0022
        verts.append(to_figure(p))
    for i in range(seg):
        q=(i+1)%seg
        face((i,base+i,base+q,q),0)

    rng=random.Random(39476)
    # Slight skin clearance at the taper keeps the natural irregular hairline,
    # while multiple overlapping rows at the crown avoid a concentric cap.
    for band,count in enumerate((122,108,73)):
        for i in range(count):
            a=TAU*(i+rng.uniform(-.30,.30))/count
            side=rng.uniform(-.07,.07)
            end= rng.uniform(-.032,.09) if band==0 else rng.uniform(.13,.39) if band==1 else rng.uniform(.43,.65)
            start=rng.uniform(.54,.79) if band==0 else rng.uniform(.77,.94) if band==1 else rng.uniform(.92,.995)
            width=rng.uniform(.009,.029)
            mid=rng.choices((0,1,2,3),weights=(.25,.45,.22,.08))[0]
            first=len(verts)
            steps=15
            for j in range(steps+1):
                u=j/steps
                t=end+(start-end)*u
                wave=math.sin(math.pi*u)
                axis=a+side*wave+.054*math.sin(a*2.1+u*2.4)*wave
                spread=width*(.018+wave**.69)
                height=.00024+.00093*wave**.7
                for da,h in ((-spread,height*.18),(0,height),(spread,height*.18)):
                    verts.append(to_figure(surface(axis+da,t,h)))
            for j in range(steps):
                k=first+3*j
                face((k,k+1,k+4,k+3),mid)
                face((k+1,k+2,k+5,k+4),mid)
    materials=[_mat('V3 / hair '+s,c,rough=r) for s,c,r in (
        ('espresso',(.025,.016,.013),.51),('deep umber',(.034,.022,.017),.54),
        ('cocoa',(.041,.027,.020),.49),('warm fibre',(.050,.031,.022),.53))]
    for m in materials:
        p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        aniso=next((i for i in p.inputs if 'Anisotropic' in i.name and i.type=='VALUE' and 'Rotation' not in i.name),None)
        if aniso is not None:aniso.default_value=.30
    mesh=bpy.data.meshes.new('Passenger / crown, brushed locks and feathered hairline')
    mesh.from_pydata(verts,[],faces)
    for material in materials:mesh.materials.append(material)
    mesh.polygons.foreach_set('material_index',indices)
    mesh.polygons.foreach_set('use_smooth',[True]*len(faces));mesh.update()
    obj=bpy.data.objects.new('Traveller / swept short cut, crown and tapered nape',mesh);_inherit(obj,fig)
    obj['Construction']='Physical scalp sections with 303 overlapping tapered locks.'
    return obj


def apply(scene):
    """Refit the public graphic system and the existing gallery observer in place."""
    if scene.get('Edition III / public graphics and traveller'):
        return
    count=_signs(scene)
    haircut=_hair(scene)
    scene['Edition III / public graphics and traveller']=True
    print('Edition III art: %d editable sign lines, %d groom polygons.'%(count,len(haircut.data.polygons)),flush=True)


