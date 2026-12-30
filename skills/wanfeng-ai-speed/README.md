# 晚枫AI加速器

AI 客户端越用越慢、越用越占资源时，用它找出**真正的原因**。

不绑定任何一家：WorkBuddy、Qoder、Trae、CodeBuddy、Codex、Claude、ChatGPT、ima 都能查，没登记过的新客户端会被自动扫出来。

**macOS、Linux、Windows 三平台通用。**

---

## 为什么需要一个专门的工具

AI 客户端变慢有五种完全不同的原因，而且它们长得都像「卡」：

| 层 | 典型表现 | 真实原因 |
|---|---|---|
| 系统层 | 整台电脑都卡 | 好几个客户端同时跑，内存耗尽在换页 |
| 索引层 | 回答前要等 | 工作区有几十万文件，每轮都在比对 |
| 数据层 | 越用越占空间 | 缓存、会话产物、索引堆积 |
| 日志层 | 持续轻微卡顿 | 性能诊断日志每秒在写 |
| 会话层 | 跑任务越跑越慢 | 上下文太长、重复安装、残留文件 |

**顺序很重要**：系统层没解决时，做应用层优化等于白做。而系统层最大的元凶往往是**跨应用总量**——单个应用都不算离谱，加起来就爆了。

---

## 五条铁律

1. **动任何文件或目录之前，必须先问人** —— 清单摆出来，拿到明确同意才执行；没点头一律不删
2. **先取证，再下结论** —— 没跑体检不给判断
3. **先摘系统层** —— 交换空间快满时谁做优化都看不出效果
4. **预演优先** —— 清理脚本默认不删，加了 `--apply` 还会在删除前当场再问一次
5. **禁区不碰** —— 数据库、技能、项目、会话历史、密钥根本不在清理范围内

---

## 怎么用

```bash
# 1. 体检（只读，安全）
python3 scripts/ai_speed_doctor.py
python3 scripts/ai_speed_doctor.py --deep                     # 追加统计工作区文件数
python3 scripts/ai_speed_doctor.py --deep --workspace <目录>   # 指定工作区
python3 scripts/ai_speed_doctor.py --app qoder                # 只看一个客户端

# 2. 预演清理（不删，只列清单）
python3 scripts/ai_speed_clean.py --all --old-logs --residue --caches

# 3. 确认后真删（脚本还会当场再问一次，回答 yes 才动手）
python3 scripts/ai_speed_clean.py --all --apply --old-logs --residue --caches
```

只要输入不是交互终端、或者你没回答 `yes`，脚本就中止，什么都不删。

只依赖 Python 3 标准库，不需要 `pip install` 任何东西。

### 体检报告长什么样

```
==================================================================
  晚枫AI加速器 · 体检报告
  平台 macOS · Python 3.11
==================================================================

[系统层]
  物理内存      <总量>
  交换空间      <已用> / <总量>（<占比>%）
  Load Average  <数值>（<核数> 核）
  磁盘剩余      <可用>

[应用总览]  按数据体积排序
  应用                    数据        内存    进程       日志  状态
  <客户端 A>        <体积>     <内存>    <数>   <体积>  运行中
  <客户端 B>        <体积>        0 B      0   <体积>  未运行
  合计              <总体积>   <总内存>
```

最后是一份按严重度排序的结论，每条都带「现象」和「建议」。

---

## 处置顺序（按性价比）

| 顺序 | 动作 |
|---|---|
| 1 | 同一时间只留一个 AI 客户端主用，其余退出 |
| 2 | 别把几十万文件的大目录当工作区 |
| 3 | 各客户端自带的「存储 / 清理缓存」；调小任务保留期限 |
| 4 | 技能与连接器只留要用的（工具条目 < 80） |
| 5 | 卡的时候新开会话，别在同一个会话里硬撑 |
| 6 | 删掉重复安装的旧版客户端及其数据 |
| 7 | 清旧轮转日志、进程残留、旧缓存 |

第 1、2 条是结构性的，第 7 条是保洁性的。**别把顺序做反。**

---

## 清理脚本只碰四类东西

| 类别 | 参数 |
|---|---|
| 旧轮转日志（`*.old.log`） | `--old-logs` |
| 旧日期日志（超过 N 天） | `--old-logs --days 14` |
| 进程残留（`epoch-marker-*.json`） | `--residue` |
| 缓存与旧日志目录 | `--caches` |

**永不触碰**：任何 `.db` / `.wal` / `.shm`、`binaries`、`blobs`、`projects`、`sessions`、`file-history`、`skills`、`plugins`、配置文件、任何 Key。

不要自己写 `rm -rf` 删数据目录——里面混着数据库、账号态、技能、项目历史，只有日志和缓存是可以随便删的。

详细边界见 [`references/cleanup-targets.md`](references/cleanup-targets.md)。

---

## 支持哪些客户端

| 客户端 | 数据目录（按平台自动定位） |
|---|---|
| WorkBuddy | `<应用数据根>/WorkBuddy`、`~/.workbuddy` |
| Qoder | `<应用数据根>/Qoder`、`~/.qoder` |
| Trae | `<应用数据根>/Trae CN`、`~/.trae` |
| CodeBuddy | `<应用数据根>/CodeBuddy CN`、`~/.codebuddy` |
| Codex | `<应用数据根>/Codex`、`~/.codex` |
| Claude | `<应用数据根>/Claude`、`~/.claude` |
| ChatGPT | `<应用数据根>/ChatGPT`、`~/.chatgpt` |
| ima | `<应用数据根>/ima.copilot` |

`<应用数据根>` 随平台变化：

| 平台 | 应用数据根 | 缓存根 |
|---|---|---|
| macOS | `~/Library/Application Support` | `~/Library/Caches` |
| Linux | `~/.config`、`~/.local/share` | `~/.cache` |
| Windows | `%APPDATA%` | `%LOCALAPPDATA%` |

没登记的新客户端：程序目录下名字含 `GPT`、`Claude`、`Copilot`、`Cursor`、`Trae`、`Qoder`、`CodeBuddy`、`WorkBuddy`、`Codex`、`Kiro`、`Windsurf` 等关键词的会被自动纳入。

要正式支持一个新产品，在 `scripts/app_profiles.py` 的 `REGISTRY` 里加一条即可。

---

## 三平台差异

| 项 | macOS | Linux | Windows |
|---|---|---|---|
| 负载指标 | Load Average | Load Average | **CPU 使用率**（Windows 无 load average，报告里会注明） |
| 交换空间 | `sysctl vm.swapusage` | `/proc/meminfo` | 页面文件占用 |
| 进程内存 | `ps` | `ps` | PowerShell + CIM |
| 版本号读取 | `Info.plist` | — | 可执行文件属性 |

Windows 走系统自带 PowerShell，无需额外安装。三平台都只用 Python 标准库。

---

## 两个数字陷阱

体检脚本已经处理了，但你自己复核时要知道：

1. **`grep -i error` 会骗人** —— MCP 日志里大量 `"isError":false` 是**成功**响应，含 error 字样。只能认 `"level":"error"`。
2. **`timeout` 在正常日志里也有** —— 渲染进程的 perf tick 每行都带 `raf-batch.fallback.timeout=2`。只在 error 行里统计才算准。

---

## 不适用的情况

- 某个客户端报错、打不开、登录不上 —— 那是故障排查，不是性能问题
- 只想清磁盘、不关心快慢 —— 直接去客户端设置

---

## 文件结构

```
wanfeng-ai-speed/
├── SKILL.md
├── README.md
├── scripts/
│   ├── app_profiles.py        客户端档案库与通用度量（含三平台路径生成）
│   ├── ai_speed_doctor.py     只读体检
│   └── ai_speed_clean.py      分级清理（默认预演）
└── references/
    ├── diagnosis.md           阈值推导与日志错误对照表
    └── cleanup-targets.md     可清 / 需确认 / 禁动 三张表
```

---

MIT-0 开源 · 晚枫工作室
