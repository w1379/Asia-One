"""CPU-only clock and resume checks. All test state is created in a temporary directory."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
from types import SimpleNamespace
import json
import tempfile
import unittest

from release import Film,Job
from render_eta import Forecast


class EstimateTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.film=Film(self.root,self.root/'cache');self.sha='dc'*32
        self.args=SimpleNamespace(action='run',stabilize=True,no_prores=False)
        self.job=Job(self.film,self.args)
        self.medians={'E':5.5,'B':49,'J':38,'G':56,'C':63,'A':97}
        self.profile={'scene_sha256':self.sha,'shot_seconds':{k:{'p25':v*.9,'median':v,'p75':v*1.1} for k,v in self.medians.items()},'finish_seconds_per_frame':2.1,'encoding_seconds':420.}
        self.clock=datetime(2026,11,18,6,tzinfo=timezone.utc)
        self.f=Forecast(self.film,self.args,self.sha,self.job.db)

    def tearDown(self):
        self.job.db.close();self.temp.cleanup()

    def publish(self):
        self.f.file.parent.mkdir(exist_ok=True,parents=True)
        self.f.file.write_text(json.dumps(self.profile),encoding='utf8')

    def get(self,stage='rendering',tick=0,**fields):
        return self.f.estimate(stage,fields or {'shot':'E'},tick,self.clock)

    def test_weighted_shots_partial_resume_and_post(self):
        self.publish();self.assertEqual(self.get()['timing_profile'],'matched')
        for i in range(60):self.f.observe('native',i,'E',7)
        # Existing frames may include gaps before and after a cut. Never infer
        # the native shot from a contiguous-prefix count.
        valid={*range(62),650,1260,1261,1262};self.f.inventory('native',valid)
        rate=(12*5.5+60*7)/72
        native=208*rate+240*49+149*38+270*56+330*63+537*97
        finish=1800*2.1;total=round(native+finish+420)
        result=self.get()
        self.assertEqual(result['remaining_seconds_by_stage'],{'native':round(native),'stabilized':round(finish),'encoding':420})
        self.assertEqual(result['estimated_seconds_remaining'],total)
        self.assertEqual(result['estimated_completion_utc'],(self.clock+timedelta(seconds=total)).isoformat(timespec='seconds'))
        in_flight=self.get(shot='A',current_exposure_seconds=44)
        self.assertEqual(in_flight['estimated_seconds_remaining'],total-44)
        self.assertEqual(result['native_remaining_by_shot']['A']['seconds_per_frame'],97)
        self.assertEqual(result['native_remaining_by_shot']['E']['observations'],60)
        # Resume uses recorded same-shot duration samples, then the disk inventory.
        self.f=Forecast(self.film,self.args,self.sha,self.job.db);self.f.inventory('native',valid)
        self.assertEqual(self.get()['estimated_seconds_remaining'],total)
        self.job.forecast=self.f;self.job.event('rendering',shot='E',validated=len(valid),total=1800)
        persisted=json.loads((self.film.state/'progress.json').read_text())
        self.assertEqual(persisted['estimated_seconds_remaining'],total)
        self.f.inventory('native',range(1800));self.f.inventory('stabilized',range(1790))
        self.assertEqual(self.get('stabilizing',shot='A')['estimated_seconds_remaining'],441)
        self.f.inventory('stabilized',range(1800))
        self.assertEqual(self.get('encoding',1,file='master.mp4',frame=0,total=1800)['estimated_seconds_remaining'],420)
        self.assertEqual(self.get('encoding',101,file='master.mp4',frame=900,total=1800)['estimated_seconds_remaining'],320)
        self.get('verified',201,file='master.mp4');self.get('already_verified',202,file='master.mov')
        self.assertEqual(self.get('complete',203)['estimated_seconds_remaining'],0)

    def test_missing_mismatched_late_and_incomplete_profile(self):
        self.assertEqual(self.get()['timing_profile'],'missing')
        self.f.observe('native',0,'E',6)
        self.profile['scene_sha256']='a'*64;self.publish()
        r=self.get(tick=11);self.assertEqual(r['timing_profile'],'scene_hash_mismatch')
        self.assertEqual(r['estimate_scope'],'current_stage_only');self.assertIsNone(r['estimated_completion_utc'])
        self.assertEqual(r['estimated_seconds_remaining'],1799*6)
        self.profile['scene_sha256']=self.sha.upper();del self.profile['encoding_seconds'];self.publish()
        r=self.get(tick=22);self.assertEqual(r['timing_profile'],'matched');self.assertEqual(r['native_remaining_by_shot']['B']['seconds_per_frame'],49)
        self.assertIsNone(r['remaining_seconds_by_stage']['encoding']);self.assertIsNone(r['estimated_completion_utc'])
        self.args.action='render';self.args.stabilize=False
        self.f=Forecast(self.film,self.args,self.sha,self.job.db)
        self.f.inventory('native',range(1799));r=self.get()
        self.assertEqual(r['remaining_seconds_by_stage'],{'native':97,'stabilized':0,'encoding':0});self.assertEqual(r['estimate_scope'],'all_enabled_stages')

    def test_unmeasured_look_is_pending_and_each_pass_learns_its_own_rate(self):
        self.args.look='012120';self.publish()
        self.f=Forecast(self.film,self.args,self.sha,self.job.db)
        r=self.get()
        self.assertEqual(r['estimate_scope'],'current_stage_only')
        self.assertIsNone(r['estimated_completion_utc'])
        self.assertIsNone(r['remaining_seconds_by_stage']['look'])
        self.assertEqual(r['look_remaining_by_shot']['J']['passes'],2)
        self.f.observe('look',0,'E',.2);self.f.observe('look',270,'B',1.3)
        self.assertIsNone(self.get()['estimated_completion_utc'])
        self.f.observe('look',510,'J',2.1)
        self.f.inventory('look',set(range(1798)))
        r=self.get('finishing_look',1,shot='A')
        self.assertEqual(r['seconds_per_frame'],.2)
        self.assertEqual(r['look_remaining_by_shot']['A']['frames'],2)
        self.assertEqual(r['estimate_scope'],'all_enabled_stages')
        # Restoring the ledger retains distinct timings for all three pass counts.
        self.f=Forecast(self.film,self.args,self.sha,self.job.db)
        rates=self.get()['look_remaining_by_shot']
        self.assertEqual([rates[s]['seconds_per_frame'] for s in ('E','G','C')],[.2,1.3,2.1])


if __name__=='__main__':unittest.main()
