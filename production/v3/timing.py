"""Build the projector's ETA from measured full-gate renders of each shot."""
from pathlib import Path
import json
import re
import statistics
import hashlib
import argparse
ROOT=Path(__file__).resolve().parents[2]
LAB=ROOT/'proofs/v3/civil_twilight'
def logtext(p):
    data=p.read_bytes()
    return data.decode('utf16') if data[:2] in (b'\xff\xfe',b'\xfe\xff') else data.decode('utf-8-sig',errors='replace')
def main():
    p=argparse.ArgumentParser();p.add_argument('--encode-seconds',type=int,required=True)
    p.add_argument('--logs',type=Path,default=ROOT/'cache/v3/supervision/logs',help='Worker logs from a local standard render')
    a=p.parse_args()
    shots={k:{} for k in 'EBJGCA'}
    for path in a.logs.glob('native-*.log'):
        for n,code,duration in re.findall(r'\bFRAME (\d{5}) ([EBJGCA]) ([\d.]+)s',logtext(path)):
            shots[code][int(n)]=float(duration)
    stats={}
    for code,rows in shots.items():
        if len(rows)<4:raise RuntimeError(f'Awaiting native {code} sample')
        values=list(rows.values());q=statistics.quantiles(values,n=4,method='inclusive')
        stats[code]=dict(median=round(statistics.median(values),3),p25=round(q[0],3),p75=round(q[2],3),count=len(rows))
    finishes=[]
    for path in a.logs.glob('stabilized-*.log'):
        finishes.extend(float(x) for x in re.findall(r'FINISHED \d{5} ([\d.]+)s',logtext(path)))
    with (ROOT/'scenes/Asia One - Edition III.blend').open('rb') as f:scene=hashlib.file_digest(f,'sha256').hexdigest()
    report={'scene_sha256':scene,'shot_seconds':stats,'encoding_seconds':a.encode_seconds}
    if finishes:report['finish_seconds_per_frame']=round(statistics.median(finishes),2)
    LAB.mkdir(parents=True,exist_ok=True)
    (LAB/'timing_profile.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
if __name__=='__main__':main()
