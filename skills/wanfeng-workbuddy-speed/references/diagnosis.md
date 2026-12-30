# 五层归因：阈值怎么来的，日志里那些错误是什么

本文件解释 `wb_doctor.py` 报告里每个数字的读法，以及经验阈值的推导依据。

阈值是**经验值**，不是官方参数。判断时看趋势与组合，不要只盯一个数字。

---

## 1 系统层

### 为什么这层排第一

WorkBuddy 是 Electron 应用，渲染进程、主进程、多个 node 子进程加起来常驻 1.5–2.5 GB。当物理内存不够时，macOS 会把不活跃页写进 swap，之后每次访问都要从磁盘读回来（pagein）。这时**所有**应用都变慢，用户却只会觉得「当前在用的那个变慢了」。

在一台 swap 已用 90% 的机器上清 35 MB 日志，等于往失火的房子里搬灭火器——方向没错，但不够。

### 指标读法

| 指标 | 怎么取 | 读法 |
|---|---|---|
| 物理内存 | `sysctl -n hw.memsize` | 32 GB 是当前主流配置；16 GB 时更容易被吃满 |
| Swap 占用 | `sysctl -n vm.swapusage` | **> 70% 严重，> 40% 注意**，< 30% 才算健康 |
| Load Average | `os.getloadavg()` | macOS/Linux 的 load 含 I/O 等待，**> 核数 × 0.8 即偏高** |
| Pageins | `vm_stat` | 绝对值意义不大，看增速：持续每秒上千说明在反复换页 |
| 进程内存榜 | `ps -Ao rss,pid,comm` | 看谁在前三；WorkBuddy 通常不是第一名 |

### 常见误判

- **CPU 空闲时正常 ≠ 没问题。** WorkBuddy 空闲时 CPU 往往只有 2%–3%，尖峰只出现在执行任务时。用户说的「卡」多半发生在内存和 I/O 上，不是 CPU。
- **WorkBuddy 常驻 2 GB 是正常量级**，Electron 应用都这样。真正的问题是有几个同类应用同时在跑。

---

## 2 索引层

### 机制

WorkBuddy 会为当前工作区维护一套变更追踪：

| 目录 | 作用 |
|---|---|
| `file-tree-manifests/trees/` | 目录树的哈希快照，按内容哈希命名，用于快速判断「有没有变化」 |
| `file-tree-manifests/<session>.json` | 每个会话的清单 |
| `file-history/` | 文件历史版本，用于回滚 |
| `changes-index/` `changes-detail/` | 变更索引与明细 |
| `artifact-index/` `media-index/` | 产出物与媒体索引 |

每轮对话前后都要在这套结构上做比对。**工作区越大，比对的成本越高。**

### 指标读法

| 指标 | 阈值 | 说明 |
|---|---|---|
| 工作区文件数 | **> 10 万严重，> 2 万注意** | 需要 `--deep` 才统计，因为遍历本身要时间 |
| 工作区体积 | > 50 GB 注意 | 体积大但文件数少（如视频素材）影响小于文件数多 |
| `file-tree-manifests` | > 30 MB 注意 | 说明历史快照堆积 |

### 一个真实例子

把 `/Users/wanfeng/晚枫工作室`（142 GB / 345,776 个文件）当工作区时：

- `file-tree-manifests` 涨到 64 MB / 273 份快照
- `file-history` 38 MB / 2,782 个文件
- `changes-detail` 39 MB / 631 个文件
- `artifact-index` 27 MB / 133 个文件

即使什么任务都不跑，光维持这套索引就是持续的 I/O 负担。

**注意**：`--deep` 对超大目录设了 45 秒预算，数不完会显示「未统计」，而不是报一个错的数。宁可不说，不给假数据。

---

## 3 数据层

### 体积构成

`~/.workbuddy` 的典型分布（按体积）：

| 子目录 | 性质 | 能不能动 |
|---|---|---|
| `binaries/` | 内置 Node / Python 运行时 | **不能动**，删了就跑不起来 |
| `app/` | Chromium 用户数据与缓存 | 交给设置里的清理，别手删 |
| `workspace/sessions/` | 会话产物 | 能在设置里设保留期限 |
| `projects/` | 项目历史与索引 | 不能乱删 |
| `blobs/` | 内容寻址存储 | 不能手删，会和索引对不上 |
| `plugins/` | 插件与内置技能（文件数极多） | 用插件管理卸载 |
| `logs/` | 日志 | **可以清旧的** |
| `*-marketplace*` | 市场源缓存 | 可由设置清理 |

另外三处容易被忘掉：

- `~/Library/Application Support/WorkBuddy`（通常 1–2 GB）
- `~/Library/Application Support/WorkBuddyExtension`
- `~/Library/Application Support/WorkBuddy AI`（旧版残留）

### 指标读法

| 指标 | 阈值 |
|---|---|
| `~/.workbuddy` 总量 | **> 8 GB 注意，> 15 GB 严重** |
| 单个会话产物 | **> 300 MB 注意**（通常是里面存了图片、视频或大量快照） |
| `workspace/sessions` 合计 | > 1 GB 注意 |

---

## 4 日志层

### 为什么日志会影响速度

WorkBuddy 的渲染进程会周期写 perf tick（约每秒一条），每条带十几个指标：

```
[perf] [tick] elapsed=1006ms raf-batch.notify=82 raf-batch.fallback.timeout=2
raf-batch.scheduled=82 CT.render=2 timeline.refStabilize.reused=4
CT.ui.stable.hit=2 ipc.push.wb-event.total=13 ...
```

单条不大，但**每秒一条 × 一天开机 10 小时 = 3.6 万条**。日志文件涨到几十 MB 后，追加写和轮转本身就成了负担。

### 两个必须避开的统计陷阱

**陷阱一：`isError:false` 也是 error 关键字。**

MCP 工具调用日志长这样：

```
rpc.notifyToolCallUpdate toolCallId=... result={"isError":false,"contentCount":1,...}
```

这是**成功**响应。用 `grep -i error` 一数，两万条「错误」全是假的。

正确口径：

```bash
grep -c '"level":"error"'  日志文件      # 真错误
grep -c '"isError":true'   日志文件      # 真失败的工具调用
```

**陷阱二：`timeout` 在健康日志里也很常见。**

上面那条 perf tick 就带 `raf-batch.fallback.timeout=2`。直接数 `timeout` 会把正常指标算成故障。

正确口径：**只统计 error 行里出现的 timeout**。

`wb_doctor.py` 已经按这两个口径实现，所以它报的数字可以直接信。

### 常见错误类型对照

| 日志里的样子 | 含义 | 要不要管 |
|---|---|---|
| `fileRead failed ... applications.yaml` | 被索引的文件在扫描后被删了，读不到 | 一般无害，量大会拖慢 |
| `rpc.notifyToolCallUpdate` + `"isError":false` | 工具调用成功 | 不管 |
| `"level":"error"` + `timeout` | 请求超时，通常会重试 | 反复出现要查网络 |
| `config.fetch attempt=2` | 第一次失败后重试成功 | 偶发不管；持续出现说明网络抖动 |
| `login.account.poll` 频繁出现 | 登录态轮询 | 正常 |

### 指标读法

| 指标 | 阈值 |
|---|---|
| `logs` 目录总量 | **> 80 MB 注意** |
| 真 error 累计 | **> 500 条注意** |
| perf tick 条数 | **> 1000 条注意**（说明性能诊断日志常开） |

---

## 5 会话层

这一层没有本地「硬指标」，只有数量和上下文长度。

| 指标 | 阈值 | 依据 |
|---|---|---|
| 已装技能数 | **> 25 注意** | 每个技能的描述都会进上下文 |
| 启用的工具 / 连接器条目 | **> 80 严重** | 官方文档建议不要超过 80 个工具 |
| 单会话轮次 | > 50 轮注意 | 上下文越来越长，压缩会丢细节 |

### 社区与官方的一致性结论

检索公开资料，多个来源指向同一组原因：

- 技能、MCP 连接器、记忆规则越装越多，**每轮对话都塞进上下文**
- 一个窗口聊几十上百轮，上下文持续变长
- 长任务变慢的常见原因：**上下文变长、读取材料过多、工具反复重试、模型或网络拥堵**
- 单纯催「继续快一点」，往往让同一段无效流程重复跑
- 关掉技能是「暂停调用」而非卸载，随时可以开回来；开关状态随账号多端同步

所以这一层的处置原则是：**按当前任务精简，不是永久删除**。

---

## 报告怎么读成话

把五层结论翻译成用户能听懂的三句话：

1. **先摘哪一层**（通常是系统层）——「你机器内存满了，谁都会卡」
2. **最反直觉的那条**（通常是索引层）——「你把一个 34 万文件的目录当工作区」
3. **做完会怎样** —— 给可验证的预期，别承诺「一定快 3 倍」

不要念参数名、不要贴指标表、不要说「我执行了 du -sh」。
