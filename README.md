# 短视频爆款分析 · short-video-review

**“假如你第一次刷到这条视频，看到第几秒会划走？”**

把粗剪交给 Codex，它会先看前 5 秒，记下自己期待看到什么，再回看全片，找出最值得提前的一幕。你可以只问开头，也可以让它对比两种剪法，把选中的方案写成带时间码的剪辑表。

[下载 Skill 安装包（ZIP）](https://github.com/sbsbsbbs702-cpu/short-video-review/raw/refs/heads/main/dist/short-video-review.zip) · [安装与使用](#安装与使用) · [查看源码](short-video-review/SKILL.md)

## 效果图

### 观众在哪一秒想划走？

拿介绍这个 Skill 的宣传片做了一次试验。模拟观众在第 8 秒就想走，直到 1 分 47 秒才看到最有说服力的演示。建议把那段演示提前，让人先听一遍删掉重复解说前后的差别。

![审片笔记示例，左侧是宣传片，右侧是模拟首刷判断和分段点评](docs/first-watch.png)

### 具体怎么剪？

另一条片子讲的是用语音指挥 GPT 玩 2048。原片第 5 秒还在讲发布日期。下面这版直接把第 41 秒的游戏画面挪到开头，接着保留现场的方向口令。

![剪辑表按新时间列出原片位置、画面和声音，覆盖前 35 秒](docs/edit-plan.png)

第一张图是将审片意见排成的网页笔记，第二张是对话里的剪辑表。你可以直接让 Codex 输出文字或表格。安装包只含技能文件，不含播放器和示例视频。

## 安装与使用

**让 Codex 安装**　把下面这句话发给 Codex。

```text
请从 https://github.com/sbsbsbbs702-cpu/short-video-review 安装 short-video-review 目录下的 Skill。
```

**手动安装**　解压 [short-video-review.zip](dist/short-video-review.zip)，把整个 `short-video-review` 文件夹放进 `~/.codex/skills/`。确认能找到 `~/.codex/skills/short-video-review/SKILL.md`，再重启 Codex。如果你设置了 `CODEX_HOME`，使用该目录下的 `skills/`。

附上视频或提供本地路径，任选一句试试。

```text
用 $short-video-review 只看前 5 秒。第 2 秒你在等什么？到第 5 秒你还想看吗？先别看后面。
```

```text
用 $short-video-review 审这条粗剪，别读后台数据。给我两个不同的开头，
选一个写成前 10 秒的剪辑表，标出原片时间码、要删的台词和保留的现场声。
```

```text
用 $short-video-review 比较 A、B 两版。哪一版更早兑现了标题的承诺？
如果只能改一刀，你会把哪一幕挪到哪里？
```

## 离线取样与历史对照

想在本地取样，可以在请求里写明“仅在本地取样，不上传原片”。取样需要 Python 3.7+，并能在终端运行 `ffmpeg` 和 `ffprobe`。下面的命令在安装后的 `short-video-review` 目录内运行，每次 `--out` 指向一个尚不存在的目录。

```bash
python3 scripts/offline_review.py "video.mp4" --out opening --opening-only
# 看过开头后，再取全片样本并加看第 16 秒和第 41 秒
python3 scripts/offline_review.py "video.mp4" --out review --at 16 41
```

检查 `manifest.json` 中的 `missing`，再结合抽出的 JPG 画面和可用的 WAV 试听片段审片。取样脚本只负责整理素材，审片意见由能查看这些素材的模型给出。使用云端模型时，提交的样本仍可能发送到云端。

如果手上有同一账号、同类作品在相同时间窗内的自然播放量，还可以算一算过去有多少条达到了目标。

```bash
python3 scripts/baseline.py 800 1200 900 3200 1100
```

这组示例的中位数是 1,100，默认门槛为中位数的 3 倍，即 3,300。5 条里有 0 条达标。这个结果只描述过去的样本。

**如何看待预测**　“想划走”是模拟观感。缺少后台数据时，2 秒和 5 秒累计跳出率、完播率及爆款概率都是主观估计。发布后可用同口径数据复盘。详见[预测与复盘口径](short-video-review/references/forecast.md)和[修改方向与剪辑清单](short-video-review/references/recut.md)。
