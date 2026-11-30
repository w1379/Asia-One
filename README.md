# 亚洲一号 / Asia One

在 Blender 的空场景里造一座长 45 公里、内径 8 公里的圆筒城市，再从水边一路拍到失重的轴心。这里收录了 Codex 参与制作时使用的 Python 源码、建模输入和检查工具。你可以只重建第一版拍一张图，也可以沿制作顺序生成绿荫南埠、北岸商埠和两部滨水短片的可编辑场景。[观看作品与全景](https://w1379.com/asia-one/)

Asia One is a procedural Blender reconstruction of the rotating space city in Liu Cixin’s *Death’s End*, the third novel in the *Three-Body Problem* trilogy. Use the Python scripts and source assets to build editable Blender scenes of the cylinder, waterfront districts and bridges. [Blender 3D 资产与场景重建指南 / Asset guide](https://w1379.com/asia-one/blender-assets/)

**在 Bilibili 看成片**

- [GPT-6.2 Astra 重建《三体》亚洲一号太空城](https://www.bilibili.com/video/BV1vVst6eELd/)
- [以防你不知道，GPT-6.2 Astra 的城市建模能力【三体·亚洲一号太空城】](https://www.bilibili.com/video/BV1YtyZzLEpY/)

第一段提示词描述了乘电梯抵达轴心时看到的景象。第二段把镜头拉近，追问楼与楼之间该留多少空间、行人该离镜头多远、一个水果摊该摆在哪里。[阅读两段完整提示词](PROMPTS.md)

![从轴心联廊望向圆筒内壁，人物、舱门与导轨勾勒出失重区的尺度](docs/gallery/axial-gallery.webp)

*轴心联廊。站在失重区的栏杆旁，街道与灯火沿着圆筒内壁围成一圈。*

| 北端船坞 | 《绿荫两岸》开场第一帧 | 快艇驶过鹭汀桥 |
| :---: | :---: | :---: |
| ![接驳船掠过圆筒外壳](docs/gallery/north-dock.webp) | ![快艇近旁的水面、南岸钟楼与横跨两岸的红色拱桥](docs/gallery/luyin-city-opening.webp) | ![快艇从红色拱桥下驶过](docs/gallery/luting-bridge.webp) |
| **南岸公园钟楼** | **双塔天桥** | **市集里的晚市** |
| ![从公园树下望向钟楼与岸边高楼](docs/gallery/park-clock.webp) | ![两位行人走过双塔间的玻璃天桥，桥后可见圆筒内壁和云带](docs/gallery/twin-tower-skybridge.webp) | ![傍晚的市集街道通向两座高楼之间](docs/gallery/evening-market.webp) |

开场、桥下快艇和公园钟楼分别取自《绿荫两岸》DLSS 5 成片的第一帧、15.2 秒和 2.6 秒。双塔天桥取自《南埠黄昏》最终剧照《双塔之间》。七张网页预览合计约 879 KB。[素材署名](THIRD_PARTY.md)

### 从零拍出第 499 帧

在可写的仓库副本根目录用 PowerShell 运行。使用 Blender 5.2 LTS、Python 3.12、FFmpeg 和 FFprobe。Blender 的 Python 负责 `bpy`、OpenVDB 和几何，普通 Python 负责获取素材和混音。如果 Blender 已在 PATH，可略过设置 `BLENDER` 的那一行。

```powershell
$env:BLENDER = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
python -m pip install numpy pillow
python tools/assets.py fetch --first-edition
python tools/build.py prepare --first-only
python tools/build.py scenes --through v1
python tools/build.py preview
```

打开本机生成的 `scenes/Asia One.blend` 即可编辑，`proofs/frame499.png` 是 A 机位的 320 × 150、2 样本 Cycles 检查图。预览默认自动选择计算设备，需要强制 CPU 时设置 `$env:ASIA_CYCLES_DEVICE = 'CPU'`。

### 继续建到绿荫两岸

在刚才的副本里继续运行。全量准备会重算两个云体及五份主线混音。如果直接从全新副本开始，省去场景命令中的 `--from-stage v2`。

```powershell
python tools/assets.py fetch
python tools/build.py prepare
python tools/build.py scenes --from-stage v2 --through city
python tools/build.py check city
```

每一代都写入独立场景。最后打开 `scenes/Asia One - Luyin City.blend` 即可查看城市剪辑和它的摄影机。用 `python tools/build.py list` 查询全部 11 个阶段及原脚本，或用 `--through north` 在北岸精修模型停下。本次完整构建在本地生成约 4.15 GB 的场景，素材、音轨与渲染缓存另计。

| 我想研究 | 入口 |
| --- | --- |
| 运行顺序、设备和中途恢复 | [给 Coding Agent 的工作说明](AGENTS.md) |
| 圆筒几何、实测楼群、街区重建和两次影片改剪 | [创作过程与源码导读](docs/process.md) |
| 立体全景、轴心走廊、摄影集、桌面漫步 | [可选分支](docs/branches.md) |
| 实际跑过哪些检查、与制作原件有哪些差异 | [复现记录](docs/verification.md) |
| 素材作者、许可、外部原件及 SHA-256 | [第三方声明](THIRD_PARTY.md) · [输入清单](manifests/assets.json) |

### 许可与作品来源

原创项目代码及其配套说明采用 [MIT 许可证](LICENSE)。第三方素材、字体和第三方程序按各自条款使用。四个模型或音乐原件在首次准备时从作者站点下载并校验。小说设定来自刘慈欣《三体Ⅲ·死神永生》，本项目为独立创作。使用本仓库的软件许可不授予小说改编权。原电影母版使用过的 NGX / DLSS 专有后期未随库分发，公开渲染以原生 Cycles 为准。
