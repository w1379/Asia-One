# 从一座圆筒到两岸街市

这里的顺序来自制作脚本的输入、输出与镜头设计。可以在同一座城市上对照前后两代的对象、摄影机和材质，也可以只改一个部门，再运行对应检查。工程保留了这些可执行的创作决策；没有完整的逐轮 Agent 对话记录。

| 制作问题 | 源码怎样处理 |
| --- | --- |
| 从水边抬头时，对岸如何延伸到头顶？ | [初版组装](../production/scene.py)从空场景建起外壳、城市、电梯和机位。[城市生成器](../production/city.py)铺设圆筒内壁的土地与楼群，[云体生成器](../production/cloud_field.py)分别写出密度与散射能量。A 机第 499 帧能同时检查内壁曲率、云轴和电梯观察位置。 |
| 远处成片的楼房怎样经得起近看？ | 第二版把 [新宿三块实测数据](../production/v2/prepare_survey.py)转成带摄影 UV 的建筑原型；[街区布置](../production/v2/surveyed_blocks.py)挑选并组合原型。[室内](../production/v2/inhabited_rooms.py)、[住宅](../production/v2/residence.py)和[滨水花园](../production/v2/quay_gardens.py)分别补上窗内空间、近景立面和共享植株。可在单独副本中用 DracoPy 2.2.0、NumPy、Pillow 重做 `python production/v2/prepare_survey.py`，再用素材清单核对产物。 |
| 同一空间改成真 60 帧，模型与摄影怎样分工？ | [第三版构建](../production/v3/build.py)先生成新时间线、相机运动和开片状态，[太阳灯光改造](../production/v3/solar_conform.py)再写入正式第三版。每秒有 60 次原生曝光，时间线 1–1800 对应输出文件编号 00000–01799。两个阶段都能独立打开比较。 |
| 怎么在已有城市中插入一整片可步行街区？ | [市集街区](../production/v3/market_quarter/build.py)先建立公共构件和实例。[南埠](../production/v3/river_ward/build.py)从选区扩展到连通网格，再移除被新街坊取代的旧几何。[局部坐标系](../production/v3/river_ward/common.py)把桥面、街道、岸线的米制测量投回圆筒。[北岸](../production/v3/river_ward/north_front.py)沿用同一水面和桥头，继续细化商埠。 |
| 快艇和镜头如何共用同一片水？ | [船体运动](../production/river_film/seakeeping.py)在四处采样水面，以 120 Hz 积分船体的升沉、纵摇和横摇。[《绿荫行舟》](../production/river_film/build.py)围绕这艘船组织镜头；[《绿荫两岸》](../production/river_city_film/build.py)保留同一条航线，改用钟楼、街市和双塔组织城市剪辑。 |
| 正式七镜与保存的十镜城市剪辑有何区别？ | [城市剪辑检查](../production/river_city_film/inspect_edit.py)逐格检查保存场景里的 900 次曝光。[七镜版原生渲染](../production/river_city_film/folio_master.py)在渲染时从重建的城市和快艇场景取镜，另写新的底片与输入指纹。它保留了改剪后的机位和 Cycles 曝光设置。 |

### 单独检查七镜版的公园钟楼镜头

先完成 `python tools/build.py scenes --through city`。第 52 帧为公园镜头的第一个曝光。从仓库根目录执行：

```powershell
python production/river_city_film/folio_master.py --start 52 --stop 52
```

默认使用 1920 × 1080、16 位 RGB PNG、96 样本上限，底片写入 `cache/river_city_film/folio-native/native/`。这个入口会核对本次重建的输入指纹；改动场景或摄影代码后，用独立的工作副本保留旧底片。用 `python production/v3/release.py plan` 可另行查看超宽幅第三版的原生拍摄计划。
