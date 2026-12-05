# 横版长视频工程骨架（分类 2）

给一条已经有声音和字幕的口播 / 录屏，做 3–15 分钟的 16:9 无人出镜长片。完整方法见
[`参考/横版长视频.md`](../参考/横版长视频.md)，这里只放可直接跑的最小骨架。

## 用法

```bash
bash 新建横版长视频工程.sh "我的长片" ~/某个目录
cd "~/某个目录/我的长片/剪辑过程/mograph-task-01"
python3 src/render_longform.py plan
python3 src/render_longform.py stills 0.3,5.0,12.0
python3 src/render_longform.py full            # 输出/成片.mp4
python3 src/render_longform.py audit 输出/成片.mp4
```

`scenes.json` 是唯一的内容入口：一个场景一个语义段，`start`/`end` 首尾相接，
`kind` 选 `stat / bars / steps / quote / panels / key`。正式使用时按删减并重定时后的
字幕逐句填，参数从当句口播里抽，不要照抄示例数字。

渲染依赖 Pillow（本机用 `~/.workbuddy/binaries/python/envs/default/bin/python3`；
报 `No module named 'PIL'` 是解释器用错了，不是缺包——换个装了 Pillow 的 python3
也行，`pip3 install pillow`）。

## 骨架已经做了什么

- 1920×1080 / 30fps；`--ss 2` 超采样（静帧默认 2，全片默认 1）。
- 左标题栏 + 右主体卡 + 底部步骤条 + 居中字幕条 + 进度线。
- 六种卡片：大数字滚动、柱状增长、步骤逐条、引语打字、左右对比、要点打勾。
- **场景内子拍 `beats`**：`[{"at": 1.5, "text": "…"}, …]`，按拍追加脚注，并触发整卡一次
  轻呼吸（alpha 14 / 0.4s）——这是过「单一画面 ≤1.5s 静止」闸的最小手段，正式片子按拍换内容。
- **卡片底部声音天际线 + 播报游标**：游标按场景进度从左到右，语义是「这句播到哪」。
  天际线现在是多频正弦占位，正式工程换成原声 RMS（`speech-level.npy`）逐帧高度。
- `plan` 校验接缝与空场；`full` 拒绝覆盖已有成片；`audit` 出节拍数据（最长静止 / 超 3s 段 / 帧差）。
- 示例自身已过闸：21.6 秒成片，`audit` 实测最长静止 1.12s、超 3s 静止段 0（阈值 0.6 @ 8fps，取卡片区）。

## 骨架没有做（正式工程要补）

- 删减脚本、cues 重建、真实语音包络、并行分段渲染、逐场抽帧联络表、封面脚本。
  这些按 [`参考/横版长视频.md`](../参考/横版长视频.md) §3、§7、§8 补。
- 示例文案只用于看版式与节奏，不是可发布内容。
