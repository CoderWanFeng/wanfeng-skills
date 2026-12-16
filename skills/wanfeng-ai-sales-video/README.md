# 晚枫 AI 带货视频（wanfeng-ai-sales-video）

> **用 AI 生成带货视频** —— 不是「卖 AI 产品的视频」。给一个商品链接、几张商品图或一段卖点文字，出一条 9:16 竖屏、24.6 秒、9 场景的**不出镜**带货短片：商品图 + MG 动画卡片 + 逐句 TTS 配音。全程本地零付费。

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
# 1. 填商品信息卡、写 9 句口播稿（模板在 templates/），放到工程根
cp templates/商品信息卡.md <工程>/商品信息卡.md
cp templates/口播稿.md <工程>/口播稿.md

# 2. 校验（无 FAIL 再往下）
python3 scripts/check_sales.py --card <工程>/商品信息卡.md --script <工程>/口播稿.md

# 3. 用 ai-style-video 新建选题.sh 起工程（B 亮色动效 9:16），再换成本 Skill 带货渲染器
#    详见 SKILL.md S4
cp templates/build_sales_bright.py <工程>/MG样片-亮色动效/build_sales_bright.py
rm -f <工程>/MG样片-亮色动效/build_mg_bright.py

# 4. 放 3 张素材：素材-官网截图-HD/主图.jpg、素材-证据图/细节图.jpg、场景图.jpg
# 5. 空跑看检查图 → 出无声底片 → 逐句配音 → 工程根混流（SKILL.md S6–S7）
(cd <工程>/MG样片-亮色动效 && python3 build_sales_bright.py --preview)
(cd <工程>/MG样片-亮色动效 && python3 build_sales_bright.py)
python3 scripts/tts_voice.py --script <工程>/口播稿.md
```

## 目录

```
SKILL.md                     主流程（S1–S8 + Step 00 + 能力边界）
README.md                    本文件
references/
  product-card.md            商品信息卡字段规范、链接抓取失败处理
  script-formula.md          带货五段式、9 场景映射、改写示例
  compliance.md              禁用词、类目红线、逐句自检表
  render-backend.md          复用 ai-style-video + 带货渲染器的确切命令与常见坑
templates/
  商品信息卡.md              唯一事实源模板
  口播稿.md                  9 句模板（含虚构演示占位，75 汉字）
  build_sales_bright.py      带货专用渲染器（9 场景 / 数据驱动 / 24.6s）
  发布包清单.md              交付 checklist
scripts/
  check_sales.py             合规/字数/必填项校验，FAIL 阻断交付
  tts_voice.py               逐句对齐配音（say + ffmpeg，输出 24.60s 口播全轨）
```

## 依赖与复用

- **渲染底层**：`ai-style-video`（晚枫AI动画，v2.3.0+）提供 `新建选题.sh` 工程脚手架与 `mgkit/`（字体 / 画幅 / 重叠检测 / 素材加载）。**画面用本 Skill 自带的 `templates/build_sales_bright.py`**——后端自带的 8 个示例渲染器都是写死的知识类内容，不能直接出带货片。找不到后端会明确报错并给安装指引。
- **环境**：Python 3（标准库 + Pillow，Pillow 随 ai-style-video 的 mgkit 一起满足）、`ffmpeg` / `ffprobe`、macOS `say`（V1 配音，零依赖，非 macOS 自动导出纯文本）。
- **本 Skill 不消耗开放平台额度**，不需要 `MINIMAX_API_KEY`。

## 与其它视频 Skill 的分工

| Skill | 定位 |
|---|---|
| `ai-style-video` | 把一件事讲清楚（知识/资讯 MG 片），本 Skill 的渲染底层与 mgkit 来源 |
| `mograph-pro` | 真人口播 / 数字人混剪 |
| `mograph-vlog` | 随手拍素材自动剪 vlog |
| `wanfeng-digital-human` | 数字人出镜 |
| `wanfeng-ai-model` | 模特换装走秀 |
| **`wanfeng-ai-sales-video`** | **把一个商品卖出去（带货号话术 + 合规闸）** |

## 版本

1.1.0 · 2026-12-16 · 晚枫工作室

- **1.1.0**：新增带货专用数据驱动渲染器 `templates/build_sales_bright.py`（替换后端写死的知识类示例渲染器，自动读商品卡 + 口播稿 + 3 张固定名素材，9 场景按字数占比分配 24.6s）；新增逐句对齐配音 `scripts/tts_voice.py`（按场景起点拼接 24.60s 音轨，超窗自动提速并警告）；修正混流路径（`../../` → 工程根）、通配符 mp4 冲突、TTS 直读 Markdown 的问题；字数口径按实测改为「推荐 ≤80 字 / 单句 ≤12 字（硬上限 125 / 16）」；`check_sales.py` 对齐 24.6s 并新增自然语速 WARN。
- **1.0.0** · 2026-12-01 · 首版
