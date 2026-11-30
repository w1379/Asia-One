# 从主线继续建模、摄影与漫步

这些分支读取由主线搭建的场景。先按 [项目首页](../README.md) 准备素材并生成第三版或北岸。所有示例从工作副本根目录执行。每次打开一个新 Blender 进程，避免同名模块和机位状态影响下一项。

以下 PowerShell 示例使用已安装 Blender 5.2 和可导入 Pillow 的主机 Python。Blender 未加入 PATH 时，把 `$b` 设为本机可执行文件。需要指定 CPU 时设置 `$env:ASIA_CYCLES_DEVICE = 'CPU'`。

~~~powershell
$b = (Get-Command blender -ErrorAction Stop).Source
$py = (Get-Command python -ErrorAction Stop).Source
$v3 = 'production/v3'
$edition = 'scenes/Asia One - Edition III.blend'
$quay = 'scenes/Asia One - Luyin North Quay.blend'
function Run([string]$exe, [string[]]$argv) {
    & $exe @argv
    if ($LASTEXITCODE -ne 0) { throw "Failed ($LASTEXITCODE) $exe $argv" }
}
function Shot([string]$scene, [string]$script, [string[]]$options = @()) {
    $argv = @('-b','--factory-startup','--disable-autoexec',$scene,'--python-exit-code','3','-P',$script)
    if ($options.Count) { $argv += '--'; $argv += $options }
    Run $b $argv
}
~~~

## 轴心联廊

导向屏由 Pillow 使用随包字体绘制。甲板读取 `media/v3/gallery_deck_grain.png` 的固定纹理。其余机舱、导轨、控制台、舱门和信号灯在 Blender 中生成。新设的 `--model-only` 保存原 4:3 摄影机位的可编辑模型，方便直接进入联廊的下一轮建模。

~~~powershell
Run $py @('-B',"$v3/draw_gallery_wayfinder.py")
Shot $edition "$v3/gallery_still.py" @('--refined','--model-only')
Shot 'scenes/Asia One - Axial Gallery Refined.blend' "$v3/gallery_aisle_render.py" @('prepare')
~~~

两个步骤分别生成 `scenes/Asia One - Axial Gallery Refined.blend` 和 `scenes/Asia One - Axial Gallery Aisle.blend`。首次执行时两个目标都应为空。控制台叠印、旧展览母图与专用后期的最终合成不在此流程内。

## 原生剧照与立体全景

~~~powershell
Shot $edition "$v3/still_folio/render.py" @('piling','--check')
Shot $quay "$v3/still_folio/quay_edition.py" @('park_entry','proofs/park-entry.png','--proof')
foreach ($eye in 'left','right') {
    Shot $edition "$v3/vr360/render_eye.py" @('escort',$eye,'1024')
}
Run $py @('-B',"$v3/vr360/package.py",'escort','1024')
~~~

第一条核对两潭铁路桥机位，第二条实际渲染南埠公园试片。第一组摄影集可将 `--check` 换成 `--output proofs/piling.png` 生成 16 位原生剧照。晚茶使用源码目录随附的原版纸质时刻表 PNG。可选 `draw_timetable.py` 会用 Noto 重绘到 `proofs/v3/still_folio`。原版使用工作站的 Arial Bold，两种排版略有差异。可以用 `--font` 指定读者自有的授权字体。

全景左、右眼分别使用 Cycles 球面立体、64 mm 瞳距，底片在 `cache/v3/quest360/<眼宽>/<机位>/<眼别>`。拼合器从 1024 到 16384 接受 1024 整数倍的眼宽，输出上左下右 JPEG 到 `release/亚洲一号 - 成片与图片/Quest 3 · 立体全景`。高分辨率作业复用已有区块。变更模型、灯光或设置时，换新工作副本或移走对应机位的旧区块。

| 需要的本地场景 | 代表机位 |
| --- | --- |
| Edition III | `escort`、`freight`、`gallery`、`tea`、`bridge` |
| City Districts | `market_detail`、`book_arcade`、`crossing_detail` 等，两眼均用同一份街区新版 |
| Axial Gallery Aisle | `gallery_aisle` |
| Luyin North Quay，第 948 帧 | `quay03`、`quay09`、`quay10`、`quay11` 及各自的 `_no_mist` 版本 |

北岸常规全景的拼合器会用同机位的单目全景核对方向。先执行 `Shot $quay "$v3/river_ward/panoramas.py" @('03')` 生成该机位的完整 3072 × 1536 参考图。做其他机位时替换编号。北岸 8K 及以上拼合还要求同一机位 2048 眼宽的两张试片，包括无雾版。渲染一整组单目图后，可以执行 `python -B production/v3/river_ward/pano_viewer/serve.py`，在本机 13791 端口查看。

`web/build_stations.py` 可在 Blender 后台单独执行，从 Edition III、联廊通道和北岸场景导出 8 个摄影站的初始朝向及相互方位。`web/build_tiles.py` 可以从 `package.py` 生成的 16K 原生双目 JPEG 构建网页立方体瓦片。脚本内声明 NumPy、OpenCV 与 Pillow 依赖，例如 `uv run web/build_tiles.py axis` 处理轴心站。输出位于 `web/dist/asia-one/assets`，公开目录只提供摄影数据导出、瓦片和南埠单目预览代码。原站的成品、发布配置、访问控制和专用后期版图片不随附。

## 北岸桌面漫步

此分支将第 948 帧的求值网格转换为米制 WebGL 单元。几何出口单独可用。完整前端还要计算地面、光照和受遮挡约束的摄影纹理。安装主机 Python 3.12、下列 Python 包和 Node/npm 后，从新缓存按顺序执行。Chromium 浏览器可打开最终包，自动 QA 另需 Playwright 可调用的 Google Chrome。

~~~powershell
$walk = "$v3/river_walk"
$cache = 'cache/v3/river_walk'
Run $py @('-m','venv',"$cache/venv")
$wp = "$cache/venv/Scripts/python.exe"
Run $wp @('-m','pip','install','numpy','scipy','embreex','pillow','OpenEXR','playwright')
Run (Get-Command npm.cmd -ErrorAction Stop).Source @('install','--prefix',"$cache/tools",'--no-package-lock','three@0.187.0')
Shot $quay "$walk/geometry.py"
Shot $quay "$walk/probes.py"
Shot $quay "$walk/facades.py"
Run $wp @('-B',"$walk/prepare.py",'depth','lod','ground','route')
Run $wp @('-B',"$walk/visibility.py")
Run $wp @('-B',"$walk/lighting.py")
Run $wp @('-B',"$walk/draw_groups.py")
$env:ASIA_WALK_BEAUTY = '1'
try { Shot $quay "$walk/probes.py" @('horizon','market','north','embankment') }
finally { Remove-Item Env:ASIA_WALK_BEAUTY -ErrorAction SilentlyContinue }
Run $wp @('-B',"$walk/package_walk.py")
Run $wp @('-B',"$walk/check_walk.py",'--package','--views','market','north','--route')
~~~

成包输出 `release/亚洲一号 - 成片与图片/绿荫两岸 · 桌面漫步`，其中的 `serve.py --open` 启动本地浏览器。Three.js 按原制作版本安装并随其 MIT 许可证复制入包。改变场景后使用新缓存，尤其应避免沿用旧深度图或已经分组的网格。

## 验证范围

在独立工作副本内，以 Blender 5.2.5 LTS 打开**用本公开版源码新生成的第三版与北岸场景**，得到以下结果。

- 精修轴心和通道两级模型均已生成。四个剧照入口 `piling`、`works`、`evening_tea`、`breakwater` 完成机位与道具配置。`piling` 为第 740 帧、29 mm、3072 × 3840。
- 实际拍摄 `escort` 左右眼各 1024 × 512，通过 1024 × 1024 JPEG 的眼序与格式验收。北岸 `park_entry --proof` 使用 28 mm、20 样本，输出 683 × 427 的 16 位 RGB PNG。
- 北岸漫步几何出口生成 728 格、10,194,194 个三角形。8 个网页摄影站各导出 7 个目标方位。

另以审计时独立重建的北岸场景测试漫步的中间步骤：导出 7 组外墙与印刷品 UV 图件；重拍远景与滨水步道辐射、深度；生成中远景网格和光照体；找到市集至北岸 545.2 米连续地面路径。本次分支验收尚未跑完整套探针、完整 16K 瓦片与全部剧照，亦未重跑整套浏览器性能测试。
