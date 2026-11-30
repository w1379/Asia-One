# 在本机重建 Asia One

- 以仓库根目录为工作目录，保持 `production`、`audio`、`media` 和生成的 `scenes` 相邻。部分部门按对象名、上游场景文件名和帧号工作。一个阶段使用一个新的 Blender 进程。所有命令均可由人或 Coding Agent 执行，不用 AI 服务密钥。
- 首先确认 `python --version`、`ffmpeg -version`、`ffprobe -version` 和实际 Blender 路径。主线测试使用 Windows 11、Blender 5.2.5 LTS 和 Python 3.12。保留 Blender 自带的 Python、NumPy、OpenVDB、Cycles 和 glTF 导入器。普通 Python 需要 NumPy，图件处理用 Pillow。可以在用户自己的虚拟环境中安装。
- 先执行 `python tools/assets.py verify --bundled-only`，再用 `python tools/assets.py fetch` 获取外部原件。离线机器可从已准备好的副本复制清单中标为 `download` 的四个文件到相同相对路径，再执行 `python tools/assets.py verify`。哈希不一致时查看清单中的作者页和版本，保留本地差异进行排查。
- 标准环境变量为 `BLENDER`（可执行文件的路径）和 `ASIA_CYCLES_DEVICE`（例如 `CPU` 或 `OPTIX`）。先用常规 Cycles 出一帧确认设备。主线无需桥接程序、远程节点或专用后期。
- `python tools/build.py list` 列出每一阶段实际运行的脚本。`prepare` 重新生成指定云体和混音。用 `scenes --from-stage <阶段> --through <阶段>` 接已有的上游成果，指定范围内的目标文件必须尚未存在。直接调用原制作脚本可能覆盖同名输出，试验优先使用独立工作副本。
- 用 `python tools/build.py check v2`、`check v3`、`check districts`、`check south`、`check river` 或 `check city` 核对已生成场景。先看最早的非零退出码及其对应阶段。普通模型检查不必渲染整部影片。
- 建模单位为公里，原点在圆筒北端，南端在 X = 45，内半径为 4。街区、桥、船和电梯常以米建立局部网格或动画，然后映射到公里场景。保留随机种子、米制局部坐标和上游集合命名有助于逐步对照。
- 修改输入时同时维护对应的署名和摘要。生成的场景、逐帧缓存、本地下载的植物库和音乐属于本地工作文件。分发这份源码时保留 [素材声明](THIRD_PARTY.md)。
