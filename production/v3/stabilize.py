"""Three-exposure, bidirectionally checked finishing for a 16-bit Cycles negative.

All output frames have their own middle exposure. Neighbours supply a bounded
correction only where their measured flow, colour and visibility agree.
"""
from pathlib import Path
import argparse
import collections
import os
import time
import numpy as np
import cv2

CUTS=(0,270,510,660,930,1260,1800)
cv2.setNumThreads(6)

def luminance(im):
    return cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)

class Finish:
    def __init__(self,folder):
        self.folder=Path(folder);self.frames=collections.OrderedDict()
        self.flow=collections.OrderedDict()
        self.dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        self.dis.setFinestScale(0)
        self.grid=None
    def load(self,i):
        if i not in self.frames:
            im=cv2.imread(str(self.folder/f'{i:05d}.png'),cv2.IMREAD_UNCHANGED)
            if im is None or im.dtype!=np.uint16 or im.ndim!=3:raise ValueError(('Bad source frame',i))
            h,w=im.shape[:2];small=cv2.resize(luminance(im),(w//2,h//2),interpolation=cv2.INTER_AREA)
            self.frames[i]=(im,cv2.convertScaleAbs(small,alpha=1/257))
            if len(self.frames)>5:self.frames.popitem(last=False)
        return self.frames[i]
    def motion(self,i,j):
        key=i,j
        if key not in self.flow:
            a=self.load(i)[1];b=self.load(j)[1]
            self.flow[key]=self.dis.calc(a,b,None)
            if len(self.flow)>8:self.flow.popitem(last=False)
        return self.flow[key]
    def frame(self,i):
        center=self.load(i)[0];h,w=center.shape[:2]
        if self.grid is None:
            y,x=np.mgrid[:h,:w].astype(np.float32)
            sy,sx=np.mgrid[:h//2,:w//2].astype(np.float32)
            self.grid=x,y,sx,sy
        x,y,sx,sy=self.grid
        c=center.astype(np.float32)/65535.
        lum=luminance(c)
        hi=cv2.dilate(lum,None);lo=cv2.erode(lum,None);contrast=hi-lo
        # High-contrast silhouettes, fine mullions and headlines keep the current
        # exposure as the dominant sample; haze, water and flats can average more.
        edge_weight=.61/(1+4.8*contrast)
        total=np.zeros_like(c);weight=np.zeros_like(lum)
        before=max(k for k in CUTS if k<=i);after=min(k for k in CUTS if k>i)
        for j in (i-1,i+1):
            if j<before or j>=after:continue
            f=self.motion(i,j);back=self.motion(j,i)
            reverse=cv2.remap(back,sx+f[:,:,0],sy+f[:,:,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
            e=np.sqrt(np.sum((f+reverse)**2,axis=2))*2.
            confidence=np.exp(-np.minimum(e,10.)**2/1.2)
            flow=cv2.resize(f,(w,h))*2.;xx=x+flow[:,:,0];yy=y+flow[:,:,1]
            inside=(xx>=1)&(xx<w-2)&(yy>=1)&(yy<h-2)
            other=cv2.remap(self.load(j)[0],xx,yy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)/65535.
            diff=other-c;ydiff=luminance(diff)
            chroma=np.max(np.abs(diff-ydiff[:,:,None]),axis=2)
            # Outlier rejection responds to a crossing train, glint or newly
            # revealed guard rail before the spatial limit can soften its edge.
            allowed=.020+.12*contrast
            residual=np.maximum(abs(ydiff),chroma*.72)/allowed
            joint=edge_weight*cv2.resize(confidence,(w,h))*np.exp(-np.minimum(residual,8.)**2*.53)*inside
            limit=(.007+.105*contrast)[:,:,None]
            total+=np.clip(diff,-limit,limit)*joint[:,:,None];weight+=joint
        out=np.rint(np.clip(c+total/(1+weight[:,:,None]),0,1)*65535.).astype(np.uint16)
        return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--folder',required=True)
    p.add_argument('--start',type=int,default=0);p.add_argument('--stop',type=int,default=1800);args=p.parse_args()
    source=Path(args.source).resolve();folder=Path(args.folder).resolve()
    if source==folder:raise ValueError('A finish must have a different output directory')
    folder.mkdir(parents=True,exist_ok=True);f=Finish(source)
    for i in range(args.start,args.stop):
        dest=folder/f'{i:05d}.png'
        if dest.is_file():
            with dest.open('rb') as stream:
                if dest.stat().st_size>=64:
                    stream.seek(-12,2)
                    if stream.read()==bytes.fromhex('0000000049454e44ae426082'):continue
            raise ValueError(f'Invalid finished frame {dest}')
        start=time.monotonic();out=f.frame(i);tmp=dest.with_suffix('.partial.png')
        if not cv2.imwrite(str(tmp),out,[cv2.IMWRITE_PNG_COMPRESSION,2]):raise OSError(tmp)
        os.replace(tmp,dest);print(f'FINISHED {i:05d} {time.monotonic()-start:.2f}s',flush=True)
if __name__=='__main__':main()
