# GitHub下载幻镜 · github-download-auto-selector

GitHub 直连卡住时，换一个自己测出来还能用的加速节点，把东西下完。覆盖 Release 资产、archive 源码包、`raw.githubusercontent.com` 单文件、只读 clone 四类地址。

工具本身不需要 AI：Windows 双击、Linux / macOS 敲条命令、或者装个浏览器脚本点按钮，都能用。仓库里另有一个 skill（`SKILL.md`）教 AI 助手怎么用这套工具——那是**额外的一条路，不是工具的全部**。

> A speed-test-driven switcher for slow GitHub downloads. Works standalone on Windows / Linux / macOS, ships a browser userscript, and includes an AI skill so an agent can drive it for you.

<sub>[更新日志](https://github.com/TechOtakuMeow/github-download-auto-selector/releases) · [怎么开始](#-三步)</sub>

## 🚦 什么时候该用

直连慢起来没有预兆：同一个链接上午 3 MB/s，下午卡在 20 KB/s 不动。进度条停着，你看不到是断网、被限速，还是文件本身在慢慢吐；也不知道换个公共节点能不能救、该换哪个、那几个还活着吗。

这个工具把这几件事变成可执行的步骤：先探直连，不行就按自己测出来的速度换节点，下完再跟直连通道拿到的 `digest` 比对。

| 直连状况 | 动作 |
| --- | --- |
| 能下且 ≥ 200 KB/s | **不要用**，绕一圈只会更慢 |
| 5 秒无响应 / SSL 失败 / 403 | 换节点 |
| 能下但持续低于 200 KB/s | 换节点 |
| 下载中断、clone 卡住不动 | 换节点 |

## ✨ 有什么

| 能力 | 说明 |
| --- | --- |
| 一条规则覆盖四类地址 | 把整条原始 URL 原样接在节点 `base` 后面，不为每种 URL 写一套逻辑 |
| 自己测速 | 先探连通性淘汰死节点，再对慢节点提前掐断；结果写独立文件，池子不动 |
| 两个节点池 | 内置池随包发（公开、过得了审的公益节点），用户池自己加（私有、收费、自己信任的），运行时去重合并 |
| 四档分级 | T1 优秀 / T2 可用 / T3 慢速 / T4 不可用，选路从 T1 随机取 |
| 校验分通道 | release 资产比对 GitHub API 的 `digest`（只走直连），clone 比对 `ls-remote` 的 commit SHA |
| 定时刷新 | 注册系统计划任务，隔几天自己重测一次 |
| 浏览器脚本 | 在 GitHub 页面上直接出加速链接，不用开终端 |
| AI 助手（skill） | 装上 skill，agent 自己测速、自己换节点、自己校验 |

## 🧭 装哪个

同一套测速代码、同一份结果文件。装哪个都能用，混装也不冲突，差别只在你想怎么点。

| 你想怎么用 | 拿这个 | 怎么开始 |
| --- | --- | --- |
| Windows 双击，机器上有 Python | `-windows-x64-lite.zip` | 解压，双击 `1-测速.bat` |
| Windows 双击，机器上没 Python | `-windows-x64-full.zip` | 同上，包里自带解释器，解压约 25 MB |
| Linux 或 macOS | `-unix.tar.gz` | 解压，`./1-测速.sh`，需要 python3.8+ |
| 只在浏览器里点按钮 | 包里的 `github-enhance.user.js`，或 Release 单独下载 | 装 Tampermonkey，导入测速结果 |
| 让 AI 助手替你干 | `-skill-<版本>.zip` | 装进 skills 目录，见「给 AI 助手用」一章 |

`.bat` / `.sh` 会自己挑解释器：先看包内有没有自带，再找系统里的。

## 🚀 三步

**1. 拿到工具。** 上表挑一个：解压发行包、拖装浏览器脚本、或者把 skill 装进助手。三件事互不依赖，只装一个也够用。

**2. 测一次速。** 拿到工具第一件事，否则池子里只有候选、没有速度数据。

```bash
python3 scripts/speedtest.py        # Windows 用 python，或直接双击 1-测速.bat
```

只用标准库，不需要 pip 装任何东西。没装 Python 的话，`1-测速.bat` / `.sh` 会提示怎么装——它只会挑解释器，装不上就直说，不会装作跑起来了。

跑完得到 `speedtest-result.json`：四档计数、每个节点的速度和错误，都在里面。

**3. 用。** 三条路，任挑一条。

**浏览器里点**：装好脚本后打开 GitHub 页面，下载按钮旁边多出加速入口。

**手动拼**：从结果里挑一个 `T1` 节点的 `base`，把完整原始 URL 接在后面。

```
base   https://某节点/
原始   https://github.com/owner/repo/releases/download/v1/xxx.zip
加速   https://某节点/https://github.com/owner/repo/releases/download/v1/xxx.zip
```

release 资产、archive、raw、clone 都是同一个拼法：整条原始 URL 原样接在 `base` 后面，中间不换域名、不省略 `https://`。

**交给助手**：装了 skill 就说一句「这个 release 下不动，用加速节点拉下来」。

## 🧪 测速

**全量跑，不抽样。** 只测一部分，排出来的顺序只对那部分成立——那还不如不测。

开跑前先算流量账、要求确认一次——**点开不等于开跑**，直接回车就取消，一个字节都不下。没有可交互终端时也是直接退出。跑起来有两道自我修正：一旦有 5 个节点正常下完，阈值立刻抬到第 5 名的速度，后面开测的节点 5 秒内低于它就放弃；超时按「文件大小 ÷ 阈值」算，不会把合格节点误判成超时。

| 场景 | 命令 | 理论最多 |
| --- | --- | --- |
| 全部节点、单轮（默认） | `python3 scripts/speedtest.py` | ~700 MB |
| 全部节点、两轮 | `--rounds 2` | ~1.4 GB |
| 两轮取最高值 | `--rounds 2 --round-mode max` | ~1.4 GB |
| 两轮取最低值（保守） | `--rounds 2 --round-mode min` | ~1.4 GB |
| 先下 4 MB 试试 | `--sample-mb 4` | ~260 MB |
| 这轮测得不好 | `--rollback` | — |

并发 8 时通常 3–5 分钟。**这些数字是「每个节点都下满」的极端值**：连不上的根本不下载，慢的提前截断，实际会比这个数小不少。

`--rollback` 是撤销上一次测速：把 `speedtest-result.json.bak` 还原成正式结果。在测速目录里执行 `python3 scripts/speedtest.py --rollback`（Windows 用 `python`），不确定就重测一次。

**参数都在 `config.ini`，每项带注释**：轮数与取值方式、放弃轮次、并发、速度阈值、观察窗、卡住判定、探测次数与失败阈值、T1 基准名次与百分比、T4 下限、素材地址。改完重跑即生效，不用碰代码。优先级 **命令行 > `config.ini` > 内置默认**。

> 为什么默认 150 KB/s：100 几乎不砍，慢节点白跑几十秒；150 能砍掉明显没戏的，又不误伤刚好过线的；240 最准但边缘节点容易误判；300 以上会误杀——高速节点的慢启动阶段也会被掐断。

### 两步筛

1. **连通性探测**：Range 请求只拉 1 个字节，8 秒超时。默认探两次、失败一次就判连不上（`probe_times=2`、`probe_fail=1`），两次都通才算活着；想给偶发抖动留机会，把 `probe_fail` 也设成 2。
2. **正式下载**：下完整测试文件；过了观察窗还低于阈值就掐断；链路上 6 秒没有新数据判卡住。多轮时，失败或过慢累计到 `give_up_after` 轮就不再测它（默认 1，第一轮不行就不跑第二轮），已经跑出来的速度照样参与分级。

```
本次参数（想改就编辑 config.ini，命令行参数优先）
  轮次      1 轮，取平均值
  并发      8 个节点同时测
  节点      66 个（内置池 + 用户池）
  测试文件  xxx.zip  每个节点下完整文件 10.6 MB
  探测      每个节点最多探 2 次，累计失败 1 次算连不上
  掐断线    低于 150 KB/s 提前放弃；凑够 5 个正常节点后抬到当前第 5 名
  分级线    第 1 名速度的 50% 以上算 T1，高于 150 KB/s 算 T2
  理论流量  约 700 MB（66 个节点 × 10.6 MB × 1 轮）
            这是每个节点都下满的极端值：连不上的根本不下载，慢的提前掐断。

阶段 1/2  连通性探测：66 个节点，每个最多探 2 次，每次只拉 1 个字节
[################] 66/66 21秒

阶段 2/2  测速：48 个节点 × 1 轮，每节点最多下 10.6 MB，理论最多约 509 MB
[####------------] 11/48 12秒  gh-proxy.org  OK 459 KB/s
```

跑完会给出四档说明、本次实际下载量，以及和上次最好节点的速度对比。

### 跑完得到什么

| 产物 | 装的是 | 谁读它 |
| --- | --- | --- |
| `speedtest-result.json` | `version`（测速时的项目版本）、`topKbps`、`thresholdKbps`、`startedAt`、`durationSec`、`summary` 四档计数、`nodes`（每条带 `tier` / `kbps` / `ttfb` / `error`） | 你自己看、浏览器脚本导入、助手选节点 |

**池子只存候选，结果单独一个文件。** `node-pool.json` 里只有 `base`（可选 `region`、`style`、`note`）——显示名由 `base` 去掉协议和结尾斜杠得来，不另存一份。测速不写它——不然下次测速前就分不清哪条数据是新的。每次写结果前，上一份存成 `.bak`，只留一份。

| 档 | 判定 |
| --- | --- |
| `T1` 优秀 | 基准名次（默认第一名）及速度不低于其 50% 的 |
| `T2` 可用 | 其余速度高于阈值（默认 150 KB/s）的 |
| `T3` 慢速 | 低于阈值，但还连得上 |
| `T4` 不可用 | 连不上，或速度不到 10 KB/s |

- **自己下**：从 `T1` 里随便挑一个 `base`，按上面那个拼法拼出地址；不通就换下一个。
- **浏览器里点**：油猴菜单 → 「导入测速结果」→ 选 `speedtest-result.json`。
- **交给助手**：它按 `T1` → `T2` 顺序试，连续 3 个节点失败会停下来建议重测。

### 测速素材

`config.ini` 的 `[素材]` 段指定，默认取作者另一个项目 `TechOtakuMeow/who-ate-my-rice` 的 release 资产（`*-windows-x64-full.zip`，约 10.6 MB），每次经 GitHub API 直连解析。不用本项目自己的 release——素材要的是一个冷门、大小稳定、作者自己说了算的公开文件。

选它有三个理由：**便于维护**（自己发的 release，命名和留存自己说了算）、**足够小众**（冷门项目没有 CDN 缓存加持，测出来是节点真实速度）、**大小稳定**（十兆出头，流量和时间可预期）。

别换成热门项目——热门资产的 CDN 缓存会给假速度，测出来好看，跟你下冷门文件的速度没关系。

## 🐵 浏览器脚本（可选）

给不开终端的人：在 GitHub 页面上把加速链接直接挂出来。脚本在 Release 里单独挂着，也在发行包里（`userscript/github-enhance.user.js`）。

命令行那条路是「测完自己拼地址」，脚本这条路是「点一下就下」。两条路互不依赖，装一个也能用。

**脚本固定，数据靠导入。** 节点速度天天变、注入逻辑几个月才改一次，焊在一起就得让所有人反复重装。

### 装

1. 装 Tampermonkey（Chrome / Edge / Firefox / Safari 都有），把 `github-enhance.user.js` 拖进浏览器，安装页确认。
2. 跑一次测速，拿到 `speedtest-result.json`。
3. GitHub 任意页面 → 油猴菜单 →「📥 导入测速结果」→ 选文件，或者把内容粘进去。
4. 菜单里「ℹ️ 当前数据」看上次测速是多久前。

### 挂在哪儿

五个位置，菜单里逐项开关（`✅` / `❌` 一点即生效，不用重装脚本）：

| 位置 | 会出现什么 |
| --- | --- |
| Release 资产行 | 每个资产后面的加速按钮，含 Source code 的 zip / tar.gz |
| Blob 页 | Raw 按钮旁边的加速入口 |
| Code 面板 · Download ZIP | 整包下载的加速入口 |
| Code 面板 · Git Clone | clone 命令的加速写法 |
| 文件列表 | 单文件下载的云图标，鼠标移上去才出现 |

数据不强制过期：旧了就在按钮旁标出时间（3 天转黄、7 天转红）。下载不动了自己重测，比脚本替你判断可靠。

## 🤖 自动化

两件事都能让它自己转：定时重新测速，和把新结果自动送到浏览器。

### ⏱ 定时测速

节点会死，测一次放着迟早失效。Windows 与 Linux / macOS 各用系统自带调度器，`2-定时测速.bat` / `.sh` 自己认平台，双击后问「隔几天」「几点」，打一遍计划再确认才写系统。

**不带 `--yes` 不会动系统**，只把时间、范围和流量打印出来。改你的机器这件事，应该你自己点头。任务名 `GitHubDownloadSelector-Speedtest`，撤掉：

```bash
schtasks /Delete /TN GitHubDownloadSelector-Speedtest /F   # Windows
./2-定时测速.sh --remove --yes                             # Linux / macOS
```

技能包里没有这个脚本（安全审核会把它判成「注册计划任务」）。想要定时：用发行包，或让助手按你的参数用系统命令建。

### 🔄 自动同步（本机结果服务）

每次测完手动导入太烦。本机起一个只读小服务，脚本每次打开 GitHub 自己去取最新结果。

```bash
双击 3-本地服务.bat        # 端口回车用 8899，再选 1 前台 / 2 后台
```

**前台**占一个窗口，关掉就停；**后台**用 `pythonw` 跑，完全无窗口，地址打印一次并存进 `.serve-url.txt`，要停就 `4-停止服务.bat`（Unix 是 `./3-本地服务.sh --background` 与 `./4-停止服务.sh`）。

打出的那行填进油猴菜单「🔗 本机结果地址」，之后每次打开 GitHub 拉一次，**服务端比本地新才覆盖**，拉不到就静默跳过。

```
http://127.0.0.1:8899/result.json?token=xxxxxxxx
```

- 只监听 `127.0.0.1`，只读，没有写接口，不联网上报。
- token 首次自动生成，存在 `.serve-token`（已进 `.gitignore`），重启不用重配。
- 一个 Python 进程，空闲 CPU 为 0、内存十几 MB。
- **技能包不带这个部件**：它只服务浏览器脚本，跟助手干活无关，不跟着送审。

## 🧠 给 AI 助手用（skill）

不用 AI 助手就跳过这一章。

`SKILL.md` 只干一件事：把「什么时候该换节点、地址怎么拼、下完怎么校验、什么时候别用」写成 agent 能照着做的规则。它不含新代码，跑的还是 `scripts/speedtest.py`，读的还是同一份 `speedtest-result.json`。

### 装

交给助手一句话：

> 装这个技能：https://github.com/TechOtakuMeow/github-download-auto-selector

或者手动放进 skills 目录：

| Agent | 目录 |
| --- | --- |
| WorkBuddy | `~/.workbuddy/skills/github-download-auto-selector/` |
| Claude Code | `~/.claude/skills/github-download-auto-selector/` |
| Cursor | `~/.cursor/skills/github-download-auto-selector/` |
| OpenClaw | `<workspace>/skills/github-download-auto-selector/` |

脚本用 `__file__` 推导技能目录，不依赖任何 Agent 的路径约定，放哪都能跑。

### 装上之后

- 先探直连，直连已经够快就不掺和
- 换节点时按测速结果的 T1 → T2 顺序取，连续 3 个节点失败就停下来建议重测
- 下完校验：release 资产对 GitHub API 的 `digest`（只走直连通道），clone 对 `ls-remote` 的 commit SHA
- 会提醒该重测了；要不要建定时任务由你点头

技能包里只有五个文件——`SKILL.md`、`LICENSE.md`、`config.ini`、`node-pool.json`、`scripts/speedtest.py`。浏览器脚本和本地服务不进包：它们只服务人手动操作，审核也过不去。详见下一章。

## 📦 包里有什么

核心是三样：**测速脚本、参数、节点池**。三个面向人的发行包都带 `scripts/`（测速、定时、本地服务）、`config.ini`、`node-pool.json`、`SKILL.md`、`LICENSE.md`；技能包是同一个内核去掉只在手动操作时用得上的部件。

| 包 | 多带什么 |
| --- | --- |
| `-windows-x64-lite.zip` | `0-使用说明.txt`、四个 `.bat` 入口（另有 `_findpy.bat` 挑解释器）、`userscript/` |
| `-windows-x64-full.zip` | 同上，再加内置 `python\`（解压约 25 MB） |
| `-unix.tar.gz` | 同上，入口换成 `.sh` |
| `-skill-<版本>.zip` | 只有五样：`SKILL.md` / `LICENSE.md` / `config.ini` / `node-pool.json` / `scripts/speedtest.py` |

入口按使用顺序编号，双击就懂：

| 文件 | 做什么 |
| --- | --- |
| `1-测速` | 测速，写 `speedtest-result.json` |
| `2-定时测速` | 建系统计划任务，隔几天自动测一次 |
| `3-本地服务` | 起本机结果服务，给浏览器脚本取数 |
| `4-停止服务` | 停掉后台服务 |

**技能包为什么不带浏览器脚本和本地服务**：浏览器脚本会被安全审核判成「注入页面、读写本地存储、发通知」；定时和本地服务只有人手动操作时才用得上，助手自己就能跑测速。**空的用户池也不随包**——不需要就不该有那个文件。

**仓库里还多这些，不随包**：`tools/`（打包、发布对账、VT 扫描）、`userscript/`、`docs/`。分界只有一条：**发行包只带 `scripts/`**。

**为什么不发速度数据。** 节点快慢取决于每个人自己的网络、运营商和时段，同一天不同时段能差几倍。带上我们的结论，等于把「某天下午某条线路」当通用推荐。所以发行版的 `node-pool.json` 只留事实字段，速度你自己测。

## ⚠️ 已知限制

- 公益节点随时可能挂，同一节点上午 2 MB/s、下午 200 KB/s 都正常，所以要留降级顺序和定期测速。
- 测速结论只对这台机器、这个网络、这个时段有效，换环境要重测。
- 阈值设太高会误杀：速率窗口包含 TCP 慢启动，起步慢的好节点会被判 `slow`。
- 测速素材挂在作者另一个项目的 release 上，那个 release 删了测速就跑不起来（改 `config.ini` 的 `[素材]` 段）。
- Windows 包的控制台提示是中文，依赖 GBK（cp936）代码页；非中文区域的 Windows 会显示成乱码。

## ❓ 常见问题

**装完助手说没这个技能？** 会话得重启一次，`SKILL.md` 只在启动时读。路径必须正好是 `skills/github-download-auto-selector/SKILL.md`，多套一层就读不到。

**Windows 提示 `python` 不是内部或外部命令？** 没装或不在 PATH。`winget install Python.Python.3.12`，装完重开终端；或者用 `-full` 包。

**测出来全是 `FAIL` / `连不上`？** 先确认直连 GitHub 通不通（浏览器能不能打开）。直连不通、节点也不通，问题在你这边的网络。

**测出来全是 `SLOW`？** 阈值对这段网络偏高。`--speed-limit 60` 放宽一次，或换个时间段再测。

**测速跑一半像卡住了？** 某个节点不吐数据时会被掐断：链路上 6 秒没有新数据就放弃它，整体超时按「文件大小 ÷ 阈值」自动算。嫌慢就调低 `--sample-mb` 或 `--concurrency`。

**为什么节点没有速度数字？** 故意的。发行包只带候选清单，速度必须你自己测。

## 🛡️ 安全检测

每次发版过三道关，结论在 Release 说明的「安全检测」表里：

| 关卡 | 查什么 |
| --- | --- |
| VirusTotal | 五个资产的多引擎扫描（四个包 + 浏览器脚本） |
| 科恩实验室 | 技能包逐文件静态判定 |
| 云顶实验室 | 技能包逐文件静态判定 |

表里每一行都能点开原始报告，结论自己核。

## 🔒 安全与隐私

- **读什么**：`node-pool.json` 的节点列表、`config.ini` 的参数、`[素材]` 指向的 release 元信息（只走直连 API）。
- **写什么**：只写一个 `speedtest-result.json`，覆盖上一次。**池子一律不动**。
- **不碰**：不改系统代理、不改 hosts、不改环境变量。注册计划任务是唯一会动系统的功能，且必须显式确认。
- **不收集**：没有账号、没有上报、没有统计。测速就是往候选节点下一次公开文件。

**红线：**

1. 第三方节点能完整看到你的下载内容和 URL——**私有仓库、带 token 的 URL 一律不要走**。
2. 加速 clone 只适合只读拉取，**push 一律走原始地址**。

## 📜 免责声明

**本项目不提供网络代理服务。** 内置节点名单全部来自网络上公开的、公益性质的加速节点；本项目与这些节点的提供者没有任何利益关系，也不对这些节点的可用性和安全性作任何保证。我们提供的只是一个自动测速、筛选并改写下载地址的工具。

第三方节点能看到你的完整请求和下载内容，所以私有仓库、带 token 或凭据的 URL 一律不要走它们；经第三方取回的文件，摘要只能从直连通道核对。

<details>
<summary>🔧 维护（改池子、打包、编码）</summary>

- **两个池，没有第三个**：

  | 文件 | 角色 | 随包 |
  | --- | --- | --- |
  | `node-pool.json` | 内置池，只放过审的节点 | 是 |
  | `node-pool.user.json` | 用户池，自己加的节点，默认不存在 | 否 |

- **加节点**：直接改 `node-pool.json`（内置池，随包）或 `node-pool.user.json`（自己用，不进包），一条只写 `base`（代理站根地址 + 结尾斜杠），显示名自动从地址推出来。没有生成脚本，测速跑的就是这两个文件的并集，中间不生成第三个文件。
- **池子只存候选**：不写 `last_*`、不写速度。测出来 `fail` 也留在池子里——今天不通的节点，换个网络可能就通了。
- **被情报命中的域名不进内置池**：名单和判定理由记在 `docs/blocked-nodes.md`，这类节点只放 `node-pool.user.json`，不随包分发。
- **打包一律走 `tools/pack.ps1`**：它把内置池换成剥掉运行期字段的发行版，再检查被标记域名 0 命中、无 `last_*` 字段、无空用户池、无调度命令字面量、py 不带 BOM、bat 编码合规，任一项不过直接中止。
- **编码**：`.py` UTF-8 无 BOM、LF；`.bat` 必须 CRLF + GBK（cp936），不带 BOM，也不要写 `chcp`——换了代码页，它后面的中文会被 cmd 读串行；`.sh` LF 且保住执行位。

目录约定（工作目录，不是仓库）：

```
github-download-auto-selector/
├── project/            git 仓库本体，克隆它就能当技能用
├── releases/           打包产物与送审快照
└── .workbuddy/memory/  开发记录（不进仓库）
```

</details>

## 🙏 参考与致谢

- [XIU2/UserScript](https://github.com/XIU2/UserScript)（GPL-3.0）——国内 GitHub 加速做得最早、覆盖最广的项目，思路受它启发。**没有使用它的任何代码**；唯一的数据来源是池子里的 `gh.h233.eu.org`，该节点用 `note` 标了出处。
- [github.qqday.com](https://github.qqday.com) 实时测速榜——池子里一部分域名从这里收集，再逐个实测。
- [weekoo2025/Ghproxy](https://github.com/weekoo2025/Ghproxy) 等自动更新仓库——补充候选域名用。

节点池的全部速度数据由 `scripts/speedtest.py` 在本机实测产生，不引用任何第三方的测速结论。

## 📄 License

GPL-3.0，全文见 [LICENSE.md](LICENSE.md)。
