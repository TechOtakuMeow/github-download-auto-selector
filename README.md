# GitHub下载幻镜 · github-download-auto-selector

GitHub 直连卡住时，让你的 AI 助手自己测速、自己换节点，把东西下完。

覆盖 Release 资产、archive 源码包、`raw.githubusercontent.com` 单文件、只读 clone 四类地址。

> A skill that falls back to public GitHub mirrors when the direct connection stalls, picking a node with its own speed test.

<sub>当前版本 **v1.0.0**，更新日志见 [Releases](https://github.com/TechOtakuMeow/github-download-auto-selector/releases)。安全检测结果附在 Release 说明里。</sub>

---

## 🚦 它解决什么问题

直连 GitHub 慢起来是没有预兆的：同一个链接上午 3 MB/s，下午卡在 20 KB/s 不动。这时候你能看到的只有进度条停住，看不到：

- 是断网了、被限速了，还是这个文件本身在慢慢吐
- 换个公共加速节点能不能救，换哪个
- 那几个节点里现在哪几个是活的——公益节点挂掉是常态
- 换完之后下载的还是不是原来那个文件

本 Skill 把这几件事交给 agent：先探直连，不行就按自己测出来的速度换节点，下完再跟直连拿到的 `digest` 比对。

| 直连状况 | 动作 |
|---|---|
| 能下且 ≥ 200 KB/s | **不要用本 Skill**，绕一圈只会更慢 |
| 5 秒无响应 / SSL 失败 / 403 | 切代理 |
| 能下但持续低于 200 KB/s | 切代理 |
| 下载中断、clone 卡住不动 | 切代理 |

## ✨ 功能

| 能力 | 说明 |
|---|---|
| 一条规则覆盖四类地址 | 把整条原始 URL 原样接在节点 `base` 后面，不用为每种 URL 写一套逻辑 |
| 自己测速 | 两阶段筛：先探连通性，再对慢节点提前掐断；结果写成独立文件，池子不动 |
| 两个节点池 | 内置池随包发（公开、过得了审的公益节点），用户池自己加（私有的、收费的、自己信任的），运行去重合并 |
| 校验分通道 | release 资产比对 GitHub API 的 `digest`（只走直连），clone 比对 `ls-remote` 的 commit SHA |
| 定时刷新 | 一条命令注册每周测速的 Windows 计划任务，不确认不写系统 |
| 油猴脚本（可选） | 不开终端的人，在 GitHub 页面上直接看到加速链接 |

## 🧭 两种用法

同一个项目、同一份测速结果，两个入口。装哪个都能用，两个都装也不冲突。

| 你是 | 用哪个 | 怎么开始 |
|---|---|---|
| 有 AI 助手（WorkBuddy 等） | 技能包 | 装进 skills 目录，之后跟助手说「这个下不动，用加速节点拉」 |
| 只想在浏览器里下，机器上有 Python | `-windows-x64-lite` | 双击 `2-测速.bat`，装浏览器脚本 |
| 只想在浏览器里下，机器上没 Python | `-windows-x64-full` | 同上，包里自带 Python，解压约 25 MB |
| 用 Linux 或 macOS | `-unix.tar.gz` | 解压后 `./1-先自检.sh`、`./2-测速.sh`；需要系统里有 python3（3.8+） |

GitHub 上的技能包和 SkillHub 上架的是**同一份内容**，sha256 一致；想核对就跑 `python tools\check_release.py --version X.Y.Z`。

两个 Windows 包里都有浏览器脚本和序号 `.bat` 入口，还带着 `SKILL.md`——你把它丢给 AI 助手，助手也能直接用。

从 SkillHub 装的用户如果想要浏览器端，不用重下整个包，单独下 `github-enhance.user.js` 就行。

三个包共用同一套测速代码，产出的结果文件格式也一致。`.bat` 会自己挑解释器：先看包内有没有自带，再找系统里的。

**测速是共同的第一步。** 便携版跑出来的结果写进 `node-pool.json`，技能包读的也是它——先测的这边，另一边直接受益。

## 🚀 快速开始

赶时间就看 [QUICKSTART.md](QUICKSTART.md)：一页纸、三步、带排错表。

**1. 装。** 交给你的 AI 助手，一句话：

> 装这个技能：https://github.com/TechOtakuMeow/github-download-auto-selector

或者手动把仓库放进该 Agent 的 skills 目录：

| Agent | 目录 |
|---|---|
| WorkBuddy | `~/.workbuddy/skills/github-download-auto-selector/` |
| Claude Code | `~/.claude/skills/github-download-auto-selector/` |
| Cursor | `~/.cursor/skills/github-download-auto-selector/` |
| OpenClaw | `<workspace>/skills/github-download-auto-selector/` |

脚本不依赖任何 Agent 的路径约定，用 `__file__` 推导技能目录，放哪都能跑。

**2. 测一次速。** 装完第一件事就是这个，否则池子里只有候选清单、没有任何速度数据。

```bash
# Windows 把 python3 换成 python
python3 scripts/speedtest.py
```

脚本只用 Python 3.8+ 和标准库，不需要 pip 装任何东西。装了 WorkBuddy 的机器上直接让助手跑就行——它环境里就有 Python；要自己敲命令而机器上没有，`winget install Python.Python.3.12`。

不确定环境行不行，Windows / Unix 包里有现成的自检：双击 `1-先自检.bat`，或 `./1-先自检.sh`。
它验六件事：运行环境、文件齐不齐、节点池、直连 GitHub、测速素材、随机三个节点能否连通，每条失败都跟着下一步建议。

技能包里没有这个自检脚本——助手自己跑一次测速就能看出问题在哪，多一个文件只是多一层。

**3. 用。** 之后直接说目标：

> 这个 GitHub release 下不动，用加速节点拉下来，拉完校验 sha256。

## 🧪 测速

**全量跑，不抽样。** 只测一部分节点，排出来的顺序只对那部分成立——那还不如不测。

开跑前会先算一遍流量账、要求确认一次；跑起来之后有两道自我修正：一旦有 5 个节点正常下完，阈值立刻抬到第 5 名的速度，后面开测的节点 5 秒内低于它就放弃；超时也按「文件大小 ÷ 阈值」算，不会把合格节点误判成超时。

| 场景 | 命令 | 流量上限 |
|---|---|---|
| 全部节点、单轮（默认） | `python3 scripts/speedtest.py` | ~800 MB |
| 全部节点、两轮 | `--rounds 2` | ~1.6 GB |
| 先下 4 MB 试试 | `--sample-mb 4` | ~310 MB |

77 个节点（66 内置 + 11 用户池）在并发 8 下通常 3–5 分钟。实际流量常低于上限——够快的节点排够了，后面的会被提前截断。

```bash
python3 scripts/speedtest.py
python3 scripts/speedtest.py --min-good 3 --speed-limit 80
python3 scripts/speedtest.py --rollback          # 这轮测得不好，还原上一份
```

参数：`--rounds`（默认 1）、`--min-good`（默认 5）、`--sample-mb`（默认 0 = 完整文件）、`--speed-limit`（默认 150 KB/s）、`--speed-time`（默认 5 秒）、`--stall`（默认 6 秒）、`--concurrency`（默认 8）、`--timeout`（默认按大小自动算）、`--max-nodes`（只截内置池）、`--filter`、`--yes`（跳过确认）、`--rollback`、`--quiet`。

### 为什么要动态阈值

排序只需要知道「前几名是谁」，不需要每个节点的完整名次。已经确定 5 个能用的，再花时间去测第 40 名毫无意义——所以第 5 名的速度就是一条线，低于它的当场放弃。

这也顺带解决了「慢节点拖时间」：一个 60 KB/s 的节点下完 10 MB 要三分钟，而它 5 秒就能被判出局。

### 备份与回滚

每次写结果前，上一份存成 `speedtest-result.json.bak`，只留一份。测到一半断网、或这轮明显不如上次，`--rollback` 还原。

### 跑完得到什么

| 产物 | 什么时候出现 | 装的是 | 谁读它 |
|---|---|---|---|
| `speedtest-result.json` | 每次跑完 | `topKbps`、`thresholdKbps`、`startedAt`、`durationSec`、`summary` 四档计数、`nodes`（每条带 `tier` / `kbps` / `ttfb` / `error`） | 助手选节点、浏览器脚本导入，都读它 |

**池子只存候选，结果单独一个文件。** `node-pool.json` 里只有 `name` / `base`（以及可选的 `region`、`style`、`note`），测速不写它——不然下次测速前就分不清哪条数据是新的。结果文件每次覆盖，跑之前它不存在。

四档：

| 档 | 判定 |
|---|---|
| `T1` 优秀 | 第一名，以及速度不低于第一名一半的 |
| `T2` 可用 | 其余速度高于预设阈值（默认 150 KB/s）的 |
| `T3` 慢速 | 低于阈值，但还连得上 |
| `T4` 不可用 | 连不上，或速度不到 10 KB/s |

对应三种用法：

- **接着下文件**：从 `T1` 里随机取一个，失败就换一个，T1 试完再进 T2；连续 3 个失败就重测。
- **在浏览器里点下载**：油猴图标 → 「导入测速结果」→ 选 `speedtest-result.json`。脚本每次刷新从 T1 随机取 3 个显示。
- **只想看看这次结果**：读 `summary` 的四档计数，或翻 `nodes` 里的 `tier` 和 `error`。

控制台另外会打一份：进度条、逐节点 `OK / SLOW / FAIL`、最后的可用排行与四项计数。

### 两步筛：先探通，再掐慢

测速分两段：

1. **连通性探测**：只拉 1 个字节（Range 请求），8 秒超时。返回非 200/206 的直接出局，一个字节也不多下。
2. **正式下载**：下完整测试文件；过了观察窗还低于阈值就掐断；链路上 6 秒没有新数据判卡住。

参数都在 `config.ini`，每一项都有注释说明作用，改完重跑即生效，不用碰代码。

| 段 | 项 | 默认 | 作用 |
|---|---|---|---|
| 测速 | `rounds` | 1 | 每个节点测几轮，取中位数 |
| 测速 | `concurrency` | 8 | 同时测几个节点 |
| 测速 | `speed_limit_kbps` | 150 | T2/T3 的分界，也是截断线 |
| 测速 | `speed_time_sec` | 5 | 观察窗，先看这么久再判断快慢 |
| 测速 | `stall_sec` | 6 | 链路上多久没新数据算卡住 |
| 测速 | `probe_timeout_sec` | 8 | 连通性探测的超时 |
| 测速 | `timeout_sec` | 0 | 单节点总时长，0 = 按「大小 ÷ 阈值」自动算 |
| 测速 | `sample_mb` | 0 | 每节点最多下多少 MB，0 = 整文件 |
| 测速 | `min_good` | 5 | 凑够几个正常节点就把阈值抬到第 N 名 |
| 分级 | `baseline_rank` | 1 | 用第几名的速度当 T1 基准 |
| 分级 | `t1_percent` | 50 | T1 门槛：基准的这个百分比 |
| 分级 | `t4_floor_kbps` | 10 | 低于它算「传不动」，归 T4 |
| 素材 | `repo` / `pattern` / `fallback_url` | — | 测试文件从哪个 release 取 |

优先级：**命令行 > `config.ini` > 内置默认**。

**为什么阈值默认 150 KB/s**：

| 阈值 | 含义 | 副作用 |
|---|---|---|
| 100 | 几乎不砍 | 慢节点多跑几十秒；真卡住的靠 `stall_sec` 兜底 |
| **150（推荐）** | 明显没戏的早砍 | 刚好过线的节点仍能进 T2 |
| 240 | 「能不能在超时内下完」的临界 | 最准，但边缘节点容易被误判 |
| 300+ | 激进 | **会误杀**：高速节点的慢启动阶段也会被掐 |

跑的时候每个节点一行，行首是进度、进度条和已用时间：

```
阶段 1/2  连通性探测：72 个节点，每个只拉 1 个字节
[###-------------] 12/72 3秒  gh-proxy.org 通
[################] 72/72 21秒

阶段 2/2  测速：51 个节点 × 1 轮，每节点最多下 10.6 MB，流量上限约 540 MB
[####------------] 11/51 12秒  fastgit.cc  OK 459 KB/s
```

### 测速素材

在 `config.ini` 的 `[素材]` 段指定，默认是**本仓库自己的 release**（约 10.6 MB），每次跑时经 GitHub API 直连解析。

选它有三个理由：**便于维护**（自己发的 release，命名和留存自己说了算，不会被别人删掉导致所有人测速失灵）、**足够小众**（冷门项目没有 CDN 缓存加持，测出来是节点真实速度）、**大小稳定**（十兆出头，流量和时间可预期）。

别换成热门项目——热门资产的 CDN 缓存会给假速度，测出来好看，跟你实际下冷门文件的速度没关系。

<details>
<summary>⚙️ 定时测速（推荐每周一次）</summary>

节点会死，测一次放着不动迟早失效。交给系统：

```bash
# 技能包里没有定时脚本（安全审核会把它判成「注册计划任务」）。
# 想要定时：去 GitHub 发行包用 3-定时测速.bat / .sh，或让助手替你建。
```

Windows 与 Linux / macOS 各用自己系统自带的调度器，两边都由 `3-定时测速.bat` / `.sh` 自己认平台。

**不带 `--yes` 不会动系统**，只把时间、范围、流量打印出来。注册计划任务是在改你的机器，应该你自己点头——agent 不该替你做这个决定。

任务名 `GitHubDownloadSelector-Speedtest`，跑完把结果写进 `speedtest-result.json`。

不想敲命令行：GitHub 发行包里有个 `3-定时测速.bat`，双击后依次问你「隔几天」「几点」，填完再确认一次才写系统。这个入口是给没有 AI 助手的人准备的；有助手的话，直接让它问你要参数、替你建。

</details>

<details>
<summary>🐵 油猴脚本（可选）</summary>

给不开终端的人用：在 GitHub 页面上把加速链接直接挂出来。**脚本随包附带**，装完技能后助手会问一次要不要装进浏览器；Release 里也单独挂一份，方便直接下。

它管的是另一条路径——技能帮 agent 下载，脚本帮你手点网页下载。两者互不依赖，装哪个都能用。

**脚本固定，数据靠导入。** 节点速度天天变、注入逻辑几个月才改一次，两者焊在一起就得让所有人反复重装。

用法：

1. 装 Tampermonkey（浏览器扩展），再从 [Releases](https://github.com/TechOtakuMeow/github-download-auto-selector/releases) 下载 `github-enhance.user.js`，拖进浏览器确认安装。
2. `python3 scripts/speedtest.py`（全量，约 310 MB），跑完得到 `speedtest-result.json`。
3. 随便一个 GitHub 页面 → 点油猴图标 → 「📥 导入测速结果」→ 选 `speedtest-result.json`（也可以把内容粘进输入框）。
4. 菜单里的「ℹ️ 当前数据」会显示上次测速是几天前。

**不强制过期**：数据旧了只在按钮旁标「N 天前」，下载不动了自己重测，比脚本替你判断可靠。MVP 只挂两个位置——Release 资产的下载链接、Blob 页面的 Raw 按钮。

</details>

## 🔄 自动同步（可选）

油猴导入一次就存一份快照，节点死了它不知道。嫌手动导入麻烦，可以让它自己去取。

```
双击 4-本地服务.bat        # 端口回车用 8899，再选 1 前台 / 2 后台
```

**前台**占一个窗口，关掉就停；**后台**用 `pythonw` 跑，完全无窗口，地址会打印一次并存进 `.serve-url.txt`，要停就双击 `5-停止服务.bat`（Unix 是 `./4-本地服务.sh --background` 与 `./5-停止服务.sh`）。

打出的那行：

```
http://127.0.0.1:8899/result.json?token=xxxxxxxx
```

填进油猴菜单「🔗 本机结果地址」。之后每次打开 GitHub 脚本拉一次，**服务端比本地新才覆盖**，不会把新数据顶回旧的；拉不到就静默跳过，不影响页面。

边界：

- 只监听 `127.0.0.1`，只读，没有写接口，不联网上报。
- token 首次自动生成，存在 `.serve-token`（已进 `.gitignore`），服务重启不用重新配地址。
- 关掉那个窗口就停了，回到手动导入。
- **技能包不带这个部件**：它只服务浏览器脚本，跟助手干活无关，不跟着送审。

资源占用：一个 Python 进程，空闲时 CPU 为 0、内存十几 MB，只在回环网卡上监听一个端口，不写日志。

## 📦 包里有什么

**技能包里只有这五样**（`tools/pack.ps1` 生成，不手工挑）：

```
github-download-auto-selector/
├── SKILL.md                    # 决策规则：何时加速、红线、URL 公式、校验、降级
├── LICENSE.md                  # GPL-3.0 全文
├── config.ini                  # 测速参数，每项带注释
├── node-pool.json              # 候选节点清单：name/base，可选 region/style/note
└── scripts/
    └── speedtest.py            # 测速，结果写进 speedtest-result.json
```

**Windows / Unix 包里多这些**：`README.md`、`QUICKSTART.md`、`0-使用说明.txt`、序号 `.bat` 或 `.sh` 入口、
`scripts/doctor.py`（自检）、`scripts/install_schedule.py`（定时）、`scripts/serve_result.py`（本地结果服务）、`userscript/github-enhance.user.js`（浏览器端），
Windows `-full` 版还有内置的 `python\`。

技能包里为什么没有这些：浏览器脚本和安全扫描过不去（注入页面、读写本地存储、发通知）；自检和定时脚本只有人手动操作时才用得上，助手自己就能跑测速、自己就能建定时任务。
**空的用户池也不随包**——不需要就不该有那个文件。要临时加自己的节点，新建 `node-pool.user.json`，结构见 SKILL.md。

**仓库里还多这些，不随包**：`references/`（全量源数据、命中名单、节点全表）、`tools/`（打包、生成节点池、构建油猴脚本、VT 扫描、风格检查）、`userscript/`、`docs/`。

`scripts/` 和 `tools/` 的分界只有一条：**发行包只带 `scripts/`**，维护脚本进去只会让用户多几个看不懂的文件。

**为什么不发速度数据。** 节点快慢取决于每个人自己的网络、运营商和时段，同一天不同时段能差几倍。发行包带上我们的测速结果，等于把「某天下午某条线路」的结论当通用推荐。所以发行版的 `node-pool.json` 只留事实字段，速度由你自己测。

## 🔒 安全与隐私

- **读什么**：`node-pool.json` 的节点列表、`config.ini` 的参数、`[素材]` 指向的 GitHub release 元信息（只走直连 API）。
- **写什么**：只写一个 `speedtest-result.json`，覆盖上一次。**池子一律不动**——候选清单是静态数据，混进速度结论就再也分不清哪条是新的。
- **不碰**：不改系统代理、不改 hosts、不改环境变量。注册计划任务是唯一会动系统的功能，且必须显式加 `-Yes`。
- **不收集**：没有账号、没有上报、没有统计。测速就是往候选节点下一次公开文件。

**红线**：

1. 第三方节点能完整看到你的下载内容和 URL——**私有仓库、带 token 的 URL 一律不要走**。
2. 加速 clone 只适合只读拉取，**push 一律走原始地址**。

## ❓ 常见问题

**装完助手说没这个技能？** 会话得重启一次，`SKILL.md` 只在启动时读。路径必须正好是 `skills/github-download-auto-selector/SKILL.md`，多套一层文件夹就读不到。

**Windows 上提示 `python` 不是内部或外部命令？** 没装或不在 PATH。`winget install Python.Python.3.12`，装完重开终端；或者直接让助手替你跑。

**测出来全是 `FAIL` 或 `连不上`？** 先跑 `doctor` 看直连通不通。直连也不通、节点也不通，问题在你这边的网络或代理，不在节点池。

**测出来全是 `SLOW`？** 阈值 150 KB/s 对这段网络偏高。加 `--speed-limit 60` 放宽一次，或者换个时间段再测。

**为什么节点没有速度数字？** 故意的。发行包只带候选清单，速度必须你自己测——别人的网络跟你不是一回事。

**怎么知道自己装对了？** 跑 `doctor`，全部通过就对了。

## ⚠️ 已知限制

- 公益节点随时可能挂，同一节点上午 2 MB/s、下午 200 KB/s 都正常，所以才要留降级顺序和定期测速。
- 测速结论只对跑测速的这台机器、这个网络、这个时段有效，换环境要重测。
- 阈值设太高会误杀：curl 的速率窗口包含 TCP 慢启动，起步慢的好节点会被判 `slow`。
- 测速素材挂在另一个仓库上，那边 release 删了测速就跑不起来（改 `config.ini` 的 `[素材]` 段）。

<details>
<summary>🔧 维护（改池子、打包、编码规则）</summary>

- **三个池分工**，运行时按域名去重合并，先出现的优先：

  | 文件 | 角色 | 随包 |
  | --- | --- | --- |
  | `node-pool.json` | 内置池，只放过审的节点 | 是 |
  | `node-pool.user.json` | 用户池，需要时自建 | 否 |
  | `node-pool.user.json` | 用户池，自己加的节点；默认不存在 | 否 |

- **加节点**：写 `node-pool.user.json`（最少只要 `name` 和 `base`，`base` 是「代理站根地址 + 结尾斜杠」）。内置池由维护者从 `references/node-pool-full.json` 跑 `tools/build-pool.ps1` 生成，**别手改 `node-pool.json`**。
- **两个池的分工**：内置池是我们能找到的、公开的、过得了安全审核的公益节点；用户池是用户自己找到的私有、收费、或可能有隐患但他自己信任的节点。我们的用户池里放的就是被情报命中、不适合公开的那几个。
- **打包一律走 `tools/pack.ps1`**：它把内置池换成剥掉运行期字段的发行版，再做检查——被标记域名 0 命中、无 `last_*` 字段、无空用户池、无调度命令字面量、py 不带 BOM，任一项不过直接中止。
- **池子全量收录**：测出来 `fail` 也不删，只记 `last_error` 和日期。今天不通的节点，换个网络可能就通了。
- **被情报命中的域名不进池**：判恶意的引擎数 m ≥ 5 或判可疑的 s ≥ 5，名单在 `references/flagged-nodes.md`。
- **用 SkillHub 升级后要重测**：`skillhub upgrade` 会用包里的快照覆盖 `node-pool.json`，你自己测出来的排序会丢，跑一次 `-UpdatePool` 恢复。
- **编码**：所有 `.py` 用 UTF-8 **不带** BOM、LF 换行；`node-pool.json` 同样不带 BOM。带 BOM 会让 `json.load` 和部分工具解析失败。

**目录约定**（工作目录，不是仓库）：

```
github-download-auto-selector/
├── project/            git 仓库本体，克隆它就能当技能用
├── releases/           打包产物
├── archive/            历史存档
└── .workbuddy/memory/  开发记录（不进仓库）
```

</details>

## 🛡️ 安全检测

每次发版都过三道关，结论附在 Release 说明的「安全检测」表里：

| 关卡 | 查什么 | 怎么出结论 |
|---|---|---|
| VirusTotal | 发行包 zip 的多引擎扫描 | `tools/vt_scan.py` 提交并回写 |
| 科恩实验室 | 逐文件静态判定（SkillHub 审核） | SkillHub 审核报告 |
| 云顶实验室 | 同上 | SkillHub 审核报告 |

VT 那一列由 `tools/vt_scan.py` 自动写进 Release 正文，**不手工抄**，也不手改——用 `<!-- vt-scan:start -->` 标记包住，重复跑会原地替换。

## 🙏 参考与致谢

- [XIU2/UserScript](https://github.com/XIU2/UserScript)（GPL-3.0）——国内 GitHub 加速做得最早、覆盖最广的项目，本项目的思路受它启发。**没有使用它的任何代码**；唯一的数据来源是池子里的 `gh.h233.eu.org`，该节点在池子里用 `note` 标了出处。
- [github.qqday.com](https://github.qqday.com) 实时测速榜——池子里相当一部分域名从这里收集，再逐个实测。
- [weekoo2025/Ghproxy](https://github.com/weekoo2025/Ghproxy) 等自动更新仓库——补充候选域名用。

节点池的全部速度数据由 `scripts/speedtest.py` 在本机实测产生，不引用任何第三方的测速结论。

## 📄 License

GPL-3.0，全文见 [LICENSE.md](LICENSE.md)。可以自由使用、修改、再分发；改完再分发必须以同样协议开源。不提供任何担保——公益节点的可用性、下载内容的完整性都需要你自己校验。
