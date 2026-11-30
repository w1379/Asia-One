"""Removable mechanical fittings for the Sun 01 maintenance walk. Units are metres."""
from math import cos, sin, pi, radians

import bpy

import solar_works as sw

NAME='Daylight 01 / equipment at the inspection quay'
X,Y,Z=sw.X,sw.Y,sw.Z


def basis(degrees):
    phi=radians(degrees-5)
    return -Y*cos(phi)+Z*sin(phi), Y*sin(phi)+Z*cos(phi)


def apply(scene):
    if NAME in bpy.data.objects:
        return bpy.data.objects[NAME]
    first = min((s for s in scene.objects if s.type=='MESH' and 'photosphere' in s.name),key=lambda o:o.location.x)
    col=bpy.data.collections['Daylight 01 / maintenance arc']
    def metal(key):return bpy.data.materials['Solar works / '+key]
    frame=metal('Darkened truss web')
    recess=metal('Sheltered docking recess')
    alloy=metal('Satin nickel access ways')
    pale=metal('Pale refractory cladding')
    rust=metal('Rescue orange hull stripe')
    bronze=metal('Thermal blanket / dull bronze')
    mesh=sw.Mesh()
    def plate(p,u,v,n,w,h,d,m):
        mesh.box(p,u*(.5*w),v*(.5*h),n*(.5*d),m)
    def deckpoint(deg,r,xx):
        radial,_=basis(deg)
        return radial*r+X*xx
    # Only the five solid white access decks receive non-slip drain gratings.
    # The existing open truss bays remain visually distinct.
    for j in (2,3,8,9,12):
        start=-85+j*110/15
        stop=start+110/15
        mid=(stop+start)/2
        n,t=basis(mid)
        ext=11.5*(.34+.66*sin(pi*(j+.5)/15)**.68)
        c=n*(138+ext*.52)+X*15.055
        plate(c,t,n,X,12.4,ext*.51,.12,frame)
        for k in range(18):
            # Raised galvanized treads with open dark interstices.
            plate(c+t*(-5.94+.699*k)-X*.071,t,n,X,.22,ext*.47,.052,alloy)
        for off in (-2.87,2.87):
            plate(c+t*off-X*.105,t,n,X,.15,ext*.49,.038,bronze)
        # Outboard edge, with barrier returns at both ends and a clear inboard aisle.
        r=138+ext-.45
        knots=[]
        for k in range(8):
            deg=start+.68+(stop-start-1.36)*k/7
            foot=deckpoint(deg,r,11.10)
            mesh.strut(foot,foot-X*1.18,.068,alloy,n=8)
            plate(foot+.04*X,t,n,X,.27,.26,.13,frame)
            knots.append(foot)
        for a,b in zip(knots,knots[1:]):
            for height,diam,mat in ((1.16,.077,pale),(.58,.045,alloy),(.18,.075,rust)):
                mesh.strut(a-X*height,b-X*height,diam,mat,n=8)

    def hatch(c,u,v,front,tagmat):
        # Dogged pressure hatch. Overall metal frame is 1.18 x 2.12 m.
        plate(c,u,v,front,1.20,2.16,.09,recess)
        plate(c+front*.064,u,v,front,1.03,1.98,.059,alloy)
        plate(c+v*.50+front*.103,u,v,front,.55,.26,.035,frame)
        for d in (-1,1):
            for h in (-.76,.74):
                plate(c+u*(.47*d)+v*h+front*.108,u,v,front,.22,.10,.07,bronze)
        mesh.strut(c+u*.26-v*.14+front*.16,c+u*.26+v*.23+front*.16,.046,tagmat,n=8)
        for h in (-.14,.23):
            mesh.strut(c+u*.26+v*h+front*.09,c+u*.26+v*h+front*.18,.043,tagmat,n=8)

    def louvres(c,u,v,front,w,h,count):
        plate(c,u,v,front,w,h,.13,recess)
        for i in range(count):
            y=(i+.5)*h/count-h*.5
            # The outer lip catches a reflection while the aperture remains dark.
            plate(c+v*y+front*.112,u,v,front,w-.21,.18,.12,alloy)
            plate(c+v*(y-.075)+front*.162,u,v,front,w-.30,.049,.065,pale)
        for d in (-1,1):
            plate(c+u*(d*w*.5)+front*.075,u,v,front,.12,h+.13,.11,frame)

    def stencil01(c,u,v,front):
        # 1.39 m cap height, two characters stamped on a shared part-number panel.
        plate(c,u,v,front,2.47,1.84,.044,frame)
        f=c+front*.035
        for dx in (-.83,-.15):
            for y in (-.43,.44):
                plate(f+u*dx+v*y,u,v,front,.134,.48,.024,pale)
        for y in (-.665,.665):plate(f-u*.49+v*y,u,v,front,.71,.125,.024,pale)
        plate(f+u*.56,u,v,front,.15,1.4,.024,pale)
        plate(f+u*.474+v*.57,u,v,front,.25,.13,.024,pale)
        plate(f+u*.56-v*.65,u,v,front,.53,.12,.024,pale)

    n,t=basis(-39)
    quay=n*154.8+X*13.4
    for sign in (-1,1):
        c=quay+t*(sign*10.25)+n*3.85-X*2.
        # Window panels occupy the middle 4.9 m of these faces.
        hatch(c-X*8.78+t*4.35+n*3.95,t,n,-X,rust)
        stencil01(c-X*8.75-t*4.3+n*3.9,n,t,-X)
        # Two externally serviceable return pipes, held off the front panel
        # by bright clamps. Offsets clear the dark glazing and recessed bolts.
        for d in (-.26,.26):
            pts=[c-X*8.97+t*(-6.6)+n*(-4.8+d),c-X*9.02+t*(-5.9)+n*(-4.28+d),
                 c-X*9.02+t*(5.26)+n*(-4.28+d),c-X*8.97+t*6.08+n*(-4.88+d)]
            for a,b in zip(pts,pts[1:]):mesh.strut(a,b,.093,alloy,n=8)
            for a in (pts[0],pts[-1]):mesh.strut(a+X*.26,a-X*.11,.18,frame,n=6)
            for u in (-3.7,0,3.7):
                k=c-X*9.02+t*u+n*(-4.28+d)
                mesh.strut(k-t*.11,k+t*.11,.143,bronze,n=10)
        for dt in (-4.7,3):
            louvres(c+n*6.42+t*dt-X*4.5,t,X,n,4.15,4.65,8)
        # Grab irons bound the outboard cable chase. Two longitudinal orange
        # rub strips avoid the existing four protected portholes.
        for side in (-1,1):
            plate(c+t*4.3*side-n*3.35-X*8.77,t,n,X,5.9,.30,.09,rust)
        for k in range(6):
            foot=c-X*8.81+t*(6.35+k*.105)+n*(2.58+k*.46)
            mesh.strut(foot-t*.29-X*.17,foot+t*.29-X*.17,.047,alloy)
            for h in (-1,1):
                mesh.strut(foot+t*(h*.29),foot+t*(h*.29)-X*.19,.044,frame)
    # A separate berth at the far upper edge of frame. Work around the
    # existing horizontal instrument window and leave its beacon free.
    n,t=basis(9)
    cabin=n*168+t*5.5+X*14.6
    hatch(cabin-X*6.79-t*4.5-n*3.76,t,n,-X,rust)
    louvres(cabin-X*6.80+t*3.4-n*3.9,t,n,-X,8.0,2.1,5)
    stencil01(cabin-X*6.80+t*7.6+n*3.5,n,t,-X)
    result=mesh.complete(NAME,col,first)
    result['Original layer']='Sun 01 near-side inspection hardware / in metres'
    result.hide_render=False
    scene.frame_set(scene.frame_current)
    return result
