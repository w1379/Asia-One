"""A resident's view from the shared terrace at Liangtan West Court.

Still camera, not an edit marker. Default release framing 5600 x 3500 (8:5).
720-frame cut: expose 321 at 24 Hz, 13:08, equivalent to zero-based 30 Hz
frame 400. The 576-frame exposure has separate train and lighting schedules:
train 359 / lighting approximately 270. Build after residence.
"""
import math
import random
import bpy
from mathutils import Matrix, Vector
from residence import foundation
from edit import site


NAME="J | Laundry above Liangtan"
STILL_FRAME=321
STILL_ASPECT=(8,5)


def build():
    existing=bpy.data.objects.get(NAME)
    if existing:return existing
    sc=bpy.context.scene
    court=bpy.data.collections["West / laundry courtyard"]
    group=bpy.data.collections.new("Liangtan west / communal drying terrace");court.children.link(group)
    transform=foundation(7.66270,14.21210)
    floor=16.62
    rng=random.Random(72104)
    palette=[]
    def material(name,c,r,metal=0,noise=0):
        m=bpy.data.materials.new('West court / '+name);m.use_nodes=True;m.diffuse_color=(*c,1)
        nt=m.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        for k,v in [('Base Color',(*c,1)),('Roughness',r),('Metallic',metal),
                    ('Emission Color',(*c,1)),('Emission Strength',.024)]:
            p.inputs[k].default_value=v
        if noise:
            co=nt.nodes.new('ShaderNodeTexCoord');t=nt.nodes.new('ShaderNodeTexNoise')
            t.inputs['Scale'].default_value=noise;t.inputs['Detail'].default_value=2.1
            nt.links.new(co.outputs['Object'],t.inputs['Vector'])
            rmp=nt.nodes.new('ShaderNodeValToRGB')
            for e,f in zip(rmp.color_ramp.elements,(.68,1.21)):e.color=(*[min(.99,v*f) for v in c],1)
            nt.links.new(t.outputs['Fac'],rmp.inputs[0]);nt.links.new(rmp.outputs[0],p.inputs['Base Color'])
        palette.append(m);return len(palette)-1
    steel=material('satin stainless tubing',(.46,.49,.45),.31,.78)
    iron=material('patinated folding frame',(.145,.195,.167),.46,.56)
    oak=material('waxed ash / honey tone',(.445,.294,.166),.48,.08,3.)
    tile=material('warm aggregate / soffit joint',(.394,.374,.317),.75,.04,4.9)
    tile2=material('replacement paver',(.352,.347,.304),.73,.04,5.7)
    grout=material('mortar bed',(.192,.191,.173),.88,0,12.3)
    black=material('warm black rubber',(.066,.075,.070),.59)
    cream=material('cream cotton / sun side',(.678,.646,.537),.89,0,335)
    indigo=material('indigo twill',(.127,.229,.236),.87,0,280)
    band=material('thread-dyed blue stripe',(.213,.316,.31),.88,0,419)
    seam=material('ecru selvedge',(.60,.563,.461),.85,0,307)
    terra=material('salt-glazed red stoneware',(.38,.185,.101),.47,.05,9.)
    water=material('brewed tea',(.105,.057,.025),.22,.14)
    enamel=material('ivory porcelain',(.738,.720,.617),.22,.06)
    celadon=material('celadon rim',(.333,.501,.406),.28,.07)
    rattan=material('sun-bleached reed',(.465,.352,.211),.65,0,12.)
    # Reuse the packed photographic aggregate from the project's material
    # department. These coordinates are real metres on the occupied roof.
    scanned=next((im for im in bpy.data.images if im.name.startswith('concrete_floor_02_diff_2k')),None)
    if scanned:
        for mi in (tile,tile2):
            nt=palette[mi].node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
            coords=nt.nodes.new('ShaderNodeTexCoord');scale=nt.nodes.new('ShaderNodeVectorMath');scale.operation='SCALE'
            scale.inputs['Scale'].default_value=.52;nt.links.new(coords.outputs['Object'],scale.inputs[0])
            photo=nt.nodes.new('ShaderNodeTexImage');photo.image=scanned;nt.links.new(scale.outputs[0],photo.inputs[0])
            grain=nt.nodes.new('ShaderNodeMapRange')
            for field,value in (('From Min',.014),('From Max',.24),('To Min',.63),('To Max',1.39)):grain.inputs[field].default_value=value
            nt.links.new(photo.outputs[0],grain.inputs[0]);mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY'
            mix.inputs[0].default_value=.63
            nt.links.new(p.inputs['Base Color'].links[0].from_socket,mix.inputs[1]);nt.links.new(grain.outputs[0],mix.inputs[2])
            nt.links.new(mix.outputs[0],p.inputs['Base Color'])
    for mi in (cream,indigo,band,seam):
        node=next(n for n in palette[mi].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        node.inputs['Sheen Weight'].default_value=.30;node.inputs['Sheen Roughness'].default_value=.72
    class Batch:
        def __init__(self):self.v=[];self.f=[];self.ids=[];self.smooth=[]
        def poly(self,verts,mi,smooth=False):
            k=len(self.v);self.v.extend(verts);self.f.append(tuple(range(k,k+len(verts))));self.ids.append(mi);self.smooth.append(smooth)
        def box(self,center,dims,mi,angle=0):
            cx,cy,cz=center;dx,dy,dz=(v*.5 for v in dims);a,b=math.cos(angle),math.sin(angle)
            p=[(cx+x*a-y*b,cy+x*b+y*a,cz+z) for x,y,z in ((-dx,-dy,-dz),(dx,-dy,-dz),(dx,dy,-dz),(-dx,dy,-dz),(-dx,-dy,dz),(dx,-dy,dz),(dx,dy,dz),(-dx,dy,dz))]
            for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):self.poly([p[j] for j in f],mi)
        def tube(self,a,b,r,mi,end=None,sides=9):
            a,b=Vector(a),Vector(b);t=(b-a).normalized();v=t.cross(Vector((0,0,1)))
            if v.length<.01:v=t.cross(Vector((0,1,0)))
            v.normalize();w=t.cross(v);end=r if end is None else end
            rr=[v*math.cos(j*math.tau/sides)+w*math.sin(j*math.tau/sides) for j in range(sides)]
            for j in range(sides):
                k=(j+1)%sides;self.poly([a+r*rr[j],a+r*rr[k],b+end*rr[k],b+end*rr[j]],mi,True)
        def turn(self,x,y,profile,mi,sides=36):
            rings=[]
            for z,r in profile:
                rings.append([(x+r*math.cos(k*math.tau/sides),y+r*math.sin(k*math.tau/sides),z) for k in range(sides)])
            for a,b in zip(rings,rings[1:]):
                for j in range(sides):k=(j+1)%sides;self.poly([a[j],a[k],b[k],b[j]],mi,True)
            self.poly(rings[-1],mi)
        def mesh(self,name):
            me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.f)
            for m in palette:me.materials.append(m)
            me.polygons.foreach_set('material_index',self.ids);me.polygons.foreach_set('use_smooth',self.smooth);me.update()
            o=bpy.data.objects.new('West court / '+name,me);group.objects.link(o);o.matrix_world=transform
            return o
    b=Batch()
    # Protective paving is dry-jointed over the existing 5-storey lower wing.
    west,east,south,north=-27.86,16.46,-16.77,-2.36
    b.box(((east+west)/2,(north+south)/2,floor+.023),(east-west,north-south,.042),grout)
    for j in range(math.ceil((north-south)/.48)):
        yy=south+j*.48
        for i in range(math.ceil((east-west)/.60)+1):
            sx=west+(i-.5*(j%2))*.60;lo=max(sx,west);hi=min(sx+.60,east)
            if hi-lo<.02:continue
            low=max(south,yy);high=min(north,yy+.48)
            if high-low<.02:continue
            b.box(((lo+hi)/2,(low+high)/2,floor+.049),(hi-lo-.005,high-low-.005,.028),tile2 if rng.random()<.12 else tile)
    # Continuous safety rails along the actual top-storey setback and E parapet.
    for (ax,ay),(bx,by) in (((-27.7,-16.8),(16.45,-16.8)),((16.45,-16.8),(16.45,-2.35))):
        a=Vector((ax,ay,floor));p=Vector((bx,by,floor));n=math.ceil((p-a).length/1.58)
        for j in range(n+1):
            t=a.lerp(p,j/n);b.box((t.x,t.y,floor+.067),(.15,.15,.127),iron)
            b.tube(t,t+Vector((0,0,1.08)),.026,iron)
        for h,r,m in ((.18,.011,steel),(.43,.008,steel),(.69,.009,steel),(.88,.009,steel),(1.09,.036,iron)):
            b.tube(a+Vector((0,0,h)),p+Vector((0,0,h)),r,m,sides=10)
    b.mesh('raised pavers, drainage joints and terrace guard')
    cloth=Batch();frame=Batch()
    rack_y=-4.46;rack_x=5.12
    for x in (rack_x-1.12,rack_x+1.12):
        for a,bx in ((-.43,.24),(.43,-.24)):
            frame.tube((x,rack_y+a,floor+.075),(x,rack_y+bx,floor+1.86),.019,steel)
            frame.tube((x,rack_y+a,floor+.062),(x,rack_y+a*.95,floor+.16),.027,black)
        frame.tube((x,rack_y-.27,floor+1.87),(x,rack_y+.27,floor+1.87),.026,iron)
        frame.box((x,rack_y,floor+1.19),(.075,.10,.09),iron)
    for dy in (-.235,0,.235):
        frame.tube((rack_x-1.16,rack_y+dy,floor+1.86),(rack_x+1.16,rack_y+dy,floor+1.86),.017,steel)
    def towel(x0,y0,width,length,phase,primary,striped):
        segments=33;down=28
        def surface(u,v,face):
            # Both sides fold over one rail. Folds run from small bunches at
            # the pinned edge and relax unevenly down to the weighted hem.
            fl=(.018+.057*v)*math.sin(12.8*u+phase+v*.82)+.025*v*math.sin(23*u-.9*v)
            yy=y0+face*(.017+v*.046)+.018*math.sin(u*5+phase)+fl*min(1,v*3.5)+.046*v*v*math.sin(6.1*u+phase*.53)
            z=floor+1.872-length*v+.061*v*math.sin(7.6*u+phase)+.016*math.sin(math.pi*u)*(1-v)-.059*u*v
            return (x0+u*width+.019*v*math.sin(8.2*u+phase),yy,z)
        for face,fall in ((-1,1),(1,.72)):
            for k in range(down):
                v=fall*k/down;vv=fall*(k+1)/down
                for j in range(segments):
                    u=j/segments;uu=(j+1)/segments
                    mi=primary
                    if striped and (k in (3,5,21,23) or k%8==0):mi=band
                    if k==down-1 or j in (0,segments-1):mi=seam if not striped else band
                    pp=[surface(u,v,face),surface(uu,v,face),surface(uu,vv,face),surface(u,vv,face)]
                    cloth.poly(pp if face>0 else pp[::-1],mi,True)
        for j in range(segments):
            u=j/segments;v=(j+1)/segments
            cloth.poly([surface(u,0,-1),surface(v,0,-1),surface(v,0,1),surface(u,0,1)],primary,True)
        for u in (.11,.86):
            x=x0+width*u
            for sign in (-1,1):
                frame.box((x,y0+sign*.012,floor+1.894),(.022,.013,.079),oak,.09)
            frame.tube((x-.014,y0,floor+1.892),(x+.014,y0,floor+1.892),.007,steel)
    towel(4.13,rack_y-.235,.62,.91,.71,indigo,True);towel(5.02,rack_y-.235,.73,.73,2.93,cream,False)
    airer=frame.mesh('folding airer, hinges and sprung ash pegs')
    towels=cloth.mesh('cotton drying over the rail')
    rack_transform=Matrix.Translation((7.95,-6.05,0))@Matrix.Rotation(math.pi/2,4,'Z')@Matrix.Translation((-rack_x,-rack_y,0))
    for part in (airer,towels):part.matrix_world=transform@rack_transform
    furniture=Batch()
    # One small folding tea table and a bent-tube chair can be carried upstairs.
    tx,ty=6.57,-10.76
    ttop=floor+.787
    for k in range(8):
        yy=(k-3.5)*.086;half=math.sqrt(.379**2-yy**2)
        furniture.box((tx,ty+yy,ttop),(2*half,.079,.036),oak)
    for sg in (-1,1):
        furniture.tube((tx-.24,ty+sg*.217,floor+.075),(tx+.24,ty+sg*.217,ttop-.023),.017,iron)
        furniture.tube((tx+.24,ty+sg*.217,floor+.075),(tx-.24,ty+sg*.217,ttop-.023),.017,iron)
        furniture.tube((tx,ty+sg*.245,floor+.43),(tx,ty+sg*.193,floor+.43),.026,steel)
    cx,cy=tx+.80,ty+.03
    def ch(px,py,z):return cx+px*.87-py*.493,cy+px*.493+py*.87,floor+z
    for sx in (-1,1):
        for sy in (-1,1):furniture.tube(ch(sx*.235,sy*.202,.061),ch(sx*.181,-sy*.177,.487),.016,iron)
        furniture.tube(ch(sx*.204,.171,.423),ch(sx*.204,.273,.891),.017,iron)
    for j in range(7):furniture.box(ch(0,-.175+j*.055,.491),(.438,.046,.033),oak,.515)
    for j in range(3):furniture.box(ch(0,.23+j*.014,.653+.066*j),(.468,.035,.052),oak,.515)
    def cup(x,y,z,scale):
        path=[(.0,.041),(.006,.050),(.061,.061),(.077,.061),(.078,.053),(.065,.052)]
        furniture.turn(x,y,[(z+zz*scale,r*scale) for zz,r in path],enamel)
        furniture.turn(x,y,[(z+.074*scale,.0613*scale),(z+.078*scale,.0615*scale),(z+.0785*scale,.0572*scale)],celadon)
        furniture.turn(x,y,[(z+.064*scale,.0535*scale),(z+.065*scale,.0535*scale)],water)
    cup(tx+.122,ty-.085,ttop+.018,1)
    px,py=tx-.134,ty+.025;zz=ttop+.018
    furniture.turn(px,py,[(zz,.055),(zz+.011,.073),(zz+.079,.089),(zz+.115,.073),(zz+.136,.049)],terra)
    furniture.turn(px,py,[(zz+.133,.054),(zz+.141,.054),(zz+.157,.020),(zz+.166,.014)],terra)
    for i in range(16):
        t=i*math.pi/16;u=(i+1)*math.pi/16
        def knot(a):return (px-.064-.058*math.sin(a),py,zz+.062+.044*math.cos(a))
        furniture.tube(knot(t),knot(u),.010,oak)
    furniture.tube((px+.056,py,zz+.052),(px+.128,py,zz+.133),.023,terra,.012)
    furniture.mesh('folding table, slatted chair, teapot and porcelain cup')
    basket=Batch();xx,yy,base=8.31,-7.34,floor+.071
    def loop(t,h,extra=0):
        dx=(.257+.091*h/.367+extra)*math.cos(t);dy=(.167+.052*h/.367+extra)*math.sin(t)
        return xx+dx*.901-dy*.434,yy+dx*.434+dy*.901,base+h
    for j in range(32):
        t=j*math.tau/32
        basket.tube(loop(t,.02),loop(t,.369),.0074,rattan)
    for k in range(16):
        h=.018+.022*k
        rr=[loop(j*math.tau/48,h,.0042*math.cos(math.pi*j*.67+math.pi*k)) for j in range(48)]
        for j in range(48):
            a,b=rr[j],rr[(j+1)%48]
            basket.poly([a,b,(b[0],b[1],b[2]+.0172),(a[0],a[1],a[2]+.0172)],rattan,True)
    top=[loop(j*math.tau/48,.366) for j in range(48)]
    for j in range(48):basket.tube(top[j],top[(j+1)%48],.0085,oak)
    filling=[]
    for r0 in (.0,.3,.65,.93):
        row=[]
        for j in range(30):
            t=j*math.tau/30;a=loop(t,.311)
            row.append((xx+(a[0]-xx)*r0,yy+(a[1]-yy)*r0,base+.321+.038*math.sin(3*t+r0*6.2)*r0+.018*math.cos(t*8)*r0))
        filling.append(row)
    for r0,r1 in zip(filling,filling[1:]):
        for j in range(30):basket.poly([r0[j],r0[(j+1)%30],r1[(j+1)%30],r1[j]],indigo if j<24 else cream,True)
    basket.mesh('woven laundry hamper and folded cotton')
    # Two pots use the native, already-modelled leaves from the public gardens.
    pots=Batch()
    leaves=(bpy.data.meshes.get('Garden / Hosta blade cups and midribs'),bpy.data.meshes.get('Garden / Dryopteris-type divided fronds'))
    for k,(x,y,r) in enumerate(((9.61,-6.15,.145),(9.91,-6.35,.123),(9.88,-5.89,.165))):
        z=floor+.038
        pots.turn(x,y,[(z,r*.63),(z+.016,r*.71),(z+r*1.37,r*.95),(z+r*1.43,r*1.02),(z+r*1.53,r)],terra)
        if leaves[k%2]:
            ob=bpy.data.objects.new('West court / potted terrace greens',leaves[k%2]);group.objects.link(ob)
            ob.matrix_world=transform@Matrix.Translation((x,y,z+r*1.47))@Matrix.Rotation(k*2.39,4,'Z')@Matrix.Scale(.47+k*.06,4)
    pots.mesh('terracotta planters')
    other=foundation(7.74286,14.21465)
    person=bpy.data.meshes.get('Master / pedestrian 2')
    if person:
        resident=bpy.data.objects.new('East court / resident on fifth-floor loggia',person);group.objects.link(resident)
        # The street department authors its human master in km. The residential
        # survey uses metres. This corrects the scale under the local datum.
        resident.matrix_world=other@Matrix.Translation((-30.51,-1.85,16.85))@Matrix.Rotation(2.67,4,'Z')@Matrix.Scale(1000.,4)
    lamp=bpy.data.lights.new('West court / bounce off occupied rooms','AREA')
    lamp.shape='DISK';lamp.size=.0055;lamp.energy=.00023;lamp.color=(1,.85,.66)
    ob=bpy.data.objects.new(lamp.name,lamp);group.objects.link(ob)
    ob.location=transform@Vector((2.04,-3.05,floor+3.83))
    aim=transform@Vector((4.85,-6.41,floor+1.11))
    ob.rotation_euler=(aim-ob.location).to_track_quat('-Z','Y').to_euler();ob.visible_volume_scatter=False
    ob.light_linking.receiver_collection=group
    # A shared gate makes this independent camera department compatible both
    # before edit.recut() and when added to an already retimed release scene.
    visible=list(group.objects);driver=visible[0];cut=108 if sc.frame_end==720 else 120
    for fr,hide in ((1,True),(cut,True),(cut+1,False),(sc.frame_end,False)):
        driver.hide_render=hide;driver.keyframe_insert(data_path='hide_render',frame=fr)
    action=driver.animation_data.action;action.name='West courtyard / interior visibility';slot=driver.animation_data.action_slot
    for obj in visible:
        if obj!=driver:
            ad=obj.animation_data_create();ad.action=action;ad.action_slot=slot
        obj['visibility_channels']='hide_render'
    eye=transform@Vector((2.10,-6.10,18.29));aim=site(7.883,14.108,.055)
    axis=(aim-eye).normalized();up=Vector((0,-eye.y,-eye.z)).normalized();right=axis.cross(up).normalized()
    camera=bpy.data.cameras.new(NAME);camera.clip_start=.00010;camera.clip_end=140.;camera.sensor_width=36;camera.lens=23.5
    c=bpy.data.objects.new(NAME,camera);next(k for k in sc.collection.children if k.name.startswith('07  |')).objects.link(c)
    c.matrix_world=Matrix((right,right.cross(axis).normalized(),-axis)).transposed().to_4x4();c.location=eye
    c['Photography']='View from the shared drying terrace of Liangtan West Court. Eye 1.67 m above the fifth-storey roof.'
    c['Print gate and focal length']='8:5 landscape / 23.5 mm on 36 mm horizontal gate'
    c['Release still (24 fps; 30 seconds)']=STILL_FRAME;c['Review index (30 fps; zero based)']=400
    c['Pre-edit lighting frame']=270;c['Pre-edit train frame']=359
    sc.frame_set(sc.frame_current)
    return c
