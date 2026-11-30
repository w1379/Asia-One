"""Resume the 1,800-exposure Asia One film and its verified SDR releases."""
import argparse
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import json
import os
import re
import shutil
import sqlite3
import struct
import subprocess
import sys
import time
import uuid
import zlib
from worker_process import OwnedProcess
from encode_release import digest, encode, fingerprint, read_json, save_json
from render_eta import Forecast

ROOT=Path(__file__).resolve().parents[2]
CUTS=((0,'E'),(270,'B'),(510,'J'),(660,'G'),(930,'C'),(1260,'A'))
SIGNATURE=b'\x89PNG\r\n\x1a\n'
@dataclass
class Film:
    root: Path
    base: Path
    width: int=3440
    height: int=1440
    count: int=1800
    fps: int=60
    cuts: tuple=CUTS

    @property
    def scene(self):return self.root/'scenes/Asia One - Edition III.blend'

    @property
    def state(self):return self.base/'supervision'

    def folder(self,kind):
        return self.base/{'native':'native60','stabilized':'stabilized60'}[kind]


def timestamp():return datetime.now(timezone.utc).isoformat(timespec='seconds')


@contextmanager
def keep_system_awake():
    if os.name!='nt':
        yield
        return
    import ctypes
    flag=ctypes.windll.kernel32.SetThreadExecutionState
    flag.argtypes=[ctypes.c_uint32];flag.restype=ctypes.c_uint32
    if not flag(0x80000001):raise OSError('Unable to request temporary Windows system-awake state')
    try:yield
    finally:flag(0x80000000)


@contextmanager
def exclusive(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a+b') as f:
        if not path.stat().st_size:f.write(b'0');f.flush()
        f.seek(0)
        if os.name=='nt':
            import msvcrt
            try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            except OSError:raise RuntimeError('Another supervisor owns this job') from None
        else:
            import fcntl
            try:fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:raise RuntimeError('Another supervisor owns this job') from None
        yield


def inspect_png(path,width,height):
    """Read every chunk, verify CRCs and the exact decoded RGB16 row count."""
    sha=hashlib.sha256()
    with path.open('rb') as f:
        def read(n):
            data=f.read(n)
            if len(data)!=n:raise ValueError('truncated PNG')
            sha.update(data);return data
        if read(8)!=SIGNATURE:raise ValueError('PNG signature')
        rows=0;idat=False;first=True;inflater=zlib.decompressobj()
        while True:
            length,kind=struct.unpack('>I4s',read(8))
            if length>256*1024**2:raise ValueError('excessive chunk length')
            if first and (kind!=b'IHDR' or length!=13):raise ValueError('missing IHDR')
            crc=zlib.crc32(kind);left=length
            while left:
                data=read(min(left,262144));left-=len(data);crc=zlib.crc32(data,crc)
                if kind==b'IHDR':
                    if not first or struct.unpack('>IIBBBBB',data)!=(width,height,16,2,0,0,0):raise ValueError('expected non-interlaced RGB16 at delivery size')
                if kind==b'IDAT':
                    capacity=(width*6+1)*height-rows
                    rows+=len(inflater.decompress(data,capacity+1));idat=True
                    if rows>(width*6+1)*height or inflater.unconsumed_tail:raise ValueError('inflated data exceeds frame size')
            if read(4)!=struct.pack('>I',crc):raise ValueError('chunk CRC mismatch')
            first=False
            if kind==b'IEND':
                rows+=len(inflater.flush())
                if length or f.read(1) or not idat or not inflater.eof or inflater.unused_data or rows!=(width*6+1)*height:raise ValueError('incomplete image payload')
                return sha.hexdigest()


class Job:
    def __init__(self,film,args):
        self.film,self.args=film,args
        self.state=film.state;self.state.mkdir(parents=True,exist_ok=True)
        self.logs=self.state/'logs';self.logs.mkdir(exist_ok=True)
        self.db=sqlite3.connect(self.state/'frames.sqlite3')
        self.db.execute('CREATE TABLE IF NOT EXISTS frames(kind TEXT, idx INTEGER, size INTEGER, modified INTEGER, sha TEXT, PRIMARY KEY(kind,idx))')
        self.current={};self.events=self.state/'events.jsonl';self.inputs={};self.forecast=None

    def event(self,stage,**fields):
        now=timestamp()
        if self.forecast and stage in ('start_worker','rendering','stabilizing','encoding','decode_check','verified','already_verified','editing_master_deferred','complete'):
            fields.update(self.forecast.estimate(stage,fields))
        progress=fields.get('frame',fields.get('validated'))
        previous=self.current.get('frame',self.current.get('validated'))
        if stage!=self.current.get('stage') or stage not in ('rendering','stabilizing','encoding') or (progress!=previous and progress%60==0):
            with self.events.open('a',encoding='utf-8') as f:f.write(json.dumps(dict(time=now,stage=stage,**fields),ensure_ascii=False)+'\n')
        self.current=dict(time=now,pid=os.getpid(),stage=stage,**fields)
        save_json(self.state/'progress.json',self.current)

    def bind(self,name,inputs):
        path=self.state/(name+'_identity.json');value=fingerprint(inputs)
        found=read_json(path)
        if found and found['sha256']!=value:raise RuntimeError(f'{name} inputs changed. Preserve this cache and select a new --cache folder.')
        if not found:save_json(path,{'sha256':value,'inputs':inputs})

    def validate(self,kind,i,p,canonical):
        stat=p.stat();row=self.db.execute('SELECT size,modified,sha FROM frames WHERE kind=? AND idx=?',(kind,i)).fetchone()
        if canonical and row and row[:2]==(stat.st_size,stat.st_mtime_ns):return row[2]
        sha=inspect_png(p,self.film.width,self.film.height)
        if canonical:self.record(kind,i,p,sha)
        return sha

    def record(self,kind,i,p,sha):
        stat=p.stat();self.db.execute('INSERT OR REPLACE INTO frames VALUES (?,?,?,?,?)',(kind,i,stat.st_size,stat.st_mtime_ns,sha));self.db.commit()

    def quarantine(self,path,reason):
        q=self.state/'quarantine';q.mkdir(exist_ok=True)
        dest=q/(path.stem+'-'+uuid.uuid4().hex[:12]+path.suffix)
        os.replace(path,dest);self.event('preserved_invalid_frame',location=str(dest),original=str(path),reason=str(reason))

    def scan(self,kind):
        folder=self.film.folder(kind);folder.mkdir(parents=True,exist_ok=True);valid={}
        for i in range(self.film.count):
            p=folder/f'{i:05d}.png'
            if not p.is_file():continue
            try:valid[i]=self.validate(kind,i,p,True)
            except (ValueError,zlib.error) as exc:self.quarantine(p,exc)
        return valid

    def harvest(self,kind,spool,valid):
        published=[]
        for p in sorted(spool.glob('[0-9][0-9][0-9][0-9][0-9].png')):
            i=int(p.stem)
            if not 0<=i<self.film.count:continue
            if i in valid:
                continue
            try:sha=self.validate(kind,i,p,False)
            except (ValueError,zlib.error) as exc:self.quarantine(p,exc);continue
            dest=self.film.folder(kind)/p.name
            os.replace(p,dest);self.record(kind,i,dest,sha);valid[i]=sha
            published.append((i,dest.stat().st_mtime))
        return published

    def command(self,kind,spool,begin,end):
        r=self.film.root
        common=['--start',str(begin),'--stop',str(end),'--folder',str(spool)]
        if kind=='native':return [self.args.blender,'-b',str(self.film.scene),'--python-exit-code','13','-P',str(r/'production/v3/photography.py'),'--',*common]
        return [sys.executable,str(r/'production/v3/stabilize.py'),'--source',str(self.film.folder('native')),*common]

    def snapshot_inputs(self,files):
        for path in files:
            stat=path.stat();self.inputs[path]=(stat.st_size,stat.st_mtime_ns)

    def check_inputs(self):
        for path,known in self.inputs.items():
            stat=path.stat()
            if (stat.st_size,stat.st_mtime_ns)!=known:
                raise RuntimeError(f'Input changed while this supervisor was running: {path}. Reopen with a matching snapshot or a new cache.')

    def sequence(self,kind,allow_render):
        film=self.film;valid=self.scan(kind)
        state=self.state
        bank=state/'pending'/kind;bank.mkdir(parents=True,exist_ok=True)
        for spool in bank.iterdir():
            if spool.is_dir():self.harvest(kind,spool,valid)
        self.forecast.inventory(kind,valid)
        if not allow_render and len(valid)<film.count:raise RuntimeError(f'{kind}: {len(valid)}/{film.count} valid frames, run render or run first')
        errors={}
        while len(valid)<film.count:
            begin=next(i for i in range(film.count) if i not in valid)
            shot=next(name for i,name in reversed(film.cuts) if i<=begin)
            cut_end=next((i for i,name in film.cuts if i>begin),film.count)
            end=begin+1
            while end<min(begin+self.args.batch,cut_end) and end not in valid:end+=1
            spool=bank/(f'{begin:05d}-{end:05d}-'+uuid.uuid4().hex[:9]);spool.mkdir()
            logpath=state/'logs'/(kind+'-'+spool.name+'.log')
            self.check_inputs()
            command=self.command(kind,spool,begin,end)
            self.event('start_worker',kind=kind,shot=shot,start=begin,stop=end,validated=len(valid),log=str(logpath))
            last=time.monotonic();last_file_time=time.time()
            stage={'native':'rendering','stabilized':'stabilizing'}[kind]
            with logpath.open('ab') as log:
                proc=OwnedProcess(command,film.root,log)
                try:
                    while True:
                        rc=proc.proc.poll()
                        published=self.harvest(kind,spool,valid);now=time.monotonic()
                        for i,stamp in published:
                            duration=stamp-last_file_time
                            if not 0<duration<2*self.args.idle_timeout:duration=(now-last)/len(published)
                            self.forecast.observe(kind,i,shot,duration);last_file_time=stamp
                        if published:last=now
                        active=rc is None and any(i not in valid for i in range(begin,end))
                        self.event(stage,kind=kind,shot=shot,worker_pid=proc.proc.pid,start=begin,stop=end,validated=len(valid),total=film.count,current_exposure_seconds=round(now-last,2) if active else 0,log=str(logpath))
                        if rc is not None:break
                        if now-last>self.args.idle_timeout:
                            self.event('worker_idle_timeout',worker_pid=proc.proc.pid,seconds=round(now-last));break
                        time.sleep(self.args.poll)
                finally:proc.close()
            self.harvest(kind,spool,valid)
            self.forecast.inventory(kind,valid)
            missing=[i for i in range(begin,end) if i not in valid]
            if missing:
                i=missing[0];errors[i]=errors.get(i,0)+1
                self.event('incomplete_worker',kind=kind,first_missing=i,attempt=errors[i],exit_code=proc.proc.returncode,log=str(logpath))
                if errors[i]>self.args.retries:raise RuntimeError(f'{kind} frame {i} remains incomplete after {errors[i]} attempts; see {logpath}')
            if not any(spool.iterdir()):spool.rmdir()
        return fingerprint([valid[i] for i in range(film.count)])

    def execute(self):
        film=self.film;r=film.root;a=self.args
        try:
            self.event('checking_inputs')
            media=[p for p in sorted((r/'media').rglob('*')) if p.is_file() and p.suffix.lower() in ('.jpg','.jpeg','.exr','.png','.vdb','.hdr','.tif','.tiff','.webp','.ttf','.otf')]
            self.snapshot_inputs([film.scene,r/'production/v3/photography.py',r/'production/cycles_device.py',*media])
            scene_hash=digest(film.scene)
            self.bind('native',{'scene':scene_hash,'photography':digest(r/'production/v3/photography.py'),'device_code':digest(r/'production/cycles_device.py'),'media':{str(p.relative_to(r)):digest(p) for p in media},'frame_count':film.count,'dimensions':[film.width,film.height],'fps':film.fps,'cuts':film.cuts})
            self.forecast=Forecast(film,a,scene_hash,self.db)
            frame_hash=self.sequence('native',a.action!='encode')
            if a.stabilize:
                self.snapshot_inputs([r/'production/v3/stabilize.py'])
                self.bind('stabilized',{'native':frame_hash,'stabilizer':digest(r/'production/v3/stabilize.py')})
                frame_hash=self.sequence('stabilized',True)
            source='stabilized' if a.stabilize else 'native'
            output=a.output;export_state=self.state
            self.check_inputs()
            if a.action!='render':encode(r,film.folder(source),output,export_state,film.width,film.height,film.count,film.fps,film.cuts,frame_hash,not a.no_prores,self.event)
            self.event('complete',action=a.action,native_frames=film.count,stabilized=a.stabilize,release_directory=str(output),encoding_frames=str(film.folder(source)))
        except BaseException as exc:
            self.event('interrupted' if isinstance(exc,KeyboardInterrupt) else 'failed',error=str(exc),previous=self.current);raise
        finally:self.db.close()


def blender_path():
    return os.environ.get('BLENDER_EXE') or os.environ.get('BLENDER') or shutil.which('blender') or 'blender'


def plan(film,args):
    source='stabilized' if args.stabilize else 'native'
    bounds=(*film.cuts,(film.count,''))
    return {'input':str(film.folder(source)), 'batch_size':args.batch,
            'shots':[{'shot':shot,'start':start,'stop':bounds[j+1][0]} for j,(start,shot) in enumerate(film.cuts)],
            'encoded_directory':str(args.output)}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=['run','render','encode','status','plan']);ap.add_argument('--cache',type=Path,default=ROOT/'cache/v3')
    ap.add_argument('--output',type=Path,default=ROOT/'release');ap.add_argument('--blender',default=blender_path());ap.add_argument('--ffmpeg-bin',type=Path)
    ap.add_argument('--stabilize',action='store_true');ap.add_argument('--no-prores',action='store_true')
    ap.add_argument('--batch',type=int,default=36);ap.add_argument('--retries',type=int,default=2);ap.add_argument('--idle-timeout',type=int,default=3600)
    args=ap.parse_args();args.poll=3;args.output=args.output.resolve()
    if args.batch<1 or args.retries<0 or args.idle_timeout<30:ap.error('Require positive batch, nonnegative retries, and idle timeout >=30 s')
    film=Film(ROOT,args.cache.resolve())
    if args.action=='plan':
        print(json.dumps(plan(film,args),indent=2,ensure_ascii=False));return
    if args.action=='status':
        info=read_json(film.state/'progress.json') or {'stage':'not_started'}
        info['supervisor_active']=False
        if (film.state/'release.lock').exists():
            try:
                with exclusive(film.state/'release.lock'):pass
            except RuntimeError:info['supervisor_active']=True
        print(json.dumps(info,indent=2,ensure_ascii=False));return
    if args.ffmpeg_bin:os.environ['PATH']=str(args.ffmpeg_bin.resolve())+os.pathsep+os.environ.get('PATH','')
    with exclusive(film.state/'release.lock'),keep_system_awake():Job(film,args).execute()


if __name__=='__main__':main()
