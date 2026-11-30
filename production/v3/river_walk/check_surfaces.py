"""Photograph the bridge deck, an actual traffic vehicle and a facade off the capture points."""
from pathlib import Path
from io import BytesIO
import json
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[3]
POSES={
    'crossing':[32.10,-69.,2.51,33,11,-290],
    'towards-bank':[32.1,-113.,4.89,22,18,-254],
    'car':[34.,-74.,2.9,42.2,3.6,-72.9],
    'car-front':[45.,-82.,3.35,42.2,3.6,-72.9],
    'frontage':[-99.,42.,.22,-91,13,77],
    'frontage-oblique':[-86.,41.,.19,-98,13,76],
}


def capture(label,modes):
    out=ROOT/'proofs/v3/river_walk/repair'
    out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as worker:
        browser=worker.chromium.launch(channel='chrome',headless=True,args=['--use-angle=d3d11','--enable-gpu'])
        page=browser.new_page(viewport={'width':1720,'height':720})
        page.goto('http://127.0.0.1:13792/?test')
        page.wait_for_function('window.walkTest',timeout=90000)
        page.keyboard.press('h')
        for tag,pose in POSES.items():
            page.evaluate('v=>walkTest.pose(...v)',pose)
            for mode in modes:
                page.evaluate('m=>walkTest.diagnose(m==="projected",m==="full")',mode)
                page.wait_for_timeout(300)
                page.screenshot(path=str(out/f'{label}-{tag}-{mode}.jpg'),type='jpeg',quality=94)
                if label=='final' and tag=='crossing' and mode=='projected':
                    # The deck and footway have no animated lighting or water pixels.
                    def fixed_deck():
                        shot=Image.open(BytesIO(page.screenshot(type='png'))).convert('RGB')
                        return np.asarray(shot.crop((920,540,1640,675))).astype('i2')
                    first=fixed_deck()
                    page.wait_for_timeout(350)
                    delta=abs(first-fixed_deck()).max(axis=2)
                    fraction=float((delta>3).mean())
                    (out/'deck-check.json').write_text(json.dumps(dict(changed_fraction=fraction,
                        max_channel_difference=int(delta.max()),pixels=int(delta.size))))
                    if fraction>.002:
                        raise RuntimeError('The stationary road surface flickers')
        browser.close()
    if label=='final' and (out/'before-crossing-projected.jpg').exists():
        w,h=1080,452
        sheet=Image.new('RGB',(2*w,2*h+56),'#19201f')
        draw=ImageDraw.Draw(sheet)
        font=ImageFont.truetype(str(ROOT/'media/fonts/NotoSansSC-VF.ttf'),28)
        for col,(prefix,title) in enumerate([('before','修正前'),('final','修正后')]):
            draw.text((col*w+18,7),title,fill='#f0ebdc',font=font)
            for row,tag in enumerate(['crossing','car']):
                im=Image.open(out/f'{prefix}-{tag}-projected.jpg')
                sheet.paste(im.resize((w,h),Image.Resampling.LANCZOS),(col*w,56+row*h))
        sheet.save(out/'桥面与汽车修正对照.jpg',quality=93)

if __name__=='__main__':
    capture(sys.argv[1],sys.argv[2:] or ['projected'])
