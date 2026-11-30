"""Bake visibility of the cylinder sky and the original fixtures into a local light volume."""
import json

from embreex import mesh_construction, rtcore_scene
import numpy as np
from scipy.spatial import cKDTree
from scipy import ndimage

from prepare import A, CACHE, open_cell


def bake():
    scene=rtcore_scene.EmbreeScene()
    city=json.loads((A/'city.json').read_text(encoding='utf-8'))
    mid=json.loads((A/'mid.json').read_text())
    buf=np.memmap(A/'mid.bin','u1','r')
    opaque=np.array([m['kind'] not in ('water','glass') for m in city['materials']])
    handles=[]
    for cell,info in zip(city['cells'],mid):
        low=np.array(cell['min'])
        high=low+cell['span']
        if high[0]<-450 or low[0]>450 or high[2]<-570 or low[2]>300:
            continue
        c=dict(cell,offset=info[0],vertices=info[1],indices=info[2])
        v,t,p=open_cell(buf,c)
        t=t[opaque[v[t[:,0],3]]]
        if len(t):
            handles.append(mesh_construction.TriangleMesh(scene,p,t.astype('i4')))
    lights=json.loads((CACHE/'lights.json').read_text())
    positions=np.float32([l['p'] for l in lights])
    axes=np.float32([l['d'] for l in lights])
    intensity=np.float32([l['power'] for l in lights])
    tint=np.float32([l['color'] for l in lights])
    omni=np.array([l['omni'] for l in lights])
    lookup=cKDTree(positions)
    nx,nz,ny=311,349,106
    x0,z0,h0=-310.,-498.,-4.
    dx,dh=2.,2.
    output=np.empty((ny,nz,nx,4),'u1')
    zz,xx=np.mgrid[0:nz,0:nx]
    x,z=x0+dx*xx.ravel(),z0+dx*zz.ravel()
    def visibility(o,d,limit):
        ray=np.broadcast_to(np.float32(d),o.shape).copy()
        limit=np.broadcast_to(np.float32(limit),len(o)).copy()
        return scene.run(o,ray,dists=limit,query='DISTANCE')
    directions=[(.25,.96,.12),(-.75,.59,.30),(.62,.67,.41),(.45,.52,-.72),
                (-.21,.70,-.68),(-.84,.34,-.42),(.07,.34,.94)]
    key=np.array([[-.63,.65,-.43],[-.35,.86,-.37],[-.76,.62,-.18]],'f')
    key/=np.linalg.norm(key,axis=1)[:,None]
    def illuminate(o):
        ambient=np.zeros(len(o),'f')
        for direction in directions:
            ray=np.float32(direction);ray/=np.linalg.norm(ray)
            dist=visibility(o,ray,48)
            ambient+=1.-np.exp(-np.maximum(0,dist)/10)
        ambient/=len(directions)
        direct=sum(np.clip(visibility(o,ray,140)/75,0,1) for ray in key)/len(key)
        distances,idx=lookup.query(o,k=4)
        lamps=np.zeros((len(o),2),'f')
        for j in range(4):
            n=idx[:,j]
            d=distances[:,j].astype('f')
            dr=(positions[n]-o)/np.maximum(d,.01)[:,None]
            incidence=np.maximum(0,np.sum(-dr*axes[n],axis=1))
            amount=intensity[n]*np.where(omni[n],1,incidence)/(8*np.pi*(d*d+.8))
            significant=(amount>.004)&(d<33)
            if not significant.any():
                continue
            ds=d[significant]
            obstacle=visibility(o[significant],dr[significant],ds)
            power=amount[significant]*np.where(obstacle>ds-.50,1.,.045)
            lamps[significant,0]+=power*tint[n[significant],0]
            lamps[significant,1]+=power*tint[n[significant],2]
        rgba=np.column_stack((ambient,direct,np.sqrt(np.minimum(1,lamps/1.8))))
        return np.rint(np.clip(rgba,0,1)*255).astype('u1')
    for level in range(ny):
        h=h0+dh*level
        mask=np.ones(len(x),bool) if h<40 else (abs(x)<185)&(z>-20)&(z<215)
        layer=np.full((len(x),4),[246,250,0,0],'u1')
        o=np.column_stack((x[mask],z[mask]**2/7990+h,z[mask])).astype('f')
        layer[mask]=illuminate(o)
        output[level]=layer.reshape(nz,nx,4)
    output.tofile(A/'light.partial')
    (A/'light.partial').replace(A/'light.bin')
    (A/'light.json').write_text(json.dumps(dict(size=[nx,nz,ny],origin=[x0,z0,h0],spacing=[dx,dx,dh])))
    meta=json.loads((A/'ground.json').read_text())
    floor=np.fromfile(A/'ground.bin','<i2').reshape(2,meta['h'],meta['w'])[0]
    closest=ndimage.distance_transform_edt(floor==-32768,return_distances=False,return_indices=True)
    heights=floor[tuple(closest)]*.01
    zz,xx=np.mgrid[:meta['h'],:meta['w']]
    xx=meta['x']+xx*meta['step'];zz=meta['z']+zz*meta['step']
    paving=[]
    for start in range(0,meta['h'],48):
        part=slice(start,start+48)
        o=np.column_stack((xx[part].ravel(),heights[part].ravel()+.095,zz[part].ravel())).astype('f')
        paving.append(illuminate(o))
    np.concatenate(paving).tofile(A/'ground-light.bin')
    print('LIGHT VOLUME',output.shape,'emitters',len(lights),flush=True)


if __name__=='__main__':
    bake()
