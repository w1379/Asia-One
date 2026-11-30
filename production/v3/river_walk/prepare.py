"""Prepare distance meshes, sampled ground clearances and photographic range maps."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT/'cache/v3/river_walk'
A = CACHE/'assets'


def pack_photos():
    import Imath
    import OpenEXR
    for source in sorted(CACHE.glob('*.exr')):
        dest = A/(source.stem+'-range.png')
        if dest.exists() and dest.stat().st_mtime > source.stat().st_mtime:
            continue
        if not (A/(source.stem+'.jpg')).exists():
            continue
        f = OpenEXR.InputFile(str(source))
        box = f.header()['dataWindow']
        w,h = box.max.x+1,box.max.y+1
        values = np.frombuffer(f.channel('ViewLayer.Depth.Z', Imath.PixelType(Imath.PixelType.FLOAT)), '<f4')
        # Cycles' transparent film samples can have infinite range. Take the median
        # of the valid samples in each 2x2 footprint, then fill isolated dropouts.
        values = values.reshape(h//2,2,w//2,2).transpose(0,2,1,3).reshape(h//2,w//2,4)
        sorted_z = np.sort(values,axis=2)
        count = (sorted_z<130).sum(axis=2)
        depth = np.take_along_axis(sorted_z, np.maximum(0,(count-1)//2)[:,:,None],axis=2)[:,:,0]
        valid = count>0
        nearest = ndimage.distance_transform_edt(~valid, return_distances=False,return_indices=True)
        depth = np.minimum(65000,depth[tuple(nearest)]*1000)
        code = np.rint(np.log2(1+depth)*4095).astype('u2')
        # RG decoding is linear across adjacent values, including byte boundaries.
        rgb = np.zeros((*code.shape,3),'u1')
        rgb[:,:,0],rgb[:,:,1] = code>>8,code&255
        Image.fromarray(rgb).save(dest,compress_level=3)
        print('RANGE', source.stem, flush=True)


def open_cell(blob, cell):
    off,n,ni = (cell[k] for k in ('offset','vertices','indices'))
    v = np.frombuffer(blob,'<u2',n*4,off).reshape(-1,4)
    t = np.frombuffer(blob,'<u4',ni,off+8*n).reshape(-1,3)
    p = np.float32(cell['min'])+v[:,:3]*(np.float32(cell['span'])/65535)
    return v,t,p


def distance_meshes(city,blob):
    for level, spacing in [('mid',.22),('far',.85)]:
        result = []
        with (A/(level+'.bin')).open('wb') as out:
            for cell in city['cells']:
                v,t,pos = open_cell(blob,cell)
                key = np.empty((len(v),4),'i4')
                key[:,:3] = np.rint(pos/spacing)
                key[:,3] = v[:,3]
                _, first, remap = np.unique(key.view('V16').ravel(),return_index=True,return_inverse=True)
                rt = remap.ravel()[t]
                keep = (rt[:,0]!=rt[:,1]) & (rt[:,1]!=rt[:,2]) & (rt[:,0]!=rt[:,2])
                rt = rt[keep].astype('<u4')
                compact,indices = np.unique(rt.ravel(),return_inverse=True)
                offset = out.tell()
                out.write(v[first[compact]].tobytes())
                out.write(indices.astype('<u4').tobytes())
                result.append([offset,len(compact),len(indices)])
        (A/(level+'.json')).write_text(json.dumps(result,separators=(',',':')))
        print('LOD',level,sum(r[2]//3 for r in result),flush=True)


def ground(city,blob):
    from embreex import rtcore_scene, mesh_construction
    solids = rtcore_scene.EmbreeScene()
    handles = []
    mat = city['materials']
    excluded = np.array([m['kind']=='water' or 'submerged silt' in m['name'].lower() for m in mat])
    xmin,zmin,step = -305,-510,.4
    width,height = 1551,1774
    for cell in city['cells']:
        v,t,p = open_cell(blob,cell)
        low = np.float32(cell['min'])
        high = low + cell['span']
        if high[0]<xmin-3 or low[0]>xmin+width*step+3 or high[2]<zmin-3 or low[2]>zmin+height*step+3:
            continue
        floor_guess = p[:,2]**2/7990
        # Only the lower floors participate in pedestrian collision.
        keep = np.any(np.abs(p[:,1]-floor_guess)[t]<8,axis=1) & ~excluded[v[t[:,0],3]]
        if keep.any():
            handles.append(mesh_construction.TriangleMesh(solids,p,t[keep].astype('i4')))
    def distance(points,direction,limit):
        ray = np.broadcast_to(np.float32(direction),points.shape).copy()
        hit = solids.run(points.copy(),ray,dists=np.full(len(points),limit,'f'),query='DISTANCE')
        return np.asarray(hit)
    # A second layer preserves the timber walk below the bridge.
    layers = []
    for under in (False,True):
        field = np.full((height,width),-32768,'<i2')
        for row in range(0,height,25):
            rr,cc = np.mgrid[row:min(row+25,height),0:width]
            x,z = (xmin+step*cc).ravel(),(zmin+step*rr).ravel()
            y = -z
            near = 60+12*(np.sin((6.170+x/1000-4.6)*4.2)-np.sin((6.170-4.6)*4.2))
            far = near+23+np.clip((6.57-6.170-x/1000)/.58,0,1)*(340+75*np.sin((6.170+x/1000-4.3)*2.8))
            # Scope follows the surveyed parcels and includes both river landings.
            on_bridge = (abs(x-40)<10.4)&(y>11)&(y<far+38)
            shore = ((x>-193)&(x<170)&(y>-196)&(y<near+9)) | ((y>far-2)&(y<far+118))
            allowed = shore|on_bridge
            if under:
                allowed = (abs(x-40)<16)&(y>near-4)&(y<near+11)
            idx = np.flatnonzero(allowed)
            if not len(idx):
                continue
            # East/west curvature is zero. z^2/2R is the tangent-plane rise.
            upper = np.where(y>far-3, .85, 1.0)
            upper = np.where(on_bridge,4.23,upper)
            if under:
                upper[:] = -.75
            top = z*z/7990+upper
            o = np.column_stack((x[idx],top[idx],z[idx])).astype('f')
            down = distance(o,(0,-1,0),7)
            good = (down>0)&(down<6.8)
            floor = o[:,1]-down
            # Submerged shores and the retaining wall cannot serve as a footpath.
            water_zone = (y[idx]>near[idx]+9)&(y[idx]<far[idx]-2)&~on_bridge[idx]
            good &= ~water_zone
            # Side impacts at knee and chest height guard walls, rails, trees and stalls.
            for lift in (.40,1.16):
                o[:,1] = floor+lift
                for d in ((1,0,0),(-1,0,0),(0,0,1),(0,0,-1)):
                    hit = distance(o,d,.29)
                    good &= (hit>=.2899)|(hit<0)
            o[:,1] = floor+.10
            head = distance(o,(0,1,0),1.64)
            good &= (head>=1.639)|(head<0)
            field[rr.ravel()[idx[good]],cc.ravel()[idx[good]]] = np.rint(floor[good]*100).astype('i2')
        layers.append(field)
    np.stack(layers).tofile(A/'ground.bin')
    (A/'ground.json').write_text(json.dumps(dict(x=xmin,z=zmin,step=step,w=width,h=height)))
    print('GROUND',[(f!=-32768).sum() for f in layers],flush=True)


def crossing():
    """Find a continuous ground route for the browser's traversal regression."""
    from collections import deque
    m=json.loads((A/'ground.json').read_text())
    eyes=json.loads((A/'probes.json').read_text())
    grid=np.fromfile(A/'ground.bin','<i2').reshape(2,m['h'],m['w'])[0]
    def index(key):
        x,_,z=eyes[key]
        return round((z-m['z'])/m['step']),round((x-m['x'])/m['step'])
    start,end=index('market'),index('north')
    directions=[(-1,0),(0,1),(1,0),(0,-1)]
    # The gradient restrictions match step() in the controller. Precompute
    # them so the queue only needs to inspect four booleans per road cell.
    valid=grid!=-32768
    edges=[]
    for dz,dx in directions:
        adj=np.roll(grid,(-dz,-dx),axis=(0,1))
        edges.append(valid&(adj!=-32768)&(abs(grid.astype('i4')-adj)<34))
    previous=np.full(grid.shape,-1,'i1')
    previous[start]=4
    queue=deque([start])
    while queue:
        z,x=queue.popleft()
        if (z,x)==end:
            break
        for i,(dz,dx) in enumerate(directions):
            nz,nx=z+dz,x+dx
            if 0<=nz<m['h'] and 0<=nx<m['w'] and previous[nz,nx]<0 and edges[i][z,x]:
                previous[nz,nx]=i
                queue.append((nz,nx))
    if previous[end]<0:
        raise ValueError('Market and north quay disconnected')
    points=[]
    z,x=end
    while (z,x)!=start:
        points.append([round(m['x']+x*m['step'],2),round(m['z']+z*m['step'],2)])
        dz,dx=directions[previous[z,x]]
        z,x=z-dz,x-dx
    points.append([round(m['x']+x*m['step'],2),round(m['z']+z*m['step'],2)])
    (CACHE/'route.json').write_text(json.dumps(points[::-1],separators=(',',':')))
    print('MARKET TO NORTH',round((len(points)-1)*m['step'],1),'m',flush=True)

if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stages', nargs='+',choices=['depth','lod','ground','route'])
    stages = parser.parse_args().stages
    if 'depth' in stages:
        pack_photos()
    if 'lod' in stages or 'ground' in stages:
        city = json.loads((A/'city.json').read_text(encoding='utf-8'))
        blob = np.memmap(A/'city.bin',dtype='u1',mode='r')
        if 'lod' in stages:
            distance_meshes(city,blob)
        if 'ground' in stages:
            ground(city,blob)
    if 'route' in stages:
        crossing()
