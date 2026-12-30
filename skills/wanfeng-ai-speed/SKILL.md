---
name: "wanfeng-ai-speed"
display_name: 晚枫AI加速器
display_name_en: WanFeng AI Speed
description: "排查并解决 AI 客户端变慢、卡顿、吃内存、占磁盘的问题，不限于某一家。macOS / Linux / Windows 三平台通用。自动发现本机装了的 AI 客户端（WorkBuddy、Qoder、Trae、CodeBuddy、Codex、Claude、ChatGPT、ima 等，未登记的新客户端也会被扫出来），按「系统层 → 索引层 → 数据层 → 日志层 → 会话层」五层取证：交换空间占用、负载、跨应用内存总量、各应用数据体积排行、日志报错量、索引与会话产物、重复安装与进程残留。先只读体检拿到硬指标，再按性价比给处置动作，最后分级清理——默认预演，删除前过白名单，数据库、技能、项目、会话历史与密钥一律不碰。当用户说「电脑越来越卡」「AI 工具好慢」「XX 占了我好多空间」「清理缓存」「越用越慢」「内存不够用」时使用。"
description_zh: "排查并解决 AI 客户端变慢、卡顿、吃内存、占磁盘，不限于某一家。macOS / Linux / Windows 三平台通用，路径按操作系统约定自动生成。自动发现本机已装的 AI 客户端（WorkBuddy / Qoder / Trae / CodeBuddy / Codex / Claude / ChatGPT / ima，未登记的新客户端按关键词自动纳入），五层取证：系统层（交换空间、负载或 CPU、跨应用内存总量与逐应用内存）、索引层（工作区文件数、索引目录）、数据层（各应用数据体积排行、单会话产物）、日志层（日志体积、真错误数、perf tick 频率）、会话层（重复安装、进程残留、保留期限）。先只读体检，再按性价比给动作，最后分级清理：默认预演，删除前二次校验白名单，数据库 / 技能 / 项目 / 会话历史 / 密钥永不触碰。触发词：AI 工具变慢、卡顿、吃内存、占空间、清理缓存、越用越慢。"
description_en: "Diagnose and fix slow, laggy, memory-hungry or disk-hungry AI clients — not tied to any single vendor, and works on macOS, Linux and Windows. Auto-discovers installed AI clients (WorkBuddy, Qoder, Trae, CodeBuddy, Codex, Claude, ChatGPT, ima, plus unregistered apps matched by keyword), then runs five-layer forensics: system (swap, load or CPU, cross-app memory total and per-app memory), indexing (workspace file count, index directories), data (per-app footprint ranking, single-session artifacts), logging (log volume, real error counts, perf-tick frequency) and session (duplicate installs, leftover residue, retention). Read-only diagnosis first, then a cost-benefit ordered action list, then tiered cleanup that previews by default and re-checks a whitelist before deleting."
version: 2.1.0
author: 晚枫工作室
license: MIT-0
allowed-tools: Bash, Read, Glob, Grep, AskUserQuestion, WebSearch
examples_zh:
- "电脑越来越卡，帮我看看是谁在吃资源"
- "Qoder 占了我 26 个 G，能清吗"
- "WorkBuddy 特别慢，查一下原因"
- "我装了好几个 AI 工具，哪些该关掉"
examples_en:
- "My machine is getting slow, find out what is eating resources"
- "Qoder is using 26 GB, can I clean it"
- "WorkBuddy is really laggy, find out why"
---

# 晚枫AI加速器

AI 客户端越用越慢、越用越占资源时，用这个 skill 找出**真正的原因**，而不是凭感觉删缓存、重装、关插件。

**不绑定任何一家。** WorkBuddy、Qoder、Trae、CodeBuddy、Codex、Claude、ChatGPT、ima 都能查；没登记过的新客户端会按关键词自动扫出来。

**核心思路：五层归因，先把系统层摘干净，再谈应用层。** 大多数人的问题根本不在「缓存太多」，而在于**同时开了好几个 AI 客户端，内存被分光了**。

---

## 五条铁律

1. **动任何文件或目录之前，必须先问人。** 这一条优先级最高，高于下面所有步骤。
   - 不许替用户决定删什么、删多少。
   - 不许「先删了再说」，也不许把删除藏在别的操作里顺手做掉。
   - 必须先把**完整清单**（哪一项、多大、在哪）摆给用户看，拿到明确同意才执行。
   - 用户没回答、回答含糊、或者只说了「你看着办」，一律按**不删**处理。
2. **先取证，再下结论。** 没跑体检脚本不许给判断，不许说「应该是缓存太多」。
3. **先摘系统层，尤其是跨应用总量。** 交换空间快满、几个客户端合计吃掉十几个 G 的时候，做单应用优化等于白做。
4. **只读优先、预演优先。** 体检脚本不写不删；清理脚本不加 `--apply` 只预演，加了 `--apply` 还会在删除前当场再问一次。
5. **禁区不碰。** 任何 `.db` / `.wal` / `.shm`、`skills`、`plugins`、`binaries`、`blobs`、`projects`、`sessions`、`file-history`、配置文件、账号与密钥文件，一律不动。这些不是「确认后可以删」，而是**根本不进清理范围**。

---

## Step 0 · 先问一句：哪里慢？

不同症状的根因侧重完全不同，问清楚再动手：

| 用户说什么 | 更可能的原因 | 优先看 |
|---|---|---|
| 「整台电脑都卡」 | 多个客户端同时跑，内存耗尽在换页 | 系统层·总量 |
| 「某个客户端卡」 | 该客户端进程数过多、日志狂写 | 该应用内存 + 日志层 |
| 「启动慢 / 打开要等」 | 数据目录臃肿、重复安装 | 数据层 + 重复安装 |
| 「越用越占空间」 | 缓存、会话产物、索引堆积 | 数据层 + 索引层 |
| 「跑任务半天不动」 | 工作区太大、上下文太长 | 索引层 + 会话层 |

说不清就全查一遍，体检脚本本来就是一次出全量。

---

## Step 1 · 跑只读体检

```bash
cd <技能目录>
python3 scripts/ai_speed_doctor.py                    # 全机体检
python3 scripts/ai_speed_doctor.py --deep             # 追加统计当前工作区文件数
python3 scripts/ai_speed_doctor.py --deep --workspace ~/某目录
python3 scripts/ai_speed_doctor.py --app qoder        # 只看一个
python3 scripts/ai_speed_doctor.py --json             # 机器可读
```

脚本**只读不写**，可以放心在用户机器上跑。输出分七块：系统层、应用总览、各应用明细、日志、索引层工作区，最后是按严重度排序的结论。

一个客户端都没发现时直接退出（退出码 2），不会乱报。

---

## Step 2 · 五层归因

| 层 | 关键指标 | 经验阈值 | 处置方向 |
|---|---|---|---|
| **1 系统层** | Swap 占用率<br>Load Average<br>**跨应用内存合计**<br>单应用内存 | swap > 70% 严重<br>load > 核数 × 0.8 严重<br>合计 > 8 GB 严重<br>单应用 > 4 GB 严重 | 同一时间只留一个主用 |
| **2 索引层** | 当前工作区文件数<br>索引目录体积 | > 10 万文件严重<br>> 2 万文件注意 | 换小目录当工作区 |
| **3 数据层** | 各应用数据体积<br>单会话产物 | > 20 GB 严重<br>> 8 GB 注意<br>单会话 > 300 MB 注意 | 用客户端自带的存储清理 |
| **4 日志层** | 日志体积<br>真错误数<br>perf tick 条数 | > 80 MB 注意<br>error > 500 注意<br>tick > 1000 注意 | 清旧轮转日志 |
| **5 会话层** | 重复安装<br>进程残留<br>历史会话 | 多份安装、残留 > 6 个 | 删旧版、清残留、调保留期限 |

**为什么顺序不能反**：系统层在换页时，应用层做什么都看不出效果。而系统层最大的元凶通常是**跨应用总量**——单个应用都不算离谱，加起来就爆了。

详细阈值推导与日志错误含义见 [`references/diagnosis.md`](references/diagnosis.md)。

---

## Step 3 · 处置动作（按性价比排序）

| 顺序 | 动作 | 为什么放这个位置 |
|---|---|---|
| **1** | 同一时间只留一个 AI 客户端主用，其余退出；关掉多余浏览器标签 | 最直接，零风险，立刻见效 |
| **2** | 别把几十万文件的大目录当工作区，换成空目录或只放当前项目 | 索引与每轮变更检测的根在这里 |
| **3** | 各客户端自带的「存储 / 清理缓存」入口；调小「任务保留期限」 | 安全，能收掉 GB 级 |
| **4** | 技能与连接器只留当前要用的（工具条目建议 < 80） | 缩短上下文，回答更快也更准 |
| **5** | 卡的时候新开会话，别在同一个会话里硬撑 | 立竿见影，成本为零 |
| **6** | 删掉重复安装的旧版客户端及其数据目录 | 回收 GB 级，避免版本混淆 |
| **7** | 清旧轮转日志、进程残留、旧缓存 | 减少 I/O，锦上添花 |

第 1、2 条是**结构性**的，第 7 条是**保洁**性的。别把顺序做反：清 35 MB 日志救不了一个在换页的机器。

---

## Step 4 · 分级清理

```bash
# 第一步：永远先预演，把清单拿给用户看
python3 scripts/ai_speed_clean.py --all --old-logs --residue --caches

# 只清一个客户端
python3 scripts/ai_speed_clean.py --app workbuddy --old-logs --residue

# 第二步：用户明确同意之后才真删（脚本还会当场再问一次）
python3 scripts/ai_speed_clean.py --all --apply --old-logs --residue --caches --days 14
```

只认三类目标，全部来自登记表：

| 类别 | 参数 | 具体路径 |
|---|---|---|
| 旧轮转日志 | `--old-logs` | 各应用日志目录下 `**/*.old.log` |
| 旧日期日志 | `--old-logs` | `<日志目录>/<YYYY-MM-DD>/`（超过 `--days` 天） |
| 进程残留 | `--residue` | `epoch-marker-*.json` 等残留文件 |
| 缓存目录 | `--caches` | 各平台的缓存根下 `<应用>` / `<应用>*`（见文末「平台支持」） |

**五层安全机制**：

1. **默认预演**，不加 `--apply` 一个字节都不删。
2. **必须点名类别与范围**，不给参数直接退出。
3. **删除前逐项列出并当场确认**，回答 `yes` 才动手；非交互终端直接中止（`--yes` 只用于「清单已给用户看过并拿到同意」的场景）。
4. **删除前过禁区名单**，命中 `.db` / `.wal` / `.shm` 或禁区目录名直接跳过并在 stderr 说明。
5. **对应客户端在运行时拒绝执行**，避免文件被占用导致半删。

### 怎么跟用户确认（不许省这一步）

预演跑完，把清单原样摆出来，让用户自己判断：

> 可以清的是这几项，都不影响正常使用：
> - 旧轮转日志 3 个，约 35 MB（`renderer.old.log` 这类，只是历史记录）
> - 进程残留 11 个，不到 1 KB（上次异常退出留下的标记文件）
> - 某某客户端缓存约 980 MB（删了下次打开会稍微慢一点，之后自动重建）
> 合计约 1 GB。要清吗？清完就不能恢复了。

**用户没点头就不执行。** 用户说「随便」「你决定」时，也要先给出你的建议再做，不能当成默认同意。

清单与理由见 [`references/cleanup-targets.md`](references/cleanup-targets.md)。

**不要**自己写 `rm -rf` 删数据目录。里面混着数据库、账号态、技能、项目历史，删掉等于重装且丢历史。

---

## Step 5 · 复检

关掉该关的客户端，重启被清的那个，再跑一次体检，用前后数字对比：

```bash
python3 scripts/ai_speed_doctor.py
```

只报**变化量**，不要重复念一遍完整报告。

---

## 三个已经踩过的坑（别重犯）

1. **`grep -c -i error` 会骗人。** MCP 日志里大量 `"isError":false` 是**成功**响应，含 error 字样。只能认 `"level":"error"`；`"isError":true` 才是真失败。脚本已按这个口径统计。
2. **`timeout` 在正常日志里也满天飞。** 渲染进程的 perf tick 每行都带 `raf-batch.fallback.timeout=2` 这类指标，直接数 `timeout` 会把健康日志算成故障。正确做法是**只在 error 行里**统计。
3. **`du -sh` 和脚本 walk 出来的数会差一点。** 稀疏文件、硬链接、权限跳过的目录都造成差异，几个百分点属正常，别拿两个数硬对。

---

## 交付话术

结构固定，别念指标名。下面的数字**都要换成体检报告里的实际值**，别照抄：

> 你这台机器现在有 **N 个问题**，最严重的是内存——**X 个 AI 客户端同时在跑，合计吃掉 Y G**，交换空间用掉 Z%，整机在换页，这时候谁都会卡。
> 其次是磁盘，**某某客户端一家占了 A G**，其余几个加起来 B G。
> 工作区也偏大，你把一个 **C 万文件 / D G** 的目录当成了项目根。
> 先做三件事：① 同一时间只留一个客户端；② 换个小目录当工作区；③ 各客户端里点一次存储清理。这三步做完会明显不一样。

要具体数字就贴体检报告的对应段，不要自己估，也不要用示例里的数字充数。

---

## 什么时候不该用这个 skill

- 某个客户端报错、打不开、登录不上 —— 那是故障排查，不是性能问题
- 只想清磁盘、不关心快慢 —— 直接去各客户端的存储设置

---

## 平台支持

**macOS、Linux、Windows 三平台都支持**，路径按操作系统约定自动生成，不写死某一个平台：

| 数据目录根 | macOS | Linux | Windows |
|---|---|---|---|
| 应用数据 | `~/Library/Application Support` | `~/.config`、`~/.local/share` | `%APPDATA%` |
| 缓存 | `~/Library/Caches` | `~/.cache` | `%LOCALAPPDATA%` |
| 日志 | `~/Library/Logs` | `~/.local/state` | `%LOCALAPPDATA%` |

各平台的指标差异：

| 项 | macOS | Linux | Windows |
|---|---|---|---|
| 负载 | Load Average | Load Average | **CPU 使用率**（Windows 无 load average，脚本自动切换并在报告里注明） |
| 交换空间 | `sysctl vm.swapusage` | `/proc/meminfo` | 页面文件占用 |
| 进程内存 | `ps` | `ps` | PowerShell + CIM |

只依赖 Python 标准库；Windows 走系统自带 PowerShell，不需要额外安装任何东西。清理前都要求退出对应客户端。

---

## 文件结构

```
wanfeng-ai-speed/
├── SKILL.md
├── README.md
├── scripts/
│   ├── app_profiles.py        客户端档案库与通用度量
│   ├── ai_speed_doctor.py     只读体检
│   └── ai_speed_clean.py      分级清理（默认预演）
└── references/
    ├── diagnosis.md           阈值推导与日志错误对照表
    └── cleanup-targets.md     可清 / 需确认 / 禁动 三张表
```
