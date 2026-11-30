"""Originating artwork for the physical newsstand, bus shelter and exhibition banners."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'media/v3/river_ward'
INK='#193b38'
CREAM='#efe5c8'
RED='#ac492e'
GOLD='#daa652'


def font(size,bold=False,serif=False):
    face='NotoSerifSC-VF.ttf' if serif else 'NotoSansSC-VF.ttf'
    f=ImageFont.truetype(str(ROOT/'media/fonts'/face),size)
    f.set_variation_by_axes([750 if bold else 450])
    return f


def artwork():
    OUT.mkdir(parents=True,exist_ok=True)
    W,H=680,1024
    def title(d,xy,s,size,color,bold=False,serif=False):
        d.text(xy,s,fill=color,font=font(size,bold,serif),anchor='lt')
    im=Image.new('RGB',(W,H),INK)
    d=ImageDraw.Draw(im)
    title(d,(42,40),'航运公所    /    南埠城市档案馆',24,CREAM,True)
    d.line((42,93,638,93),fill=GOLD,width=3)
    title(d,(34,124),'造  埠',127,CREAM,True,True)
    title(d,(45,284),'BUILDING THE SOUTH BANK',26,GOLD,True)
    # Original elevation of the clock house and its copper lantern, drawn as a linocut.
    d.ellipse((85,365,605,885),fill=RED)
    for j in range(10):
        u=100+j*51
        d.line((u,472,u-98,854),fill=GOLD,width=2)
    d.polygon([(64,818),(64,737),(199,737),(199,592),(208,586),(208,520),
               (231,505),(251,462),(271,446),(284,410),(295,446),(314,465),
               (334,505),(356,523),(356,589),(371,595),(371,720),(557,720),
               (605,748),(605,819)],fill=INK)
    d.polygon([(214,513),(244,474),(281,449),(318,478),(343,513)],fill=GOLD)
    d.rectangle((208,531,355,538),fill=CREAM)
    d.ellipse((242,551,314,623),outline=CREAM,width=5)
    d.line((280,560,280,588,299,598),fill=CREAM,width=4)
    for x in range(78,605,26):
        d.rectangle((x,753,x+12,804),fill=GOLD)
    for y in (718,739,816,826):
        d.line((54,y,623,y),fill=CREAM,width=4)
    title(d,(43,865),'河岸建筑图纸展',46,CREAM,True,True)
    title(d,(45,954),'钟楼东厅     每日 09.00 — 18.00',23,GOLD)
    im.save(OUT/'exchange.png')

    im=Image.new('RGB',(W,H),'#e9dbbb')
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,16),fill=RED)
    title(d,(32,39),'绿 荫 晚 报',86,INK,True,True)
    title(d,(39,149),'LUYIN EVENING POST   ·   南埠版',19,INK,True)
    d.rectangle((31,190,647,196),fill=INK)
    title(d,(31,225),'桥港路通往两岸',47,INK,True,True)
    title(d,(33,295),'清晨第一班环线车抵达航运公所站',22,INK)
    d.rectangle((33,349,647,616),fill='#8aa49a')
    for j,(x,w,h) in enumerate(((34,69,89),(105,39,131),(146,77,105),(222,58,155),
                               (280,68,96),(348,46,132),(395,80,101),(476,60,97),(538,108,75))):
        d.rectangle((x,520-h,x+w,520),fill=('#496961','#5c796f')[j%2])
        for xx in range(x+6,x+w-4,10):
            d.line((xx,527-h,xx,510),fill='#b4b99d',width=2)
    d.rectangle((33,525,647,616),fill='#507d76')
    d.line([(37,523),(337,518),(646,530)],fill=CREAM,width=10)
    for x in range(62,576,5):
        t=(x-62)/515
        z=520-112*4*t*(1-t)
        d.line((x,z,x+4,z),fill=RED,width=7)
        if x%45==17: d.line((x,z,x,522),fill=RED,width=3)
    title(d,(33,641),'城市生活',30,RED,True)
    d.line((32,689,647,689),fill=INK,width=3)
    body=(('南埠的新展厅','老图纸上的钟楼','看见早期水务工程','河岸新开阅览室','本报城市组'),
          ('午间的交易市场','粮行与茶室延时','晚市增设公共餐桌','市集里的小书亭','街区通讯'),
          ('乘环线去河边','桥头步道的树荫','从公所走到水边','渡口公园开放日','绿荫观察'))
    for i,col in enumerate(body):
        x=34+i*207
        for j,line in enumerate(col):
            title(d,(x,724+j*44),line,20 if j else 23,INK,j==0,True)
        if i: d.line((x-9,717,x-9,948),fill='#9b967f',width=2)
    title(d,(34,979),'住区印务合作社        南埠发售处',15,INK)
    im.save(OUT/'evening-post.png')

    im=Image.new('RGB',(W,H),'#a24130')
    d=ImageDraw.Draw(im)
    title(d,(45,43),'城市环线    /    CIRCULAR',28,CREAM,True)
    title(d,(29,119),'06',204,CREAM,True)
    title(d,(48,369),'桥 港 路',77,CREAM,True,True)
    for i,(n,en) in enumerate([('航运公所','TIDE EXCHANGE'),('南埠桥','SOUTH BANK BRIDGE'),
                              ('绿荫渡口','LUYIN LANDING'),('东岸工场','EASTBANK WORKS')]):
        y=528+i*99
        if i<3:d.line((70,y+8,70,y+106),fill=GOLD,width=8)
        d.ellipse((53,y-9,87,y+25),fill=CREAM)
        title(d,(113,y-17),n,34,CREAM,True)
        title(d,(115,y+30),en,17,CREAM)
    title(d,(45,956),'南埠交通    SOUTH BANK TRANSIT',22,CREAM)
    im.save(OUT/'circular.png')


if __name__=='__main__':
    artwork()
