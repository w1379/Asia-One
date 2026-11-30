"""Portable photographic cameras and the on-axis production notes."""
from pathlib import Path
import bpy
from mathutils import Vector


ROOT=Path(__file__).resolve().parents[2]


def attach_print():
    card=ROOT/'media/Camera_reference_II.jpg'
    screen=bpy.data.screens.get('Rendering')
    if screen:
        for area in screen.areas:
            if area.type=='IMAGE_EDITOR':area.spaces.active.image=None
    if not card.is_file():return
    image=bpy.data.images.load(str(card),check_existing=True)
    image.name='Edition II | North transfer gallery, frame 634'
    image.pack();image.filepath='//../media/Camera_reference_II.jpg'
    if screen:
        for area in screen.areas:
            if area.type=='IMAGE_EDITOR':area.spaces.active.image=image
    with bpy.context.temp_override(id=bpy.context.scene):
        if bpy.ops.ed.lib_id_load_custom_preview.poll():
            bpy.ops.ed.lib_id_load_custom_preview(filepath=str(card))


def build():
    s=bpy.context.scene
    cameras=next(c for c in s.collection.children if c.name.startswith('07  |'))
    data=bpy.data.cameras.new('H | The floating observatory')
    data.type='PANO';data.panorama_type='EQUIRECTANGULAR'
    data.clip_start=.0003;data.clip_end=140
    ob=bpy.data.objects.new(data.name,data);cameras.objects.link(ob)
    ob.location=(4.81,-.48,-.11)
    ob.rotation_euler=Vector((1,.055,.009)).to_track_quat('-Z','Y').to_euler()
    ob['Survey position']='X 4.81 km from the north bulkhead; free-floating, close to the axis'
    text=next((t for t in bpy.data.texts if 'Scene notes' in t.name),None)
    if text:
        text.clear()
        text.write('''亚洲一号　第二版 / ASIA ONE

长轴从北端 X=0 延至南端 X=45 公里，半径四公里。三颗聚变光球分别在 X=12.5、22.5、32.5 公里。北端沿径向上行的电梯抵达轴端，楼房和道路向四周伸展。A 机位和电梯相隔数米，乘客的鞋固定在缓冲带上。

30 秒 / 原生摄影时间线 24 fps。第 1–108 格为木星外景，109–264 格为滨水步道，265–372 格为两潭站过桥列车，373–504 格为向上穿行的电梯，505–720 格为轴心观景廊。默认帧 634。小键盘 0 看相机，F12 渲染当前帧。序列编辑器的 Theatrical mix 音轨保存了与五镜一致的立体声总混。审片 MP4 的放映速率是 30 fps。

D 为云轴研究机位，F 为北环换乘桥，P 为单独取景的竖幅海报，H 为自由漂浮全景。按主题展开 Outliner 里的城市、天气、轨道和摄影分组。主体城市使用原生网格和几何节点散布，拆开实例前可先编辑对应的原型。东京新宿测绘的屋顶保留实拍纹理，局部立面按太空城重新设计。实际使用的图片、录音和外部资料见工程资料页。

保持 scenes、media、audio 的目录关系。Cycles 读取 media/axial_cirrus.vdb 内的 density 与 inscatter 两个体积网格。此工程以公里为坐标单位。''')
    attach_print()
    return ob
