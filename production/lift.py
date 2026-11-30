def build_lift():
    """Build the public axial lift in metres beneath a single km-scale root."""
    import math
    from pathlib import Path

    import bpy
    from mathutils import Vector

    top = bpy.data.collections.new("04 | 轴心电梯 · Axial elevator")
    bpy.context.scene.collection.children.link(top)
    root = bpy.data.objects.new("LIFT | Terminal origin — local metres", None)
    top.objects.link(root)
    root.location = (2.4, -0.035, 0.0094)
    root.scale = (0.001,) * 3
    root.empty_display_size = 1
    root["design"] = "Pressurised public lift, north transfer gallery. Local dimensions in metres."
    units = {}
    for name in ("01 | Boarding gallery", "02 | Lift car", "03 | Fittings & services",
                 "04 | Travellers", "05 | Radial guideway", "06 | Signs & lights"):
        sub = bpy.data.collections.new(name)
        top.children.link(sub)
        units[name[:2]] = sub

    materials = []

    def mat(name, color, metal=0.0, rough=0.5, light=0, patina=False):
        material = bpy.data.materials.new("LIFT · " + name)
        material.diffuse_color = (*color, 1)
        material.use_nodes = True
        nodes = material.node_tree.nodes
        links = material.node_tree.links
        shader = nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*color, 1)
        shader.inputs["Metallic"].default_value = metal
        shader.inputs["Roughness"].default_value = rough
        if light:
            shader.inputs["Emission Color"].default_value = (*color, 1)
            shader.inputs["Emission Strength"].default_value = light
        if patina:
            coord = nodes.new("ShaderNodeTexCoord")
            texture = nodes.new("ShaderNodeTexNoise")
            texture.inputs["Scale"].default_value = 4.8
            texture.inputs["Detail"].default_value = 3.0
            links.new(coord.outputs["Object"], texture.inputs["Vector"])
            ramp = nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].color = tuple(min(c * .71, 1) for c in color) + (1,)
            ramp.color_ramp.elements[1].color = tuple(min(c * 1.12, 1) for c in color) + (1,)
            links.new(texture.outputs["Fac"], ramp.inputs[0])
            links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
        materials.append(material)
        return len(materials) - 1

    graphite = mat("Graphite composite", (.036, .048, .052), .42, .39, patina=True)
    black = mat("Vitreous seals", (.009, .015, .017), .09, .50)
    silver = mat("Weathered aluminium", (.38, .43, .42), .74, .31, patina=True)
    ivory = mat("Warm ceramic skin", (.55, .558, .505), .34, .34, patina=True)
    darksteel = mat("Titanium gunmetal", (.125, .159, .163), .79, .31, patina=True)
    warmsteel = mat("Patinated alloy", (.22, .185, .141), .72, .38)
    oxide = mat("Protective orange paint", (.55, .163, .044), .36, .42)
    amber = mat("Ochre safety inlay", (.91, .49, .091), .22, .46, .10)
    white = mat("Ceramic lettering", (.78, .831, .771), .05, .45, .22)
    turquoise = mat("Service green", (.24, .74, .59), .12, .32, 1.8)
    nightlight = mat("Amber practical", (1., .44, .14), .05, .25, 5.8)
    reading = mat("Frosted light well", (.82, .937, 1.), .05, .26, 4.5)
    navydye = mat("Night-blue woven fabric", (.035, .067, .100), .03, .82)
    skin = mat("Traveller skin", (.32, .189, .124), .01, .62)
    hair = mat("Dark hair", (.024, .019, .017), .01, .63)
    ochre = mat("Marigold jacket", (.48, .139, .033), .03, .73)
    twill = mat("Oxide twill reinforcement", (.284, .081, .027), .03, .77)
    piping = mat("Muted ochre seam tape", (.635,.265,.068), .03, .71)
    denim = mat("Folded trouser fabric", (.047,.082,.110), .02, .85)
    deckm = [mat("Deck ceramic %d" % k, (v*.89, v*.98, v), .36, .53, patina=True)
             for k, v in enumerate((.158, .166, .172, .18))]
    pane = mat("Laminated clear bow glass", (.341, .50, .52), .78, .17)
    glass_tree = materials[pane].node_tree
    glass = glass_tree.nodes.get("Principled BSDF")
    transparent = glass_tree.nodes.new("ShaderNodeBsdfTransparent")
    mix = glass_tree.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = .082
    glass_tree.links.new(transparent.outputs[0], mix.inputs[1])
    glass_tree.links.new(glass.outputs[0], mix.inputs[2])
    glass_tree.links.new(mix.outputs[0], glass_tree.nodes.get("Material Output").inputs["Surface"])

    class Batch:
        def __init__(self, group, label):
            self.group, self.label = group, label
            self.verts, self.faces, self.indices, self.smoothing = [], [], [], []

        def piece(self, positions, polygons, material, smooth_sides=()):
            start = len(self.verts)
            self.verts.extend(positions)
            for i, polygon in enumerate(polygons):
                self.faces.append(tuple(start + j for j in polygon))
                self.indices.append(material)
                self.smoothing.append(i in smooth_sides)

        def flat(self, verts, material):
            self.piece(verts, [tuple(range(len(verts)))], material)

        def finish(self):
            if not self.faces:
                return
            mesh = bpy.data.meshes.new("LIFT · " + self.label)
            mesh.from_pydata(self.verts, [], self.faces)
            unique = list(dict.fromkeys(self.indices))
            for i in unique:
                mesh.materials.append(materials[i])
            remap = {i: j for j, i in enumerate(unique)}
            mesh.polygons.foreach_set("material_index", [remap[i] for i in self.indices])
            mesh.polygons.foreach_set("use_smooth", self.smoothing)
            mesh.update()
            ob = bpy.data.objects.new(self.label, mesh)
            units[self.group].objects.link(ob)
            ob.parent = root
            return ob

    batches = []

    def batch(group, label):
        b = Batch(group, label)
        batches.append(b)
        return b

    def prism(b, poly, bottom, height, material):
        n = len(poly)
        points = [(x, y, bottom) for x, y in poly] + [(x, y, bottom + height) for x, y in poly]
        faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
        faces.extend((j, (j+1) % n, n+(j+1) % n, n+j) for j in range(n))
        b.piece(points, faces, material)

    def plate(b, x0, y0, x1, y1, z0, z1, material, cut=0):
        a = min(cut, (x1-x0)*.49, (y1-y0)*.49)
        if a > .00001:
            p = [(x0+a,y0),(x1-a,y0),(x1,y0+a),(x1,y1-a),
                 (x1-a,y1),(x0+a,y1),(x0,y1-a),(x0,y0+a)]
        else:
            p = [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
        prism(b, p, z0, z1-z0, material)

    def tube(b, a, d, radius, material, n=10, endradius=None):
        v0, v1 = Vector(a), Vector(d)
        direction = (v1-v0).normalized()
        if not direction.length_squared:
            return
        ref = Vector((0, 0, 1)) if abs(direction.z) < .92 else Vector((0, 1, 0))
        u = direction.cross(ref).normalized()
        v = direction.cross(u)
        endradius = radius if endradius is None else endradius
        cross = [u*math.cos(i*math.tau/n) + v*math.sin(i*math.tau/n) for i in range(n)]
        pts = [v0+e*radius for e in cross] + [v1+e*endradius for e in cross]
        faces = [tuple(reversed(range(n))), tuple(range(n, n*2))]
        faces += [(j, (j+1)%n, (j+1)%n+n, j+n) for j in range(n)]
        b.piece(pts, faces, material, range(2, len(faces)) if n > 6 else ())

    def girder(b, a, d, width, height, material):
        v0, v1 = Vector(a), Vector(d)
        axis = (v1-v0).normalized()
        ref = Vector((0,0,1)) if abs(axis.z) < .95 else Vector((0,1,0))
        side = axis.cross(ref).normalized()*(width/2)
        up = axis.cross(side).normalized()*(height/2)
        cross = [-side-up, side-up, side+up, -side+up]
        points = [v0+t for t in cross] + [v1+t for t in cross]
        b.piece(points, [(3,2,1,0),(4,5,6,7),(0,1,5,4),
                        (1,2,6,5),(2,3,7,6),(3,0,4,7)], material)

    def oval(b, center, radii, material, n=12, latitudes=8):
        cx, cy, cz = center
        rx, ry, rz = radii
        points = [(cx, cy, cz-rz)]
        for i in range(1, latitudes):
            lat = -math.pi/2 + math.pi*i/latitudes
            for j in range(n):
                az = j*math.tau/n
                points.append((cx + rx*math.cos(az)*math.cos(lat),
                               cy + ry*math.sin(az)*math.cos(lat), cz + rz*math.sin(lat)))
        points.append((cx, cy, cz+rz))
        faces = [(0, 1+(j+1)%n, 1+j) for j in range(n)]
        for i in range(latitudes-2):
            bot = 1 + i*n
            for j in range(n):
                faces.append((bot+j, bot+(j+1)%n, bot+(j+1)%n+n, bot+j+n))
        top_index = len(points)-1
        faces += [(top_index-n+j, top_index-n+(j+1)%n, top_index) for j in range(n)]
        b.piece(points, faces, material, range(len(faces)))

    # Convex plan clipped into individual non-repeating floor panels.
    deck_outline = [(-28,-7.6),(-7,-7.6),(6,-.8),(15,6.2),(15,15),(-28,15)]

    def clip_polygon(poly, boundary_a, boundary_b):
        ax, ay = boundary_a
        dx = boundary_b[0] - ax
        dy = boundary_b[1] - ay
        def side(p):
            return dx*(p[1]-ay) - dy*(p[0]-ax)
        result = []
        for p, q in zip(poly, poly[1:]+poly[:1]):
            sp, sq = side(p), side(q)
            if sp >= 0:
                result.append(p)
            if (sp >= 0) != (sq >= 0):
                f = sp/(sp-sq)
                result.append((p[0]+(q[0]-p[0])*f, p[1]+(q[1]-p[1])*f))
        return result

    shell = batch("01", "Gallery | pressure deck and tessellated floor")
    prism(shell, deck_outline, -1.03, .94, graphite)
    for j in range(18):
        y0 = -7.59+j*1.31
        for i in range(20):
            x0 = -31.2 + i*2.63 + (j % 2)*1.315
            x1, y1 = x0+2.615, y0+1.296
            p = [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
            for a, d in zip(deck_outline, deck_outline[1:]+deck_outline[:1]):
                if p:
                    p = clip_polygon(p, a, d)
            if len(p) >= 3:
                prism(shell, p, -.09, .09, deckm[(i*5+j*3+i*j)%4])
    stripe = batch("01", "Gallery | expansion joints, grilles and tactile nosings")
    rail = batch("01", "Gallery | grasp rails, clamps and anchor castings")
    def interp(a,d,t,z,offset=0):
        x,y = a
        ux,uy = d[0]-x,d[1]-y
        dist = math.hypot(ux,uy)
        return (x+ux*t-uy/dist*offset,y+uy*t+ux/dist*offset,z)
    for side_index, (a,d) in enumerate(zip(deck_outline[:4],deck_outline[1:5])):
        length = math.dist(a,d)
        girder(stripe, interp(a,d,0,-.13),interp(a,d,1,-.13),.13,.22,silver)
        for offset,width in ((.39,.055),(.69,.11)):
            girder(stripe,interp(a,d,0,.006,offset),interp(a,d,1,.006,offset),width,.012,amber)
        bays = max(2, int(length/2.1))
        tube(rail, interp(a,d,0,1.16,.08),interp(a,d,1,1.16,.08),.041,silver,16)
        tube(rail, interp(a,d,0,.53,.1),interp(a,d,1,.53,.1),.024,darksteel,12)
        for k in range(bays+1):
            t=k/bays
            x,y,_ = interp(a,d,t,0,.13)
            plate(rail,x-.118,y-.083,x+.118,y+.083,.005,.051, silver,.03)
            tube(rail,(x,y,.05),(x,y,1.104),.038,darksteel,12)
            tube(rail,(x,y,.081),(x,y,.195),.056,black,12)
            if k<bays:
                tube(rail, interp(a,d,t+.055/bays,1.16,.08),
                     interp(a,d,t+.91/bays,1.16,.08),.0455,graphite,16)
                for g in (.075,.11):
                    tube(rail,interp(a,d,t+g/bays,1.16,.08),
                         interp(a,d,t+(g+.012)/bays,1.16,.08),.047,amber,16)
                tstart=t+.20/bays
                girder(stripe,interp(a,d,tstart,-.13,-.075),
                       interp(a,d,tstart+.48/bays,-.13,-.075),.035,.048,nightlight)
        for k in range(int(length/.31)):
            t = (k+.5)*.31/length
            girder(stripe,interp(a,d,t,.012,.78),interp(a,d,t,.012,.89),.061,.008,black)
    # Inset removable service panels with recessed handles and individually modeled fasteners.
    for x in (-18,-12,-6,0,6):
        for y in (4.6, 7.3):
            plate(stripe,x-.87,y-.49,x+.87,y+.49,.003,.014,black,.085)
            plate(stripe,x-.849,y-.465,x+.849,y+.465,.014,.023,darksteel,.075)
            for xx in (x-.72,x+.72):
                for yy in (y-.33,y+.33):
                    tube(stripe,(xx,yy,.023),(xx,yy,.035),.032,silver,6)
            for q in range(12):
                plate(stripe,x-.55+q*.10,y-.20,x-.516+q*.10,y+.20,.024,.026,black,.014)

    car = batch("02", "Car | ceramic and aluminium monocoque")
    glass_b = batch("02", "Car | laminated panoramic glazing and mullions")
    interior = batch("02", "Car | seats, restraint webs and floating handholds")
    # Passenger cabin on the cityward gallery flank. Keep panorama-facing bays transparent.
    cabin_outline=[(-19.5,8.5),(8.6,8.5),(11.3,9.45),(12.3,10.48),
                   (12.3,14.0),(11.35,14.75),(-19.5,14.75),(-21.1,13.5),(-21.1,9.7)]
    prism(car,cabin_outline,-.36,.70, graphite)
    prism(car,cabin_outline,.34,.18, silver)
    prism(car,cabin_outline,3.97,.31,black)
    prism(car,cabin_outline,4.28,.25,ivory)
    for i,(a,d) in enumerate(zip(cabin_outline,cabin_outline[1:]+cabin_outline[:1])):
        length=math.dist(a,d)
        count=max(1,round(length/2.9))
        for j in range(count):
            p=j/count
            q=(j+1)/count
            isdoor=i==0 and j in (3,4)
            lo=.56 if isdoor else .84
            if i in (0,1,2,3,4):
                glass_b.flat([interp(a,d,p,lo),interp(a,d,q,lo),interp(a,d,q,3.83),interp(a,d,p,3.83)],pane)
                if not isdoor:
                    girder(car,interp(a,d,p,.63),interp(a,d,q,.63),.11,.28,ivory)
                girder(glass_b,interp(a,d,p,lo),interp(a,d,p,3.97),.071,.081,darksteel)
                girder(glass_b,interp(a,d,p,3.81),interp(a,d,q,3.81),.059,.082,silver)
                girder(glass_b,interp(a,d,p,lo),interp(a,d,q,lo),.060,.065,silver)
                if isdoor:
                    girder(glass_b,interp(a,d,p,2.55),interp(a,d,q,2.55),.035,.055,amber)
                    for t in (p+.13/count,q-.13/count):
                        tube(glass_b,interp(a,d,t,1.10,-.085),interp(a,d,t,1.95,-.085),.032,silver)
            else:
                girder(car,interp(a,d,p,2.23),interp(a,d,q-.004/count,2.23),.115,3.52,ivory)
        if i<=2:
            girder(car,interp(a,d,0,4.16,-.025),interp(a,d,1,4.16,-.025),.065,.033,reading)
    for i in range(11):
        x=-18.4+i*2.59
        plate(car,x,9.51,x+1.76,13.75,4.53,4.61,darksteel,.16)
        plate(car,x+.07,9.61,x+1.69,13.65,4.605,4.65,silver,.11)
        for j in range(10):
            plate(car,x+.17,9.89+j*.34,x+1.59,9.928+j*.34,4.65,4.666,graphite,.015)
    for i in range(13):
        x=-17+i*1.99
        # Seats face the panorama, with visible crossed restraint webs.
        plate(interior,x-.33,12.46,x+.33,13.13,.51,.62,graphite,.12)
        plate(interior,x-.31,12.42,x+.31,13.04,.61,.77,navydye,.12)
        girder(interior,(x,13.03,.65),(x,13.27,1.46),.57,.15,navydye)
        oval(interior,(x,13.29,1.48),(.258,.10,.15),graphite)
        for sign in (-1,1):
            girder(interior,(x+sign*.185,13.10,1.40),(x-sign*.085,12.84,.79),.047,.025,black)
            tube(interior,(x+sign*.35,12.74,.68),(x+sign*.35,12.72,.89),.024,silver)
            tube(interior,(x+sign*.35,12.56,.89),(x+sign*.35,12.90,.90),.033,graphite)
        # Suspended seat pedestal, restraint clasp, front edge, and a bound headrest.
        girder(interior,(x,13.08,.51),(x,13.30,.35),.23,.11,darksteel)
        plate(interior,x-.07,12.79,x+.07,12.866,.777,.813,silver,.019)
        plate(interior,x-.036,12.768,x+.036,12.80,.782,.807,oxide,.009)
        tube(interior,(x-.24,12.45,.665),(x+.24,12.45,.665),.016,darksteel)
        girder(interior,(x-.14,13.194,1.471),(x+.14,13.194,1.471),.018,.026,graphite)
        for k in (-1,1):
            tube(interior,(x+k*.077,13.22,1.35),(x+k*.077,13.235,1.47),.014,silver,8)
    # Real cabin fit-out behind the rows. Window frit and door marks appear only at the margins.
    for x in (-18.5,-12.8,-7.1,-1.4,4.3):
        plate(interior,x,14.43,x+5.62,14.60,2.81,3.05,darksteel,.04)
        for j in range(8):
            xx=x+.22+.685*j
            plate(interior,xx,14.375,xx+.52,14.45,2.91,2.932,black,.009)
        plate(interior,x+.17,8.475,x+5.42,8.509,.747,.771,graphite,.008)
    for i in range(7):
        x=-17.52+i*4.09
        plate(interior,x-.036,8.449,x+.036,8.484,1.44,1.50,silver,.007)
    for x in (-16,-1,6):
        plate(interior,x-.67,14.49,x+.67,14.58,1.95,2.42,graphite,.08)
        panelx=x-.49
        for w in (.61,.43,.72):
            plate(interior,panelx,14.479,panelx+w,14.50,2.13+.2*(w-.43),2.15+.2*(w-.43),turquoise,.008)
    # Corridor tension grips hang on a tensioned cable at a second height.
    tube(interior,(-18.7,10.25,2.70),(10.25,10.25,2.70),.018,darksteel)
    for i in range(21):
        x=-17.7+i*1.29
        tube(interior,(x,10.25,2.70),(x+.07,10.25,2.45),.015,amber)
        tube(interior,(x+.07,10.25,2.45),(x+.26,10.25,2.45),.025,graphite)
        tube(interior,(x+.26,10.25,2.45),(x+.33,10.25,2.70),.015,amber)
    for x in (-17,-7.2,3.0,9.5):
        plate(interior,x-.6,12.73,x+.6,12.91,3.90,3.946,reading,.045)

    services = batch("03", "Station | mooring jaws, equipment racks and bundled conduits")
    for x in (-23,-16,-9,-2,5,12):
        xp=x+1.4
        plate(services,x,13.49,xp,14.64,-1.80,-.86, graphite,.14)
        for k in range(3):
            plate(services,x+.19,13.54+k*.32,xp-.19,13.65+k*.32,-1.86,-1.79,silver,.03)
    for j in range(4):
        y=12.2+j*.27
        tube(services,(-25,y,-1.18),(13.8,y,-1.18),.075,
             (warmsteel,graphite,oxide,darksteel)[j],12)
    # Public information and freestanding weatherproof telescope/control plinth.
    console = batch("03", "Station | traveller information lectern")
    x,y=8.25,4.20
    plate(console,x-.39,y-.48,x+.39,y+.48,.005,.085,darksteel,.08)
    girder(console,(x,y,.08),(x+.09,y,1.18),.43,.28,ivory)
    p=[(x-.40,y-.63,1.14),(x+.38,y-.63,1.32),(x+.38,y+.63,1.32),(x-.40,y+.63,1.14)]
    console.flat(p,black)
    def panelrect(f0,f1,g0,g1,material,raise_z=.003):
        q=[]
        for f,g in ((f0,g0),(f1,g0),(f1,g1),(f0,g1)):
            q.append((x-.4+.78*f,y-.63+1.26*g,1.14+.18*f+raise_z))
        console.flat(q,material)
    panelrect(.05,.95,.035,.965,darksteel)
    panelrect(.15,.87,.079,.722,black,.006)
    for i in range(7):
        panelrect(.23+i*.083,.237+i*.083,.13,.24+(i*5%9)*.044,turquoise,.012)
    for j in range(3):
        panelrect(.24+j*.19,.33+j*.19,.80,.89,amber,.012)
    for i in (0,1):
        px,py=(11.65,8.20) if i==0 else (-8,7.85)
        plate(services,px-.246,py-.21,px+.246,py+.21,.004,.08,black,.07)
        plate(services,px-.16,py-.135,px+.16,py+.135,.08,2.48,ivory,.065)
        plate(services,px-.19,py-.14,px+.19,py+.14,1.10,1.31,oxide,.045)
        plate(services,px-.186,py-.15,px+.186,py+.15,2.45,2.77,graphite,.04)
        plate(services,px-.17,py-.135,px+.17,py+.135,2.73,2.79,nightlight,.04)

    guide = batch("05", "Guideway | four-kilometre tension truss")
    gx,gy=-13.0,10.5
    guide_sockets=[(gx-2.4,gy-2.0),(gx+2.4,gy-2.0),
                   (gx+2.4,gy+2.0),(gx-2.4,gy+2.0)]
    guide_depth=4009.1
    for ex,ey in guide_sockets:
        tube(guide,(ex,ey,-guide_depth),(ex,ey,-1.02),.275,darksteel,12)
    for i in range(112):
        zh=-1.02-i*(guide_depth-1.02)/112
        zl=-1.02-(i+1)*(guide_depth-1.02)/112
        for j,((ex,ey),(fx,fy)) in enumerate(zip(guide_sockets,guide_sockets[1:]+guide_sockets[:1])):
            tube(guide,(ex,ey,zh),(fx,fy,zh),.139,silver,8)
            if (i+j)%2:
                tube(guide,(ex,ey,zh),(fx,fy,zl),.113,darksteel,8)
            else:
                tube(guide,(fx,fy,zh),(ex,ey,zl),.113,darksteel,8)
        if i%7==0:
            for ex,ey in guide_sockets:
                tube(guide,(ex,ey,zh-.81),(ex,ey,zh-.46),.284,amber,8)
        if i%14==0:
            for ex,ey in guide_sockets[::2]:
                oval(guide,(ex,ey,zh-.32),(.33,.33,.16),nightlight,8,4)

    # The observer's hands follow the diagonal viewing rail. Back and profile are seen together.
    figure = batch("04", "Traveller | anchored observer, woven jacket and shoe loops")
    ox, oy=10.75,3.33
    gaze=math.atan2(-9.,7.)
    cs,sn=math.cos(gaze),math.sin(gaze)
    def f(p):
        return (ox+p[0]*cs-p[1]*sn,oy+p[0]*sn+p[1]*cs,p[2])
    def person_oval(c, radii, m, n=16, l=10):
        # Ellipsoids align with gaze even for the nose, shoes, and small garment details.
        before=len(figure.verts)
        oval(figure,c,radii,m,n,l)
        for k in range(before,len(figure.verts)):
            figure.verts[k]=f(figure.verts[k])
    def person_loft(rows, m, n=16):
        pts=[]
        for z,rx,ry,xc,yc in rows:
            pts.extend(f((xc+rx*math.cos(k*math.tau/n),yc+ry*math.sin(k*math.tau/n),z)) for k in range(n))
        faces=[tuple(reversed(range(n))),tuple(range((len(rows)-1)*n,len(rows)*n))]
        for j in range(len(rows)-1):
            faces.extend((j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k) for k in range(n))
        figure.piece(pts,faces,m,range(2,len(faces)))
    def seam(path, radius, m):
        for a,d in zip(path,path[1:]):
            tube(figure,f(a),f(d),radius,m,8)
    for side in (-1,1):
        delta=side*.105
        heel=(-.021 if side<0 else -.121)
        person_oval((heel+.048,delta,.063),(.158,.069,.052),graphite)
        person_oval((heel+.027,delta,.101),(.123,.063,.065),black)
        person_oval((heel+.098,delta,.098),(.083,.064,.041),navydye)
        person_loft([(.115,.056,.059,heel,delta),(.176,.066,.065,heel-.009,delta),
                     (.235,.059,.057,heel-.010,delta),(.355,.070,.064,heel+.009,delta),
                     (.445,.071,.074,heel+.02+side*.027,delta),
                     (.505,.078,.072,heel+.031+side*.025,delta),
                     (.609,.081,.073,-.052+side*.007,delta),
                     (.772,.096,.087,-.075,delta*.94),(.875,.102,.087,-.083,delta*.84)],navydye)
        seam([(heel-.011,delta*1.55,.19),(heel+.02+side*.027,delta*1.66,.45),
              (-.041,delta*1.75,.61),(-.065,delta*1.77,.81)],.004,denim)
        for j in range(3):
            seam([(heel+.055+j*.021,delta-.037,.148-j*.008),
                  (heel+.070+j*.021,delta+.035,.145-j*.008)],.004,denim)
    person_oval((-.085,0,.88),(.139,.196,.167),navydye)
    # Lofted, softly faceted fabric has different chest and shoulder silhouettes.
    rows=[(.89,.128,.191,-.091),(.99,.138,.183,-.090),(1.15,.146,.183,-.074),
          (1.32,.142,.214,-.049),(1.425,.106,.213,-.034),(1.47,.078,.122,-.025)]
    person_loft([(z,rx,ry,xc,0) for z,rx,ry,xc in rows],ochre,20)
    person_loft([(.883,.129,.19,-.091,0),(.896,.137,.194,-.090,0),
                 (.915,.132,.191,-.091,0)],twill,20)
    # Folded hood sits across the shoulder blades, with an opening and rolled piping.
    person_oval((-.149,0,1.316),(.095,.16,.134),twill,18,12)
    path=[(-.051,-.148,1.430),(-.164,-.137,1.39),(-.220,-.088,1.32),
          (-.238,0,1.275),(-.22,.088,1.32),(-.164,.137,1.39),(-.051,.148,1.430)]
    seam(path,.011,piping)
    for s in (-1,1):
        seam([(-.105,s*.157,.922),(-.127,s*.153,1.023),
              (-.151,s*.151,1.15),(-.100,s*.191,1.33)],.004,twill)
        seam([(-.171,s*.106,1.048),(-.191,s*.097,1.097),
              (-.199,s*.083,1.139)],.0045,piping)
    for sign in (-1,1):
        shoulder=f((-.045,sign*.192,1.37))
        elbow=f((.081,sign*.243,1.152))
        wrist=f((.267,sign*.229,1.17))
        person_oval((-.045,sign*.192,1.37),(.082,.081,.09),ochre)
        tube(figure,shoulder,elbow,.081,ochre,12,.065)
        person_oval((.081,sign*.243,1.152),(.066,.062,.068),ochre)
        tube(figure,elbow,wrist,.064,ochre,12,.044)
        tube(figure,f((.239,sign*.232,1.167)),wrist,.048,twill,12,.044)
        person_oval((.294,sign*.226,1.172),(.049,.038,.028),skin)
        for j in range(4):
            cy=sign*.226+(j-1.5)*.014
            seam([(.316,cy,1.174),(.337,cy,1.163),(.340,cy,1.143)],.008,skin)
    tube(figure,f((-.015,0,1.430)),f((.005,0,1.551)),.070,skin,14)
    tube(figure,f((-.03,0,1.438)),f((-.019,0,1.49)),.091,ochre,14)
    person_loft([(1.513,.054,.045,.037,0),(1.530,.078,.065,.027,0),
                 (1.565,.091,.075,.020,0),(1.613,.107,.088,.005,0),
                 (1.658,.108,.091,.000,0),(1.702,.103,.089,-.003,0),
                 (1.748,.081,.077,-.009,0),(1.772,.048,.045,-.011,0)],skin,22)
    # Hairline is higher over the brow and drops behind the ears.
    strands=26
    pts=[]
    for j in range(7):
        t=j/6
        for k in range(strands):
            az=k*math.tau/strands
            lat0=(-.36+.72*math.cos(az))
            lat=lat0+(1.53-lat0)*t
            pts.append(f((-.012+.113*math.cos(lat)*math.cos(az),
                          .097*math.cos(lat)*math.sin(az),
                          1.658+.125*math.sin(lat))))
    faces=[(j*strands+k,j*strands+(k+1)%strands,(j+1)*strands+(k+1)%strands,(j+1)*strands+k)
           for j in range(6) for k in range(strands)]
    figure.piece(pts,faces,hair,range(len(faces)))
    person_oval((-.106,0,1.597),(.073,.065,.069),hair,18,11)
    person_oval((.106,0,1.630),(.023,.021,.030),skin,12,8)
    for s in (-1,1):
        person_oval((-.011,s*.09,1.623),(.023,.013,.034),skin,12,8)
        seam([(.098,s*.038,1.652),(.089,s*.047,1.654),(.080,s*.056,1.652)],.0025,hair)
        seam([(.091,s*.038,1.671),(.084,s*.049,1.674),(.072,s*.059,1.665)],.0035,hair)
    # A small magnetic shoe bail and a woven anchor strap explain an idle posture at zero g.
    for s in (-1,1):
        xd=(-.021 if s<0 else -.121)
        path=[(xd+.055,s*.105-.079,.025),(xd+.054,s*.105-.057,.102),
              (xd+.052,s*.105,.142),(xd+.054,s*.105+.057,.102),
              (xd+.055,s*.105+.079,.025)]
        seam(path,.009,warmsteel)

    labels = units["06"]
    def lettering(body, pos, size, material, upright=False, chinese=False):
        c=bpy.data.curves.new("Lift legend · " + body, "FONT")
        c.body=body
        c.size=size
        c.space_character=1.07
        c.resolution_u=6
        font=None
        if chinese:
            loc=Path(__file__).resolve().parents[1]/"media/fonts/SourceHanSansJP-Bold.otf"
            font=bpy.data.fonts.load(str(loc),check_existing=True)
            c.font=font
        ob=bpy.data.objects.new("Legend | " + body,c)
        c.materials.append(materials[material])
        labels.objects.link(ob)
        ob.parent=root
        ob.location=pos
        if upright:
            ob.rotation_euler=(math.pi/2,0,0)
        else:
            ob.rotation_euler=(0,0,-math.pi/2)
        if font:
            # Keep the glyph outlines in this asset without an external font dependency.
            mesh=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            glyph=bpy.data.objects.new("Station name | " + body,mesh)
            labels.objects.link(glyph)
            glyph.parent=root
            glyph.matrix_basis=ob.matrix_basis.copy()
            bpy.data.objects.remove(ob,do_unlink=True)
            bpy.data.curves.remove(c)
            if not font.users:
                bpy.data.fonts.remove(font)
    lettering("AXIS TRANSFER",(-1.5,3.5,.016),.44,white)
    lettering("N  /  01",(-.84,3.46,.016),.25,amber)
    lettering("轴心换乘",(-4.6,8.428,3.31),.46,white,True,True)
    lettering("AXIAL GALLERY   /   NORTH",(-4.58,8.425,3.07),.15,white,True)
    lettering("ASIA     01",(4.63,8.425,4.03),.19,black,True)
    lettering("L-03",(-13.,8.425,.60),.20,graphite,True)

    def area(name, pos, target, size, watts, color):
        light=bpy.data.lights.new(name,"AREA")
        light.energy=watts
        light.color=color
        light.shape="DISK"
        light.size=size
        ob=bpy.data.objects.new(name,light)
        labels.objects.link(ob)
        ob.parent=root
        ob.location=pos
        ob.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat("-Z","Y").to_euler()
    area("Practical | soft ceiling bounce",(1.5,11.6,3.76),(3.2,6.1,0),3.4,.0015,(.86,.92,1.))
    area("Practical | cabin forward downlight",(9.9,9.8,3.75),(8.0,6.3,.45),1.7,.0018,(1.,.69,.44))
    area("Practical | gallery reader fill",(2.8,-3.5,8.2),(9.9,4.6,.6),5.8,.0060,(.70,.81,1.))
    area("Practical | return from ceramic roof",(12.4,8.4,4.8),(9.5,4.3,.5),2.1,.0013,(1.,.57,.28))
    for b in batches:
        b.finish()
    return root
