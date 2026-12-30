# 晚枫 WorkBuddy 加速器

WorkBuddy 越用越慢、越用越占空间时，用它找出**真正的原因**。

不靠猜，先取证。跑一遍只读体检，拿到硬指标，再决定动哪里。

---

## 为什么需要一个专门的工具

WorkBuddy 变慢有五种完全不同的原因，而且它们长得都像「卡」：

| 层 | 典型表现 | 真实原因 |
|---|---|---|
| 系统层 | 点一下卡一下 | 内存满了，整机在换页 |
| 索引层 | 回答前要等 | 工作区有几十万文件，每轮都在比对 |
| 数据层 | 越用越占空间 | 会话产物与缓存堆积 |
| 日志层 | 持续轻微卡顿 | 性能诊断日志每秒在写 |
| 会话层 | 跑任务越跑越慢 | 技能与工具太多，上下文太长 |

**顺序很重要**：系统层没解决时，做应用层优化等于白做。所以这个 skill 强制先看系统层。

---

## 四条铁律

1. **先取证，再下结论** —— 没跑体检不给判断
2. **先摘系统层** —— swap 快满时谁做优化都看不出效果
3. **预演优先** —— 清理脚本默认不删，加 `--apply` 才动手
4. **禁区不碰** —— 数据库、技能、项目、会话历史、密钥一律不动

---

## 怎么用

```bash
# 1. 体检（只读，安全）
python3 scripts/wb_doctor.py
python3 scripts/wb_doctor.py --deep                    # 追加统计工作区文件数
python3 scripts/wb_doctor.py --deep --workspace ~/项目  # 指定工作区

# 2. 预演清理（不删）
python3 scripts/wb_clean.py --old-logs --epoch-markers --caches

# 3. 确认后真删
python3 scripts/wb_clean.py --apply --old-logs --epoch-markers --caches
```

### 体检报告长什么样

```
[系统层]
  物理内存      32.0 GB
  Swap          9.6 GB / 10.0 GB（96%）
  Load Average  7.79（10 核）
  WorkBuddy     15 个进程，常驻 2.2 GB

[索引层]
  file-tree-manifests          64.0 MB（273 个文件）
  当前工作区 /Users/xxx/晚枫工作室
    345776 个文件 / 142.0 GB

[日志层]
  logs 合计 103.4 MB
    renderer.old.log             20.0 MB  error=3670 tick=7414
```

最后是一份按严重度排序的结论，每条都带「现象」和「建议」。

---

## 处置顺序（按性价比）

| 顺序 | 动作 |
|---|---|
| 1 | 关掉同时开着的其他 AI 客户端，把 swap 压回 30% 以下 |
| 2 | 别把几十万文件的大目录当工作区 |
| 3 | 设置 → **存储** → 一键清理缓存；设「任务保留期限」 |
| 4 | 技能只留当前要用的；连接器精简到 80 个工具以内 |
| 5 | 卡的时候新开会话，别在同一个会话里硬撑 |
| 6 | 删掉旧版本 WorkBuddy.app 及其 Library 数据 |
| 7 | 清旧轮转日志 |

第 1、2 条是结构性的，第 6、7 条是保洁性的。**别把顺序做反。**

---

## 清理脚本只碰四类东西

| 类别 | 参数 |
|---|---|
| 旧轮转日志（`*.old.log`） | `--old-logs` |
| 旧日期日志（超过 N 天） | `--old-logs --days 14` |
| 进程残留（`epoch-marker-*.json`） | `--epoch-markers` |
| 浏览器缓存与日志 | `--caches` |

**永不触碰**：`workbuddy.db*`、`binaries`、`blobs`、`projects`、`workspace/sessions`、`file-history`、`skills`、`plugins`、`mcp.json`、任何 Key 文件。

不要 `rm -rf ~/.workbuddy`——里面混着运行时、数据库、账号态、技能、项目历史，只有日志和缓存是可以随便删的。

详细边界见 [`references/cleanup-targets.md`](references/cleanup-targets.md)。

---

## 两个数字陷阱

体检脚本已经处理了，但你自己复核时要知道：

1. **`grep -i error` 会骗人** —— MCP 日志里大量 `"isError":false` 是**成功**响应，含 error 字样。只能认 `"level":"error"`。
2. **`timeout` 在正常日志里也有** —— 渲染进程的 perf tick 每行都带 `raf-batch.fallback.timeout=2`。只在 error 行里统计才算准。

---

## 适用范围

- **平台**：macOS（脚本按 macOS 路径写）。Windows 只能人工照着五层模型查。
- **不适用**：WorkBuddy 报错、打不开、登录不上（那是故障排查）；只想清磁盘不关心快慢（直接去设置里的「存储」）。

---

## 文件结构

```
wanfeng-workbuddy-speed/
├── SKILL.md
├── README.md
├── scripts/
│   ├── wb_doctor.py          只读体检
│   └── wb_clean.py           分级清理（默认预演）
└── references/
    ├── diagnosis.md          阈值推导与日志错误对照表
    └── cleanup-targets.md    可清 / 需确认 / 禁动 三张表
```

---

MIT-0 开源 · 晚枫工作室
