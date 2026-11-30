"""Three floating municipal daylight stations, Edition III / native 60 fps.

The original photospheres, their animation, and the Fusion lighting remain the
optical source. These additive assets represent only the partly silhouetted
service works. Dimensions below are metres, converted to scene km at assembly.
"""
import math
import bpy
from mathutils import Vector

NAME='Solar works / three daylight stations'
X=Vector((1,0,0))
Y=Vector((0,1,0))
Z=Vector((0,0,1))


def finish(label,rgb,metal,rough,emission=.04):
    m=bpy.data.materials.new('Solar works / '+label);m.diffuse_color=(*rgb,1);m.use_nodes=True
    s=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for key,value in (('Base Color',(*rgb,1)),('Metallic',metal),('Roughness',rough),
                      ('Emission Color',(*rgb,1)),('Emission Strength',emission)):
        s.inputs[key].default_value=value
    if emission<1:
        # The omnidirectional city lighting and the visible globe are two
        # separately exposed render sources. For nearby hardware the same
        # city-wide lamp would bleach even the graphite on the sheltered side.
        # A ceramic multilayer guard returns a small amount of that glare;
        # retain authentic live speculars above a soft, radial lift from the sun.
        g=m.node_tree;out=next(n for n in g.nodes if n.type=='OUTPUT_MATERIAL')
        tex=g.nodes.new('ShaderNodeTexCoord')
        normal=g.nodes.new('ShaderNodeNewGeometry')
        inward=g.nodes.new('ShaderNodeVectorMath');inward.operation='NORMALIZE'
        g.links.new(tex.outputs['Object'],inward.inputs[0])
        dp=g.nodes.new('ShaderNodeVectorMath');dp.operation='DOT_PRODUCT'
        g.links.new(inward.outputs[0],dp.inputs[0]);g.links.new(normal.outputs['Normal'],dp.inputs[1])
        intensity=g.nodes.new('ShaderNodeMapRange');intensity.clamp=True
        intensity.inputs['From Min'].default_value=-1;intensity.inputs['From Max'].default_value=.65
        intensity.inputs['To Min'].default_value=.63;intensity.inputs['To Max'].default_value=.075
        g.links.new(dp.outputs['Value'],intensity.inputs[0])
        diffuse=g.nodes.new('ShaderNodeEmission');diffuse.inputs[0].default_value=(*rgb,1)
        g.links.new(intensity.outputs[0],diffuse.inputs[1])
        mix=g.nodes.new('ShaderNodeMixShader');mix.label='Sunward guard and real rim reflection'
        mix.inputs[0].default_value=(.72 if label.startswith('Satin nickel') else
                                     .56 if label.startswith('Pale refractory') else
                                     .12 if label.startswith('Darkened truss') else
                                     .018 if label.startswith('Sheltered') else .22)
        g.links.new(diffuse.outputs[0],mix.inputs[1]);g.links.new(s.outputs[0],mix.inputs[2]);g.links.new(mix.outputs[0],out.inputs['Surface'])
    if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    return m


class Mesh:
    def __init__(self):
        self.v=[];self.faces=[];self.mats=[];self.idx=[];self.smooth=[]
    def surface(self,points,faces,m,smooth=False):
        k=len(self.v);self.v.extend(p*.001 for p in points)
        if m not in self.mats:self.mats.append(m)
        n=self.mats.index(m)
        for f in faces:
            self.faces.append(tuple(k+j for j in f));self.idx.append(n);self.smooth.append(smooth)
    def box(self,c,a,b,d,m):
        self.surface([c+a*i+b*j+d*k for i,j,k in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                                                    (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))],
                     ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)),m)
    def strut(self,a,b,r,m,r2=None,n=8):
        d=(b-a).normalized()
        e=d.cross(X if abs(d.x)<.90 else Z).normalized();q=d.cross(e)
        sides=[e*math.cos(math.tau*j/n)+q*math.sin(math.tau*j/n) for j in range(n)]
        k=r if r2 is None else r2
        self.surface([a+v*r for v in sides]+[b+v*k for v in sides],
                     [(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
                     +[tuple(reversed(range(n))),tuple(range(n,2*n))],m)
    def casing(self,c,n,t,a,b,depth,cut,m):
        outline=((-a+cut,-b),(a-cut,-b),(a,-b+cut),(a,b-cut),
                 (a-cut,b),(-a+cut,b),(-a,b-cut),(-a,-b+cut))
        ring=[c+t*u+n*v for u,v in outline]
        self.surface([q-X*depth for q in ring]+[q+X*depth for q in ring],
                     [(j,(j+1)%8,(j+1)%8+8,j+8) for j in range(8)]
                     +[tuple(reversed(range(8))),tuple(range(8,16))],m)
    def complete(self,label,col,sun):
        me=bpy.data.meshes.new(label);me.from_pydata(self.v,[],self.faces)
        for m in self.mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',self.idx);me.polygons.foreach_set('use_smooth',self.smooth)
        me.update();o=bpy.data.objects.new(label,me);col.objects.link(o);o.parent=sun
        for f,h in ((1,True),(270,True),(271,False),(1800,False)):
            o.hide_render=h;o.keyframe_insert(data_path='hide_render',frame=f,group='Interior cutaway')
        return o


def apply(scene):
    prior=bpy.data.collections.get(NAME)
    if prior:return prior
    if scene.render.fps!=60 or scene.frame_end!=1800:raise ValueError('Open the Edition III 60 fps scene.')
    suns=sorted((o for o in scene.objects if o.type=='MESH' and 'photosphere' in o.name),key=lambda o:o.location.x)
    if len(suns)!=3:raise ValueError('Three existing daylight sources are required.')
    whole=bpy.data.collections.new(NAME);suns[0].users_collection[0].children.link(whole)
    nickel=finish('Satin nickel access ways',(.34,.385,.393),.70,.35,.08)
    pearl=finish('Pale refractory cladding',(.53,.55,.51),.38,.43,.06)
    iron=finish('Darkened truss web',(.066,.093,.107),.68,.49,.08)
    black=finish('Sheltered docking recess',(.032,.046,.054),.32,.58,.09)
    amber=finish('Thermal blanket / dull bronze',(.292,.181,.087),.62,.44,.09)
    orange=finish('Rescue orange hull stripe',(.51,.187,.064),.27,.46,.10)
    glass=finish('Instrument portholes',(.124,.230,.236),.62,.23,.18)
    work=finish('Hooded ivory work lights',(.88,.68,.40),.08,.33,2.1)
    marker=finish('Small jade dock light',(.29,.66,.62),.08,.32,1.55)
    saved=scene.frame_current
    for i,sun in enumerate(suns):
        name=f'Daylight {i+1:02d}'
        col=bpy.data.collections.new(name+' / maintenance arc');whole.children.link(col)
        arc=Mesh();facility=Mesh();arms=Mesh();details=Mesh()
        phase=(-5.,6.,-12.)[i]
        def radial(deg):
            a=math.radians(deg+phase)
            return -Y*math.cos(a)+Z*math.sin(a)
        def tan(deg):
            a=math.radians(deg+phase)
            return Y*math.sin(a)+Z*math.cos(a)
        def point(deg,r,h):return radial(deg)*r+X*h
        def arcbeam(mesh,a,b,r0,r1,h,depth,m,n=4):
            # A bevelled plate shaped to the local circumference, with a visible
            # outer edge and a recessed working surface distinct from the sphere.
            v=[];ff=[]
            for j in range(n+1):
                angle=a+(b-a)*j/n
                for rad,xx in ((r0,h-depth),(r1,h-depth),(r1,h+depth),(r0,h+depth)):v.append(point(angle,rad,xx))
            for j in range(n):
                for k in range(4):ff.append((4*j+k,4*j+(k+1)%4,4*j+4+(k+1)%4,4*j+4+k))
            ff.extend(((3,2,1,0),tuple(4*n+k for k in range(4))))
            mesh.surface(v,ff,m)
        # A single southern-side workwalk follows only a short sector of the
        # rear limb. Between about two and six o'clock the sky can be seen
        # through it. Most of the photosphere has no attached outline at all.
        bays=15
        angles=[-85.+j*110./bays for j in range(bays+1)]
        for j,(a,b) in enumerate(zip(angles,angles[1:])):
            t=(j+.5)/bays; taper=.34+.66*math.sin(math.pi*t)**.68
            r0=138.;r1=r0+11.5*taper
            arcbeam(arc,a+.30,b-.30,r0,r0+3.4,19.,2.05,iron)
            arcbeam(arc,a+.26,b-.26,r1-2.15,r1+1.35,13.4,2.2,nickel)
            # The open web is broken up by three useful narrow access decks
            # and a few independently removable heat shelters.
            if j in (2,3,8,9,12):
                arcbeam(arc,a+.56,b-.55,r0+.9,r1+.15,16.2,1.10,pearl)
            else:
                arc.strut(point(a+.3,r0+1.,19.),point(b-.3,r1-.5,13.5),1.07,nickel)
            if j in (0,4,7,11,14):
                n=radial(a);tt=tan(a);c=point(a,r0+5.,16)
                arc.box(c,tt*1.55,n*(5.65*taper),X*4.25,amber)
        # Three staggered mounts root in the rear hemisphere; none crosses the face.
        for angle in (-72.,-40.,10.):
            a=point(angle,90,85);b=point(angle,117,60);c=point(angle,138.5,19)
            arms.strut(a,b,2.9,iron,3.25);arms.strut(b,c,3.,nickel,2.65)
            arms.strut(point(angle+3.4,108,74),c,1.57,iron)
            arms.strut(c,point(angle,147.5,13.8),2.22,amber)
        # Compact permanent maintenance quay. Its footprint interrupts the arc,
        # creating a short, stepped silhouette rather than a planetary ring.
        angle=-39.;n=radial(angle);tt=tan(angle);p=point(angle,154.8,13.4)
        facility.casing(p,n,tt,23.,6.4,8.1,3.1,iron)
        for side in (-1,1):
            c=p+tt*(side*10.25)+n*3.85-X*2.
            facility.casing(c,n,tt,9.7,6.3,8.7,2.5,pearl if side>0 else nickel)
            for k in range(4):
                q=c+tt*((k-1.5)*3.4)-X*8.90
                facility.box(q,tt*1.28,n*2.45,X*.23,glass if k<3 else black)
            facility.box(c-X*9.09-n*1.20,tt*6.9,n*.40,X*.22,iron)
            facility.box(c+X*2.1+n*6.45,tt*3.8,X*2.1,n*.20,orange)
            facility.box(c+X*2.1+n*6.99,tt*2.7,X*1.1,n*.39,black)
        # One folding retrieval arm terminates in a docking head, with a
        # short stowed jib on the opposite end of the workwalk.
        heel=p+tt*20.;elbow=p+n*20.+tt*26.+X*2.;tip=p+n*29.+tt*40.-X*3.5
        for d in (-1,1):
            arms.strut(heel+X*d*3.3,elbow+X*d*3.1,2.40,nickel,2.12)
            arms.strut(elbow+X*d*3.1,tip+X*d*2.6,1.85,iron,1.50)
        arms.strut(elbow-X*4.,elbow+X*4.,3.85,amber,n=14)
        facility.casing(tip,n,tt,5.6,4.20,4.60,1.5,nickel)
        details.box(tip-X*4.80,tt*3.42,n*1.65,X*.23,black)
        details.box(tip-X*5.10,tt*2.43,n*.96,X*.21,work)
        # Two hooded service lamps under the long equipment shed. No blinking,
        # halo billboards or new light sources affect the existing city exposure.
        for side in (-1,1):
            c=p+tt*(side*16.)+n*5.5-X*11.0
            details.box(c,tt*2.64,n*1.45,X*1.18,iron)
            details.box(c-X*1.25,tt*1.97,n*.72,X*.10,work if side==-1 else marker)
        c=point(9.,146.,14.6);n2=radial(9.);tt2=tan(9.)
        q=c+n2*22.+tt2*5.5
        # A rectangular insulated service cabin stands separately just outside
        # the disc on two legs. Its illuminated coping is the only bright line.
        arms.strut(c-tt2*5.5,q-tt2*8.,2.4,iron,1.85)
        arms.strut(c+tt2*4.5,q+tt2*8.,2.1,nickel,1.75)
        facility.casing(q,n2,tt2,13.4,6.3,6.7,1.9,black)
        facility.casing(q+X*.65+n2*4.55,n2,tt2,14.0,2.1,7.0,.95,nickel)
        details.box(q-X*7.03,tt2*9.9,n2*1.45,X*.24,glass)
        details.box(q-X*7.32+tt2*7.4,tt2*2.0,n2*.81,X*.14,work)
        for label,m in (('Open rear service walk',arc),('North service cabin and docking head',facility),
                        ('Inspection arms and supports',arms),('Shielded service lights',details)):
            m.complete(name+' / '+label,col,sun)
        col['Service geometry']='A partial rear-sided workwalk and compact outboard inspection quay.'
        col['Photosphere radius m']=125.;col['Workwalk angular span deg']=110.
    scene.frame_set(saved)
    whole['Source status']='Art direction inferred for the film. The novel specifies floating fusion suns and a 24-hour intensity cycle.'
    return whole
