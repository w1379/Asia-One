# 素材来源、署名与许可

根目录 MIT 许可证适用于项目原创代码。下表记录建模输入和随代码使用的其他作品。每个固定输入的相对路径、作者条目、获取方式、字节数及 SHA-256 均在 [素材清单](manifests/assets.json)。从仓库根目录执行 `python tools/assets.py verify --bundled-only` 可核对随包素材。执行 `python tools/assets.py fetch` 可从原提供方补齐两份植物源库和两首原曲，并核对全部输入。只重建第一版时可执行 `python tools/assets.py fetch --first-edition`，仅下载 *Beyond These Walls* 并核对该版本的七个固定输入。

## 实测城市与建筑材料

| 内容 | 来源、改动与许可 |
| --- | --- |
| 东京新宿 326 个建筑原型和十张摄影立面 | 出典：3D都市モデル（Project PLATEAU）東京都23区（2022年度）。日本国土交通省与参与的地方公共团体。项目按 CC BY 4.0 使用。原始 Shinjuku LOD2 3D Tiles 的第 182、184、199 块随包保存在 `media/survey/source/`。处理脚本提取单体、转至局部米制坐标、对齐足迹、缩放纹理并写入 NPZ 和 JPEG，组景时重新布置和照明。保留各模型的地物 ID 以及以下署名。[数据集](https://www.geospatial.jp/ckan/dataset/plateau-tokyo23ku-2022) · [官方条款](https://www.mlit.go.jp/plateau/site-policy/) · [本地许可证](LICENSES/CC-BY-4.0.txt) · [原型清单](media/survey/catalog.json) |
| 两潭住宅和岸边植物 | James Ray Cock 的 *Modular Urban Apartments Facade*、Rico Cilliers 的 *Tree Small 02*、Rob Tuytel 与 Rico Cilliers 的 *Grass Medium 01*，均为 Poly Haven CC0。住宅重新拼装，植物使用原生库共享 LOD1 几何。住宅 glTF 与贴图、两套植物贴图随包。两个植物库在准备素材时从作者站下载，保存在 `media/quay_gardens/` 对应目录。[住宅原件](media/residence/CREDITS.md) · [植物原件与作者](media/quay_gardens/SOURCES.md) · [许可](https://polyhaven.com/license) |
| 岩面和屋面 | Rob Tuytel 的 *Concrete Floor 02*、*Metal Plate 02*、*Bitumen*，Charlotte Baglioni 的 *Granite Tile*，Amal Kumar 的 *Box Profile Metal Sheet*，均为 Poly Haven CC0。项目按实际尺度重排、调色、组合粗糙度与高低信息。逐资产链接在素材清单的 `sources` 表中。[Poly Haven 素材许可](https://polyhaven.com/license) · [本地 CC0 文本](LICENSES/CC0-1.0.txt) |
| 摄影立面 | Lennart Demes / ambientCG，Facade005、010、014、018A、020B 的 2K 摄影图。CC0。建模脚本按楼层调整 UV 与照明。[ambientCG 许可](https://docs.ambientcg.com/license/) |
| 木星圆柱投影 PIA07782 | **NASA/JPL/Space Science Institute**。使用卡西尼号无经纬网版本，建模脚本将摄影明暗用于木星背阳面并重新设色。请保留此影像署名；NASA/JPL/SSI 未为本项目背书。[原图及图注](https://science.nasa.gov/photojournal/cassinis-best-maps-of-jupiter-cylindrical-map/) · [JPL 影像政策](https://www.jpl.nasa.gov/jpl-image-use-policy/) |

适合附在使用新宿数据的衍生作品中的英文署名：

> 3D City Model (Project PLATEAU), Tokyo 23 wards, FY2022, Shinjuku. MLIT, Japan and contributing local public authorities. CC BY 4.0. Selected building meshes and photographs were extracted, reprojected and relit for Asia One.

## 声音

*Beyond These Walls* 与 *Origami* 由 **Scott Buckley** 作曲、录音并以 CC BY 4.0 发布。两首完整 MP3 通过作者提供的原始下载地址取得。使用其音乐制作影片时，项目对片段作了剪切、均衡、声像及增益调整并与画面同步。请在影片简介中写出所用曲名、作者、许可、作者网址与剪辑说明。作者另外说明了与其他媒体同步使用、流媒体重发和音频指纹登记的注意事项。[Beyond These Walls](https://www.scottbuckley.com.au/library/beyond-these-walls/) · [Origami](https://www.scottbuckley.com.au/library/origami/) · [作者使用说明](https://www.scottbuckley.com.au/library/using-this-music/) · [本地许可证](LICENSES/CC-BY-4.0.txt)

六条环境录音均按各录音页列出的 CC0 分发。项目从这些未修改的 WAV 节选、均衡和混合水流、交通与环境人声。[BigSoundBank 许可说明](https://bigsoundbank.com/licenses.html)

| 现场录音 | 创作者 |
| --- | --- |
| [Pontoon, marina](https://bigsoundbank.com/pontoon-marina-s1444.html)、[Boat – Foredeck](https://bigsoundbank.com/boat-foredeck-s0694.html)、[Rowing Quickly](https://bigsoundbank.com/rowing-quickly-s1513.html) | Joseph Sardin |
| [Tram passing #2](https://bigsoundbank.com/tram-passing-2-s3372.html)、[Covered market #1](https://bigsoundbank.com/covered-market-1-s3346.html) | Joseph Sardin 与 Axeline T. |
| [Group of Asian tourists](https://bigsoundbank.com/group-of-asian-tourists-s2677.html) | Pierre Sibanarco |

## 字体、项目图像与程序库

README 的机位图保存在 `docs/gallery/`，由本项目最终剧照和《绿荫两岸》成片画面裁切、缩放并压缩为 WebP。画面涉及的实测楼群与摄影立面的来源及加工方式见上方素材表，这些预览沿用项目图像的授权范围。

- `media/fonts/` 的五份字体来自 Noto CJK 与 Adobe Source Han，保留原文件、家族、版本、原作者和各自版权记录，使用 SIL OFL 1.1。工程的图形和标牌使用这些字体。南埠时刻表分支还保留历史排版对应的 PNG 供复现。[逐文件字体声明](media/font_notices/CREDITS.md) · [完整 OFL](media/font_notices/OFL.txt)
- 三张工程摄影参考图为本项目历版轴心机位的固定图像，供 Blender 界面预览。`media/v3/gallery_deck_grain.png` 是项目使用 ImageGen 生成并选定的地板纹理，重建使用同一 PNG。生成提示和能够复造相同像素的流程未保留。三张南埠海报来自工程的 Pillow 绘图脚本。[河岸图件生成器](production/v3/river_ward/graphics.py) · [时刻表生成器](production/v3/still_folio/draw_timetable.py)
- 项目自制参考图、海报、时刻表与生成纹理随包供复现工程。源码的 MIT 许可不为这些图片、其中的外部素材、项目名称或原著授予独立美术授权。题材源自刘慈欣《三体Ⅲ·死神永生》对亚洲一号的描写，街坊与具体工程由本项目设计。[作品与出版信息](https://read.douban.com/ebook/594929542/)
- 网页查看器随附 Pannellum，版权归 Matthew Petroff 等相应权利人，依据其 MIT 许可分发。桌面漫步前端的 Three.js 由使用者通过 npm 安装，前端打包时保留该版本的许可。[Pannellum 完整声明](web/vendor/pannellum/COPYING) · [Three.js 项目许可](https://github.com/mrdoob/three.js/blob/dev/LICENSE)
