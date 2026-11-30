"""Asia One | modeled habitat, maps and quays. Coordinates in kilometres."""


def build_city():
    from array import array
    import math
    import random
    import time
    import bpy
    import numpy as np

    started = time.monotonic()
    rng = random.Random(110945)
    noise = np.random.default_rng(110945)
    tau = 2 * math.pi
    perimeter = tau * 4
    lake_s = 3 * math.pi * 2
    clamp = lambda v, a=0., b=1.: max(a, min(b, v))
    materials = []

    def collection(name, parent=None):
        result = bpy.data.collections.new(name)
        (parent.children if parent else bpy.context.scene.collection.children).link(result)
        return result

    city = collection("ASIA ONE  /  CIVIL HABITAT")
    architecture = collection("01  ·  Housing, offices and civic buildings", city)
    landscape = collection("02  ·  Parks and urban forest", city)
    transport = collection("03  ·  Streets, railways and courts", city)
    waterfront = collection("04  ·  Luyin waterfront district", city)

    def material(name, color, metallic=0., roughness=.55, glow=0.):
        m = bpy.data.materials.new("City / " + name)
        m.diffuse_color = (*color, 1.)
        m.use_nodes = True
        bs = m.node_tree.nodes.get("Principled BSDF")
        for socket, value in (("Base Color", (*color, 1.)), ("Metallic", metallic),
                              ("Roughness", roughness), ("Emission Color", (*color, 1.)),
                              ("Emission Strength", glow)):
            bs.inputs[socket].default_value = value
        materials.append(m)
        return len(materials) - 1

    def canvas(n, color):
        result = np.empty((n, n, 4), dtype=np.float32)
        result[:, :, 0:3] = np.asarray(color) + noise.normal(0, .009, (n, n, 1))
        result[:, :, 3] = 0
        return result

    def rect(img, x, y, w, h, col, lum=0.):
        hmax, wmax = img.shape[:2]
        x0, y0 = max(int(x), 0), max(int(y), 0)
        x1, y1 = min(int(x + w), wmax), min(int(y + h), hmax)
        if x1 > x0 and y1 > y0:
            img[y0:y1, x0:x1, :3] = col
            img[y0:y1, x0:x1, 3] = lum

    def mapped(name, pixels, metal, rough, power, ambient):
        avg = pixels[:, :, :3].mean(axis=(0, 1)).tolist()
        i = material(name, avg, metal, rough)
        m = materials[i]
        bs = m.node_tree.nodes.get("Principled BSDF")
        image = bpy.data.images.new("A1 • " + name, width=pixels.shape[1],
                                    height=pixels.shape[0], alpha=True)
        image.colorspace_settings.name = "Non-Color"
        image.alpha_mode = "CHANNEL_PACKED"
        image.pixels.foreach_set(np.clip(pixels, 0, 1).ravel())
        image.update()
        image.pack()
        tex = m.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = image
        tex.label = "Architectural surface and occupied window mask"
        tex.location = (-520, 120)
        mul = m.node_tree.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY_ADD"
        mul.location = (-235, -180)
        mul.inputs[1].default_value = power
        mul.inputs[2].default_value = ambient
        for socket in ("Base Color", "Emission Color"):
            m.node_tree.links.new(tex.outputs["Color"], bs.inputs[socket])
        m.node_tree.links.new(tex.outputs["Alpha"], mul.inputs[0])
        m.node_tree.links.new(mul.outputs[0], bs.inputs["Emission Strength"])
        return i

    facades = []
    clads = [(.27,.32,.35), (.35,.37,.36), (.21,.255,.285),
             (.40,.40,.37), (.22,.28,.31), (.33,.305,.27)]
    glass = [(.10,.14,.155), (.125,.16,.169), (.155,.177,.175)]
    interiors = [(.94,.58,.28), (.91,.76,.49), (.66,.76,.77),
                 (.92,.85,.66), (.61,.68,.66), (.90,.485,.22)]
    for k, clad in enumerate(clads):
        img = canvas(512, clad)
        floors, bays = 12, (16 if k % 3 else 12)
        for j in range(floors):
            y0, y1 = int(j*512/floors), int((j+1)*512/floors)
            rect(img, 0, y0, 512, 3 if k%3 else 5, (.105,.13,.14))
            rect(img, 0, y0 + 3, 512, 1, (.42,.46,.45))
            for b in range(bays):
                x0, x1 = int(b*512/bays), int((b+1)*512/bays)
                w, h = x1-x0, y1-y0
                rect(img, x0, y0, 1, h, (.13,.16,.16))
                inset = int(w*(.12 if k in (1,4) else .235))
                left, bottom = x0+inset, y0 + int(h*(.28 if k%2 else .33))
                ww, hh = w-inset*2, int(h*(.57 if k%2 else .49))
                rect(img, left-1, bottom-1, ww+2, hh+2, (.065,.075,.077))
                lit = rng.random() < (.235 if k in (1,4) else .19)
                cc = rng.choice(interiors) if lit else rng.choice(glass)
                strength = rng.uniform(.34,.95) if lit else 0.
                rect(img, left, bottom, ww, hh, cc, strength)
                # Different shades, silhouettes, open blinds and a narrow window transom.
                if rng.random() < .69:
                    blind = rng.randrange(2, max(3, int(hh*.65)))
                    rect(img, left, bottom+hh-blind, ww, blind,
                         tuple(c*.59 for c in cc), strength*.28)
                if ww > 15:
                    rect(img, left+ww//2, bottom, 1, hh, (.10,.13,.13))
                if lit and rng.random() < .42:
                    rect(img, left+int(ww*.7), bottom, max(2,ww//6), hh//3,
                         (.16,.15,.12), .02)
                rect(img, left-1, bottom-2, ww+2, 2, tuple(c*.82 for c in clad))
        facades.append(mapped(("Brushed silver housing", "Curtain-wall offices",
            "Steel cassette housing", "Pearl ceramic apartments",
            "Smoked glass civic tower", "Warm aluminium terraces")[k],img,.35,.38,
             (2.2,1.62,1.9,2.0,1.52,2.4)[k],.035))

    roofs = []
    for k, col in enumerate(((.245,.28,.29),(.164,.20,.215),(.315,.33,.315))):
        img = canvas(512,col)
        for p in range(0,512,64):
            rect(img,p,0,2,512,tuple(c*.72 for c in col))
            rect(img,0,p,512,1,tuple(c*.74 for c in col))
        for n in range(19):
            x, y = rng.randint(4,467), rng.randint(4,472)
            w, h = rng.randint(8,49),rng.randint(5,27)
            rect(img,x-2,y-2,w+4,h+4,(.15,.175,.17))
            rect(img,x,y,w,h,(.37,.40,.40))
            if n%3:
                for l in range(2,h-2,4):
                    rect(img,x+2,y+l,w-4,2,(.16,.20,.21))
            else:
                rect(img,x+2,y+2,w-4,h-4,(.26,.37,.40),.11 if k == 2 else .01)
        roofs.append(mapped(("Standing-seam roof", "Service roof", "Pale skylight roof")[k],
                            img,.34,.49,.8,.04))

    lanes=[]
    for k in range(3):
        img=canvas(512,(.057,.065,.067))
        for y,h,c in [(0,47,(.235,.242,.228)),(465,47,(.23,.242,.229)),
                      (46,5,(.39,.39,.33)),(461,5,(.38,.37,.31))]:
            rect(img,0,y,512,h,c)
        for x in range(0,512,32):
            rect(img,x,1,1,44,(.16,.165,.16)); rect(img,x,469,1,43,(.16,.165,.16))
        for y in (249,261) if k<2 else (255,):
            rect(img,0,y,512,2,(.49,.39,.20))
        for x in range(0,512,64):
            for y in ((143,369) if k<2 else ()):
                rect(img,x,y,29,3,(.41,.43,.40))
        for x in (20,276):
            for y in (37,475):
                rect(img,x-5,y-3,12,8,(.43,.30,.16),.12)
                rect(img,x-1,y,4,3,(1.,.82,.50),1.)
        for ci in range(7 if k<2 else 3):
            y=rng.choice([94,185,318,408] if k<2 else [140,360])
            x=rng.randint(6,477)
            cc=rng.choice([(.63,.62,.56),(.23,.28,.30),(.30,.20,.15)])
            rect(img,x,y,21,10,cc)
            rect(img,x+5,y+1,7,8,(.09,.155,.18))
            forward = x+19 if y<253 else x
            for offset in (1,7):
                rect(img,forward,y+offset,3,2,(.92,.87,.62),.86)
        lanes.append(mapped(("Regional boulevard", "Collector avenue", "Local street")[k],
                            img,.09,.64,8.,.035))
    night_lanes=[]
    yy,xx=np.mgrid[0:256,0:256]
    for k,col in enumerate(((.96,.48,.205),(.88,.67,.39),(.55,.73,.79))):
        im=canvas(256,(.067,.074,.076))
        light=np.zeros((256,256),np.float32)
        for px,py in ((24,44),(153,46),(80,212),(209,210)):
            dx=np.minimum(abs(xx-px),256-abs(xx-px));dy=abs(yy-py)
            light+=.27*np.exp(-((dx/18.)**2+(dy/38.)**2))
            light+=.73*np.exp(-((dx/2.6)**2+(dy/5.4)**2))
        light=np.clip(light,0,1)
        for z in range(3):
            im[:,:,z]=im[:,:,z]*(1-light)+col[z]*np.minimum(1,light*2.4)
        im[:,:,3]=np.maximum(light,.015*(
            (abs(yy-58)<7)|(abs(yy-198)<7)).astype(np.float32))
        for y in (122,133):rect(im,0,y,256,1,(.53,.43,.26),.09)
        for px in range(0,256,32):
            for y in (83,173):rect(im,px,y,13,1,(.49,.51,.48),.035)
        night_lanes.append(mapped(("Boulevard / sodium pools","Boulevard / honey lamps",
                  "Boulevard / neutral-white lamps")[k],im,.09,.64,13.5,.035))

    granite=canvas(512,(.235,.239,.222))
    for row in range(8):
        for col in range(-1,5):
            x=(col+.5*(row%2))*128
            tone=rng.uniform(.83,1.13)
            slab=(.235*tone,.239*tone,.222*tone)
            rect(granite,x,row*64,128,64,(.095,.103,.096))
            rect(granite,x+2,row*64+2,125,61,slab)
            rect(granite,x+2,row*64+2,125,1,tuple(c*1.08 for c in slab))
    granite[:,:,:3]+=noise.normal(0,.014,(512,512,1))
    stone=mapped("Flamed granite / staggered setts",granite,.09,.68,.1,.05)
    concrete=material("Structural pier silver",(.32,.355,.365),.32,.45,.035)
    substrate=material("Local streets / recycled mineral aggregate",(.245,.26,.257),.08,.72,.045)
    backlot=[material("Civic ground / "+name,c,.08,.75,.05) for name,c in (
        ("terraced limestone",(.317,.305,.266)),("district paving",(.236,.248,.241)),
        ("granite allotments",(.267,.267,.252)),("shared garden",(.192,.231,.182)))]
    iron=material("Graphite streetwork",(.095,.119,.123),.55,.37,.025)
    warmmetal=material("Brushed bronze",(.34,.21,.105),.61,.34,.03)
    lamp=material("Warm public lighting",(.99,.67,.34),.05,.28,6.)
    white=material("Porcelain markings",(.72,.73,.61),.07,.55,.06)
    red=material("Clay playing surface",(.28,.105,.068),.02,.8,.04)
    lawn=[material("Grass "+name,col,0,.91,.065) for name,col in
          [(" / public lawn",(.135,.226,.116)),(" / meadow",(.105,.188,.098)),
           (" / sedge",(.15,.235,.135)),(" / dry green",(.182,.225,.125))]]
    foliage=[material("Canopy "+str(i+1), col,0,.85,.066) for i,col in enumerate(
        ((.066,.155,.075),(.088,.18,.080),(.115,.215,.103),(.058,.126,.071),(.14,.222,.113)))]
    for i in lawn+foliage:
        mat=materials[i]; nt=mat.node_tree
        bs=nt.nodes.get("Principled BSDF")
        pos=nt.nodes.new("ShaderNodeNewGeometry")
        texture=nt.nodes.new("ShaderNodeTexNoise");texture.inputs["Scale"].default_value=(
            85. if i in lawn else 1850.)
        texture.inputs["Detail"].default_value=3.3
        nt.links.new(pos.outputs["Position"],texture.inputs["Vector"])
        ramp=nt.nodes.new("ShaderNodeValToRGB")
        c=tuple(mat.diffuse_color[:3])
        ramp.color_ramp.elements[0].position=.20
        ramp.color_ramp.elements[0].color=tuple(v*.60 for v in c)+(1.,)
        ramp.color_ramp.elements[1].position=.80
        ramp.color_ramp.elements[1].color=tuple(v*1.42 for v in c)+(1.,)
        nt.links.new(texture.outputs["Fac"],ramp.inputs[0])
        nt.links.new(ramp.outputs[0],bs.inputs["Base Color"])
        if i in foliage:
            b=nt.nodes.new("ShaderNodeBump")
            b.inputs["Strength"].default_value=.34
            b.inputs["Distance"].default_value=.00034
            nt.links.new(texture.outputs["Fac"],b.inputs["Height"])
            nt.links.new(b.outputs[0],bs.inputs["Normal"])
    bark=material("Tree trunks and oiled wood",(.185,.122,.077),0,.74,.043)
    waters=material("Reservoir / low wind",(.024,.091,.098),.04,.31,.045)
    wm=materials[waters]
    nodes, links=wm.node_tree.nodes, wm.node_tree.links
    wbs=nodes.get("Principled BSDF")
    wbs.inputs["IOR"].default_value=1.333
    wbs.inputs["Specular IOR Level"].default_value=.30
    geom=nodes.new("ShaderNodeNewGeometry")
    stretch=nodes.new("ShaderNodeVectorMath"); stretch.operation="MULTIPLY"
    stretch.inputs[1].default_value=(.42,1.8,.9)
    links.new(geom.outputs["Position"],stretch.inputs[0])
    tex=nodes.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value=840.
    tex.inputs["Detail"].default_value=2.8; links.new(stretch.outputs[0],tex.inputs["Vector"])
    bump=nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=.26
    bump.inputs["Distance"].default_value=.00026
    links.new(tex.outputs["Fac"],bump.inputs["Height"])
    links.new(bump.outputs[0],nodes.get("Principled BSDF").inputs["Normal"])
    amber=material("Occupied glazing / honey",(.9,.62,.32),.12,.31,1.75)
    shade=material("Occupied glazing / shade",(.32,.31,.249),.22,.34,.40)
    navy=material("Transit car / petroleum blue",(.044,.18,.20),.4,.33,.04)

    def xyz(x,s,h):
        a=s*.25
        return x,(4-h)*math.cos(a),(4-h)*math.sin(a)

    # A continuous deformation of the town survey produces winding boulevards,
    # while neighbouring parcels still share precise road alignments.
    def survey(x,s):
        a=s*.25
        return (x+.36*math.sin(a*3+.21*x)+.16*math.sin(a*7-.13*x),
                s+.30*math.sin(.53*x+a*2)+.145*math.cos(.29*x-a*4))

    class Batch:
        def __init__(self):
            self.v=[]; self.faces=[]; self.mat=array("i"); self.uv=array("f")
        def verts(self,points):
            i=len(self.v); self.v.extend(points); return i
        def face(self,ids,mi,uv=None):
            self.faces.append(ids); self.mat.append(mi)
            if uv is None:
                self.uv.extend((0.,0.)*len(ids))
            else:
                self.uv.extend(uv)
        def poly(self,points,mi,uv=None):
            i=self.verts(points); self.face(tuple(range(i,i+len(points))),mi,uv)
        def finish(self,name,group):
            if not self.faces: return
            mesh=bpy.data.meshes.new(name)
            mesh.from_pydata(self.v,[],self.faces,shade_flat=True)
            if group==landscape or name.startswith("Luyin / riparian"):
                foliage_ids=set(foliage)
                smoothing=np.fromiter((i in foliage_ids for i in self.mat),
                                      dtype=np.bool_,count=len(self.mat))
                mesh.polygons.foreach_set("use_smooth",smoothing)
            for m in materials: mesh.materials.append(m)
            mesh.polygons.foreach_set("material_index",self.mat)
            layer=mesh.uv_layers.new(name="Physical surface coordinates",do_init=False)
            layer.uv.foreach_set("vector",self.uv)
            mesh.update()
            ob=bpy.data.objects.new(name,mesh); group.objects.link(ob)
            return ob

    def raw(x,s): return x,s

    def patch(batch,coords,h,mi,fn=survey,uv=None):
        batch.poly([xyz(*fn(x,s),h) for x,s in coords],mi,uv)

    def rectpatch(batch,x,s,wx,ws,h,mi,fn=survey):
        a,b=wx/2,ws/2
        nx=max(1,math.ceil(wx/.14))
        ny=max(1,math.ceil(ws/.085))
        for si in range(ny):
            s0=s-b+ws*si/ny; s1=s-b+ws*(si+1)/ny
            for xi in range(nx):
                x0=x-a+wx*xi/nx; x1=x-a+wx*(xi+1)/nx
                patch(batch,[(x0,s0),(x1,s0),(x1,s1),(x0,s1)],h,mi,fn,
                      (0,0,(x1-x0)/.08,0,(x1-x0)/.08,(s1-s0)/.08,0,(s1-s0)/.08))

    def form(batch,corners,bottom,top,wall,roof,fn=survey,phase=None):
        pts=[fn(x,s) for x,s in corners]
        n=len(pts)
        lo=batch.verts([xyz(x,s,bottom) for x,s in pts])
        hi=batch.verts([xyz(x,s,top) for x,s in pts])
        fu,fv=phase if phase else (rng.random(),rng.randrange(12)/12)
        for j,((x,s),(nx,ns)) in enumerate(zip(pts,pts[1:]+pts[:1])):
            k=(j+1)%n
            u=math.hypot(nx-x,ns-s)/.038
            v=(top-bottom)/.041
            batch.face((lo+j,lo+k,hi+k,hi+j),wall,
                       (fu,fv,fu+u,fv,fu+u,fv+v,fu,fv+v))
            fu+=u
        origin=corners[0]
        uv=tuple(t for x,s in corners for t in ((x-origin[0])/.074,(s-origin[1])/.074))
        batch.face(tuple(hi+j for j in range(n)),roof,uv)

    def box(batch,x,s,wx,ws,h0,h1,wall,roof=None,fn=survey,cut=0):
        u,v=wx*.5,ws*.5
        if cut:
            d=min(u,v)*cut
            corners=[(x-u+d,s-v),(x+u-d,s-v),(x+u,s-v+d),(x+u,s+v-d),
                     (x+u-d,s+v),(x-u+d,s+v),(x-u,s+v-d),(x-u,s-v+d)]
        else:
            corners=[(x-u,s-v),(x+u,s-v),(x+u,s+v),(x-u,s+v)]
        form(batch,corners,h0,h1,wall,roof if roof is not None else wall,fn)

    def ribbon(batch,points,width,h,mi,repeat=.098,fn=survey,cross_repeat=1.):
        pairs=[]; dist=0; last=None
        for i,(x,s) in enumerate(points):
            p=points[max(i-1,0)]; q=points[min(i+1,len(points)-1)]
            dx,ds=q[0]-p[0],q[1]-p[1]; length=max(.000001,math.hypot(dx,ds))
            nx,ns=-ds/length*width/2,dx/length*width/2
            pair=[xyz(*fn(x-nx,s-ns),h),xyz(*fn(x+nx,s+ns),h)]
            idx=batch.verts(pair)
            if i:
                newdist=dist+math.hypot(x-last[0],s-last[1])/repeat
                batch.face((pairs[-1],idx,idx+1,pairs[-1]+1),mi,
                           (dist,0,newdist,0,newdist,cross_repeat,dist,cross_repeat))
                dist=newdist
            pairs.append(idx); last=(x,s)

    def tree(batch,x,s,r,h,fn=survey,high=False,ground=.002):
        x,s=fn(x,s)
        if high:
            # Named waterfront trees have physical secondary limbs and leafy
            # clumps. The outer crowns are discontinuous so sky shows between tips.
            from mathutils import Vector
            def branch(a,b,r0,r1):
                a,b=Vector(a),Vector(b);d=(b-a).normalized()
                side=d.cross(Vector((1,0,0))).normalized()
                up=d.cross(side).normalized();n=5
                lo=batch.verts([a+(math.cos(tau*j/n)*side+math.sin(tau*j/n)*up)*r0 for j in range(n)])
                hi=batch.verts([b+(math.cos(tau*j/n)*side+math.sin(tau*j/n)*up)*r1 for j in range(n)])
                for j in range(n):
                    k=(j+1)%n;batch.face((lo+j,lo+k,hi+k,hi+j),bark)
            def tuft(px,ps,pz,rad,rz):
                m=rng.choice(foliage)
                spin=rng.random()*tau;n=6
                floor=batch.verts([xyz(px,ps,pz-rz*.70)])
                rim=batch.verts([xyz(px+rad*math.cos(spin+tau*j/n)*rng.uniform(.72,1.2),
                    ps+rad*math.sin(spin+tau*j/n)*rng.uniform(.72,1.2),
                    pz+rz*rng.uniform(-.33,.36)) for j in range(n)])
                cover=batch.verts([xyz(px+rad*.25,ps-rad*.22,pz+rz)])
                for j in range(n):
                    k=(j+1)%n
                    batch.face((floor,rim+k,rim+j),m)
                    batch.face((rim+j,rim+k,cover),m)
            trunk=xyz(x,s,ground)
            fork=xyz(x+r*.05,s-r*.045,ground+h*.55)
            branch(trunk,fork,r*.048,r*.024)
            for j in range(13):
                angle=j*2.40+rng.uniform(-.3,.3)
                spread=r*(.92-.56*(j/13))*rng.uniform(.78,1.12)
                px=x+math.cos(angle)*spread;ps=s+math.sin(angle)*spread
                pz=ground+h*(.53+j*.031)+rng.uniform(-.015,.015)*h
                branch(xyz(x,s,ground+h*(.32+j*.024)),xyz(px,ps,pz),r*.019,r*.005)
                for k in range(5):
                    aa=rng.uniform(0,tau);rr=r*rng.uniform(.04,.27)
                    tuft(px+math.cos(aa)*rr,ps+math.sin(aa)*rr,
                         pz+rng.uniform(-.07,.09)*h,r*rng.uniform(.19,.32),h*rng.uniform(.085,.13))
            return
        m=rng.choice(foliage)
        spin=rng.random()*tau
        n=8 if high else 5
        def ring(f,z,off):
            return batch.verts([xyz(x+math.cos(tau*j/n+spin+off)*r*f*rng.uniform(.87,1.12),
                               s+math.sin(tau*j/n+spin+off)*r*f*rng.uniform(.87,1.12),
                               ground+h*z) for j in range(n)])
        low=ring(.72,.42,0); mid=ring(1,.69,.16); crest=ring(.59,.91,.27)
        top=batch.verts([xyz(x+r*.18,s-r*.14,ground+h)])
        for j in range(n):
            k=(j+1)%n
            batch.face((low+j,low+k,mid+k,mid+j),m)
            batch.face((mid+j,mid+k,crest+k,crest+j),m)
            batch.face((crest+j,crest+k,top),m)

    def pitch(batch,x,s,wx=.098,ws=.056,fn=survey):
        rectpatch(batch,x,s,wx,ws,.0034,red,fn)
        k=.00053
        for t in (-.43,.43):
            rectpatch(batch,x+t*wx,s,k,ws*.85,.0036,white,fn)
            rectpatch(batch,x,s+t*ws,wx*.865,k,.0036,white,fn)
        rectpatch(batch,x,s,k,ws*.85,.0036,white,fn)
        ring=[(x+.007*math.cos(tau*j/20),s+.007*math.sin(tau*j/20)) for j in range(21)]
        ribbon(batch,ring,k,.00365,white,fn=fn)

    # The service sectors have local centres rather than a uniform ring of towers.
    centres=[(rng.uniform(0,45),rng.uniform(0,perimeter),rng.uniform(.75,1.65))
              for _ in range(36)]
    centres += [(6.4,lake_s+.83,1.7),(4.7,lake_s-1.8,1.28)]
    civic_centres=[
        (3.5,3.8,1.52),(5.9,6.9,1.65),(5.65,11.65,1.8),(3.45,16.1,1.45),
        (5.10,21.2,1.55),(8.0,1.0,1.65),(9.6,14.6,1.34),(11.7,20.8,1.63),
        (15.0,6.7,1.46),(18.5,14.9,1.5),(19.2,23.3,1.6),(23.8,3.6,1.7),
        (28.9,8.4,1.53),(31.6,18.4,1.71),(37.1,3.8,1.45),(40.0,14.1,1.55)]
    centres+=civic_centres
    # Each reservoir winds across several survey blocks. The phase, length,
    # shore width and planted margin change independently between watersheds.
    watersheds=[
        (1.35,10.6,1.9,1.03,.34,.5),(2.4,9.1,14.03,.92,.20,1.4),
        (7.10,15.8,8.96,.78,.37,2.7),(10.5,21.2,23.5,1.15,.28,4.9),
        (15.3,23.8,11.4,.78,.22,1.8),(21.8,30.6,4.8,.87,.40,2.4),
        (28.2,38.5,15.9,1.05,.27,.8),(35.2,43.6,7.5,.68,.30,1.3)]
    # Surveyed shore control points capture very different urban hydrology:
    # a broad shallow lake, linked detention ponds, a causeway basin, a narrow
    # reach, a long crescent, a reed-bed delta and two hillside reservoirs.
    shoreline_knots=[
        ((-.42,.02),(-.37,.35),(-.17,.85),(.21,1.0),(.52,.74),(.59,.20),(.31,.02)),
        ((.24,.02),(.18,.33),(-.08,.39),(-.35,.14),(-.29,.63),(.08,.30),(.28,.02)),
        ((-.53,.02),(-.37,.24),(-.08,.60),(.16,.95),(.03,.62),(-.13,.24),(-.23,.02)),
        ((-.35,.02),(-.12,.16),(.43,.42),(.63,.32),(.19,.22),(-.34,.17),(-.51,.02)),
        ((.56,.02),(.28,.35),(-.14,.76),(-.39,.65),(-.42,.39),(-.06,.21),(.38,.02)),
        ((-.18,.02),(-.33,.29),(-.39,.58),(-.12,.88),(.19,.62),(.27,.16),(.03,.02)),
        ((.41,.02),(.35,.19),(.15,.40),(-.15,.52),(-.13,.80),(.09,.30),(.12,.02)),
        ((-.11,.02),(.26,.33),(.56,.68),(.59,.59),(.32,.35),(.13,.14),(-.22,.02))]
    knot_for={w[0]:k for w,k in zip(watersheds,shoreline_knots)}
    def shore_at(spec,x):
        start,stop,base,amp,width,phase=spec
        u=clamp((x-start)/(stop-start))
        k=knot_for[start]; t=u*(len(k)-1); j=min(int(t),len(k)-2); f=t-j
        ease=f*f*(3.-2.*f)
        lateral=(1.-ease)*k[j][0]+ease*k[j+1][0]
        extent=(1.-ease)*k[j][1]+ease*k[j+1][1]
        mid=base+amp*(lateral+.057*math.sin(u*tau*3.4+phase))
        envelope=math.sin(math.pi*u)**.62
        wet=width*extent*(.88+.12*math.sin(4.1*tau*u+phase))+.001
        bank=envelope*(.091+.050*(1+math.sin(1.3*tau*u-phase)))
        return mid,wet,wet+bank
    def crossed_by_lake(x,s,margin=0):
        for spec in watersheds:
            if not spec[0]-.06<x<spec[1]+.06: continue
            mid,wet,green=shore_at(spec,x)
            if abs(s-mid)<green+margin:return True
        return False
    def civic_core(x,s):
        for cx,cs,weight in civic_centres:
            if abs(x-cx)<.33 and abs(s-cs)<.28:return True
        return False
    transit_routes=[(.2,16.8,2.25,.32,.7),(.0,20.7,15.6,-.24,1.9),
                    (2.1,17.2,20.2,.20,3.1),(13.5,32.1,5.3,.29,2.4),
                    (23.5,44.7,19.2,-.32,.7),(29.6,44.9,1.5,.39,3.7)]
    def track_y(route,x):
        a,b,s,slope,p=route
        return s+slope*(x-a)+.43*math.sin((x-a)*.63+p)+.17*math.sin((x-a)*1.15-p)
    def rail_parcel(x,s):
        return any(a<=x<=b and abs(s-track_y(route,x))<.052
                   for route in transit_routes for a,b in [route[:2]])
    def urban(x,s):
        best=0
        for cx,cs,weight in centres:
            if abs(x-cx)>2.25: continue
            dy=abs(s-cs)%perimeter; dy=min(dy,perimeter-dy)
            best=max(best,weight*math.exp(-((x-cx)**2*.80+dy**2*1.25)))
        return best
    def in_quay(x,s):
        x,s=survey(x,s)
        return 3.53<x<6.80 and abs(s-lake_s)<.72

    xs=[.0]; ss=[.0]
    for i in range(116): xs.append(xs[-1]+rng.uniform(.27,.53))
    for i in range(65): ss.append(ss[-1]+rng.uniform(.28,.50))
    xs=[v*45/xs[-1] for v in xs]; ss=[v*perimeter/ss[-1] for v in ss]
    hull=Batch()
    for j in range(256):
        a,b=perimeter*j/256,perimeter*(j+1)/256
        hull.poly([xyz(0,a,-.007),xyz(45,a,-.007),xyz(45,b,-.007),xyz(0,b,-.007)],substrate)
    hull.finish("Habitat substrate  ·  45 × 8 km",transport)

    building_count=0
    for start in range(0,116,8):
        arch,green,roads=Batch(),Batch(),Batch()
        for i in range(start,min(start+8,116)):
            x0,x1=xs[i],xs[i+1]
            x=(x0+x1)*.5; dx=x1-x0
            for j in range(65):
                s0,s1=ss[j],ss[j+1]; s=(s0+s1)*.5; ds=s1-s0
                if in_quay(x,s): continue
                majorx=i%6==2; majors=j%6==0
                wx=.025 if majorx else .011; wy=.024 if majors else .0105
                if not crossed_by_lake(x,s):
                    grain=.65*math.sin(.7*x+.45*s)+.35*math.cos(.3*x-.65*s)
                    ground=backlot[0 if grain>.62 else (3 if grain<-.64 else (1 if grain<0 else 2))]
                    rectpatch(roads,x,s,dx*.972,ds*.973,.00035,ground)
                # Each western and southern street is drawn once.
                crossmat=night_lanes[(i//6)%3] if majorx and (i//6+j//10)%5 else lanes[2]
                axmat=night_lanes[(j//6)%3] if majors and (j//6+i//12)%5 else lanes[2]
                ribbon(roads,[(x0,s0+ds*j2/3) for j2 in range(4)],wx,.00145,
                       crossmat,repeat=.117)
                ribbon(roads,[(x0+dx*j2/3,s0) for j2 in range(4)],wy,.0016,
                       axmat,repeat=.117)
                u=urban(x,s)
                park=rng.random() < .034 + .030*(u<.2)
                if civic_core(*survey(x,s)) or crossed_by_lake(*survey(x,s),.12):
                    park=False
                if park:
                    rectpatch(green,x,s,dx*.91,ds*.91,.0014,rng.choice(lawn))
                    if rng.random()<.095:
                        pool=[]
                        phase=rng.random()*tau; frequency=rng.choice((2,3,4))
                        rx,ry=dx*rng.uniform(.15,.34),ds*rng.uniform(.14,.28)
                        for t in range(24):
                            a=t*tau/24; f=1+.20*math.sin(frequency*a+phase)+.08*math.cos(a*5-phase)
                            pool.append((x+rx*f*math.cos(a),s+ry*f*math.sin(a)))
                        patch(green,pool,.00215,waters)
                    elif rng.random()<.19:
                        pitch(roads,x,s)
                    ribbon(roads,[(x-dx*.42,s-ds*.31),(x-dx*.11,s-ds*.16),
                                  (x+dx*.17,s+ds*.24),(x+dx*.40,s+ds*.36)],
                           .004,.00265,stone)
                    for n in range(rng.randint(8,22)):
                        a=rng.random()*tau
                        tree(green,x+.4*dx*math.cos(a)*rng.uniform(.77,1),
                             s+.40*ds*math.sin(a)*rng.uniform(.77,1),
                             rng.uniform(.0030,.008),rng.uniform(.008,.020))
                    continue

                # Parcel gardens and varying axial/circumferential frontages.
                if rng.random()<.094:
                    rectpatch(green,x,s,dx*.91,ds*.91,.0007,rng.choice(lawn))
                nx=rng.choices([2,3,4,5],[.07,.37,.44,.12])[0]
                ns=rng.choices([2,3,4],[.16,.47,.37])[0]
                if rng.random()<.072: nx,ns=(2,2)
                cellx=(dx-.029)/nx; cells=(ds-.030)/ns
                style=int((1.1*math.sin(.37*x+.29*s)+.85*math.sin(.92*s-.38*x)+3.05))%6
                mix=rng.random(); orient=math.sin(.6*x+.75*s)>rng.uniform(-.6,.6)
                if nx>=3:
                    ribbon(roads,[(x0+.012,s),(x,s+.006),(x1-.012,s)],
                           .0050,.0011,lanes[2])
                for p in range(nx):
                    for q in range(ns):
                        xx=x0+.0145+(p+.5)*cellx+rng.uniform(-.065,.065)*cellx
                        yy=s0+.0150+(q+.5)*cells+rng.uniform(-.065,.065)*cells
                        ux,us=survey(xx,yy)
                        if civic_core(ux,us) or crossed_by_lake(ux,us,.040) or rail_parcel(ux,us):
                            continue
                        if rng.random()<.065:
                            for _ in range(2):
                                tree(green,xx+rng.uniform(-.018,.018),yy+rng.uniform(-.021,.021),
                                     rng.uniform(.003,.0065),rng.uniform(.008,.016))
                            continue
                        fx=cellx*rng.uniform(.67,.90); fs=cells*rng.uniform(.64,.89)
                        if mix<.53:
                            if orient: fs*=rng.uniform(.50,.77)
                            else: fx*=rng.uniform(.52,.77)
                        h=rng.uniform(.012,.041)*(1+rng.uniform(0,1.9)*min(1.4,u))
                        if u>.43 and rng.random()<.25*u:
                            h+=rng.uniform(.028,.143)*u; fx*=.81; fs*=.81
                        elif mix>.90:h*=.67
                        wall=facades[style if rng.random()<.77 else rng.randrange(6)]
                        roof=rng.choice(roofs); cut=.38 if (h>.116 and rng.random()<.50) else 0
                        if h>.097 and rng.random()<.56:
                            base=rng.uniform(.012,.031)
                            box(arch,xx,yy,fx,fs,0,base,wall,roof,cut=cut)
                            fx*=.76; fs*=.78
                        else: base=0
                        box(arch,xx,yy,fx,fs,base,h,wall,roof,cut=cut)
                        if rng.random()<(.70 if h>.10 else .22):
                            box(arch,xx+fx*.045,yy-fs*.10,fx*rng.uniform(.24,.61),
                                fs*rng.uniform(.23,.57),h,h+rng.uniform(.003,.011),
                                concrete,roof)
                        building_count+=1
                if majorx or majors:
                    for q in range(3):
                        tree(green,x0+dx*(q+.5)/3,s0+.022,rng.uniform(.003,.006),
                             rng.uniform(.008,.016))
        tag="  /  %02d–%02d km"%(round(xs[start]),round(xs[min(116,start+8)]))
        arch.finish("Building fabric"+tag,architecture)
        green.finish("Urban forest and basins"+tag,landscape)
        roads.finish("Road and walking network"+tag,transport)
        print("City sector",start//8+1,"complete.",flush=True)

    greens,metro,metropolis=Batch(),Batch(),Batch()
    metrowarm=material("Metro lamps / warm sodium",(.99,.54,.20),.05,.37,3.8)
    metrocool=material("Metro lamps / cool white",(.56,.76,.88),.09,.39,2.9)
    # A lake is triangulated across its width, keeping its surface concentric
    # with the habitat. Distant bridges and riverside paths mark its true size.
    for wi,spec in enumerate(watersheds):
        start,stop=spec[:2]
        count=math.ceil((stop-start)/.054)
        rxs=[start+(stop-start)*j/count for j in range(count+1)]
        profiles=[shore_at(spec,x) for x in rxs]
        def strip(x1,x2,left1,left2,right1,right2,h,mi):
            n=max(1,math.ceil(max(right1-left1,right2-left2)/.056))
            for k in range(n):
                f=k/n; g=(k+1)/n
                patch(greens,[(x1,left1+(right1-left1)*f),(x2,left2+(right2-left2)*f),
                     (x2,left2+(right2-left2)*g),(x1,left1+(right1-left1)*g)],h,mi,raw)
        for j,(x1,x2) in enumerate(zip(rxs,rxs[1:])):
            m1,w1,b1=profiles[j];m2,w2,b2=profiles[j+1]
            strip(x1,x2,m1-w1,m2-w2,m1+w1,m2+w2,.0025,waters)
            strip(x1,x2,m1-b1,m2-b2,m1-w1,m2-w2,.00285,lawn[wi%3])
            strip(x1,x2,m1+w1,m2+w2,m1+b1,m2+b2,.00285,lawn[(wi+1)%4])
            if j%2==1:
                for side in (-1,1):
                    for k in range(rng.randrange(3,12)):
                        y=m1+side*(w1+(b1-w1)*rng.uniform(.16,.90))
                        tree(greens,x1+rng.uniform(-.025,.025),y,
                            rng.uniform(.0035,.009),rng.uniform(.010,.024),raw)
            if j%17==4 and len(rxs)*.1<j<len(rxs)*.90 and (b1-w1)>.13:
                pitch(metro,x1,m1+(w1+b1)*.50,fn=raw)
        for side in (-1,1):
            path=[(x,m+side*(w+(b-w)*.20)) for x,(m,w,b) in zip(rxs,profiles)]
            ribbon(metro,path,.0065,.0032,stone,repeat=.018,fn=raw)
        for z in (.26,.62,.82):
            x=start+(stop-start)*z;mid,w,b=shore_at(spec,x)
            points=[(x+.055*math.sin(math.pi*j/14),mid+(j/14*2-1)*(b+.025)) for j in range(15)]
            ribbon(metro,points,.012,.017,concrete,fn=raw)
            ribbon(metro,[(bx,bs+.0034) for bx,bs in points],.0009,.0174,metrowarm,fn=raw)
            for bx,bs in points[1:-1:3]:
                box(metro,bx,bs,.003,.007,.002,.017,iron,fn=raw)
    # Interchange cores: tall, independently sited landmarks against surrounding
    # 4–14 storey housing. Their silhouettes range from office slabs to terraces.
    for ci,(cx,cs,weight) in enumerate(civic_centres):
        rectpatch(metropolis,cx,cs,.65,.50,.0013,backlot[0],raw)
        count=17 if ci%3 else 22
        for j in range(count):
            a=j*2.39996+ci*.7
            r=math.sqrt((j+.35)/count)
            x=cx+math.cos(a)*.30*r;s=cs+math.sin(a)*.245*r
            if crossed_by_lake(x,s,.055) or rail_parcel(x,s):continue
            height=(.105+.160*(1-r)**.55)*rng.uniform(.76,1.06)
            if j==0:height=.275+.021*(ci%3)/2
            wx=rng.uniform(.038,.066);ws=rng.uniform(.028,.056)
            cut=.21 if ci%4 else .88
            wall=facades[(ci+j//3)%6]
            roof=roofs[(ci+j)%3]
            formtype=(ci+j)%4
            box(metropolis,x,s,wx*1.43,ws*1.58,.0016,.010,wall,roof,raw,cut)
            if formtype==0:
                for low,high,scale,shift in ((.010,.44*height,1.,0),(.44*height,.77*height,.82,.004),
                                             (.77*height,height,.65,.005)):
                    box(metropolis,x+shift,s,wx*scale,ws*scale,low,high,wall,roof,raw,cut)
            else:
                box(metropolis,x,s,wx,ws,.010,height,wall,roof,raw,cut)
                box(metropolis,x,s+.002,wx*.69,ws*.58,height,height+.0047,concrete,roof,raw)
            if formtype in (1,2):
                for level in (.32,.64,.91):
                    zlevel=height*level
                    box(metropolis,x,s,wx+.0008,ws+.0009,zlevel,zlevel+.0012,
                        concrete,roof,raw,cut)
            if j<2:
                for side in (-1,1):
                    box(metropolis,x+side*wx*.48,s,.0012,ws*.45,height-.0023,
                        height-.0013,metrocool if ci%2 else metrowarm,fn=raw)
                box(metropolis,x,s,.0013,.0013,height,height+.011,iron,fn=raw)
        # Tram islands and civic station roofs occupy the broad east plaza.
        if not crossed_by_lake(cx,cs+.27):
            for j in (-1,1):
                box(metro,cx+j*.052,cs+.277,.092,.026,.002,.009,facades[4],roofs[2],raw,.64)
                box(metro,cx+j*.052,cs+.277,.097,.031,.009,.0102,concrete,roofs[2],raw,.64)
    # Rail cuts traverse the residential survey on their own alignments. The
    # small, spaced platform lamps read as threads after the local sun fades.
    for idx,route in enumerate(transit_routes):
        a,b=route[:2];n=math.ceil((b-a)/.047)
        points=[(a+(b-a)*j/n,track_y(route,a+(b-a)*j/n)) for j in range(n+1)]
        ribbon(metro,points,.0140,.0200,iron,fn=raw)
        for side in (-1,1):
            edge=[(x,s+side*.00565) for x,s in points]
            ribbon(metro,edge,.00135,.0205,concrete,fn=raw)
            for j in range(side+2,n-2,5):
                length=2 if idx%2 else 3
                ribbon(metro,edge[j:j+length],.00175,.0208,
                       metrowarm if (idx+j//25)%3 else metrocool,fn=raw)
        for j in range(0,n,3):
            x,s=points[j]
            box(metro,x,s,.0045,.007,.0005,.020,concrete,fn=raw)
        for j in range(15,n-10,38):
            x,s=points[j]
            box(metro,x,s,.069,.020,.018,.0203,concrete,fn=raw)
            box(metro,x,s-.009,.063,.006,.0229,.0238,concrete,roofs[2],raw)
            box(metro,x,s-.006,.060,.0009,.0226,.0231,metrowarm,fn=raw)
    greens.finish("Linear parks / eight reservoir shorelines and urban forests",landscape)
    metro.finish("Express tramways / crossing viaducts, station islands and bridges",transport)
    metropolis.finish("Interchange cores / sixteen metropolitan skylines",architecture)

    # Main rail spines, low viaducts, occasional trains. Their continuity is
    # legible in the axial view, and the trains give a familiar physical scale.
    rail=Batch()
    for jj in (0,12,24,36,48,60):
        s=ss[jj]-.0025
        points=[(x*.12,s) for x in range(376)]
        for shift in (-.0035,.0035):
            ribbon(rail,[(x,y+shift) for x,y in points],.0011,.0118,concrete)
        ribbon(rail,points,.010,.011,iron)
        for t in range(3,45*9):
            x=t/9
            box(rail,x,s,.0035,.005,0,.011,concrete)
        for train in range(10):
            x=rng.uniform(.4,44.5)
            for car in range(rng.randint(3,6)):
                xx=x+car*.0242
                box(rail,xx,s,.0235,.0038,.0118,.0158,navy,roofs[0])
                for side in (-1,1):
                    box(rail,xx,s+side*.00192,.0206,.00016,.0133,.0150,amber)
    rail.finish("Metropolitan rail / elevated spines and passenger stock",transport)

    # Luyin: a hand-placed district at the foot of the cylinder. The quay
    # approach is kept clear for a street-level camera and an unobstructed lake.
    quay,homes,plants,life=Batch(),Batch(),Batch(),Batch()
    def lakeside(x):return lake_s-.035+.012*math.sin((x-4.6)*4.2)
    def farbank(x):
        factor=clamp((x-3.80)/.40)*clamp((6.57-x)/.58)
        return lakeside(x)+.023+factor*(.34+.075*math.sin((x-4.3)*2.8))
    xs2=[3.82+i*(6.57-3.82)/78 for i in range(79)]
    for x1,x2 in zip(xs2,xs2[1:]):
        n1,n2=lakeside(x1),lakeside(x2); f1,f2=farbank(x1),farbank(x2)
        for l1,l2,r1,r2,h,mi in ((n1,n2,f1,f2,.0008,waters),
                     (lake_s-.72,lake_s-.72,n1,n2,.002,lawn[1]),
                     (f1,f2,lake_s+.72,lake_s+.72,.002,lawn[0])):
            sub=max(1,math.ceil(max(r1-l1,r2-l2)/.040))
            for j in range(sub):
                f=j/sub;g=(j+1)/sub
                patch(quay,[(x1,l1+(r1-l1)*f),(x2,l2+(r2-l2)*f),
                           (x2,l2+(r2-l2)*g),(x1,l1+(r1-l1)*g)],h,mi,raw)
    path=[(x,lakeside(x)-.012) for x in xs2]
    ribbon(quay,path,.024,.00515,stone,repeat=.0042,fn=raw,cross_repeat=5.72)
    ribbon(quay,[(x,lakeside(x)-.001) for x in xs2],.002,.00540,concrete,fn=raw)
    ribbon(quay,[(x,farbank(x)+.008) for x in xs2],.012,.00395,stone,
           repeat=.0042,fn=raw,cross_repeat=2.86)
    ribbon(quay,[(x,lakeside(x)-.112) for x in xs2],.019,.0031,lanes[2],fn=raw)
    for i in range(184):
        x=3.84+i*.0147; s=lakeside(x)-.011
        ribbon(quay,[(x,s-.010),(x+.0003,s+.010)],.00012,.00523,iron,fn=raw)
    def strut(batch,p,q,w,mi):
        from mathutils import Vector
        a,b=Vector(p),Vector(q)
        d=(b-a).normalized()
        side=d.cross(Vector((0,0,1)))
        if side.length<.01: side=d.cross(Vector((0,1,0)))
        side.normalize(); up=d.cross(side).normalized()
        n=6
        lo=batch.verts([a+(side*math.cos(tau*j/n)+up*math.sin(tau*j/n))*w/2 for j in range(n)])
        hi=batch.verts([b+(side*math.cos(tau*j/n)+up*math.sin(tau*j/n))*w/2 for j in range(n)])
        for j in range(n):
            k=(j+1)%n;batch.face((lo+j,lo+k,hi+k,hi+j),mi)
        batch.face(tuple(hi+j for j in range(n)),mi)
    # The waterside rail is 1.1 m tall. Omit sections opposite the stepped landings.
    for i in range(570):
        x=3.86+i*.00465
        if int((x-3.8)/.130)%7==2:continue
        end=x+.00465; s=lakeside(x)-.0012; se=lakeside(end)-.0012
        strut(life,xyz(x,s,.0054),xyz(x,s,.00652),.000055,iron)
        for h,w in ((.00652,.000075),(.00596,.000029)):
            strut(life,xyz(x,s,h),xyz(end,se,h),w,concrete)
    for i in range(80):
        x=3.88+i*.0323; ns=lakeside(x)
        # Bronze benches with physical timber slats, spaced along the walk.
        if i%2==0:
            s=ns-.0195
            for offset in (-.00015,0,.00015):
                box(life,x,s+offset,.00215,.00012,.00559,.00566,bark,fn=raw)
            for off in (-.00070,.00070):
                box(life,x+off,s,.00011,.00037,.00515,.00561,iron,fn=raw)
            box(life,x,s-.00025,.00215,.00010,.00581,.00599,bark,fn=raw)
        s=ns-.0214
        strut(life,xyz(x,s,.0052),xyz(x,s,.0097),.00012,iron)
        strut(life,xyz(x,s,.0097),xyz(x,s+.0011,.00995),.00012,iron)
        box(life,x,s+.00109,.00072,.00037,.00984,.00996,lamp,iron,fn=raw)
    for i in range(121):
        x=rng.uniform(3.86,6.56)
        if abs(x-4.793)>.036:
            tree(plants,x,lakeside(x)-rng.uniform(.031,.081),rng.uniform(.0035,.0071),
                 rng.uniform(.009,.018),raw,True)
        tree(plants,x,farbank(x)+rng.uniform(.022,.090),rng.uniform(.004,.0081),
             rng.uniform(.011,.019),raw,True)
    # Apartment pavilions and small businesses front the quieter street.
    for i in range(42):
        x=3.70+i*.075
        for row in range(2):
            s=lakeside(x)-(.167+row*.105+rng.uniform(-.009,.009))
            wx=rng.uniform(.037,.068); ws=rng.uniform(.029,.064)
            h=rng.choice((.013,.017,.021,.025))
            box(homes,x,s,wx+.004,ws+.004,.0015,.0045,stone,fn=raw)
            box(homes,x,s,wx,ws,.0045,h,facades[(i+row)%4],rng.choice(roofs),raw)
            box(homes,x,s,wx+.002,ws+.002,h,h+.0012,concrete,rng.choice(roofs),raw)
            if row==0:
                for k in range(6):
                    t=x-wx*.40+k*wx*.157; fy=s+ws*.5+.00012
                    box(life,t,fy,.0059,.00018,.0045,.0075,
                        amber if (k+i)%4 in (0,1) else shade,fn=raw)
                box(homes,x,s+ws*.51,wx*.97,.006,.0079,.00845,iron,fn=raw)
        # Street trees, access roads and small domestic terraces behind the quay.
        for side in (-1,1):
            for j in range(3):
                s=lake_s+side*(.46+j*.076)+rng.uniform(-.02,.02)
                if side==1:s=max(s,farbank(x)+.057+j*.062)
                h=rng.uniform(.018,.065)*(.95+j*.14)
                wx=rng.uniform(.033,.058); ws=rng.uniform(.022,.050)
                box(homes,x,s,wx,ws,.002,h,rng.choice(facades),rng.choice(roofs),raw)
                tree(plants,x+.033,s-.025,rng.uniform(.003,.007),rng.uniform(.011,.016),raw,True)
    # Across the water: a timber-roofed library and a terraced civic cluster.
    for i,(x) in enumerate((4.82,5.04,5.26,5.46,5.72,6.06)):
        s=farbank(x)+.083
        wx=.09 if i%2 else .105;ws=.050
        box(homes,x,s,wx,ws,.002,.014,facades[1],roofs[2],raw)
        for z in (.0072,.0141):
            box(homes,x,s,wx+.007,ws+.008,z,z+.00085,concrete,fn=raw)
        for j in range(23):
            xx=x-wx*.47+j*wx*.043
            box(homes,xx,s-ws*.5-.001,.00062,.0023,.002,.014,warmmetal,fn=raw)
    for i in range(9):
        x=5.47+(i%3)*.16+rng.uniform(-.038,.038)
        s=lake_s+.62+i//3*.124
        h=(.068+.145*math.exp(-((i-4)/3.5)**2))*rng.uniform(.83,1.15)
        wx=.052+rng.random()*.024; ws=.052+rng.random()*.022
        for j,(a,b,w) in enumerate(((.002,.016,1.46),(.016,h*.64,1.),(h*.64,h,.77))):
            box(homes,x,s,wx*w,ws*w,a,b,facades[(i+j)%5],roofs[0],raw,.33)
    # The small reading room at the promenade entrance is detailed for the
    # pedestrian camera. Its shopfront is open, with furniture behind the mullions.
    kx=4.790;ks=lakeside(kx)-.0343
    box(homes,kx,ks,.030,.013,.002,.00530,concrete,stone,raw)
    box(homes,kx,ks-.0048,.0247,.0022,.0053,.00865,iron,fn=raw)
    box(homes,kx,ks,.0308,.014,.00858,.00912,iron,fn=raw)
    box(homes,kx,ks,.0308,.014,.00912,.00934,concrete,roofs[0],raw)
    box(life,kx,ks+.0067,.0298,.00013,.00862,.00874,amber,fn=raw)
    for j in range(9):
        xx=kx-.0132+j*.0033
        for oy in (-.0050,.0052):
            box(life,xx,ks+oy,.00013,.00015,.0053,.00864,warmmetal,fn=raw)
        for t in range(5):
            xx2=xx+t*.00057
            box(life,xx2,ks-.00599,.00014,.00032,.00536,.00854,bark,fn=raw)
    for i in range(4):
        xx=kx-.0084+.0052*i
        box(life,xx,ks+.0003,.0035,.0010,.00632,.00643,bark,fn=raw)
        for a in (-.0013,.0013):
            for b in (-.00032,.00032):
                box(life,xx+a,ks+.0003+b,.00008,.00008,.00530,.00632,iron,fn=raw)
        for yoff in (-.0010,.00165):
            for xoff in (-.0011,.0011):
                box(life,xx+xoff,ks+yoff,.00049,.00046,.00571,.00581,bark,fn=raw)
                box(life,xx+xoff,ks+yoff,.00013,.00013,.00531,.00571,iron,fn=raw)
    for j in range(23):
        xx=kx-.0105+j*.00091
        for h in (.00615,.00685,.00752):
            box(life,xx,ks-.00355,.00049,.00039,h,h+rng.uniform(.00024,.00050),
                rng.choice((warmmetal,concrete,navy,bark,shade)),fn=raw)
    for h in (.00612,.00682,.00748):
        box(life,kx,ks-.00365,.022,.00077,h-.00004,h+.00004,bark,fn=raw)
    for xx in (kx-.010,kx,kx+.010):
        light=bpy.data.lights.new("Reading room / pendant","AREA")
        light.energy=.00017;light.color=(1.,.66,.35);light.shape="DISK";light.size=.0018
        ob=bpy.data.objects.new("Reading room / dusk lamp",light); waterfront.objects.link(ob)
        ob.location=xyz(xx,ks,.00852)
        box(life,xx,ks,.0015,.0009,.00841,.00849,lamp,fn=raw)

    # The front of the plaque is normal to −X. Its Chinese characters are
    # outlined in the file, so the portable scene has no external font dependency.
    from pathlib import Path
    from mathutils import Matrix
    face_orientation=Matrix(((0,0,-1),(-1,0,0),(0,1,0))).to_quaternion()
    fontpath=Path(__file__).resolve().parents[1]/"media/fonts/NotoSansSC-VF.ttf"
    signage_font=bpy.data.fonts.load(str(fontpath))
    sign_ink=material("Station lettering / soft ivory",(.86,.83,.69),.14,.42,.34)
    def sign(content,en,px,ps,pz,size):
        data=bpy.data.curves.new("Letter outlines","FONT")
        if signage_font:data.font=signage_font
        data.body=content if signage_font else en
        data.align_x="CENTER";data.align_y="CENTER"
        data.size=size;data.resolution_u=4;data.materials.append(materials[sign_ink])
        txt=bpy.data.objects.new("Quayside / "+en,data);waterfront.objects.link(txt)
        txt.location=xyz(px,ps,pz);txt.rotation_euler=face_orientation.to_euler()
        evaluated=txt.evaluated_get(bpy.context.evaluated_depsgraph_get())
        outlined=bpy.data.meshes.new_from_object(evaluated)
        label=bpy.data.objects.new("Wayfinding / "+en,outlined)
        label.matrix_world=txt.matrix_world.copy();waterfront.objects.link(label)
        bpy.data.objects.remove(txt,do_unlink=True)
        bpy.data.curves.remove(data)
    sx=4.7395;sy=lakeside(sx)-.0210
    box(life,sx,sy,.00028,.00116,.00515,.00791,navy,fn=raw)
    box(life,sx,sy,.00032,.00117,.00791,.00798,warmmetal,fn=raw)
    box(life,sx-.000151,sy,.000012,.00089,.00674,.00677,amber,fn=raw)
    sign("04","04",sx-.000155,sy,.00735,.00075)
    sign("湖滨步道","QUAYSIDE",sx-.000157,sy,.00651,.000215)
    sign("LUYIN QUAY","LUYIN QUAY",sx-.000157,sy,.00624,.000138)
    sign("→ 图书馆","LIBRARY",sx-.000157,sy,.00588,.000162)
    box(life,kx-.01545,ks,.00015,.0095,.00737,.00855,navy,fn=raw)
    sign("滨水阅览室","READING ROOM",kx-.01555,ks,.00798,.00079)
    if signage_font and signage_font.users==0:bpy.data.fonts.remove(signage_font)
    # Small figures use measured head, torso and limb sizes. All are loose,
    # independently selectable mesh components in the waterfront furnishings.
    cloth=[material("Pedestrian / "+str(k),cc,0,.84,.08) for k,cc in enumerate(
          ((.11,.17,.21),(.47,.29,.15),(.36,.37,.32),(.47,.16,.10),(.13,.17,.12)))]
    skin=material("Skin / in twilight",(.48,.305,.203),0,.67,.09)
    hair=material("Hair / umber",(.042,.030,.024),0,.57,.055)
    shoe=material("Shoes and canvas bags",(.059,.058,.051),.04,.65,.044)
    for i in range(65):
        x=rng.uniform(3.9,6.45);s=lakeside(x)-rng.uniform(.004,.019);g=.00515
        c=rng.choice(cloth);cy=rng.uniform(.88,1.07)
        turn=(0. if i%3 else math.pi)+rng.uniform(-.25,.25)
        stride=rng.uniform(.06,.22);coat=i%3==0
        def human(a,b,z):
            return xyz(x+(a*math.cos(turn)-b*math.sin(turn))*.001*cy,
                       s+(a*math.sin(turn)+b*math.cos(turn))*.001*cy,
                       g+z*.001*cy)
        def loft(profile,mi,n=12):
            rings=[]
            for a,b,z,rx,ry in profile:
                v=life.verts([human(a+rx*math.cos(tau*k/n),b+ry*math.sin(tau*k/n),z)
                              for k in range(n)])
                rings.append(v)
            for lo,hi in zip(rings,rings[1:]):
                for j in range(n):
                    k=(j+1)%n;life.face((lo+j,lo+k,hi+k,hi+j),mi)
            life.face(tuple(rings[-1]+j for j in range(n)),mi)
        loft([(0,0,.68 if coat else .83,.138,.192),(0,0,.93,.123,.178),
              (.012,0,1.11,.108,.156),(.019,0,1.30,.139,.201),
              (.029,0,1.393,.102,.187),(.029,0,1.416,.076,.106)],c)
        loft([(.039,0,1.407,.054,.054),(.047,0,1.486,.054,.057),
              (.066,0,1.51,.075,.077),(.053,0,1.555,.097,.088),
              (.049,0,1.625,.103,.089),(.041,0,1.681,.085,.078),
              (.038,0,1.705,.034,.043)],skin)
        loft([(.015,0,1.607,.096,.092),(.02,0,1.655,.108,.097),
              (.022,0,1.695,.089,.087),(.009,0,1.716,.051,.052)],hair)
        nose=(.15,0,1.589)
        strut(life,human(.13,0,1.614),human(*nose),.000032*cy,skin)
        for side in (-1,1):
            step=side*stride
            loft([(step*.99,side*.096,.079,.051,.052),(step*.68,side*.097,.39,.061,.058),
                  (step*.47+.03,side*.095,.503,.070,.066),
                  (0,side*.088,.815,.092,.081),(0,side*.085,.90,.088,.078)],shoe,10)
            loft([(step+.044,side*.096,.014,.113,.055),(step+.052,side*.096,.046,.112,.054),
                  (step+.014,side*.096,.096,.062,.051)],shoe,10)
            upper=(.019,side*.167,1.358)
            elbow=(-.014-side*stride*.56,side*.215,1.094)
            hand=(.043-side*stride*.86,side*.232,.861)
            cuff=(hand[0],hand[1],hand[2]+.070)
            strut(life,human(*upper),human(*elbow),.000106*cy,c)
            strut(life,human(*elbow),human(*cuff),.000084*cy,c)
            loft([(hand[0],hand[1],hand[2],.027,.029),
                  (cuff[0],cuff[1],cuff[2],.037,.032)],skin,8)
        if i%4==0:
            loft([(-.132,0,.96,.055,.097),(-.163,0,1.04,.069,.146),
                  (-.163,0,1.25,.078,.145),(-.132,0,1.30,.055,.100)],navy,10)
    quay.finish("Luyin / contoured reservoir, quay and promenade",waterfront)
    homes.finish("Luyin / apartments, public library and business quarter",waterfront)
    plants.finish("Luyin / riparian planting and street trees",waterfront)
    life.finish("Luyin / shop windows, handrails, benches and residents",waterfront)
    print("ASIA ONE CITY BUILT",building_count,"surveyed buildings;",
          round(time.monotonic()-started,1),"seconds",flush=True)
