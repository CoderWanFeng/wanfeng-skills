# 晚枫 AI 带货视频（wanfeng-ai-sales-video）

> **用 AI 生成带货视频** —— 不是「卖 AI 产品的视频」。给一个商品链接、几张商品图或一段卖点文字，出一条 9:16 竖屏、24–25 秒、9 场景的**不出镜**带货短片：商品图 + MG 动画卡片 + TTS 配音。全程本地零付费。

## 它能干什么

| 输入 | 输出 |
|---|---|
| 商品链接 / 商品图 / 卖点文字 | 有声 MP4 + 无声底片 + 检查图 + 重叠检测报告 |
| — | 商品信息卡（唯一事实源）+ 9 句口播稿 + 封面 + 发布包清单 |
| — | 广告法合规自检表 |

## 它不干什么

- 不做真人出镜、数字人、逐字字幕精修、投流、上架、客服话术（需要时转 `mograph-pro` / `wanfeng-digital-human`）
- 不接药品、医疗器械、保健食品、医美、金融、法律、烟草类目
- 不虚构价格、优惠、销量、评价、资质；不承诺转化率

## 快速开始

```bash
# 1. 填商品信息卡（模板在 templates/）
cp templates/商品信息卡.md <工程>/商品信息卡.md

# 2. 写 9 句口播稿，然后校验
python3 scripts/check_sales.py --card <工程>/商品信息卡.md --script <工程>/口播稿.md

# 3. 校验无 FAIL 后，按 SKILL.md 的 S4 起复用 ai-style-video 渲染
```

## 目录

```
SKILL.md                     主流程（S1–S8 + Step 00 + 能力边界）
README.md                    本文件
references/
  product-card.md            商品信息卡字段规范、链接抓取失败处理
  script-formula.md          带货五段式、9 场景映射、改写示例
  compliance.md              禁用词、类目红线、逐句自检表
  render-backend.md          复用 ai-style-video 的确切命令与常见坑
templates/
  商品信息卡.md              唯一事实源模板
  口播稿.md                  9 句模板（含虚构演示占位）
  发布包清单.md              交付 checklist
scripts/
  check_sales.py             合规/字数/必填项校验，FAIL 阻断交付
```

## 依赖与复用

- **渲染后端**：`ai-style-video`（晚枫AI动画，v2.3.0+）。本 Skill 不自带渲染器，找不到后端会明确报错并给安装指引。
- **环境**：Python 3（标准库即可跑校验）、`ffmpeg` / `ffprobe`、macOS `say`（V1 配音，零依赖）。
- **本 Skill 不消耗开放平台额度**，不需要 `MINIMAX_API_KEY`。

## 与其它视频 Skill 的分工

| Skill | 定位 |
|---|---|
| `ai-style-video` | 把一件事讲清楚（知识/资讯 MG 片），本 Skill 的渲染后端 |
| `mograph-pro` | 真人口播 / 数字人混剪 |
| `mograph-vlog` | 随手拍素材自动剪 vlog |
| `wanfeng-digital-human` | 数字人出镜 |
| `wanfeng-ai-model` | 模特换装走秀 |
| **`wanfeng-ai-sales-video`** | **把一个商品卖出去（带货号话术 + 合规闸）** |

## 版本

1.0.0 · 2026-12-01 · 晚枫工作室
