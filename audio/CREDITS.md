# 亚洲一号 · 电影声音

**发布影片时可直接使用以下配乐署名。** 作曲家要求发布到 YouTube 时将署名同时放入视频简介。

“Beyond These Walls” by Scott Buckley, released under Creative Commons Attribution 4.0 International. This film uses an edited excerpt with EQ, gain automation and reverb. [Scott Buckley’s music library](https://www.scottbuckley.com.au/library/beyond-these-walls/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## 素材与改编

| 本地源文件 | 创作者与录音 | 用在本片的声音 | 来源与许可 |
| --- | --- | --- | --- |
| `sources/Scott_Buckley_Beyond_These_Walls.mp3` | Scott Buckley，《Beyond These Walls》 | 作者官网完整混音的 06:00.80 至 06:24.80，按四个镜头调整频段、声像宽度、音量及尾响 | [作者页](https://www.scottbuckley.com.au/library/beyond-these-walls/) · [原始 MP3](https://www.scottbuckley.com.au/library/wp-content/uploads/2021/05/sb_beyondthesewalls.mp3) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `sources/Pontoon_Marina.wav` | Joseph Sardin，《Pontoon, marina》，法国多维尔码头双麦 ORTF 录音 | 取 42.10 秒起的一段水面涟漪，裁切并均衡处理 | [录音页](https://bigsoundbank.com/pontoon-marina-s1444.html) · [原始 WAV](https://bigsoundbank.com/UPLOAD/bwf-en/1444.wav) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `sources/Pedestrian_Voices.wav` | Pierre Sibanarco，《Group of Asian tourists》，法国卢尔德广场立体声外录 | 取 0.67 秒起的一段交谈，保留人群穿过画面的移动感 | [录音页](https://bigsoundbank.com/group-of-asian-tourists-s2677.html) · [原始 WAV](https://bigsoundbank.com/UPLOAD/bwf-en/2677.wav) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `sources/Tram_Passing_02.wav` | Joseph Sardin 与 Axeline T.，《Tram passing #2》，巴黎有轨电车，Neumann KM184 双麦 ORTF 录音 | 取 1.71 秒起的驶过声，降低高频，将车辆置于行人与水岸后方 | [录音页](https://bigsoundbank.com/tram-passing-2-s3372.html) · [原始 WAV](https://bigsoundbank.com/UPLOAD/bwf-en/3372.wav) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |

电梯的牵引电机、双击式导轨接缝、制动释放、空气流动及两声站点提示音均为本作原创合成。近场车厢和远场大厅使用不同的立体声反射时间与衰减。

## 重建后的交付与使用

四份 WAV 均为 48 kHz、24-bit PCM、立体声，长度严格为 1,152,000 采样帧，即 24.000 秒或 576 格 24 fps 画面。将任一轨从影片第 1 格开始摆放。

| 文件 | 内容 |
| --- | --- |
| `master.wav` | 最终立体声混音。综合响度 −18.1 LUFS，真峰值 −2.67 dBTP，响度范围 13.3 LU |
| `music.wav` | 配乐剪辑、自动化与音乐尾响 |
| `ambience.wav` | 滨水人群、涟漪、电车和轴心廊内空气 |
| `effects.wav` | 站点提示、电梯机械、接缝、气压释放及空间回声 |

三根分轨均保留最终混音增益。以 0 dB 增益同步叠加，即可重建总混，逐采样复核的最大量化误差为 2 个 24-bit 最低有效位单位。影片顺序为 0–5 秒木星与站体外景、5–11 秒滨水生活、11–16 秒攀升、16–24 秒轴心。开头的外景以配乐入场，水岸在切入前约三格响起。

`mix.py` 保留源剪辑点、生成程序、声像与调音曲线。可使用已有的 Python、NumPy 和 FFmpeg 在此目录重新生成四轨。源文件来自上表链接，下载于 2026-11-18。
