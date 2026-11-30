"""Exercise real browser input and capture frame intervals on the installed GPU."""
import argparse
import importlib.util
import json
from pathlib import Path
import threading
import time

import numpy as np
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT/'proofs/v3/river_walk'


def readout(page,start):
    samples=np.array(page.evaluate('walkTest.sample()'))
    gpu=np.array(page.evaluate('walkTest.gpuTimes()'))
    end=page.evaluate('({...walkTest.player})')
    cumulative=np.cumsum(samples)
    windows=np.searchsorted(cumulative,cumulative+1000)-np.arange(len(samples))
    complete=windows[cumulative+1000<=cumulative[-1]]
    result=dict(page.evaluate('walkTest.status()'),frames=len(samples),
        mean_fps=round(1000/samples.mean(),1),p95_ms=round(float(np.percentile(samples,95)),2),
        gpu_p95_ms=round(float(np.percentile(gpu,95)),2) if len(gpu) else None,
        p99_ms=round(float(np.percentile(samples,99)),2),worst_ms=round(float(samples.max()),2),
        minimum_rolling_second=int(complete.min()) if len(complete) else None,
        displacement_m=round(float(np.hypot(end['x']-start['x'],end['z']-start['z'])),2))
    return result


def measure(page,name,duration):
    page.evaluate('p=>walkTest.station(p)',name)
    page.wait_for_timeout(1000)
    page.evaluate('walkTest.sample();walkTest.gpuTimes()')
    start=page.evaluate('({...walkTest.player})')
    page.keyboard.down('w')
    page.keyboard.down('ArrowRight')
    page.wait_for_timeout(duration*500)
    page.keyboard.up('ArrowRight')
    page.keyboard.down('ArrowLeft')
    page.wait_for_timeout(duration*500)
    page.keyboard.up('ArrowLeft')
    page.keyboard.up('w')
    return readout(page,start)


def comfort(page):
    page.evaluate("walkTest.station('market')")
    page.wait_for_timeout(160)
    snapshot="""() => {const {camera:c,player:p}=walkTest;return {
        fov:c.fov, roll:c.rotation.z, yaw:c.rotation.y,pitch:c.rotation.x,
        sideOffset:Math.hypot(c.position.x-p.x,c.position.z-p.z),eye:c.position.y-p.ground}}"""
    initial=page.evaluate(snapshot)
    values=[initial]
    page.keyboard.down('w')
    for key in ('walk','sprint'):
        if key=='sprint':
            page.keyboard.down('Shift')
        for _ in range(8):
            page.wait_for_timeout(50)
            values.append(page.evaluate(snapshot))
    page.keyboard.up('Shift')
    page.keyboard.up('w')
    if any(any(abs(v[k]-initial[k])>1e-6 for k in ('fov','roll','yaw','pitch','sideOffset')) for v in values):
        raise ValueError('Walking or sprinting changed the camera orientation or FOV')
    return dict(fov=initial['fov'],max_roll_rad=max(abs(v['roll']) for v in values),
        max_lateral_offset_m=max(v['sideOffset'] for v in values))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--width',type=int,default=1920)
    p.add_argument('--height',type=int,default=1080)
    p.add_argument('--seconds',type=int,default=6)
    p.add_argument('--native',action='store_true')
    p.add_argument('--headed',action='store_true')
    p.add_argument('--route',action='store_true')
    p.add_argument('--package',action='store_true')
    p.add_argument('--views',nargs='+',default=['north','market','bridge','embankment','hall','arcade'])
    opt=p.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    url='http://127.0.0.1:13792'
    server=None
    if opt.package:
        from package_walk import DEST
        spec=importlib.util.spec_from_file_location('packaged_walk',DEST/'serve.py')
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        server=module.ThreadingHTTPServer(('127.0.0.1',0),module.WalkFiles)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url=f'http://127.0.0.1:{server.server_port}'
    with sync_playwright() as driver:
        browser=driver.chromium.launch(channel='chrome',headless=not opt.headed,
            args=['--use-angle=d3d11','--enable-gpu','--disable-background-timer-throttling',
                '--disable-renderer-backgrounding','--disable-features=CalculateNativeWinOcclusion'])
        page=browser.new_page(viewport=dict(width=opt.width,height=opt.height),device_scale_factor=1)
        errors=[]
        page.on('console',lambda m: errors.append(m.text) if m.type=='error' else None)
        page.on('pageerror',lambda e: errors.append(str(e)))
        start=time.monotonic()
        page.goto(url+'/?test')
        page.wait_for_function('window.walkTest || document.getElementById("status").textContent.includes("失败")',timeout=180000)
        print('LOADED', round(time.monotonic()-start,2), page.locator('#status').text_content(),errors[:1],flush=True)
        gpu=page.evaluate("""() => {const gl=document.querySelector('canvas').getContext('webgl2');
            return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)}""")
        print('GPU',gpu,flush=True)
        if opt.native:
            page.evaluate("()=>{let q=document.getElementById('quality');q.value='1';q.dispatchEvent(new Event('change'));}")
        results={}
        page.locator('#enter').click()
        page.wait_for_function('document.pointerLockElement === document.querySelector("canvas")')
        page.mouse.move(180,135)
        page.evaluate('document.exitPointerLock()')
        page.wait_for_function('!document.pointerLockElement')
        comfort_result=comfort(page)
        for name in opt.views:
            page.evaluate('p=>walkTest.station(p)',name)
            page.wait_for_timeout(750)
            page.screenshot(path=str(OUT/(name+'.jpg')),type='jpeg',quality=91,timeout=45000)
            results[name]=measure(page,name,opt.seconds)
            print(name,results[name],flush=True)
        if opt.route:
            points=json.loads((ROOT/'cache/v3/river_walk/route.json').read_text())
            page.evaluate("walkTest.station('market')")
            page.wait_for_timeout(1000)
            start=page.evaluate('({...walkTest.player})')
            page.evaluate('walkTest.sample();walkTest.gpuTimes()')
            page.evaluate('points=>walkTest.drive(points)',points)
            page.wait_for_function('walkTest.progress().done || walkTest.progress().blocked!=null',timeout=180000)
            progress=page.evaluate('walkTest.progress()')
            if not progress['done']:
                raise RuntimeError(progress)
            results['market_to_north']=readout(page,start)
            print('CROSSING',results['market_to_north'],flush=True)
        output=dict(gpu=gpu,viewport=[opt.width,opt.height],native=opt.native,headed=opt.headed,packaged=opt.package,
                    seconds_per_view=opt.seconds,comfort=comfort_result,views=results,errors=errors)
        (OUT/f'walk-{opt.width}x{opt.height}.json').write_text(json.dumps(output,indent=2),encoding='utf-8')
        browser.close()
        if errors:
            raise RuntimeError(errors[:2])
    if server:
        server.shutdown()
        server.server_close()
