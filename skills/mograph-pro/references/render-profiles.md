# 两档渲染（draft / final）

> **目的**：改版式时 20 秒看一版，别每次都等全片。
> 默认顺序：**draft 样片 → 用户确认 → final 全片**。C 步之前不许进 D 步（W1）。
> 参数由 `scripts/render_profile.py` 统一给出，渲染器 import 或读 CLI 的 JSON，别在每期工程里各写一套。

## 参数表

| 项 | `draft`（草稿档） | `final`（成片档） |
|---|---|---|
| 渲多少 | **5–10 秒样片**（默认 8 秒，用户可指定） | 全片 |
| 帧数 | `min(round(8*fps), total_frames)` | `total_frames` |
| 编码 | `libx264 -preset veryfast -crf 22` | `libx264 -preset veryfast -crf 18`（母版可 `-crf 18`，发布版沿用） |
| 超采样 | **保持当前画布的 S，不改** | 保持；S=2 时收尾必须 `cv2.INTER_AREA`（W27） |
| 静帧 | 4 张，逐张读图 | 每场景抽帧 + contact sheet，逐张读图（W5） |
| 终检 | 跳过全片终检 | 全做 |
| 响度归一 | 跳过 | 两遍法 `loudnorm`（W6） |
| 封面 | 跳过 | 做（Step H） |
| 产物落点 | `/tmp/mg-qc/<工程名>/` | `<选题根>/发布包/` |
| 典型耗时 | 8 秒片子约 **3–8 秒** | 1080×1920 / 30fps：S=1 约 1 分钟，S=2 约 1–2 分钟（W27 优化后） |

## 硬约束

1. **draft 不改设计令牌、不改 CANVAS、不改 S、不改配色**，只缩短时间轴。样片和成片必须是同一套画面语言，否则确认了也白确认。
2. **final 前必须 draft 通过 + 用户确认**；动画优先支线还要过阶段闸（W21）。
3. **S=2 工程收尾禁用 PIL `LANCZOS`**，一律 `cv2.INTER_AREA`（无 cv2 时 PIL `BOX`），见 `wanfeng-path.md` §3.2 / W27。
4. **中间帧一律写 `qc_dir()`**（`/tmp/mg-qc/<工程名>/`）。交付目录只留：成片、封面、`scene-plan.json`、语义效果对照表、交接文档。校验帧 / 过程帧 / contact sheet / draft 样片都不进发布包。
5. 跑完 draft 先 `ffprobe` 验帧数与时长，别拿 moov 缺失的废片给人看（W9）。

## 用法

```bash
# 拿这一档该用的参数（输出 JSON，可直接给渲染器或 Agent 读）
python3 scripts/render_profile.py \
  --profile draft --project "三不接" --total 3765 --fps 30 --w 1080 --h 1920

# 换成 final
python3 scripts/render_profile.py \
  --profile final --project "三不接" --total 3765 --fps 30 --w 1080 --h 1920
```

渲染器接入（三不接 / 08 二期已接，新工程照抄）：

```python
import sys
sys.path.insert(0, '<skill>/scripts')
from render_profile import plan, qc_dir, ffmpeg_cmd

p = plan('draft', total_frames=NFRAMES, fps=FPS, w=W, h=H, project='<工程名>')
# p = {profile, frames, start_sec, end_sec, crf, preset, qc_frames, qc_root, out_dir,
#      skip_loudnorm, skip_cover, skip_full_qc, ffmpeg: [...]}
cmd = ffmpeg_cmd(p, out=some_mp4)
```

## 为什么这样分

实测（Apple M5）：渲染 16–57 ms/帧、x264 编码 175 fps，**真正贵的是「改一句 → 重渲全片 → 再改」的循环**。
把最常跑的那一环压到 8 秒样片，比优化算法更能让整条流程变快。
S=2 的老工程若还在用 LANCZOS 收尾，会慢到 4–6 分钟 —— 先按 W27 改一行，再谈两档。
