"""Convert selected open Shinjuku LOD2 surveys into portable, metric building assets.

Offline build dependency: Python, Pillow, NumPy and DracoPy. Blender only
needs the bundled archive and JPEGs. Original source and attribution travel
with the .blend and the project credits.
"""
from pathlib import Path
import json
import io
import math
import struct
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[2]
import numpy as np
from PIL import Image
import DracoPy

BASE=('https://assets.cms.plateau.reearth.io/assets/57/e338bc-4e38-447c-a82e-0f4a7b075ed0/'
      '13100_tokyo23-ku_2022_3dtiles_1_1_op_bldg_13104_shinjuku-ku_lod2/')
DST=ROOT/'media'/'survey'


def nearest_frame(positions):
    # Align a measured footprint by its long rectangular side. Searching actual
    # edge angles avoids overly wide bounding rectangles on off-axis buildings.
    best=None
    for angle in np.linspace(0,math.pi/2,91)[:-1]:
        c,s=math.cos(angle),math.sin(angle)
        XY=positions[:,:2]@np.array(((c,-s),(s,c)))
        lo=XY.min(axis=0);hi=XY.max(axis=0);size=hi-lo
        if best is None or float(np.prod(size))<best[0]:
            best=float(np.prod(size)),angle,(hi+lo)/2,size
    _,angle,ctr,size=best
    c,s=math.cos(angle),math.sin(angle)
    fitted=positions.copy()
    fitted[:,:2]=positions[:,:2]@np.array(((c,-s),(s,c)))-ctr
    if size[1]>size[0]:
        fitted[:,:2]=fitted[:,[1,0]]*np.array((1,-1))
    fitted[:,2]-=fitted[:,2].min()
    return fitted.astype('f')


def tile(idx,entry,maps):
    path=DST/'source'/f'data{idx}.b3dm'
    raw=path.read_bytes()
    _,_,fj,fb,bj,bb=struct.unpack_from('<6I',raw,4)
    meta=json.loads(raw[28+fj+fb:28+fj+fb+bj])
    glb=raw[28+fj+fb+bj+bb:]
    count,=struct.unpack_from('<I',glb,12)
    gltf=json.loads(glb[20:20+count])
    binary=memoryview(glb)[28+count:]
    def data(j):
        view=gltf['bufferViews'][j]
        a=view.get('byteOffset',0)
        return bytes(binary[a:a+view['byteLength']])
    images={}
    ids=defaultdict(list)
    lon,lat=math.radians(entry['lon']),math.radians(entry['lat'])
    east=(-math.sin(lon), math.cos(lon),0)
    north=(-math.sin(lat)*math.cos(lon),-math.sin(lat)*math.sin(lon),math.cos(lat))
    up=(math.cos(lat)*math.cos(lon),math.cos(lat)*math.sin(lon),math.sin(lat))
    enu=np.asarray([east,north,up]).T
    for prim in gltf['meshes'][0]['primitives']:
        if 'TEXCOORD_0' not in prim['attributes']:
            continue
        ext=prim['extensions']['KHR_draco_mesh_compression']
        m=DracoPy.decode(data(ext['bufferView']))
        coords=(m.points[:,[0,2,1]]*np.float32([1,-1,1]))@enu
        uv=m.tex_coord.copy()
        uv[:,1]=1-uv[:,1]
        bid=m.get_attribute_by_unique_id(ext['attributes']['_BATCHID'])['data'].ravel().astype('i')
        tex=gltf['materials'][prim['material']]['pbrMetallicRoughness']['baseColorTexture']['index']
        texinfo=gltf['textures'][tex]
        imid=texinfo.get('extensions',{}).get('EXT_texture_webp',{}).get('source',texinfo.get('source'))
        if imid not in images:
            fn=f'ward_{idx}_{imid}.jpg'
            with Image.open(io.BytesIO(data(gltf['images'][imid]['bufferView']))) as im:
                im.thumbnail((4096,4096),Image.Resampling.LANCZOS)
                im.convert('RGB').save(DST/fn,quality=93,subsampling=0)
            if fn not in maps:maps.append(fn)
            images[imid]=maps.index(fn)
        for b in np.unique(bid):
            faces=m.faces[bid[m.faces[:,0]]==b]
            pick,inv=np.unique(faces.ravel(),return_inverse=True)
            if len(pick)>0:
                ids[int(b)].append((coords[pick],uv[pick],inv.reshape(-1,3),images[imid]))
    results=[]
    for b,blocks in ids.items():
        verts=nearest_frame(np.concatenate([record[0] for record in blocks]))
        dims=np.ptp(verts,axis=0)
        if (dims[0]>142 or dims[1]<5.0 or dims[0]<6 or not 5.2<dims[2]<165 or
                dims[0]/dims[1]>5.6):
            continue
        faces=[]; mats=[];uv=[];head=0
        for pos,t,tri,mi in blocks:
            faces.append(tri+head);mats.extend([mi]*len(tri));uv.append(t)
            head+=len(pos)
        results.append((verts,np.concatenate(uv),np.concatenate(faces),np.array(mats,'i'),
                        str(meta['gml_id'][b])))
    return results


def main():
    DST.mkdir(exist_ok=True,parents=True)
    ids=[182,184,199]
    # Regions are the local East/North/Up tangent frames of the three source tiles.
    locations=[(139.6977880191,35.6925105956),(139.6978844700,35.6897124317),
               (139.6933617208,35.6859419074)]
    models=[];maps=[]
    for idx,(lon,lat) in zip(ids,locations):
        models.extend(tile(idx,dict(lon=lon,lat=lat),maps))
    arrays={};rows=[]
    for i,(v,uv,f,m,gml) in enumerate(models):
        key='b%03d'%i
        arrays[key+'v']=v;arrays[key+'u']=uv.astype('f');arrays[key+'f']=f.astype('i');arrays[key+'m']=m
        rows.append(dict(key=key,gml=gml,size=np.ptp(v,axis=0).tolist()))
    np.savez_compressed(DST/'buildings.npz',**arrays)
    (DST/'catalog.json').write_text(json.dumps(dict(models=rows,maps=maps,source=BASE+'tileset.json',
           credit='3D City Model (Project PLATEAU), Tokyo 23 wards, 2022 / Shinjuku. MLIT, Japan and contributing local public authorities. CC BY 4.0. Reprojected, cropped and relit.'),ensure_ascii=False),encoding='utf8')
    print('Prepared',len(models),'measured buildings and',len(maps),'photographic sheets.',flush=True)


if __name__=='__main__':
    main()
