"""Certify the material and first-hit distance of each radiance sample on the actual mesh."""
import json
import re
import numpy as np
from embreex import mesh_construction, rtcore_scene
from PIL import Image
from scipy import ndimage

from prepare import A, open_cell


def build():
    city=json.loads((A/'city.json').read_text(encoding='utf-8'))
    codes=np.zeros(len(city['materials']),'u1')
    pattern=re.compile(r'RW architecture|quay interior|bund|merchant|frontage|quay room|market / (plaster|stone|cinder)',re.I)
    next_code=1
    for i,material in enumerate(city['materials']):
        if material['kind'] not in ('glass','water') and pattern.search(material['name']):
            if next_code>255:
                raise ValueError('Material certificate palette exhausted')
            material['photoCode']=next_code
            codes[i]=next_code
            next_code+=1
    buf=np.memmap(A/'city.bin','u1','r')
    scene=rtcore_scene.EmbreeScene()
    handles,materials,offsets=[],[],[]
    total=0
    for cell in city['cells']:
        v,t,p=open_cell(buf,cell)
        if not len(t):
            continue
        handles.append(mesh_construction.TriangleMesh(scene,p,t.astype('i4')))
        offsets.append(total)
        materials.append(v[t[:,0],3])
        total+=len(t)
    offsets=np.int32(offsets)
    ids=np.concatenate(materials)
    for name,eye in json.loads((A/'probes.json').read_text()).items():
        if name=='horizon':
            continue
        path=A/(name+'-range.png')
        rgb=np.array(Image.open(path).convert('RGB'))
        h,w=rgb.shape[:2]
        long=((np.arange(w)+.5)/w-.5)*2*np.pi
        reference=np.exp2((rgb[:,:,0].astype('f')*256+rgb[:,:,1])/4095)-1
        visible=np.zeros((h,w),'u1')
        for row in range(0,h,32):
            lat=(.5-(np.arange(row,min(h,row+32))+.5)/h)[:,None]*np.pi
            d=np.stack(np.broadcast_arrays(np.cos(lat)*np.sin(long),np.sin(lat),-np.cos(lat)*np.cos(long)),axis=-1)
            d=d.reshape(-1,3).astype('f')
            rec=scene.run(np.broadcast_to(np.float32(eye),d.shape).copy(),d,output=1)
            dist=rec['tfar']
            ref=reference[row:row+32].ravel()
            valid=(rec['geomID']>=0)&(abs(dist-ref)<np.clip(ref*.0025,.075,.65))
            # Never project the sky, a silhouette or an edge seen at a grazing angle.
            norm=rec['Ng']
            facing=abs(np.einsum('ij,ij->i',norm,d))/np.maximum(1e-9,np.linalg.norm(norm,axis=1))
            valid &= facing>.23
            mid=ids[offsets[rec['geomID'][valid]]+rec['primID'][valid]]
            visible[row:row+32].reshape(-1)[valid]=codes[mid]
        stable=(ndimage.maximum_filter(visible,3)==ndimage.minimum_filter(visible,3))
        rgb[:,:,2]=np.where(stable,visible,0)
        Image.fromarray(rgb).save(path,compress_level=3)
        print(name,round(np.count_nonzero(rgb[:,:,2])/visible.size,3),flush=True)
    (A/'city.json').write_text(json.dumps(city,ensure_ascii=False,separators=(',',':')),encoding='utf-8')

if __name__=='__main__':
    build()
