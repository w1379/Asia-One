"""Wall-clock estimates for the six-shot film, independent of render integrity."""
from collections import defaultdict,deque
from datetime import datetime,timedelta,timezone
from pathlib import Path
import json
import math
import statistics
import time


def seconds(value):
    if isinstance(value,bool) or not isinstance(value,(float,int)) or not math.isfinite(value) or value<=0:
        raise ValueError('expected positive seconds')
    return float(value)


def blend(prior,samples):
    if not samples:return prior
    observed=statistics.median(samples)
    if prior is None:return observed
    # Twelve observations carry the same weight as the lab median. Continue
    # learning from the 60 most recent measured exposures of this same shot.
    return (12*prior+len(samples)*observed)/(12+len(samples))


def optional_seconds(data,key):
    try:return seconds(data[key])
    except (ValueError,KeyError):return None


class Forecast:
    def __init__(self,film,args,scene_hash,db):
        self.file=film.root/'proofs/v3/civil_twilight/timing_profile.json'
        self.scene_hash=scene_hash;self.db=db;self.profile=None;self.reason='missing'
        self.signature=None;self.next_check=0
        bounds=(*film.cuts,(film.count,''))
        self.ranges={name:range(start,bounds[j+1][0]) for j,(start,name) in enumerate(film.cuts)}
        self.remaining={kind:{name:len(ix) for name,ix in self.ranges.items()} for kind in ('native','stabilized')}
        self.look=dict(zip('EBJGCA',map(int,getattr(args,'look','000000'))))
        self.has_look=any(self.look.values())
        if self.has_look:self.remaining['look']={name:len(ix) for name,ix in self.ranges.items()}
        self.finish=args.stabilize;self.export=args.action!='render'
        self.expected_formats={'.mp4','.mov'} if not args.no_prores else {'.mp4'}
        self.done_formats=set();self.encode_start=None;self.file_start=None;self.encoding_file=None
        self.file_remaining=None;self.last_encode_frame=0
        self.samples=defaultdict(lambda:deque(maxlen=60));self.recent=defaultdict(lambda:deque(maxlen=50))
        db.execute('CREATE TABLE IF NOT EXISTS frame_timings(kind TEXT,idx INTEGER,shot TEXT,seconds REAL,PRIMARY KEY(kind,idx))')
        for kind,shot,duration in db.execute('SELECT kind,shot,seconds FROM frame_timings ORDER BY rowid'):
            self.samples[kind,shot].append(duration);self.recent[kind].append(duration)
        # On resume the finish stage may already be partly or wholly present.
        # Its own validated scan supersedes this preliminary inventory when it starts.
        if self.finish:
            folder=film.folder('stabilized')
            if folder.is_dir():self.inventory('stabilized',{int(p.stem) for p in folder.glob('[0-9][0-9][0-9][0-9][0-9].png')})

    def refresh(self,now):
        if now<self.next_check:return
        self.next_check=now+10
        try:
            stat=self.file.stat();signature=(stat.st_mtime_ns,stat.st_size)
            if signature==self.signature:return
            self.signature=signature;self.profile=None
            data=json.loads(self.file.read_text(encoding='utf-8-sig'))
            if data['scene_sha256'].lower()!=self.scene_hash.lower():self.reason='scene_hash_mismatch';return
            rates={}
            for name in self.ranges:
                r=data['shot_seconds'][name]
                low,mid,high=(seconds(r[k]) for k in ('p25','median','p75'))
                if not low<=mid<=high:raise ValueError('invalid quartiles')
                rates[name]=(low,mid,high)
            finish=optional_seconds(data,'finish_seconds_per_frame') if self.finish else 0.
            encoding=optional_seconds(data,'encoding_seconds') if self.export else 0.
            self.profile=(rates,finish,encoding);self.reason='matched'
        except FileNotFoundError:self.profile=None;self.signature=None;self.reason='missing'
        except (ValueError,KeyError,TypeError,AttributeError,OSError):self.profile=None;self.reason='invalid_or_unreadable'

    def inventory(self,kind,valid):
        self.remaining[kind]={name:sum(i not in valid for i in ix) for name,ix in self.ranges.items()}

    def observe(self,kind,i,shot,duration):
        self.remaining[kind][shot]=max(0,self.remaining[kind][shot]-1)
        if not math.isfinite(duration) or duration<=0:return
        if kind=='look':kind=f'look-{self.look[shot]}'
        self.samples[kind,shot].append(duration);self.recent[kind].append(duration)
        self.db.execute('INSERT OR REPLACE INTO frame_timings VALUES(?,?,?,?)',(kind,i,shot,duration));self.db.commit()

    def look_work(self):
        detail={};remaining=0.
        for name,count in self.remaining['look'].items():
            passes=self.look[name];kind=f'look-{passes}'
            samples=self.samples[kind,name] or self.recent[kind]
            rate=statistics.median(samples) if samples else None
            detail[name]={'frames':count,'passes':passes,'seconds_per_frame':round(rate,2) if rate else None}
            if count:
                if rate is None:remaining=None
                elif remaining is not None:remaining+=count*rate
        return detail,remaining

    def estimate(self,stage,fields,tick=None,clock=None):
        tick=time.monotonic() if tick is None else tick
        clock=datetime.now(timezone.utc) if clock is None else clock
        self.refresh(tick)
        def at(delay):return (clock+timedelta(seconds=round(delay))).isoformat(timespec='seconds') if delay is not None else None
        kind=fields.get('kind',{'stabilizing':'stabilized','finishing_look':'look'}.get(stage,'native'))
        shot=fields.get('shot');phase=kind
        look_detail,look_seconds=self.look_work() if self.has_look else ({},0.)
        look_fields={'look_remaining_by_shot':look_detail} if self.has_look else {}
        if 'file' in fields and stage in ('encoding','decode_check','verified','already_verified'):
            suffix=Path(fields['file']).suffix
            if stage in ('verified','already_verified'):self.done_formats.add(suffix)
            if stage=='encoding':
                if self.encode_start is None:self.encode_start=tick
                if self.encoding_file!=fields['file']:
                    self.encoding_file=fields['file'];self.file_start=tick;self.file_remaining=None;self.last_encode_frame=0
                i=fields['frame'];total=fields['total']
                if i>self.last_encode_frame:
                    self.file_remaining=(tick-self.file_start)*(total-i)/i;self.last_encode_frame=i
            if stage=='decode_check':self.file_remaining=0
        if stage=='editing_master_deferred':self.done_formats.add('.mov')
        if stage=='complete':
            return dict(estimated_seconds_remaining=0,estimated_completion_utc=at(0),estimate_scope='all_enabled_stages',estimate_method='completed')
        if not self.profile:
            samples=self.recent[phase];rate=statistics.median(samples) if samples else None
            active=stage in ('rendering','stabilizing','finishing_look','start_worker')
            value=sum(self.remaining[phase].values())*rate if active and rate is not None else None
            if phase=='look':
                rate=look_detail.get(shot,{}).get('seconds_per_frame');value=look_seconds
            if value and rate:value-=min(.95*rate,fields.get('current_exposure_seconds',0))
            all_known=active and value is not None and not self.export and (phase=='look' or (not self.has_look and (phase=='stabilized' or not self.finish)))
            return dict(estimate_method='rolling_current_stage_median',timing_profile=self.reason,
                        estimate_scope='all_enabled_stages' if all_known else 'current_stage_only',
                        seconds_per_frame=round(rate,2) if active and rate is not None else None,
                        estimated_seconds_remaining=round(value) if value is not None else None,
                        estimated_stage_completion_utc=at(value),estimated_completion_utc=at(value) if all_known else None,**look_fields)
        prior,finish,encoding=self.profile
        detail={};work={'native':0.,'stabilized':0.,'encoding':0.}
        if self.has_look:work['look']=look_seconds
        for name in self.ranges:
            low,mid,high=prior[name]
            samples=self.samples['native',name];rate=blend(mid,samples)
            count=self.remaining['native'][name];work['native']+=rate*count
            detail[name]={'frames':count,'seconds_per_frame':round(rate,2),'lab_median':mid,'lab_p25':low,'lab_p75':high,
                          'observed_median':round(statistics.median(samples),2) if samples else None,'observations':len(samples)}
            if self.finish and self.remaining['stabilized'][name] and work['stabilized'] is not None:
                rate=blend(finish,self.samples['stabilized',name])
                work['stabilized']=None if rate is None else work['stabilized']+self.remaining['stabilized'][name]*rate
        if self.export and not self.expected_formats.issubset(self.done_formats):
            elapsed=0 if self.encode_start is None else tick-self.encode_start
            work['encoding']=max(0.,encoding-elapsed,self.file_remaining or 0.) if encoding is not None else None
        if stage in ('encoding','verified','already_verified','decode_check','editing_master_deferred'):phase='encoding'
        current=blend(finish,self.samples['stabilized',shot]) if phase=='stabilized' else detail.get(shot,{}).get('seconds_per_frame')
        if phase=='look':current=look_detail.get(shot,{}).get('seconds_per_frame')
        if current and work[phase] and phase!='encoding':
            work[phase]-=min(.95*current,fields.get('current_exposure_seconds',0))
        total=sum(work.values()) if None not in work.values() else None
        estimate=total if total is not None else work[phase]
        return dict(estimate_method='scene_profile_and_same_shot_observations',timing_profile='matched',estimate_scope='all_enabled_stages' if total is not None else 'current_stage_only',
                    seconds_per_frame=round(current,2) if current else None,native_remaining_by_shot=detail,
                    remaining_seconds_by_stage={k:round(v) if v is not None else None for k,v in work.items()},estimated_seconds_remaining=round(estimate) if estimate is not None else None,
                    estimated_stage_completion_utc=at(work[phase]),estimated_completion_utc=at(total),**look_fields)
