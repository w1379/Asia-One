"""Separate opaque triangles, clear panes, the reflecting river and authored UV surfaces."""
import json
import numpy as np
from prepare import A, open_cell

def group():
    city=json.loads((A/'city.json').read_text(encoding='utf8'))
    mapped={m['material'] for m in json.loads((A/'mapped.json').read_text())}
    types=np.array([3 if m['name'] in mapped else {'water':1,'glass':2}.get(m['kind'],0)
                    for m in city['materials']],'u1')
    output=[]
    for level in ('city','mid','far'):
        cells=city['cells']
        if level!='city':
            ranges=json.loads((A/(level+'.json')).read_text())
            cells=[dict(c,offset=o,vertices=v,indices=i) for c,(o,v,i) in zip(cells,ranges)]
        blob=(A/(level+'.bin')).read_bytes()
        target=A/(level+'.grouped')
        counts=[]
        with target.open('wb') as f:
            for cell in cells:
                v,t,_=open_cell(blob,cell)
                which=types[v[t[:,0],3]]
                f.write(v.tobytes())
                amounts=[]
                for kind in range(4):
                    tri=t[which==kind]
                    f.write(tri.tobytes())
                    amounts.append(tri.size)
                counts.append(amounts[:3])
        target.replace(A/(level+'.bin'))
        output.append(counts)
    (A/'groups.json').write_text(json.dumps(output,separators=(',',':')))

if __name__=='__main__':
    group()
