# 亚洲一号 · 第二版 30 秒立体声混音

所有 WAV 均为双声道、48 kHz、24-bit 线性 PCM，精确长 1,440,000 个双声道采样帧，对应 24 fps 的 720 格。将所用轨道的起点对齐影片第 1 格。运行本目录的混音脚本后，可在剪辑软件中载入生成的 `master.wav`。四根分轨以 0 dB 对齐叠加，也能逐采样重建同一总混。

| 画面 | 起始格 | 声音 |
| --- | ---: | --- |
| 木星阴影，0.0–4.5 秒 | 1 | 暗部的低音和渐进的弦乐；水声在画面切入前 0.16 秒从右侧出现 |
| 滨水公共空间，4.5–11.0 秒 | 109 | 近处水波、广场上穿行的交谈、沿对岸移动的低速电动船 |
| 两潭钢拱桥，11.0–15.5 秒 | 265 | 高架桥面下较远的水声；左向右行驶列车的车轮、轨缝及钢构反射 |
| 电梯上升，15.5–21.0 秒 | 373 | 车厢的牵引机、变速导靴、最后一次接缝和气压缓冲 |
| 轴心银日，21.0–30.0 秒 | 505 | 管弦乐起音对齐 21.000 秒，余音逐渐让出廊内空气；最后一秒总混 RMS 约 −56.2 dBFS |

## 署名

可用于随片说明及公开发布时的视频简介：

**“Beyond These Walls” by Scott Buckley, released under CC BY 4.0. Edited, equalized, spatially balanced and synchronized to picture for *Asia One*.** [Scott Buckley’s music library](https://www.scottbuckley.com.au/library/beyond-these-walls/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

| 原始素材 | 使用方式 | 作者和许可 |
| --- | --- | --- |
| [Beyond These Walls](https://www.scottbuckley.com.au/library/beyond-these-walls/) | 官网立体声完整混音，以 05:52.952667 为源入点；高潮中约 06:13.953 的起音与轴心镜头相合。调整均衡、声像宽度、增益和尾响 | Scott Buckley，CC BY 4.0 |
| [Pontoon, marina](https://bigsoundbank.com/pontoon-marina-s1444.html) | 分别从 40.64 秒、64.30 秒处取法国多维尔水面的两段 ORTF 录音，表现低位水岸和桥面上的不同距离 | Joseph Sardin，[CC0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [Group of Asian tourists](https://bigsoundbank.com/group-of-asian-tourists-s2677.html) | 从 1.29 秒起取 6.84 秒广场人声，保留行人经过时的原始左右位移 | Pierre Sibanarco，CC0 |
| [Tram passing #2](https://bigsoundbank.com/tram-passing-2-s3372.html) | 从 1.74 秒起取巴黎电车的外录，保留音高、缩短时长，并随两潭桥的列车设置声像与钢拱反射 | Joseph Sardin、Axeline T.，CC0 |

小艇电动推进器、轮轨接缝与桥体模态、导靴、升降牵引机、气压缓冲、廊内气流以及各处的立体声混响均由本项目合成。车轮声依据场景模型中的 20.43 米车间距和四根车轴的位置编排。作者要求将配乐用于 YouTube 视频时，同时将配乐署名写入简介。出处及授权说明见[作曲家原页](https://www.scottbuckley.com.au/library/beyond-these-walls/)与 [BigSoundBank 许可页](https://bigsoundbank.com/licenses.html)。

## 分轨与校验

| 文件 | 包含内容 |
| --- | --- |
| `master.wav` | 可与最终画面直接封装的立体声混音 |
| `music.wav` | 全曲剪辑、自动化及音乐余响 |
| `waterfront.wav` | 近处水面、行人、小艇以及钢桥下的远处水声 |
| `railway.wav` | 移动列车、轨缝、钢构与桥下反射 |
| `lift_and_gallery.wav` | 电梯驱动、导轨、缓冲器和轴心空气 |
| [mix.py](mix.py) | 可重建全部轨道的工程脚本，依赖 Python、NumPy 和 FFmpeg |
| `measurements.json` | 总混、分段响度、相位、声道折叠、真实 PCM 样本数、源文件与交付 WAV 的 SHA-256 |

最终 PCM 总混为 **−18.14 LUFS-I、−1.81 dBTP，LRA 17.3 LU**。左右声道相关系数为 +0.435，合并为单声道的 RMS 差为 −1.443 dB。按半秒检查高于 −65 dBFS 的片段，最低相关系数为 +0.028，最大的单声道 RMS 衰减为 2.894 dB。四份磁盘分轨重新解码并按整数相加，与总混的最大误差为 0 LSB。总混首尾采样都为零。另用 FFmpeg 以 AAC 320 kb/s 做独立封装测试，读回为双声道 48 kHz、30.000 秒、−18.21 LUFS-I、−1.82 dBTP。以上均为解码和信号测量，未作监听室人工听审。

从此目录运行 `python mix.py` 即可重建。保留同级上层的 [sources](../sources) 目录。原素材名称、剪辑点、随机种子、混响脉冲生成、轨道声像和可选反打方向均存于脚本。
