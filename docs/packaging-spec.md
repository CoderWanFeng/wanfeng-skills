# 打包成 zip 的规范

> **适用范围**：wanfeng-skills 仓库里 `skills/<name>/` → 可上架分发包（WorkBuddy / SkillHub）。
> **什么时候用这条**：新建打包脚本、改打包脚本、给某个 skill 重新出包、排查上传被拒。
> **事实来源**：`.build/package-<skill>.py` 四个脚本的实际做法 + `dist/` 下 19 个已出包的实测数据。
> **写法约定**：本文档面向 AI 助手执行，命令与代码可直接复制。

---

## 1. 速查表

| 项 | 规范 | 依据 |
|---|---|---|
| 打包脚本位置 | `.build/package-<skill>.py`，按 skill 粒度各写一个 | `.build/` 在 `.gitignore` 里，脚本不入库 |
| 产物位置 | `dist/<skill>.zip` | `dist/` 在 `.gitignore` 里，产物不入库 |
| 顶层目录名 | `<skill>/`，必须等于 `skills/` 下的目录名 | 平台按顶层目录名解包，目录名不一致会装错位置 |
| 包内路径最大层级 | **3 段**：顶层目录 / 一级目录 / 文件 | 超了平台报「解析失败：目录层级超限」 |
| 包体积上限 | **3 MB** | 超了报「解析失败：文件大小不能超过 3MB」 |
| 条目权限 | 按源文件 mode 写进 `external_attr` | `writestr` 会丢可执行位 |
| 条目时间戳 | 固定 `(2020, 1, 1, 0, 0, 0)` | 保证同样源码打出同样的包 |
| 产物文件权限 | `644` | 产物要被后续上传流程读取 |
| 旧包处理 | 先备份到 `.build/zip-backup/<skill>-<时间戳>.zip` | 不删旧包，便于回滚对比 |
| 层级超限时的解法 | 归档分发：整份压成 `.tar.gz` 放包根 | 见 §5 |
| 命令行接口 | `--check-only` 只校验不落盘；不带参数直接出包 | 四个脚本统一 |

**一行总原则**：*本地预检通过 ≠ 平台会接收*。平台校验发生在服务端解析包之后，所以所有能在本地做的校验，必须前置进打包脚本，让失败在本地暴露。

> 本文写的是**目标态**；现有 4 个脚本有 4 处没跟上，见 §12。

---

## 2. 目录与落位

```
wanfeng-skills/
├── skills/<skill>/          # 源码，唯一权威
├── .build/
│   ├── package-<skill>.py   # 打包脚本（不入库）
│   └── zip-backup/          # 旧包备份（不入库）
└── dist/
    └── <skill>.zip          # 产物（不入库）
```

- **源码是唯一权威**，包是从源码现打的产物。不要反过来维护包。
- `skills/ZIP/` 目录存在但**是空的、从没入库过**，不是交付目录。不要往那里放产物。
- 打包脚本与产物都**不入 git**，所以 `git status` 里只会看到源码改动 —— 这是正常的。

---

## 3. ZIP 条目构造

**必须手工构造 `ZipInfo`**，不能用 `writestr(name, data)` 简写——后者只写文件名和内容，不写权限位，解压后 shell 脚本会 `permission denied`。

```python
import io, stat, zipfile
from pathlib import Path

ZIP_TIME = (2020, 1, 1, 0, 0, 0)   # 固定时间戳，保证可复现

buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    for rel in sorted(payloads):                 # 排序 → 条目顺序稳定
        src = SOURCE / rel
        info = zipfile.ZipInfo("%s/%s" % (TOP, rel), date_time=ZIP_TIME)
        info.compress_type = zipfile.ZIP_DEFLATED
        # 权限藏在外层属性高 16 位；按源文件真实 mode 写，别写死
        info.external_attr = (stat.S_IMODE(src.stat().st_mode) & 0o777) << 16
        z.writestr(info, payloads[rel])
zip_data = buf.getvalue()
```

要点：

- **中文文件名**：`zipfile` 对非 ASCII 名自动置 UTF-8 flag（`0x800`），无需手工处理；但要**回读校验**确认（见 §6）。
- **权限**：纯 Python/文档 skill 全是 `644`；含 `.sh` 的 skill 必须保留源文件的 `755`，否则装包后脚本跑不了。
- **落盘**用临时文件 + `replace()` 原子替换，别直接写目标路径：

```python
DIST_ZIP.parent.mkdir(parents=True, exist_ok=True)
if DIST_ZIP.exists():
    backup = BUILD / "zip-backup" / ("%s-%s.zip" % (TOP, datetime.now().strftime("%Y%m%d-%H%M%S")))
    backup.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(DIST_ZIP, backup)
tmp = DIST_ZIP.with_suffix(".zip.tmp")
tmp.write_bytes(data)
tmp.replace(DIST_ZIP)
DIST_ZIP.chmod(0o644)
```

> **权限位只在「真实解包」时才看得到**：系统 `unzip` / `ditto` / Finder 会按 `external_attr` 恢复权限，而 Python 的 `ZipFile.extractall()` **不恢复**（解出来永远是默认 644）。所以：
> - 打包侧写 `external_attr` 是对的——平台解包用系统工具，权限会正确生效；
> - 但**验证侧不能用 Python 解压来判断权限**，否则含 `.sh` 的 skill 会假失败。验证要么用系统 `unzip`，要么直接读 `ZipInfo.external_attr`。

---

## 4. 收录与排除

### 必须排除

| 类别 | 具体 | 原因 |
|---|---|---|
| 密钥 | `.env`、`.env.*`（`.env.example` 除外） | 绝对不能分发 |
| 隐藏文件 | 任何以 `.` 开头的文件/目录：`.gitignore`、`.DS_Store`、`.alipay-sandbox.json` | 平台会过滤，扫不到也留不下；含 `.gitignore` 的包有被拒风险 |
| Python 缓存 | `__pycache__/`、`*.pyc`、`*.pyo` | 无意义，且体积虚高 |
| 运行时产物 | `output/`、`input/`、各类 `task/<日期>-<slug>/` | 用户产物，不是 skill 的一部分 |
| 媒体产物 | `*.mp4`、`*.mov`、`*.mp3`、`*.m4a`、`*.srt` | 用户素材 |
| 虚拟环境 | `.venv/`、`venv/` | 体积爆炸 |

`skills/` 下现存的隐藏文件（打包时必须排掉）：

```
wanfeng-digital-human/.gitignore
wanfeng-digital-human-pro/.gitignore
mograph-pro-pay/.gitignore
mograph-pro-pay/.alipay-sandbox.json
personal-website-builder/templates/vitepress/.gitignore
personal-website-builder/templates/resume/.gitignore
personal-website-builder/templates/vue3-vite/.gitignore
cover-hero/assets/code/.gitignore
cover-hero/assets/code/.DS_Store
mograph/.DS_Store
wanfeng-ai-model/references/.DS_Store
```

### 扫描实现

```python
SKIP_DIRS = {"__pycache__", "output", "input", "task", ".venv", "venv"}
SKIP_NAMES = {".DS_Store"}
SKIP_SUFFIXES = (".pyc", ".pyo")

def scan_source_files() -> list[str]:
    out = []
    for p in sorted(SOURCE.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(SOURCE).as_posix()
        parts = PurePosixPath(rel).parts
        if any(part in SKIP_DIRS or part.startswith(".") for part in parts):
            continue
        if p.name in SKIP_NAMES or p.suffix in SKIP_SUFFIXES:
            continue
        out.append(rel)
    return out
```

> `task/` 是否入包要按 skill 判断：有的 skill 用 `task/` 存**模板**（该入包），有的存**用户产物**（不该入包）。拿不准就查目录内容，别一刀切。

### 不要硬编码文件清单

扫描要**自动全量**，不要在脚本里写死一份文件列表。理由：源码加了新文件而清单没改，打出来的包就是旧的，漏文件在本地完全看不出来。

---

## 5. 归档分发（层级超限时）

### 什么时候用

平台限制包内路径最多 3 段。skill 内部有天然多层目录时装不进去：

| skill | 超限目录 | 最深层级 |
|---|---|---|
| `wanfeng-digital-human` | `engine/src/ai_digital_human/pipeline/h3_line.py` | 6 段 |
| `personal-website-builder` | `templates/vue3-vite/src/components/` | 5 段 |

### 怎么解

**拍平不可行**，只能**归档分发**：整份目录压成 `.tar.gz` 放包根（2 段），装包后由 helper 解开。

```
包内：wanfeng-digital-human/engine.tar.gz
运行时：解到 <缓存目录>/engine/  →  <缓存目录>/engine/src/ai_digital_human/...
```

关键是**解包后的目录结构必须与源码形态同构**，这样所有相对路径、层级锚点都照常工作：

- `client/base.py` 用 `parents[3]` 定位 `.env`（= engine 根）→ 解包目标必须是 `<cache>/engine/`
- `pipeline/h3_r2v_workflow.json` 用 `Path(__file__).with_name()` 同级引用 → 必须与代码同层

### 归档构造（确定性）

```python
def make_engine_archive() -> bytes:
    """把 engine/ 整份打成确定性 tar.gz，返回字节。

    条目路径相对 engine/ 根（src/...、scripts/...、prompts/...、README.md），
    解包到 <缓存>/engine/ 之后，engine/src 正好是引擎源码根。
    """
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for rel in sorted(members):
            path = SOURCE / "engine" / rel
            data = path.read_bytes()
            info = tarfile.TarInfo(name=rel)
            info.size = len(data)
            info.mode = stat.S_IMODE(path.stat().st_mode)
            info.mtime = 0          # 时间戳归零
            info.uid = info.gid = 0 # 属主归零
            info.uname = info.gname = ""
            tar.addfile(info, io.BytesIO(data))
    out = io.BytesIO()
    with gzip.GzipFile(fileobj=out, mode="wb", mtime=0) as gz:   # gzip 的 mtime 也要归零
        gz.write(raw.getvalue())
    return out.getvalue()
```

### 运行侧自解包

打包脚本改了，运行时也得能解开——否则装包后直接不可用。入口脚本要同时支持两种形态：

```python
def _prepare_engine_src(skill_root: Path) -> Path:
    """返回可以 import 的引擎源码目录。"""
    src = skill_root / "engine" / "src"
    if src.is_dir():          # 源码形态：直接用，零额外开销
        return src
    archive = skill_root / "engine.tar.gz"
    if not archive.is_file():
        raise RuntimeError("引擎缺失：既没有 engine/ 也没有 engine.tar.gz")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    cache = _engine_cache_dir(skill_root)     # 三级 fallback，见下
    target = cache / "engine"
    stamp = cache / "engine.stamp"
    intact = (stamp.is_file()
              and stamp.read_text(encoding="utf-8").strip() == digest
              and (target / "src" / "ai_digital_human" / "__init__.py").is_file())
    if not intact:            # 归档变了才重解
        shutil.rmtree(target, ignore_errors=True)
        target.mkdir(parents=True, exist_ok=True)
        with tarfile.open(archive, "r:gz") as tar:
            try:
                tar.extractall(target, filter="data")
            except TypeError:   # Python 3.11 之前没有 filter 参数
                tar.extractall(target)
        stamp.write_text(digest, encoding="utf-8")
    return target / "src"
```

**缓存目录三级 fallback**（装包后的技能目录未必可写）：

1. `<技能目录>/.engine-cache/`
2. `~/.cache/<skill-name>/`
3. 系统临时目录

**sha256 stamp**：归档没变就直接复用，不重复解包。

### 归档自洽校验

`mograph-pro` 用了加强版：逐文件 sha256 清单 + 打包时把归档哈希注入 helper 常量。

```python
# 1) 归档条目必须与清单一致
with tarfile.open(fileobj=io.BytesIO(payloads["engine.tar.gz"]), mode="r:gz") as tar:
    names = {i.name for i in tar.getmembers()}
    if names != set(manifest):
        errors.append("engine.tar.gz 条目与清单不一致")
    for item in tar.getmembers():
        body = tar.extractfile(item)
        if body and hashlib.sha256(body.read()).hexdigest() != manifest.get(item.name):
            errors.append("engine.tar.gz 文件哈希不符：%s" % item.name)

# 2) helper 里注入的哈希必须等于实际归档哈希
m = re.search(r'ARCHIVE_SHA256 = "([0-9a-f]{64})"', helper_text)
if not m or m.group(1) != hashlib.sha256(payloads["engine.tar.gz"]).hexdigest():
    errors.append("helper 的 ARCHIVE_SHA256 与 engine.tar.gz 不符")
```

普通版不必上这套，但**至少要校验归档里有关键文件**（否则解包出来是空壳，本地完全看不出来）。

---

## 6. 打包脚本必须跑的校验

校验要**前置进打包脚本**，失败就 `return 1` 且不落盘。分三档：FAIL（阻断）/ WARN（提示）/ INFO（记录）。

### 6.1 frontmatter

| 字段 | 档位 | 说明 |
|---|---|---|
| `name` | FAIL | 必须等于顶层目录名，且是 kebab-case（`^[a-z0-9]+(-[a-z0-9]+)*$`） |
| `display_name` / `display_name_en` | FAIL | 平台展示名 |
| `description` | FAIL | AI 触发依据，**保留全部触发词**，长度 ≤ 1024 |
| `description_zh` / `description_en` | FAIL | 商店页展示的就是 `description_zh`；两者都要带触发语句 |
| `version` | FAIL | 形如 `x.y.z`；**必须大于平台当前最新版**，否则重传被拒 |
| `author` | FAIL | |
| `examples_zh` / `examples_en` | FAIL | 各**最多 3 条**（4 条报「最多 3 个示例」） |
| `allowed-tools` | WARN | 建议补齐 |

> `description` 是给 AI 看的触发依据，`description_zh` 是给用户看的商店简介。**面向小白的通俗化只改后者，不要动前者。**

### 6.2 包结构

```python
# 层级
for name in names:
    depth = len(PurePosixPath(name).parts)
    if depth > 3:
        errors.append("包内路径 %d 段超过平台上限 3：%s" % (depth, name))

# 体积
if len(zip_data) > 3 * 1024 * 1024:
    errors.append("zip %d 字节 > 3MB" % len(zip_data))
```

### 6.3 内容

- **分发文件齐全**：`SKILL.md` / `README.md` / `requirements.txt` / 关键 `references/*.md` / 关键 `scripts/*.py` 逐个点名核对
- **脚本语法**：对每个 `scripts/*.py` 做 `compile(data, rel, "exec")`
- **代码块围栏**：SKILL.md 里 ` ``` ` 数量必须是偶数
- **正文关键内容**：核心口径与流程关键词必须在（防止正文被误删还照样出包）
- **相对链接可达**：md 里的相对链接在包内要能解析到（解析不到只 WARN）
- **禁止分发内容**：扫描 `/Users/wanfeng`（本机绝对路径）、`PRIVATE KEY`、`.env` 内容

### 6.4 回读校验（必须做）

写完 zip 立刻打开读回来验，**别信内存里的对象**：

```python
with zipfile.ZipFile(io.BytesIO(zip_data)) as z:
    names = z.namelist()
    if len(names) != len(payloads):
        errors.append("zip 条目数 %d != 源码文件数 %d" % (len(names), len(payloads)))
    if z.read("%s/SKILL.md" % TOP) != payloads["SKILL.md"]:
        errors.append("zip 内 SKILL.md 与源码不一致")
    cn = [i for i in z.infolist() if any(ord(c) > 127 for c in i.filename)]
    if cn and not all(i.flag_bits & 0x800 for i in cn):
        errors.append("中文文件名缺 UTF-8 flag")
```

### 6.5 校验脚本自己的坑

写校验时注意两条容易自伤的地方：

1. **正则别用 `\s*` 跨行**：`re.search(r"^%s:\s*(.*)$" % key, fm, re.M)` 里的 `\s` 会把换行吃掉，`examples_zh:` 这种后面跟列表的键会取到错误的值。用 `[ \t]*`。
2. **数列表项要从下一行数**：`examples_zh:` 后面是 `- xxx` 列表，不是同行内容。只取「键后面第一行」会永远数出 0。

---

## 7. 分发态实跑

包校验通过 ≠ 装包后能用。**必须把包解压到临时目录实跑一遍**：

```python
def smoke_test(zip_data: bytes) -> list[str]:
    """把包解到临时目录，实跑分发态下的入口脚本。"""
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(io.BytesIO(zip_data)) as z:
            z.extractall(tmp)
        skill = Path(tmp) / TOP
        # 1) 入口脚本能启动
        for rel, args in [("scripts/build_digital.py", ["--help"]),
                          ("scripts/prep.py", ["--help"])]:
            r = subprocess.run([sys.executable, str(skill / rel)] + args,
                               capture_output=True, text=True, cwd=str(skill))
            if r.returncode != 0:
                problems.append("%s 启动失败：%s" % (rel, r.stderr.strip()[:200]))
        # 2) 归档分发解出来的引擎能 import
        cache = skill / ".engine-cache" / "engine" / "src"
        if not cache.is_dir():
            problems.append("分发态没有解出引擎源码")
        else:
            r = subprocess.run([sys.executable, "-c",
                "import sys; sys.path.insert(0, %r); import ai_digital_human.pricing as p; "
                "print(len(p.VIDEO_TIERS))" % str(cache)],
                capture_output=True, text=True)
            if r.returncode != 0:
                problems.append("分发态引擎无法 import：%s" % r.stderr.strip()[:200])
    return problems
```

要点：

- 在**临时目录**里跑，别污染源码目录。
- `--help` 是零副作用的冒烟入口，不会调付费接口（符合「优化类改动先不调用付费接口」的口径）。
- 归档分发的包要额外验「解出来的引擎能 import」——这是归档分发最容易翻车的地方。
- **解压用系统 `unzip`，不要用 Python `extractall()`**——后者不恢复权限位，含 `.sh` 的 skill 会假报 `permission denied`（见 §3）。

```python
# 解压实跑：优先系统 unzip，保证权限位真实
subprocess.run(["unzip", "-q", zip_path, "-d", tmp_dir], check=True)
```

**退出码契约**：验证脚本退出码时，**不要用 `cmd | tail -3` 再读 `$?`**——`$?` 取到的是管道末端命令的退出码，恒为 0，会让所有失败分支假通过。正确写法：

```bash
out=$("$@" 2>&1); code=$?; echo "$out" | tail -2; echo "退出码=$code"
```

---

## 8. 确定性（可复现打包）

同样的源码必须打出**逐字节相同**的包，否则没法用「包变了没有」来判断内容有没有变。

| 变量 | 做法 |
|---|---|
| 条目顺序 | 排序后遍历 |
| 条目时间戳 | 固定 `(2020, 1, 1, 0, 0, 0)` |
| 权限位 | 写死或取源文件 mode（不要用 umask 推导） |
| 压缩参数 | 固定 `ZIP_DEFLATED` 默认级别，不随环境变 |
| tar 内时间戳 | `info.mtime = 0` |
| tar 内属主 | `info.uid = info.gid = 0`，`uname = gname = ""` |
| gzip 头时间戳 | `gzip.GzipFile(..., mtime=0)` |

**验证方法**：连打两次比 sha256。

```bash
cp dist/<skill>.zip /tmp/run1.zip
python3 .build/package-<skill>.py
shasum -a 256 /tmp/run1.zip dist/<skill>.zip   # 两行必须一样
```

---

## 9. 版本与上架

- **平台按 `version` 判重**：内容改了但 version 没变，重新上传会被拒（报「包内版本号必须大于当前最新版本」）。任何要重传的改动都要**先递增 version**。
- **递增规则**：功能新增/破坏性变更 → 次版本号或主版本号；纯文档措辞 → 至少也要动次版本号，否则传不上去。
- **仓库版本表**：`skills/README.md` 的「版本与状态」表是版本的**单一权威来源**，每次改动 skill 都要同步那一行，避免表格与 SKILL.md frontmatter 脱节。
- **「在线体验」列**：只有真实验证发布成功的才给链接，未发布留 `—`。
- **上架 ≠ 打包**。打包完不自动上传，上传是独立决策。

---

## 10. 打包 ≠ 发布

两条线，两套机制，别混：

| | 打包（本规范） | 发布 |
|---|---|---|
| 产物 | `dist/<skill>.zip` | 平台上的线上版本 |
| 工具 | `.build/package-<skill>.py` | WorkBuddy 上传界面 / `docs/skillhub-publish/publish.py` |
| 产物目录 | 保留仓库源码结构 | SkillHub 走 staging 副本 + frontmatter 注入 |
| frontmatter | **必须齐五字段**（`version` / `display_name` / `display_name_en` / `description_zh` / `description_en`） | SkillHub 由发布器注入，不依赖源 SKILL.md |

**平台差异**（实测，2026-11）：

- **SkillHub 服务端拒收 PNG**：`publish --dry-run` 只校验本地，POST `/api/v1/community/skills/publish` 对包内 PNG 报 HTTP 400「不允许的文件类型」。PNG 图标资产与 skill 包要分开处理。
- **WorkBuddy 打包校验不涉及 PNG**，含 PNG 的包（如 `assets/execution-flow.png`）在 WorkBuddy 侧没问题。
- 两条线的校验规则**互不覆盖**，不要拿一边的通过结果推断另一边。

---

## 11. 现有脚本对照

| 脚本 | 行数 | 特点 |
|---|---|---|
| `.build/package-wanfeng-hit-ops.py` | 217 | **骨架模板**。纯 zipfile、自动全量扫描、20 项校验、回读校验。照它派生。 |
| `.build/package-wanfeng-digital-human.py` | 440 | 上面骨架 + **归档分发**（`engine.tar.gz`）+ **分发态实跑** + 层级硬校验 |
| `.build/package-mograph-pro.py` | 390 | 上面 + **归档自洽校验**（逐文件 sha256 清单 + 注入 `ARCHIVE_SHA256`） |
| `.build/package-mograph.py` | 207 | 早期版本，功能少，可作对照 |

**新建打包脚本的推荐路径**：拿 `package-wanfeng-hit-ops.py` 当骨架 → 需要归档分发就抄 `package-mograph-pro.py` 的 `make_engine_archive()` → 需要自解包就在入口脚本加 §5 的 `_prepare_engine_src()`。

---

## 12. 现状与目标态的差距

本文档写的是**目标态**。现有 4 个脚本有 4 处没跟上，改脚本时顺手改齐：

| 项 | 目标态 | 现状 | 影响 |
|---|---|---|---|
| 排除隐藏文件 | 排掉任意以 `.` 开头的路径 | 只有 `package-wanfeng-digital-human.py` 排了；其余 3 个只排 `.DS_Store` + `.pyc` | 给 `wanfeng-digital-human-pro` / `mograph-pro-pay` / `personal-website-builder` 打包会漏进 `.gitignore` / `.alipay-sandbox.json` |
| 条目权限 | 按源文件 mode | 4 个脚本全部写死 `0o644 << 16` | 含 `.sh` 的 skill 装包后丢可执行位（`personal-website-builder` 有 25 个 shell 脚本） |
| 产物文件权限 | `644` | 4 个脚本都写 `DIST_ZIP.chmod(0o600)` | 产物只有属主可读；`dist/` 下另有 15 个老包是 644，不一致 |
| 排除运行时产物 | 排 `output/` / `input/` / `task/` | 只有 digital-human 排了 `output/` | 打包前要先确认目标 skill 有没有产物目录，避免把用户产物带进去 |

**改法**（以 digital-human 脚本为参照）：扫描时统一加 `any(part.startswith(".") for part in parts)`；`external_attr` 改取源文件 mode；`chmod` 统一 `0o644`。

---

## 13. 已知坑

| 坑 | 症状 | 根因 | 修法 |
|---|---|---|---|
| 丢可执行位 | 装包后 `.sh` 报 `permission denied`，但文件列表和 CRC 全对 | `ZipFile.writestr(name, data)` 只写文件名和内容，不写权限位 | 用 `ZipInfo` 手工构造，`external_attr = (mode & 0o777) << 16` |
| 验证假失败 | 用 Python 解压后 `.sh` 报 `permission denied`，但包其实是对的 | Python `ZipFile.extractall()` **不恢复**权限位，系统 `unzip` 才恢复 | 验证用系统 `unzip`，或直接读 `ZipInfo.external_attr`（见 §3） |
| 隐藏文件漏排 | 包里有 `.gitignore` / `.DS_Store`，平台扫不到也留不下 | 扫描只按后缀过滤，没排隐藏文件 | 扫描时排掉任一段以 `.` 开头的路径 |
| 密钥外泄 | `.env` 进包 | 扫描没排除 | 显式排除 `.env` / `.env.*`（`.env.example` 除外） |
| 层级超限 | 上传报「解析失败：目录层级超限」 | 有 4 段以上路径 | 归档分发，见 §5 |
| 体积超限 | 上传报「解析失败：文件大小不能超过 3MB」 | PNG / 视频资产太大 | 压缩或改用外链；PNG 与 SkillHub 的冲突见 §10 |
| 校验假通过 | 失败分支测出来全是 0 | `cmd \| tail -3` 后读 `$?`，取到管道末端退出码 | `out=$(cmd 2>&1); code=$?` |
| 版本被拒 | 上传报「包内版本号必须大于当前最新版本」 | 内容改了 version 没改 | 先递增 `version` |
| 硬编码清单 | 源码加了文件，包里没有 | 脚本里写死了文件列表 | 自动全量扫描 |
| 归档是空壳 | 装包后引擎 import 失败 | 归档构造漏文件 | 归档后校验关键文件齐全 + 解包实跑 |
| frontmatter 取值错 | `examples_zh` 恒为空 | 正则 `\s*` 跨行吞换行 | 改 `[ \t]*`；列表项从下一行数 |
| 确定性被破坏 | 同样源码打出不同包 | 时间戳/属主/顺序未固定 | 见 §8 |

---

## 14. 打包自查清单

出包前逐条过：

- [ ] 脚本在 `.build/package-<skill>.py`，产物落 `dist/<skill>.zip`
- [ ] 自动全量扫描，无硬编码文件清单
- [ ] 排除隐藏文件、`__pycache__`、`.pyc`、`.env`、运行时产物目录
- [ ] 顶层目录名 = skill 目录名
- [ ] 包内路径最大层级 ≤ 3
- [ ] 包体积 ≤ 3 MB
- [ ] `ZipInfo` 显式写 `external_attr`（保留可执行位）
- [ ] 条目时间戳固定 `(2020,1,1,0,0,0)`
- [ ] 产物文件权限 `644`；旧包备份到 `.build/zip-backup/`
- [ ] frontmatter 五字段齐全、`name` 是 kebab-case、`version` 大于平台最新
- [ ] `examples_zh` / `examples_en` 各 ≤ 3 条
- [ ] 包内无 `/Users/...` 绝对路径、无跨包 `../` 相对链接
- [ ] 脚本语法编译通过；SKILL.md 代码块围栏成对
- [ ] 回读校验：条目数一致、SKILL.md 字节一致、中文名带 UTF-8 flag
- [ ] **解压到临时目录实跑**：`--help` 入口 + 引擎 import
- [ ] 连续打两次，sha256 一致
- [ ] `skills/README.md` 版本表已同步
