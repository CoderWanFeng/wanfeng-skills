---
name: "wanfeng-workbuddy-speed"
display_name: 晚枫 WorkBuddy 加速器
display_name_en: WanFeng WorkBuddy Speed
description: "排查并解决 WorkBuddy 变慢、卡顿、占空间的问题。按「系统层 → 索引层 → 数据层 → 日志层 → 会话层」五层取证，先跑只读体检脚本拿到硬指标（swap 占用、Load Average、进程内存榜、~/.workbuddy 体积排行、日志报错量、工作区文件数、技能与工具数量、重复安装），再按性价比给处置动作，最后用分级清理脚本回收空间——预演在前、删除在后，数据库、技能、项目、会话历史与密钥一律不碰。当用户说「WorkBuddy 好慢」「WorkBuddy 卡」「WorkBuddy 占了我好多空间」「WorkBuddy 启动慢」「清理 WorkBuddy 缓存」「WorkBuddy 越用越慢」「WorkBuddy 吃内存」时使用。"
description_zh: "排查并解决 WorkBuddy 变慢、卡顿、占空间。五层取证：系统层（swap / Load Average / 进程内存榜）、索引层（工作区文件数与 file-tree-manifests）、数据层（~/.workbuddy 体积与单会话产物）、日志层（日志体积、error 数、perf tick 频率）、会话层（技能数、工具条目数、上下文长度）。先只读体检拿硬指标，再按性价比给动作，最后分级清理：默认预演，删除前二次校验白名单，数据库 / 技能 / 项目 / 会话历史 / 密钥永不触碰。触发词：WorkBuddy 变慢、卡顿、启动慢、占空间、吃内存、清理缓存、越用越慢。"
description_en: "Diagnose and fix a slow, laggy or disk-hungry WorkBuddy. Five-layer forensics: system (swap usage, load average, per-process memory), indexing (workspace file count, file-tree-manifests), data (size of ~/.workbuddy and single-session artifacts), logging (log volume, error counts, perf-tick frequency) and session (installed skills, tool entries, context length). Read-only diagnosis first, then a cost-benefit ordered action list, then tiered cleanup that previews by default, re-checks a whitelist before deleting, and never touches databases, skills, projects, session history or credentials."
version: 1.0.0
author: 晚枫工作室
license: MIT-0
allowed-tools: Bash, Read, Glob, Grep, AskUserQuestion, WebSearch
examples_zh:
- "WorkBuddy 最近特别卡，帮我看看为什么"
- "WorkBuddy 占了我十几个 G，能清吗"
- "WorkBuddy 启动越来越慢"
examples_en:
- "WorkBuddy is really laggy lately, find out why"
- "WorkBuddy is eating 10+ GB, can I clean it"
- "WorkBuddy takes forever to start"
---

# 晚枫 WorkBuddy 加速器

WorkBuddy 越用越慢、越用越占空间时，用这个 skill 找出**真正的原因**，而不是凭感觉删缓存。

**核心思路：五层归因，先把系统层摘干净，再谈应用层。** 很多人一上来就清缓存、重装、关插件，结果一点没快——因为瓶颈根本不在那儿。

---

## 四条铁律

1. **先取证，再下结论。** 没跑体检脚本不许给判断，不许说「应该是缓存太多」。
2. **先摘系统层。** swap 快满、Load Average 高的时候，任何应用都慢，此时做应用层优化等于白做。
3. **只读优先、预演优先。** 体检脚本不写不删；清理脚本不加 `--apply` 只预演。
4. **禁区不碰。** `workbuddy.db*`、`skills`、`plugins`、`binaries`、`projects`、`workspace/sessions`、`file-history`、`mcp.json`、账号与密钥文件，一律不动。

---

## Step 0 · 先问一句：哪里慢？

不同症状的根因侧重完全不同，问清楚再动手，别把三种问题混着查：

| 用户说什么 | 更可能的原因 | 优先看 |
|---|---|---|
| 「启动慢 / 打开要等半天」 | 数据目录臃肿、重复安装、扩展与技能过多 | 数据层 + 冗余 |
| 「点一下卡一下 / 打字有延迟」 | 内存换页、渲染进程负载、日志狂写 | 系统层 + 日志层 |
| 「跑任务半天不动 / 越跑越慢」 | 上下文变长、工作区太大、工具反复重试 | 索引层 + 会话层 |

用户说不清就按顺序全查一遍，体检脚本本来就是一次出全量。

---

## Step 1 · 跑只读体检

```bash
cd <技能目录>
python3 scripts/wb_doctor.py                    # 标准体检，几十秒
python3 scripts/wb_doctor.py --deep             # 追加统计当前工作区文件数（较慢）
python3 scripts/wb_doctor.py --deep --workspace ~/某目录
python3 scripts/wb_doctor.py --json             # 机器可读，便于自己再算
```

脚本**只读不写**，因此可以放心在用户机器上跑。它会输出六块：系统层、数据层、索引层、日志层、会话层、冗余，最后给一份按严重度排序的结论。

没装 WorkBuddy 的机器会直接退出（退出码 2），不会乱报。

---

## Step 2 · 五层归因

拿到报告后按这个顺序读，**顺序不能反**：

| 层 | 关键指标 | 经验阈值 | 处置方向 |
|---|---|---|---|
| **1 系统层** | Swap 占用率<br>Load Average<br>进程内存榜 | swap > 70% 严重<br>load > 核数 × 0.8 严重 | 关掉同时开着的其他吃内存程序 |
| **2 索引层** | 当前工作区文件数<br>`file-tree-manifests` 体积 | > 10 万文件严重<br>> 2 万文件注意 | 换成小目录当工作区 |
| **3 数据层** | `~/.workbuddy` 总体积<br>单个会话产物 | > 8 GB 注意<br>单会话 > 300 MB 注意 | 用设置里的「存储 → 清理缓存」 |
| **4 日志层** | `logs` 体积<br>error 条数<br>perf tick 条数 | > 80 MB 注意<br>error > 500 注意<br>tick > 1000 注意 | 清旧轮转日志，关性能诊断 |
| **5 会话层** | 已装技能数<br>启用的工具条目数 | 技能 > 25 注意<br>工具 > 80 严重 | 关掉不用的技能与连接器 |

**为什么顺序不能反**：系统层在换页时，应用层做什么都看不出效果；索引层没缩小时，数据层清出几个 G 也只是一时的。

详细阈值推导与每条日志错误的含义见 [`references/diagnosis.md`](references/diagnosis.md)。

---

## Step 3 · 处置动作（按性价比排序）

这张表就是实战结论，直接照着报给用户：

| 顺序 | 动作 | 为什么放这个位置 |
|---|---|---|
| **1** | 关掉同时开着的其他 AI 客户端 / 大量浏览器标签，把 swap 压回 30% 以下 | 最直接，零风险，立刻见效 |
| **2** | 别把几十万文件的大目录当工作区，换成空目录或只放当前项目 | 索引与每轮变更检测的根在这里 |
| **3** | 设置 → **存储** → 一键清理缓存；顺手设「任务保留期限」 | 官方入口，安全，能收掉 GB 级 |
| **4** | 技能管理只留当前要用的；连接器精简到 80 个工具以内 | 缩短上下文，回答更快也更准 |
| **5** | 卡的时候别继续同一个会话，新开一个（或开启 Max 模式自动压缩） | 立竿见影，成本为零 |
| **6** | 删掉旧版本 WorkBuddy.app 及其 Library 数据 | 回收近 1 GB，避免版本混淆 |
| **7** | 清 `*.old.log` 等旧轮转日志 | 减少 I/O，属于锦上添花 |

第 1、2 条是**结构性**的，第 6、7 条是**保洁**性的。别把顺序做反：清 35 MB 日志救不了一个在换页的机器。

---

## Step 4 · 分级清理

```bash
# 永远先预演
python3 scripts/wb_clean.py --old-logs --epoch-markers --caches

# 看清楚了再真删
python3 scripts/wb_clean.py --apply --old-logs --epoch-markers --caches --days 14
```

脚本只认四类目标，全部在代码白名单里：

| 类别 | 参数 | 具体路径 |
|---|---|---|
| 旧轮转日志 | `--old-logs` | `~/.workbuddy/logs/**/*.old.log` |
| 旧日期日志 | `--old-logs` | `~/.workbuddy/logs/<YYYY-MM-DD>/`（超过 `--days` 天） |
| 进程残留 | `--epoch-markers` | `~/.workbuddy/epoch-marker-*.json` |
| 浏览器缓存 | `--caches` | `~/Library/Caches/WorkBuddy*`、`~/Library/Logs/WorkBuddy*` |

**安全机制**：默认预演；删除前过一遍禁区名单（命中 `.db` / `.wal` / `.shm` 或禁区目录名直接跳过并在 stderr 说明）；WorkBuddy 在运行时拒绝清理日志与缓存，提示先退出客户端。

清单与理由见 [`references/cleanup-targets.md`](references/cleanup-targets.md)。

**不要**自己写 `rm -rf ~/.workbuddy`。里面混着数据库、账号态、技能与项目历史，删掉等于重装且丢历史。

---

## Step 5 · 复检

清完重启 WorkBuddy，再跑一次体检，用前后数字对比说话：

```bash
python3 scripts/wb_doctor.py
```

只报**变化量**，不要重复念一遍完整报告。

---

## 三个已经踩过的坑（别重犯）

1. **`grep -c -i error` 会骗人。** MCP 日志里大量 `"isError":false` 是**成功**响应，含 error 字样。只能认 `"level":"error"`。同理 `"isError":true` 才是真失败。脚本已按这个口径统计。
2. **`timeout` 在正常日志里也满天飞。** 渲染进程的 perf tick 每行都带 `raf-batch.fallback.timeout=2` 这类指标，直接数 `timeout` 会把健康日志算成故障。正确做法是**只在 error 行里**统计 timeout。
3. **`du -sh` 和脚本 walk 出来的数会差一点。** 稀疏文件、硬链接、权限跳过的目录都会造成差异，几个百分点属正常，不要拿两个数硬对。

---

## 交付话术

给用户的结论按这个结构说，别念指标名：

> 你机器现在有 **N 个问题**，最严重的是内存——交换空间用掉了 96%，整机在换页，这时候谁都会卡。
> 其次是工作区，你把它指向了一个 **34 万文件 / 142 GB** 的目录，每轮对话都要在这个规模上做变更比对。
> WorkBuddy 自己占了 **8.6 GB**，其中 1 GB 是单个会话的产物。
> 先做三件事：① 关掉另外两个 AI 客户端；② 换个小目录当工作区；③ 用设置里的清理缓存。这三步做完会明显不一样。

要具体数字就贴体检报告的对应段，不要自己估。

---

## 什么时候不该用这个 skill

- WorkBuddy 报错、打不开、登录不上 —— 那是故障排查，不是性能问题
- 只想清磁盘、不关心快慢 —— 直接去设置里的「存储」
- 用户用的是 Windows —— 本 skill 的脚本按 macOS 路径写的，Windows 只能人工照着五层模型查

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
