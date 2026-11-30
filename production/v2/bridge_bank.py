"""Liangtan reservoir: riparian shelves, maintenance access and arch bearings.

Build after greenbelt, transit and quay_gardens. The published tree and grass
assets are those already packed by quay_gardens. All civil geometry and sedge
inflorescences are original. The local construction datum is in metres, with
X=0 at habitat station 7.400 km and Y=0 at circumferential station 14.000 km.
"""
import math
import random
from collections import defaultdict
from mathutils import Matrix, Vector
import bpy
import bmesh
import numpy as np
from greenbelt import Batch, coord_info, index_of


def build():
    label='V2 / Liangtan reservoir bank and bridge works'
    if label in bpy.data.collections:return bpy.data.collections[label]
    garden=bpy.data.collections['Garden | specimen trees and riparian rows']
    wild=next(o for o in garden.objects if o.name.startswith('Wild syringa / '))
    willows=list({o.data for o in garden.objects if o.name.startswith('Weeping willow / ')})
    willows.sort(key=lambda m:m.name)
    patches=[bpy.data.collections['Garden library / meadow patch %02d'%i] for i in range(1,6)]
    root=bpy.data.collections.new(label)
    bpy.data.collections['Edition II  /  Parks, orchards and reservoir margins'].children.link(root)
    def sub(name):
        c=bpy.data.collections.new('Liangtan / '+name);root.children.link(c);return c
    grove=sub('specimens and flood meadow');civil=sub('beck, bank paths and inspection works')
    frame=bpy.context.scene.frame_current
    rng=random.Random(790379)
    def world(x,y,h):
        s=(14+y*.001)/4;r=4-h*.001
        return (7.400+x*.001,r*math.cos(s),r*math.sin(s))
    def local(v):
        return (float(v[0])*1000-7400,(math.atan2(v[2],v[1])%math.tau)*4000-14000,
                4000-1000*math.hypot(v[1],v[2]))
    def smooth(t):
        t=min(1,max(0,t));return t*t*(3-2*t)
    def remove_verts(me,selected):
        if not selected:return
        bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.verts[int(i)] for i in selected],context='VERTS')
        bm.to_mesh(me);bm.free();me.update()
    basin=next(o for o in bpy.data.objects if o.name.startswith('Linear parks / eight reservoir'))
    xx,ss,_,flags,_=coord_info(basin)
    water=index_of(basin.data,lambda n:n.startswith('Municipal landscape / reservoir swell'))
    grass=index_of(basin.data,lambda n:n.startswith('City / Grass'))
    contour=defaultdict(lambda:[[],[]])
    for j,ids in enumerate((water,grass)):
        for idx in np.flatnonzero(np.isin(flags,ids)):
            for k in basin.data.polygons[int(idx)].vertices:
                if 7.27<xx[k]<8.08 and 13.45<ss[k]<14.58:
                    contour[round(float(xx[k])*1000-7400,2)][j].append(float(ss[k])*1000-14000)
    rows=sorted((x,min(a),max(a),min(b),max(b)) for x,(a,b) in contour.items() if a and b)
    if len(rows)<11:raise ValueError('Incomplete surveyed Liangtan shore')
    rx,lo,hi,outer_lo,outer_hi=np.asarray(rows).T
    def bank(x,side):
        return float(np.interp(x,rx,lo if side<0 else hi))
    def width(x,side):
        return abs(float(np.interp(x,rx,outer_lo if side<0 else outer_hi))-bank(x,side))
    def site(x,y):
        if not 0<x<523:return False
        return bank(x,-1)-width(x,-1)-8<y<bank(x,1)+width(x,1)+8
    def coast(x,side):
        return bank(x,side)-side*(4.2+2.45*math.sin(x*.047+1.4*side)+
                     1.72*math.sin(x*.106+side)+.85*math.sin(x*.280-2*side)+
                     2.75*(.5+.5*math.sin(x*.0164+.6*side))**2)
    def curvature(x,side):
        return 16.5+3.6*math.sin(x*.036+.4*side)+1.8*math.cos(x*.063+side)
    def height(x,d,side):
        # Alluvial shelf crosses water at h=2.5 m. Wet silt, grass and path
        # rise continuously into the existing surveyed 2.85 m municipal lawn.
        wrap=smooth(x/18)*smooth((523-x)/18)
        if d<0:return 2.46+max(-1.3,d*.31)
        rip=.25*math.sin(x*.062+side+d*.3)*math.sin(d*.22)*smooth(d/3)
        uplift=1.22+.31*math.sin(x*.029+side)
        rise=smooth(d/8.4)*(.81+uplift*smooth(d/19))
        inland=1-smooth((d-35.)/30.)
        return 2.52+(.30*smooth(d/4))+wrap*(rise+rip)*inland
    def zsite(x,y):
        side=-1 if abs(y-bank(x,-1))<abs(y-bank(x,1)) else 1
        return height(x,(y-coast(x,side))*side,side)
    removed_v1=[];old_locs=[]
    for ob in [basin]+[o for o in bpy.data.objects if o.name.startswith('Urban forest and basins')]:
        me=ob.data;cx,cs,cr,midx,first=coord_info(ob)
        if not np.any((cx>7.39)&(cx<7.93)&(cs>13.6)&(cs<14.35)):continue
        canopy=index_of(me,lambda n:n.startswith('City / Canopy'))
        ids=np.flatnonzero(np.isin(midx,canopy)&(cx[first]>7.39)&(cx[first]<7.935)&(cs[first]>13.55)&(cs[first]<14.36))
        tops=set();vdel=set()
        for j in ids:
            q=me.polygons[int(j)]
            if len(q.vertices)==3:tops.add(q.vertices[-1])
        for k in sorted(tops):
            ix=np.arange(k-15,k+1)
            # The city survey writes three five-point crown rings and an apex.
            # Validate its height ordering before acting on a canopy group.
            heights=(4-cr[ix])*1000
            if max(heights[:-1])>heights[-1]+.1 or min(heights[-6:-1])<max(heights[:5]):continue
            x=float(cx[ix[:5]].mean())*1000-7400;y=float(cs[ix[:5]].mean())*1000-14000
            if not site(x,y):continue
            old_locs.append((x,y,float(heights[-1])-2.0));vdel.update(ix)
        if vdel:remove_verts(me,vdel);removed_v1.append(len(vdel)//16)
    surveyed=[]
    for ob in list(bpy.data.objects):
        if not ob.name.startswith('Planting survey') or 'rushes' in ob.name:continue
        v,cs,r,_,_=coord_info(ob);indices=np.flatnonzero((v>7.4)&(v<7.923)&(cs>13.54)&(cs<14.36))
        inds=[]
        for i in indices:
            x=float(v[i])*1000-7400;y=float(cs[i])*1000-14000
            if not site(x,y):continue
            inds.append(i)
            if 'coppice' not in ob.name:surveyed.append((x,y,rng.uniform(6.9,13.3)))
        remove_verts(ob.data,inds)
    # Existing coarse shoal quads (and only those three material classes) must
    # not cut through the new planted slope as a straight floating ribbon.
    old_shelf=next(o for o in bpy.data.objects if o.name.startswith('Eight reservoirs / shoals,'))
    me=old_shelf.data;v,cs,_,flags,first=coord_info(old_shelf);rem=set()
    for i in np.flatnonzero((v[first]>7.400)&(v[first]<7.923)&(cs[first]>13.55)&(cs[first]<14.39)&np.isin(flags,[2,3,4])):
        q=me.polygons[int(i)]
        if len(q.vertices)==4 and site(float(v[first[i]])*1000-7400,float(cs[first[i]])*1000-14000):
            rem.update(q.vertices)
    remove_verts(me,rem)
    # At this distance the distant light survey's metre-wide flat lamp sprites
    # overlap real lamps and float above the trees. Retire only the original
    # street-light quads inside the two public shore parcels, below rail level.
    broad_lamps=next(o for o in bpy.data.objects if o.name.endswith('interchange and street luminaires'))
    lx,ls,lr,_,first=coord_info(broad_lamps);drop=set()
    for idx in np.flatnonzero((lx[first]>7.39)&(lx[first]<7.93)&(ls[first]>13.52)&(ls[first]<14.36)&(lr[first]>3.990)):
        ids=list(broad_lamps.data.polygons[int(idx)].vertices)
        x=float(lx[ids].mean())*1000-7400;y=float(ls[ids].mean())*1000-14000
        if site(x,y):drop.update(ids)
    remove_verts(broad_lamps.data,drop)

    mats=[]
    def newmat(n,c,rough=.69,metal=0,pattern=0,emit=.027):
        m=bpy.data.materials.new('Liangtan bank / '+n);m.use_nodes=True;m.diffuse_color=(*c,1)
        nt=m.node_tree;p=next(node for node in nt.nodes if node.type=='BSDF_PRINCIPLED')
        for key,val in [('Base Color',(*c,1)),('Emission Color',(*c,1)),('Emission Strength',emit),
                        ('Roughness',rough),('Metallic',metal)]:p.inputs[key].default_value=val
        if pattern:
            tex=nt.nodes.new('ShaderNodeNewGeometry');noise=nt.nodes.new('ShaderNodeTexNoise')
            noise.inputs['Scale'].default_value=pattern;noise.inputs['Detail'].default_value=4.1
            nt.links.new(tex.outputs['Position'],noise.inputs['Vector']);r=nt.nodes.new('ShaderNodeValToRGB')
            cast='cast concrete' in n or 'waterline stain' in n
            for e,col,at in zip(r.color_ramp.elements,((.82,1.14) if cast else (.63,1.30)),(.24,.77)):
                e.position=at;e.color=tuple(a*col for a in c)+(1,)
            nt.links.new(noise.outputs['Fac'],r.inputs[0]);nt.links.new(r.outputs[0],p.inputs['Base Color'])
            b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.19;b.inputs['Distance'].default_value=.0000018 if cast else .000003
            nt.links.new(noise.outputs[0],b.inputs['Height']);nt.links.new(b.outputs[0],p.inputs['Normal'])
        mats.append(m);return len(mats)-1
    grassmat=newmat('damp riparian meadow',(.144,.195,.095),.88,0,2100)
    moss=newmat('moss and soft alluvium',(.167,.153,.081),.80,0,3900)
    wet=newmat('tidal gravel / wet mica',(.155,.146,.116),.38,.09,4400)
    dust=newmat('stabilised crushed stone',(.33,.32,.28),.68,0,3600)
    basalt=newmat('cut basalt coping and blocks',(.224,.241,.234),.64,.09,6800)
    concrete=newmat('bush hammered cast concrete',(.455,.427,.366),.70,0,2900)
    darkcast=newmat('weathering and waterline stain',(.246,.262,.224),.64,0,3100)
    steel=newmat('passivated steel',(.45,.52,.50),.32,.73)
    dark=newmat('graphite-painted inspection works',(.115,.145,.139),.40,.60)
    wood=newmat('weathered larch',(.285,.173,.091),.55,0,7300)
    yellow=newmat('ochre marine safety paint',(.745,.448,.109),.42,.19)
    white=newmat('enamel gauge graduations',(.72,.70,.60),.41,.20)
    light=newmat('warm screened path optics',(.90,.57,.29),.34,0,0,6.0)
    hull=newmat('marine green workboat enamel',(.086,.255,.238),.37,.33)
    boatglass=newmat('smoked wheelhouse glazing',(.097,.176,.180),.19,.56)
    reed_m=[newmat('sedge indumentum '+str(i),c,.71,0,0,.032) for i,c in enumerate(
        ((.216,.291,.109),(.299,.335,.108),(.334,.303,.144),(.397,.320,.180),(.416,.360,.237)))]
    terrain=Batch();trail=Batch();works=Batch();piers=Batch();cobbles=Batch()
    def quad(b,pts,material):
        b.polygon([world(*p) for p in pts],material)
    def ring_mesh(b,rings,material,smooth_face=False):
        ids=b.rings([[world(*p) for p in ring] for ring in rings],material,smooth_face)
        n=len(rings[0]);b.face(tuple(ids[-1]+j for j in range(n)),material)
        b.face(tuple(ids[0]+j for j in reversed(range(n))),material)
    def rod(b,a,c,r,mat,taper=None):
        b.rod(world(*a),world(*c),r*.001,(r if taper is None else taper)*.001,mat,7)
    def bar(b,x,y,h,L,W,H,ang,mi):
        v=(math.cos(ang),math.sin(ang));w=(-v[1],v[0])
        def p(i,j,z):return x+i*L*.5*v[0]+j*W*.5*w[0],y+i*L*.5*v[1]+j*W*.5*w[1],h+z
        ring_mesh(b,[[p(i,j,t) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))] for t in (-H/2,H/2)],mi)
    def ball(b,x,y,z,r,w,h,phase,mi):
        loops=[]
        for a,f,rz in ((0,.69,-.28),(.23,1,.31),(.51,.59,.76)):
            loop=[]
            for j in range(7):
                theta=j*math.tau/7+phase+a
                loop.append((x+math.cos(theta)*r*f*rng.uniform(.81,1.2),y+math.sin(theta)*w*f*rng.uniform(.81,1.2),z+h*(rz+rng.uniform(-.11,.11))))
            loops.append(loop)
        ring_mesh(b,loops,mi,True)
    def slope_point(x,side,d,hadd=0):
        y=coast(x,side)+d*side;return x,y,height(x,d,side)+hadd
    for side in (-1,1):
        cross=(-6.,-.1,.84,2.15,4.0,6.8,10.5,14.5,19.5,25.,34.,46.,59.,69.)
        last=None
        for i in range(263):
            x=min(523.,i*2.);cells=[slope_point(x,side,d) for d in cross]
            if last:
                for j in range(len(cells)-1):
                    pts=[last[j],cells[j],cells[j+1],last[j+1]]
                    if side<0:pts.reverse()
                    quad(terrain,pts,wet if j<3 else moss if j<5 else grassmat)
            last=cells
        last=None
        for i in range(263):
            x=min(i*2.,523.);d=curvature(x,side);w=2.05
            vals=[slope_point(x,side,d+offset,.043) for offset in (-w-.20,-w,w,w+.20)]
            if last:
                for j in range(3):
                    pts=[last[j],vals[j],vals[j+1],last[j+1]]
                    if side<0:pts.reverse()
                    quad(trail,pts,dust if j==1 else basalt)
            last=vals
        for j in range(960):
            x=rng.uniform(3,519);d=rng.uniform(-1.25,4.95)
            if rng.random()>.38+.28*math.sin(x*.087+side)+.18*math.sin(.19*x):continue
            x,y,z=slope_point(x,side,d);size=rng.uniform(.09,.43)
            ball(cobbles,x,y,z,size,size*rng.uniform(.5,.92),size*rng.uniform(.32,.63),rng.uniform(0,6.2),wet if d<.80 else basalt)
        for j in range(13):
            x=25+j*39.2;d=curvature(x,side)+2.53;x,y,h=slope_point(x,side,d)
            rod(works,(x,y,h),(x,y,h+2.66),.063,dark,.041)
            bar(works,x+.14,y,h+2.67,.49,.19,.11,.1,dark)
            bar(works,x+.14,y,h+2.60,.36,.13,.022,.1,light)
    terrain.finish('Liangtan / convex banks, graded silt and flood meadow',mats,civil)
    trail.finish('Liangtan / contour walks and cut basalt edgings',mats,civil)
    cobbles.finish('Liangtan / sorted stone at seasonal high water',mats,civil)

    # Short floating maintenance landings connect to the curving bank on hinge
    # ramps. Timber piles, fenders and an enamel staff gauge mark the drawdown.
    def landing(center,side,length):
        yy=coast(center,side);theta=math.atan2(coast(center+1,side)-coast(center-1,side),2)
        co,si=math.cos(theta),math.sin(theta)
        def p(u,w,h):return center+co*u-si*w*side,yy+si*u+co*w*side,h
        def plank(b,u,w,h,L,W,H,mat):
            a=p(u,w,h);bar(b,*a,L,W,H,theta,mat)
        for j in range(int(length/.24)):
            u=j*.24-length*.5
            plank(works,u,-3.1,3.10,.217,3.20,.147,wood)
        for w in (-4.37,-1.84):
            plank(works,0,w,2.90,length+.35,.22,.46,dark)
        for u in (-length*.45,0,length*.45):
            x,y,_=p(u,-4.95,0)
            rod(works,(x,y,.40),(x,y,4.81),.149,dark,.141)
            rod(works,(x,y,4.53),(x,y,4.76),.157,yellow)
            plank(works,u,-4.74,2.99,.90,.22,.34,dark)
            if u!=0:
                plank(works,u,-3.98,3.25,.60,.23,.19,steel)
        # A shallow threshold-free ramp with two continuous handrails.
        u=length*.20;end=15.;dest=p(u,end,0);destz=zsite(*dest[:2])+.06
        for j in range(22):
            w=-1.45+j*(end+1.45)/21;t=j/21;z=3.16+(destz-3.16)*t
            if j:
                quad(works,[p(u-.92,lastw,lastz),p(u+.92,lastw,lastz),p(u+.92,w,z),p(u-.92,w,z)],basalt)
            if j%3==0:
                for v in (-.95,.95):rod(works,p(u+v,w,z),p(u+v,w,z+1.04),.033,dark)
            if j:
                for v in (-.95,.95):rod(works,p(u+v,lastw,lastz+1.05),p(u+v,w,z+1.05),.039,steel)
            lastw=w;lastz=z
        pos=p(-length*.36,-4.72,0);x,y=pos[:2]
        bar(works,x,y,3.66,.22,.11,2.01,theta,white)
        for j in range(15):
            u=-length*.36;pp=p(u,-4.80,2.74+j*.123)
            bar(works,*pp,.16 if j%5==0 else .085,.026,.041,theta,yellow if j>11 else dark)
        # Hose cabinet and life ring high on the fixed public side.
        c=p(-length*.33,14.8,0);zz=zsite(*c[:2]);bar(works,*c[:2],zz+.66,1.42,.46,1.26,theta,dark)
        circle=[]
        for j in range(25):
            t=j*math.tau/24;circle.append(p(-length*.33+math.cos(t)*.319,14.53,zz+.79+math.sin(t)*.319))
        for j in range(24):rod(works,circle[j],circle[j+1],.073,white if j%6<2 else yellow)
        if side!=1:return
        # The roughly 9 m survey launch stays clear of the passenger network.
        # Its two soft breast lines lead to the piles at the fixed landing.
        keel=-7.0
        sections=[(-4.46,.78,0.0),(-4.28,1.12,.0),(-3.47,1.30,.0),(1.80,1.32,.0),(3.28,.98,.14),(4.38,.15,.49)]
        roofrows=[]
        for u,w,fl in sections:
            roofrows.append([p(u,keel+f*w,2.30+z+fl) for f,z in ((-.58,.00),(-1,.49),(-.98,.93),(.98,.93),(1,.49),(.58,.00))])
        for a,b in zip(roofrows,roofrows[1:]):
            for k in range(6):quad(works,[a[k],b[k],b[(k+1)%6],a[(k+1)%6]],white if k in (1,3) else hull)
        for q in (roofrows[0],roofrows[-1]):works.polygon([world(*t) for t in q],hull)
        for (u0,w0,z0),(u1,w1,z1) in zip(sections,sections[1:]):
            for sgn in (-1,1):
                rod(works,p(u0,keel+w0*sgn,2.99+z0),p(u1,keel+w1*sgn,2.99+z1),.074,dark)
        # The wheelhouse is forward of an open work deck. Short vertical
        # mullions and wiper glazing remain legible at river level.
        plank(works,.18,keel,3.43,3.37,1.85,.46,hull)
        plank(works,.16,keel,4.14,3.16,1.74,1.01,boatglass)
        plank(works,.15,keel,4.72,3.54,2.01,.16,white)
        for sg in (-1,1):
            for q in (-1.37,-.49,.59,1.65):
                rod(works,p(q,keel+.884*sg,3.65),p(q-.11,keel+.853*sg,4.66),.046,white)
            for q in (-4.03,-3.13,-2.23,2.13,3.12):
                rod(works,p(q,keel+1.05*sg,3.23),p(q,keel+1.05*sg,3.82),.030,steel)
            for lo0,hi0 in ((-4.03,-2.23),(2.13,3.12)):
                rod(works,p(lo0,keel+1.05*sg,3.82),p(hi0,keel+1.05*sg,3.82),.036,steel)
        rod(works,p(.80,keel,4.81),p(.80,keel,5.64),.041,steel)
        rod(works,p(.80,keel,5.64),p(.80,keel,5.77),.081,yellow)
        for sg in (-1,1):rod(works,p(3.3*sg,keel+.94,3.33),p(length*.45*sg,-4.80,3.94),.028,wood)
    landing(231,1,19.9);landing(372,-1,13.6)

    # A concrete lift cap is retained structurally on the original two bearing
    # axes. Extract the actual caisson groups before replacing the V1 blocks.
    arch=next(o for o in bpy.data.objects if o.name.startswith('Liangtan / Nielsen tied arch'))
    me=arch.data
    cement=index_of(me,lambda n:n=='Express / Precast mineral concrete')
    ps=[q for q in me.polygons if q.material_index in cement]
    if len(ps)!=48:raise ValueError('Unexpected Liangtan bridge pier topology')
    parts=[]
    for j in range(0,len(ps),6):
        ids=sorted({i for q in ps[j:j+6] for i in q.vertices});vs=[me.vertices[i].co for i in ids]
        loc=np.array([local(v) for v in vs])
        parts.append((ids,loc.mean(axis=0),float(loc[:,2].max())))
    # Each end is cap, low pillar, high pillar, submerged common caisson.
    for j in (0,4):
        _,cap,_=parts[j];_,a,_=parts[j+1];_,b,_=parts[j+2]
        w2=np.asarray(b[:2]-a[:2]);w2/=np.linalg.norm(w2);u2=np.array([w2[1],-w2[0]])
        def pierp(u,w,h):return (float(cap[0]+u*u2[0]+w*w2[0]),float(cap[1]+u*u2[1]+w*w2[1]),h)
        def octa(u,w,h,l,d,ch):
            return [pierp(u+x,w+y,h) for x,y in ((-l/2+ch,-d/2),(l/2-ch,-d/2),(l/2,-d/2+ch),(l/2,d/2-ch),
                              (l/2-ch,d/2),(-l/2+ch,d/2),(-l/2,d/2-ch),(-l/2,-d/2+ch))]
        def steelbox(u,w,h,l,d,depth,mat):
            ring_mesh(piers,[octa(u,w,t,l,d,min(l,d)*.08) for t in (h-depth/2,h+depth/2)],mat)
        for w in (-6.60,6.60):
            ring_mesh(piers,[octa(0,w,1.0,6.6,3.88,1.2),octa(0,w,3.35,5.7,3.71,1.0),octa(0,w,4.05,4.71,2.81,.73)],darkcast)
            ring_mesh(piers,[octa(0,w,3.9,4.53,2.70,.65),octa(0,w,12.92,3.88,2.45,.65),
                    octa(0,w,14.75,4.10,3.75,.79),octa(0,w,16.32,4.22,5.90,.84)],concrete)
            for hh in (5.46,8.52,11.63):
                shape=4.53-(hh-3.90)*.071
                ring_mesh(piers,[octa(0,w,k,shape+.031,2.70-(hh-3.9)*.028+.027,.65) for k in (hh-.022,hh+.022)],darkcast)
            for side in (-1,1):
                xx=1.59*side
                rod(piers,pierp(xx,w+1.34,4.28),pierp(xx*.88,w+1.24,12.83),.045,darkcast)
            steelbox(0,w,18.36,2.54,2.85,.15,steel)
            for a1 in (-.95,.95):
                for a2 in (-1.13,1.13):
                    rod(piers,pierp(a1,w+a2,18.4),pierp(a1,w+a2,18.53),.10,steel)
        ring_mesh(piers,[octa(0,0,14.78,3.35,14.26,.54),octa(0,0,16.03,4.18,18.85,.60),
                       octa(0,0,17.88,4.35,20.07,.53),octa(0,0,18.36,4.52,20.05,.50)],concrete)
        for w in (-7.6,-3.1,3.1,7.6):
            rod(piers,pierp(-2.17,w,16.48),pierp(-2.22,w,17.84),.028,darkcast)
        # Galvanised service downpipe, floor grate, caged access ladder and
        # narrow inspection ledge on the river face of the nearer column.
        for w in (5.98,7.01):
            rod(piers,pierp(-2.15,w,4.28),pierp(-2.25,w,17.92),.060,steel)
        for k in range(44):
            z=4.39+k*.30
            rod(piers,pierp(-2.22,5.98,z),pierp(-2.22,7.01,z),.031,steel)
        for z in (6.36,8.12,9.88,11.64,13.40,15.16,16.92):
            for k in range(10):
                def hoop(t):
                    return pierp(-2.21-.60*math.sin(t),6.49+.56*math.cos(t),z)
                rod(piers,hoop(math.pi*k/10),hoop(math.pi*(k+1)/10),.029,dark)
        for t in (.48,1.57,2.66):
            rod(piers,pierp(-2.21-.60*math.sin(t),6.49+.56*math.cos(t),6.36),pierp(-2.21-.60*math.sin(t),6.49+.56*math.cos(t),16.92),.028,dark)
        steelbox(-2.68,4.14,15.31,1.41,11.22,.23,dark)
        for w in (-1.40,.05,1.55,3.05,4.55,8.04,9.68):
            rod(piers,pierp(-3.30,w,15.38),pierp(-3.30,w,16.45),.037,yellow)
            if w in (-1.40,1.55,4.55,9.68):
                rod(piers,pierp(-3.24,w,15.22),pierp(-1.78,w,14.02),.088,dark)
        for a1,a2 in ((-1.4,4.55),(7.24,9.68)):
            for h in (15.90,16.47):
                rod(piers,pierp(-3.30,a1,h),pierp(-3.30,a2,h),.043,yellow)
        rod(piers,pierp(1.03,-8.11,3.33),pierp(1.03,-8.11,18.67),.121,dark)
        for h in (4.11,6.76,9.41,12.06,14.71,17.36):
            rod(piers,pierp(1.03,-8.11,h-.068),pierp(1.03,-8.11,h+.068),.148,steel)
    remove_verts(me,{i for ids,_,high in parts if high>3 for i in ids})
    piers.finish('Liangtan / split pier caps, board-formed shafts, caged ladders and access ledges',mats,civil)
    works.finish('Liangtan / maintenance landings, flood gauges and shielded lanterns',mats,civil)
    def instance(n,data,x,y,h,sc,yaw,col=grove):
        ob=bpy.data.objects.new(n,data);col.objects.link(ob);ob.location=world(x,y,h)
        angle=(14+y*.001)/4+math.pi/2
        ob.rotation_euler=(Matrix.Rotation(angle,3,'X')@Matrix.Rotation(yaw,3,'Z')).to_euler()
        ob.scale=tuple(t*.001 for t in sc);return ob
    occupied=defaultdict(list)
    def vacant(x,y,r):
        cell=14
        for a in range(math.floor((x-r)/cell),math.floor((x+r)/cell)+1):
            for b in range(math.floor((y-r)/cell),math.floor((y+r)/cell)+1):
                if any((x-xx)**2+(y-yy)**2<r*r for xx,yy in occupied[a,b]):return False
        occupied[math.floor(x/cell),math.floor(y/cell)].append((x,y));return True
    trees=0
    locs=old_locs+surveyed
    for side in (-1,1):
        for i in range(9):
            x=31+i*54+rng.uniform(-9,9);span=rng.randint(2,5)
            if side==1 and 167<x<207:continue
            for j in range(span):
                xx=x+rng.uniform(-11,11);dd=rng.uniform(6,34)
                locs.append((xx,coast(xx,side)+side*dd,rng.uniform(4.6,11.3)))
    rng.shuffle(locs)
    for x,y,h in locs:
        side=-1 if abs(y-bank(x,-1))<abs(y-bank(x,1)) else 1
        d=(y-coast(x,side))*side
        if d<3.4 or abs(d-curvature(x,side))<4 or 216<x<248 and side>0 and d<18:continue
        if 151<x<444:
            rail=(30.72+(x-175.02)*(34.18/216.33))
            if abs(y-rail)<13:continue
        if not vacant(x,y,6.0 if h<8 else 8.4):continue
        droop=(d<13 or rng.random()<.29)
        data=willows[trees%2] if droop else wild.data
        height0=min(16.1,h*rng.uniform(.77,1.01))
        fac=height0/(6.28 if droop else 4.56)
        instance('Liangtan / riverside willow' if droop else 'Liangtan / open-grown shade tree',
                 data,x,y,zsite(x,y),tuple(fac*t for t in (rng.uniform(.86,1.12),rng.uniform(.80,1.09),1)),rng.random()*math.tau)
        trees+=1
    shrubs=0
    for side in (-1,1):
        # Open lawns alternate with thickets. The smaller plants get their own
        # silhouettes and visible undersides against the water in tracking shots.
        for gx in range(23,510,28):
            center=gx+rng.uniform(-9,9);dist=rng.choice((7.6,10.4,25.4,32.4))
            for k in range(rng.randint(3,8)):
                x=center+rng.uniform(-5.8,5.8);d=dist+rng.uniform(-2.3,2.3)
                if abs(d-curvature(x,side))<2.8 or (216<x<248 and side>0 and d<16) or (365<x<382 and side<0 and d<18):continue
                y=coast(x,side)+side*d
                if not vacant(x,y,2.3):continue
                f=rng.uniform(.29,.78)
                instance('Liangtan / coppice layer',wild.data,x,y,zsite(x,y),
                         (f*1.21,f*rng.uniform(1.05,1.46),f*.89),rng.random()*math.tau)
                shrubs+=1
    # A flooded swale has true leaf and seedhead silhouettes even when the
    # sunlight grazes the surface. Each clump is its own reusable local mesh.
    reeds=[]
    for variant in range(4):
        bb=Batch()
        for j in range(23):
            phi=rng.uniform(0,math.tau);size=rng.uniform(.08,.58)
            x,y=math.cos(phi)*size,math.sin(phi)*size;h=rng.uniform(.55,1.28)
            f=Vector((math.cos(phi),math.sin(phi),0));sd=Vector((-f.y,f.x,0))
            base=Vector((x,y,0));tip=base+f*(h*.18)+Vector((0,0,h))
            bb.rod(base,tip,.009,.0038,reed_m[j%3],5)
            for k in (0,1,2):
                shift=phi+k*2.399+rng.uniform(-.2,.2)
                direction=Vector((math.cos(shift),math.sin(shift),0));lateral=Vector((-direction.y,direction.x,0))
                L=rng.uniform(.32,.65);maxh=rng.uniform(.34,.72);rows0=[]
                for a in range(6):
                    t=a/5;mid=base+direction*(L*t)+Vector((0,0,h*.18*k+maxh*math.sin(t*1.78)-.13*t*t))
                    w=.025*math.sin(t*math.pi)**.92
                    rows0.append((mid-lateral*w,mid+Vector((0,0,.006*math.sin(t*math.pi))),mid+lateral*w))
                for a,b in zip(rows0,rows0[1:]):
                    for i in (0,1):bb.polygon([a[i],a[i+1],b[i+1],b[i]],reed_m[(j+k)%3])
            if j%2==0:
                bb.rod(tip,tip+f*.05+Vector((0,0,.22)),.022,.014,reed_m[3+j%2],6)
            else:
                for k in range(7):
                    a=phi+k*2.40;out=Vector((math.cos(a),math.sin(a),0))
                    base2=tip+Vector((0,0,k*.016))
                    end=base2+out*(.069*(1-k/12))+Vector((0,0,.12-k*.009))
                    bb.rod(base2,end,.009,.0038,reed_m[4],4)
        # Unlinked library mesh in metres, placed with the same transform as
        # all photographic plants. No material or texture copies are made.
        temp=bb.finish('Marsh sedge / seedhead section %d'%variant,mats)
        reeds.append(temp.data);bpy.data.objects.remove(temp,do_unlink=True)
    nreed=0;npats=0
    for side in (-1,1):
        for i in range(720):
            x=rng.uniform(4,520);d=rng.uniform(.2,9.3)
            density=.40+.30*math.sin(x*.070+side)+.17*math.cos(x*.147+2*side)
            if rng.random()>density or (214<x<244 and side==1) or (360<x<390 and side==-1):continue
            if d<4.10:
                for k in range(rng.randint(2,4)):
                    xx=x+rng.uniform(-1.7,1.7);dd=max(.01,d+rng.uniform(-.83,.83));a,b,h=slope_point(xx,side,dd)
                    sc=rng.uniform(.65,1.55)
                    instance('Liangtan / emergent sedge and seedheads',rng.choice(reeds),a,b,h-.025,(sc,sc,sc),rng.random()*math.tau)
                    nreed+=1
            else:
                x,y,h=slope_point(x,side,d);sc=rng.uniform(1.0,1.88)
                ob=instance('Liangtan / mixed flood meadow',None,x,y,h+.013,(sc,sc,sc),rng.random()*math.tau)
                ob.instance_type='COLLECTION';ob.instance_collection=rng.choice(patches)
                npats+=1
    for side in (-1,1):
        for x in (187,359):
            edge=coast(x,side)
            pos=world(x-23,edge-side*18,49);aim=world(x,edge+side*20,8)
            data=bpy.data.lights.new('Liangtan / water-reflected skylight','AREA')
            data.shape='DISK';data.size=.084;data.energy=.020 if side<0 else .027
            data.color=(.81,.88,1.0) if side<0 else (1.0,.88,.71)
            obj=bpy.data.objects.new(data.name,data);grove.objects.link(obj);obj.location=pos
            obj.rotation_euler=(Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
            obj.visible_volume_scatter=False;obj.light_linking.receiver_collection=grove
    # The garden already defines the shared 1-120 exterior / 121-576 interior
    # action. Apply it to the new mesh objects and meadow collection empties.
    ad=wild.animation_data
    for o in root.all_objects:
        aa=o.animation_data_create();aa.action=ad.action;aa.action_slot=ad.action_slot
        o['visibility_channels']='hide_render'
    root['Replaced V1 five-ring crown count']=sum(removed_v1)
    root['Replaced municipal tree locations']=len(surveyed)
    root['Linked riparian trees']=trees;root['Linked coppice specimens']=shrubs;root['Flood meadow patches']=npats
    root['Retired oversized local lamp sprites']=len(drop)//4
    root['Linked sedge clumps']=nreed;root['Survey length (m)']=523
    root['Botanical sources']='Existing packed botanical library from quay_gardens, media/quay_gardens/SOURCES.md.'
    bpy.context.scene.frame_set(frame)
    print('LIANGTAN BANK',sum(removed_v1),'original crowns,',len(surveyed),'survey trees removed;',trees,'linked trees,',shrubs,'coppice,',npats,'grass patches,',nreed,'sedge clumps;',len(drop)//4,'local lamp sprites retired; two surveyed sets of bridge supports.',flush=True)
    return root
