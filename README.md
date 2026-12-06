# GitHub下载幻镜 · github-download-auto-selector

GitHub 直连卡住时，让你的 AI 助手自己测速、自己换节点，把东西下完。

覆盖 Release 资产、archive 源码包、`raw.githubusercontent.com` 单文件、只读 clone 四类地址。

> A skill that falls back to public GitHub mirrors when the direct connection stalls, picking a node with its own speed test.

<sub>当前版本 **v1.0.0** · [更新日志](https://github.com/TechOtakuMeow/github-download-auto-selector/releases) · [快速上手](QUICKSTART.md)</sub>

---

## 🚦 它解决什么问题

直连 GitHub 慢起来没有预兆：同一个链接上午 3 MB/s，下午卡在 20 KB/s 不动。这时候进度条停着，你看不到是断网、被限速，还是这个文件本身在慢慢吐；也不知道换个公共节点能不能救、该换哪个、那几个还活着吗。

本 Skill 把这几件事交给 agent：先探直连，不行就按自己测出来的速度换节点，下完再跟直连拿到的 `digest` 比对。

| 直连状况 | 动作 |
| --- | --- |
| 能下且 ≥ 200 KB/s | **不要用本 Skill**，绕一圈只会更慢 |
| 5 秒无响应 / SSL 失败 / 403 | 切代理 |
| 能下但持续低于 200 KB/s | 切代理 |
| 下载中断、clone 卡住不动 | 切代理 |

## ✨ 有什么

| 能力 | 说明 |
| --- | --- |
| 一条规则覆盖四类地址 | 把整条原始 URL 原样接在节点 `base` 后面，不为每种 URL 写一套逻辑 |
| 自己测速 | 两段筛：先探连通性淘汰死节点，再对慢节点提前掐断；结果写独立文件，池子不动 |
| 两个节点池 | 内置池随包发（公开、过得了审的公益节点），用户池自己加（私有、收费、自己信任的），运行时去重合并 |
| 校验分通道 | release 资产比对 GitHub API 的 `digest`（只走直连），clone 比对 `ls-remote` 的 commit SHA |
| 四档分级 | T1 优秀 / T2 可用 / T3 慢速 / T4 不可用，选路从 T1 随机取 |
| 定时刷新 | 一条命令注册每周测速，不确认不写系统 |
| 浏览器脚本（可选） | 不开终端的人，在 GitHub 页面上直接看到加速链接 |

## 🧭 装哪个

同一个项目、同一份测速结果，四个入口。装哪个都能用，混装也不冲突。

| 你是 | 下哪个 | 怎么开始 |
| --- | --- | --- |
| 有 AI 助手（WorkBuddy 等） | `-skill-1.0.0.zip` | 装进 skills 目录，之后跟助手说「这个下不动，用加速节点拉」 |
| 只想在浏览器里下，机器上有 Python | `-windows-x64-lite.zip` | 双击 `2-测速.bat`，再装浏览器脚本 |
| 只想在浏览器里下，机器上没 Python | `-windows-x64-full.zip` | 同上，包里自带 Python，解压约 25 MB |
| 用 Linux 或 macOS | `-unix.tar.gz` | 解压后 `./1-先自检.sh`、`./2-测速.sh`，需要 python3.8+ |

三个平台共用同一套测速代码，产出的结果文件格式一致。`.bat` / `.sh` 会自己挑解释器：先看包内有没有自带，再找系统里的。

**测速是共同的第一步**——先测的那边，另一边直接受益，因为结果文件是同一个。

## 🚀 三步开始

**1. 装。** 交给 AI 助手一句话：

> 装这个技能：https://github.com/TechOtakuMeow/github-download-auto-selector

或者手动把仓库放进 skills 目录：

| Agent | 目录 |
| --- | --- |
| WorkBuddy | `~/.workbuddy/skills/github-download-auto-selector/` |
| Claude Code | `~/.claude/skills/github-download-auto-selector/` |
| Cursor | `~/.cursor/skills/github-download-auto-selector/` |
| OpenClaw | `<workspace>/skills/github-download-auto-selector/` |

脚本用 `__file__` 推导技能目录，不依赖任何 Agent 的路径约定，放哪都能跑。

**2. 测一次速。** 装完第一件事就是这个，否则池子里只有候选清单、没有速度数据。

```bash
python3 scripts/speedtest.py        # Windows 把 python3 换成 python
```

只用 Python 3.8+ 和标准库，不需要 pip 装任何东西。不确定环境行不行，双击 `1-先自检.bat`（或 `./1-先自检.sh`），它验六件事：运行环境、文件齐不齐、节点池、直连、测速素材、随机三个节点连通性，每条失败都跟着下一步建议。

**3. 用。** 之后直接说目标：

> 这个 GitHub release 下不动，用加速节点拉下来。

## 🧪 测速

**全量跑，不抽样。** 只测一部分，排出来的顺序只对那部分成立——那还不如不测。

开跑前先算流量账、要求确认一次。跑起来有两道自我修正：一旦有 5 个节点正常下完，阈值立刻抬到第 5 名的速度，后面开测的节点 5 秒内低于它就放弃；超时按「文件大小 ÷ 阈值」算，不会把合格节点误判成超时。

| 场景 | 命令 | 流量上限 |
| --- | --- | --- |
| 全部节点、单轮（默认） | `python3 scripts/speedtest.py` | ~800 MB |
| 全部节点、两轮 | `--rounds 2` | ~1.6 GB |
| 先下 4 MB 试试 | `--sample-mb 4` | ~310 MB |
| 这轮测得不好，还原上一份 | `--rollback` | — |

并发 8 时通常 3–5 分钟。实际流量常低于上限——够快的节点排够了，后面的会被提前截断。

**参数都在 `config.ini`，每项带注释**：轮数、并发、速度阈值、观察窗、卡住判定、T1 基准名次与百分比、T4 下限、素材地址。改完重跑即生效，不用碰代码。优先级是 **命令行 > `config.ini` > 内置默认**。

> 为什么默认 150 KB/s：100 几乎不砍，慢节点白跑几十秒；150 能砍掉明显没戏的，又不误伤刚好过线的；240 最准但边缘节点容易误判；300 以上会误杀——高速节点的慢启动阶段也会被掐断。

跑完每个节点一行，行首是进度和已用时间：

```
阶段 1/2  连通性探测：66 个节点，每个只拉 1 个字节
[################] 66/66 21秒

阶段 2/2  测速：48 个节点 × 1 轮，每节点最多下 10.6 MB，流量上限约 509 MB
[####------------] 11/48 12秒  gh-proxy.org  OK 459 KB/s
```

### 两步筛

1. **连通性探测**：只拉 1 个字节（Range 请求），8 秒超时。返回非 200/206 的直接出局，一个字节也不多下。
2. **正式下载**：下完整测试文件；过了观察窗还低于阈值就掐断；链路上 6 秒没有新数据判卡住。

### 跑完得到什么

| 产物 | 装的是 | 谁读它 |
| --- | --- | --- |
| `speedtest-result.json` | `topKbps`、`thresholdKbps`、`startedAt`、`durationSec`、`summary` 四档计数、`nodes`（每条带 `tier` / `kbps` / `ttfb` / `error`） | 助手选节点、浏览器脚本导入，都读它 |

**池子只存候选，结果单独一个文件。** `node-pool.json` 里只有 `name` / `base`（可选 `region`、`style`、`note`），测速不写它——不然下次测速前就分不清哪条数据是新的。

四档：

| 档 | 判定 |
| --- | --- |
| `T1` 优秀 | 基准名次（默认第一名）及速度不低于其 50% 的 |
| `T2` 可用 | 其余速度高于阈值（默认 150 KB/s）的 |
| `T3` 慢速 | 低于阈值，但还连得上 |
| `T4` 不可用 | 连不上，或速度不到 10 KB/s |

对应三种用法：

- **接着下文件**：从 `T1` 随机取一个，失败换一个，T1 试完进 T2；连续 3 个失败就重测。
- **在浏览器里点下载**：油猴菜单 → 「导入测速结果」→ 选 `speedtest-result.json`。
- **只想看看结果**：读 `summary` 的四档计数，或翻 `nodes` 里的 `tier` 和 `error`。

每次写结果前，上一份存成 `speedtest-result.json.bak`，只留一份。

### 测速素材

在 `config.ini` 的 `[素材]` 段指定，默认是本仓库自己的 release（约 10.6 MB），每次经 GitHub API 直连解析。

选它有三个理由：**便于维护**（自己发的 release，命名和留存自己说了算）、**足够小众**（冷门项目没有 CDN 缓存加持，测出来是节点真实速度）、**大小稳定**（十兆出头，流量和时间可预期）。

别换成热门项目——热门资产的 CDN 缓存会给假速度，测出来好看，跟你下冷门文件的速度没关系。

<details>
<summary>⚙️ 定时测速（可选）</summary>

节点会死，测一次放着迟早失效。Windows 与 Linux / macOS 各用系统自带调度器，`3-定时测速.bat` / `.sh` 自己认平台，双击后问你「隔几天」「几点」，打一遍计划再确认才写系统。

**不带 `--yes` 不会动系统**，只把时间、范围和流量打印出来。改你的机器这件事，应该你自己点头。任务名 `GitHubDownloadSelector-Speedtest`。

技能包里没有这个脚本（安全审核会把它判成「注册计划任务」）。想要定时：用 GitHub 发行包，或让助手按你的参数用系统命令建。

</details>

<details>
<summary>🐵 浏览器脚本</summary>

给不开终端的人：在 GitHub 页面上把加速链接直接挂出来。脚本在 Release 里单独挂着，也在发行包内。

它管另一条路径——技能帮 agent 下载，脚本帮你手点网页下载。两者互不依赖。

**脚本固定，数据靠导入。** 节点速度天天变、注入逻辑几个月才改一次，焊在一起就得让所有人反复重装。

1. 装 Tampermonkey，把 `github-enhance.user.js` 拖进浏览器确认安装。
2. 跑一次测速，得到 `speedtest-result.json`。
3. GitHub 任意页面 → 油猴菜单 → 「📥 导入测速结果」→ 选文件（也可以把内容粘进去）。
4. 菜单里「ℹ️ 当前数据」看上次测速是几天前。

数据不强制过期：旧了就在按钮旁标「N 天前」（3 天转黄、7 天转红），下载不动了自己重测，比脚本替你判断可靠。只挂两个位置——Release 资产链接、Blob 页面的 Raw 按钮。

</details>

<details>
<summary>🔄 自动同步（可选，省掉每次手动导入）</summary>

```
双击 4-本地服务.bat        # 端口回车用 8899，再选 1 前台 / 2 后台
```

**前台**占一个窗口，关掉就停；**后台**用 `pythonw` 跑，完全无窗口，地址打印一次并存进 `.serve-url.txt`，要停就 `5-停止服务.bat`（Unix 是 `./4-本地服务.sh --background` 与 `./5-停止服务.sh`）。

打出的那行填进油猴菜单「🔗 本机结果地址」：

```
http://127.0.0.1:8899/result.json?token=xxxxxxxx
```

之后每次打开 GitHub 脚本拉一次，**服务端比本地新才覆盖**；拉不到就静默跳过。

- 只监听 `127.0.0.1`，只读，没有写接口，不联网上报。
- token 首次自动生成，存在 `.serve-token`（已进 `.gitignore`），重启不用重配。
- 一个 Python 进程，空闲 CPU 为 0、内存十几 MB。
- **技能包不带这个部件**：它只服务浏览器脚本，跟助手干活无关，不跟着送审。

</details>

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

**Windows / Unix 包里多这些**：`README.md`、`QUICKSTART.md`、`0-使用说明.txt`、序号入口、`scripts/doctor.py`（自检）、`scripts/install_schedule.py`（定时）、`scripts/serve_result.py`（本地结果服务）、`userscript/github-enhance.user.js`，Windows `-full` 版还有内置的 `python\`。

这些为什么不进技能包：浏览器脚本过不了安全扫描（注入页面、读写本地存储、发通知）；自检和定时只有人手动操作时才用得上，助手自己就能跑测速、自己建定时任务。**空的用户池也不随包**——不需要就不该有那个文件。

**仓库里还多这些，不随包**：`references/`（全量源数据、命中名单）、`tools/`（打包、生成节点池、构建油猴脚本、VT 扫描）、`userscript/`、`docs/`。分界只有一条：**发行包只带 `scripts/`**。

**为什么不发速度数据。** 节点快慢取决于每个人自己的网络、运营商和时段，同一天不同时段能差几倍。带上我们的结论，等于把「某天下午某条线路」当通用推荐。所以发行版的 `node-pool.json` 只留事实字段，速度你自己测。

## 🔒 安全与隐私

- **读什么**：`node-pool.json` 的节点列表、`config.ini` 的参数、`[素材]` 指向的 release 元信息（只走直连 API）。
- **写什么**：只写一个 `speedtest-result.json`，覆盖上一次。**池子一律不动**。
- **不碰**：不改系统代理、不改 hosts、不改环境变量。注册计划任务是唯一会动系统的功能，且必须显式确认。
- **不收集**：没有账号、没有上报、没有统计。测速就是往候选节点下一次公开文件。

**红线：**

1. 第三方节点能完整看到你的下载内容和 URL——**私有仓库、带 token 的 URL 一律不要走**。
2. 加速 clone 只适合只读拉取，**push 一律走原始地址**。

## ❓ 常见问题

**装完助手说没这个技能？** 会话得重启一次，`SKILL.md` 只在启动时读。路径必须正好是 `skills/github-download-auto-selector/SKILL.md`，多套一层就读不到。

**Windows 提示 `python` 不是内部或外部命令？** 没装或不在 PATH。`winget install Python.Python.3.12`，装完重开终端；或者用 `-full` 包。

**测出来全是 `FAIL` / `连不上`？** 先跑 `doctor` 看直连通不通。直连不通、节点也不通，问题在你这边的网络。

**测出来全是 `SLOW`？** 阈值对这段网络偏高。`--speed-limit 60` 放宽一次，或换个时间段再测。

**为什么节点没有速度数字？** 故意的。发行包只带候选清单，速度必须你自己测。

## ⚠️ 已知限制

- 公益节点随时可能挂，同一节点上午 2 MB/s、下午 200 KB/s 都正常，所以要留降级顺序和定期测速。
- 测速结论只对这台机器、这个网络、这个时段有效，换环境要重测。
- 阈值设太高会误杀：速率窗口包含 TCP 慢启动，起步慢的好节点会被判 `slow`。
- 测速素材挂在本仓库的 release 上，那个 release 删了测速就跑不起来（改 `config.ini` 的 `[素材]` 段）。

<details>
<summary>🔧 维护（改池子、打包、编码规则）</summary>

- **两个池，没有第三个**：

  | 文件 | 角色 | 随包 |
  | --- | --- | --- |
  | `node-pool.json` | 内置池，只放过审的节点 | 是 |
  | `node-pool.user.json` | 用户池，自己加的节点，默认不存在 | 否 |

- **加节点**：写 `node-pool.user.json`（最少只要 `name` 和 `base`，`base` 是「代理站根地址 + 结尾斜杠」）。内置池由维护者从 `references/node-pool-full.json` 跑 `tools/build-pool.ps1` 生成，**别手改 `node-pool.json`**。
- **池子只存候选**：不写 `last_*`、不写速度。测出来 `fail` 也留在池子里——今天不通的节点，换个网络可能就通了。
- **被情报命中的域名不进池**：名单在 `references/flagged-nodes.md`，加一行再跑 `build-pool` 就会被移到用户池。
- **打包一律走 `tools/pack.ps1`**：它把内置池换成剥掉运行期字段的发行版，再做检查——被标记域名 0 命中、无 `last_*` 字段、无空用户池、无调度命令字面量、py 不带 BOM，任一项不过直接中止。
- **编码**：`.py` UTF-8 无 BOM、LF；`.bat` 必须 CRLF 且纯 ASCII；`.sh` LF 且保住执行位。

目录约定（工作目录，不是仓库）：

```
github-download-auto-selector/
├── project/            git 仓库本体，克隆它就能当技能用
├── releases/           打包产物与送审快照
└── .workbuddy/memory/  开发记录（不进仓库）
```

</details>

## 🛡️ 安全检测

每次发版过三道关，结论在 Release 说明的「安全检测」表里：

| 关卡 | 查什么 |
| --- | --- |
| VirusTotal | 五个发行包的多引擎扫描 |
| 科恩实验室 | 技能包逐文件静态判定 |
| 云顶实验室 | 技能包逐文件静态判定 |

VT 那一列由 `tools/vt_scan.py` 写进 Release 正文，**不手工抄**——用 `<!-- vt-scan:start -->` 标记包住，重复跑原地替换。

## 🙏 参考与致谢

- [XIU2/UserScript](https://github.com/XIU2/UserScript)（GPL-3.0）——国内 GitHub 加速做得最早、覆盖最广的项目，思路受它启发。**没有使用它的任何代码**；唯一的数据来源是池子里的 `gh.h233.eu.org`，该节点用 `note` 标了出处。
- [github.qqday.com](https://github.qqday.com) 实时测速榜——池子里一部分域名从这里收集，再逐个实测。
- [weekoo2025/Ghproxy](https://github.com/weekoo2025/Ghproxy) 等自动更新仓库——补充候选域名用。

节点池的全部速度数据由 `scripts/speedtest.py` 在本机实测产生，不引用任何第三方的测速结论。

## 📄 License

GPL-3.0，全文见 [LICENSE.md](LICENSE.md)。可自由使用、修改、再分发；改完再分发须以同样协议开源。不提供担保——公益节点的可用性、下载内容的完整性都需要你自己校验。
