# GitHub下载幻镜

GitHub 下不动的时候，换一个自己测出来还通的加速节点，把文件下完。支持 Release 资产、源码 zip、`raw.githubusercontent.com` 单文件、只读 clone。

它只干一件事：把原始地址前面接上一个能用的节点前缀。不改系统代理、不装驱动、不上报。

> A speed-test-driven switcher for slow GitHub downloads. Windows / Linux / macOS, plus a browser userscript and an optional AI skill.

<sub>[下载最新版](https://github.com/TechOtakuMeow/github-download-auto-selector/releases/latest) · [更新日志](https://github.com/TechOtakuMeow/github-download-auto-selector/releases)</sub>

## 📦 下载哪个

| 你的情况 | 下这个 | 说明 |
| --- | --- | --- |
| Windows | `-windows-x64-full.zip` | 自带解释器，解压约 25 MB，不用装 Python |
| Windows，本来就有 Python 3.8+ | `-windows-x64-lite.zip` | 体积小得多 |
| macOS / Linux | `-unix.tar.gz` | 需要 python3.8+ |
| 想交给 AI 助手 | `-skill-<版本>.zip` | SkillHub 过审版，功能是残的，见下方说明 |

四份用的是同一套代码，装一个就够，混装也不冲突。

**`-skill-<版本>.zip` 是 SkillHub 的过审版本，功能是残的。** SkillHub 的安全审核严格，定时、本地服务、浏览器脚本这几样都过不了，包里只剩规则文件和测速脚本。它只服务一种人：懒得动手、平时也不在浏览器里逛 GitHub，只想把活儿丢给 AI。

**其他三个包已经带完整了**——`SKILL.md` 加全部脚本，把文件夹丢给助手就能用，不用再单独下这一份。它挂在 GitHub 上主要是个展示位，也方便从 SkillHub 过来的用户直接拿完整版。

## 🚀 三步上手

**1. 测一次速。** 解压后双击 `1-测速.bat`（macOS / Linux 跑 `./1-测速.sh`）。它会先算出这次大概要下多少流量，输入 `Y` 才开始。

全部节点跑完一般 3–5 分钟，理论最多约 700 MB，实际会少很多：连不上的根本不下载，慢的会被提前掐断。

跑完得到 `speedtest-result.json`，后面全靠它。它放在你的用户目录，不跟解压出来的文件夹走：

| 系统 | 位置 |
| --- | --- |
| Windows | `C:\Users\你的用户名\GitHubDownloadAutoSelector\` |
| macOS | `~/Library/Application Support/GitHubDownloadAutoSelector/` |
| Linux | `~/.local/share/github-download-auto-selector/` |

测速跑完会把完整路径打出来，照那个找就行。这样升级、换目录、同一台机器装多份，用的都是同一份结果。

**2. 用起来。** 两个办法，挑一个：

- **装浏览器脚本**：在 GitHub 页面直接出按钮，点一下就下。
- **自己拼地址**：从结果里挑一个 `T1` 节点，把原始地址接在它后面。

```
节点   https://某个节点/
原始   https://github.com/owner/repo/releases/download/v1/xxx.zip
拼好   https://某个节点/https://github.com/owner/repo/releases/download/v1/xxx.zip
```

Release 资产、源码 zip、raw 文件、`git clone` 都这么拼：整条原始地址原样接在后面，中间不换域名、不省 `https://`。

**3. 变慢了就重测。** 节点会死，测完放着太久就不准了，觉得下载又变慢时跑一次 `1-测速` 就行。

## 🐵 浏览器脚本

**脚本本身不含速度数据，必须配合测速结果用。** 只装脚本、什么都不导入，它只能从内置候选里随机挑几个，按钮上标着「未测速」——那不算能用。

装法：

1. 浏览器装 Tampermonkey。
2. 把 `github-enhance.user.js` 拖进去确认安装（发行包的 `userscript/` 里有；也可以从 Release 单独下脚本，但下面第 3、4 步不能省）。
3. 跑一次测速，拿到 `speedtest-result.json`。
4. 打开 GitHub 任意页面 → 油猴菜单 →「📥 导入测速结果」→ 到用户目录的 `GitHubDownloadAutoSelector` 文件夹里选那个文件。
5. 菜单里「ℹ️ 当前数据」能看到上次测速是多久以前。

导入之后，这些位置会多出加速入口，菜单里能逐个关掉：

| 位置 | 看到什么 |
| --- | --- |
| Release 资产行 | 每个资产后面的加速按钮，含 Source code 的 zip / tar.gz |
| Blob 页 | Raw 按钮旁边的加速入口 |
| Code 面板 · Download ZIP | 整包下载的加速入口 |
| Code 面板 · Git Clone | clone 命令的加速写法 |
| 文件列表 | 单文件下载的云图标，鼠标移上去才出现 |

数据超过 3 天标黄、7 天标红，提醒你该重测了。

## 🧠 用 AI 助手

装着 AI 助手的话，可以让它自己测速、自己换节点、下完自己校验，你只说一句：

> 这个 release 下不动，用加速节点拉下来。

装法：把仓库地址发给助手让它装成技能，或者手动放进对应目录：

| 助手 | 目录 |
| --- | --- |
| WorkBuddy | `~/.workbuddy/skills/github-download-auto-selector/` |
| Claude Code | `~/.claude/skills/github-download-auto-selector/` |
| Cursor | `~/.cursor/skills/github-download-auto-selector/` |
| OpenClaw | `<workspace>/skills/github-download-auto-selector/` |

发行包和仓库里都带 `install.py`：`python install.py` 会探测本机装了哪些 agent，逐个问你要不要装。装完重启一次会话才生效。

## 🤖 自动跑起来

**每隔几天自动重测。** 双击 `2-定时测速.bat`（macOS / Linux：`./2-定时测速.sh`），它问隔几天、几点，把计划打出来确认后才写进系统。不带 `--yes` 时只打印，不会动你的机器。想撤掉：

```bash
schtasks /Delete /TN GitHubDownloadSelector-Speedtest /F   # Windows
./2-定时测速.sh --remove --yes                             # macOS / Linux
```

**测完自动同步给浏览器脚本。** 双击 `3-本地服务.bat`，选前台或后台，把窗口里打出的地址填进油猴菜单的「🔗 本机结果地址」。之后每次打开 GitHub，脚本自己取最新结果，不用手动导入。要停就双击 `4-停止服务.bat`。

服务只监听 `127.0.0.1`，只读，不联网上报。

## 🧪 测速结果怎么看

选节点从上往下挑：

| 档 | 含义 |
| --- | --- |
| `T1` 优秀 | 最快的那个，以及速度不低于它一半的 |
| `T2` 可用 | 其余高于 150 KB/s 的 |
| `T3` 慢速 | 低于 150 KB/s，但还连得上 |
| `T4` 不可用 | 连不上，或慢到 10 KB/s 都不到 |

`speedtest-result.json` 是给脚本和助手读的，你不用手改。想调参数改 `config.ini`，每项都有注释，改完重跑就生效；网络整体偏慢的话，把 `speed_limit_kbps` 从 150 调到 80 左右，能让更多节点进榜。

## 🆘 出问题先看这里

**双击后窗口一闪就没了？** 那是报错了。右键 →「在终端中打开」，手动敲 `1-测速.bat`，错误信息会留在窗口里。

**提示没找到 Python？** 装一个 Python 3.8 以上（`winget install Python.Python.3.12`），或者换 `-full` 包。

**测出来全是「连不上」？** 先确认不加速时 GitHub 能不能打开。直连也不通，问题在本地网络，跟节点无关。

**测出来全是 `SLOW`？** 阈值对这段网络偏高：`1-测速.bat --speed-limit 60` 重跑一次，或者换个时段。

**测速跑着像卡住了？** 单个节点 6 秒没有新数据就会被放弃，整体超时按文件大小自动算，不会一直挂着。嫌慢可以先用 `--sample-mb 4` 试一轮。

**本地服务提示端口用不了？** 换一个端口：`3-本地服务.bat 9000`，然后把新地址重新填进油猴菜单。

**脚本装好了但页面没按钮？** 还没导入测速结果，或者那几个入口在菜单里被关掉了。

## 🛡️ 安全检测

每次发版都过这三道关，结论写在 Release 说明里：

| 关卡 | 查什么 |
| --- | --- |
| VirusTotal | 五个资产的多引擎扫描（四个包 + 浏览器脚本） |
| 科恩实验室 | 技能包逐文件静态判定 |
| 云顶实验室 | 技能包逐文件静态判定 |

## 🔒 安全与隐私

- **读什么**：`node-pool.json` 的节点列表、`config.ini` 的参数，以及测速时从 GitHub API 直连拿的 release 元信息。
- **写什么**：只往用户目录写 `speedtest-result.json`，覆盖上一次。**池子一律不动。**
- **不碰**：不改系统代理、不改 hosts、不改环境变量。注册计划任务是唯一会动系统的功能，而且要你显式确认。
- **不收集**：没有账号、没有上报、没有统计。测速就是往候选节点下一次公开文件。

**两条红线：**

1. 第三方节点能完整看到你的下载内容和 URL——**私有仓库、带 token 的 URL 一律不要走**。
2. 加速 clone 只适合只读拉取，**push 一律走原始地址**。

## 📜 免责声明

**本项目不提供网络代理服务。** 内置节点名单全部来自网络上公开的、公益性质的加速节点；本项目与这些节点的提供者没有任何利益关系，也不对这些节点的可用性和安全性作任何保证。我们提供的只是一个自动测速、筛选并改写下载地址的工具。

第三方节点能看到你的完整请求和下载内容，所以私有仓库、带 token 或凭据的 URL 一律不要走它们；经第三方取回的文件，摘要只能从直连通道核对。

## 🙏 节点来源

- [XIU2/UserScript](https://github.com/XIU2/UserScript)（GPL-3.0）——国内 GitHub 加速起步最早的项目，思路受它启发，**没有使用它的代码**；池子里的 `gh.h233.eu.org` 用 `note` 标了出处。
- [github.qqday.com](https://github.qqday.com) 实时测速榜、[weekoo2025/Ghproxy](https://github.com/weekoo2025/Ghproxy) 等自动更新仓库——补充候选域名，再逐个实测。

速度数据全部由 `speedtest.py` 在本机实测产生，不引用任何第三方的测速结论。

## 📁 目录结构

GitHub 仓库是完整项目；SkillHub 上架的只是其中一个子集（只读文件、不发系统命令的那部分）。代码只有一份，住在 `src/`；技能包由构建从 `src/` 挑脚本装配，不存第二份。

```
src/                   全部运行时代码 + 它读的数据
  speedtest.py         测速本体
  install_schedule.py  注册定时任务（只进 GitHub 包）
  serve_result.py      本机结果服务，给浏览器脚本用（只进 GitHub 包）
  config.ini           测速参数，每项都有注释
  node-pool.json       内置池
skill/                 技能源：只放能上架的东西
  SKILL.md             助手怎么用
  install.py           装进本机的 agent（复制式）
packaging/win/         Windows 双击入口（4 个 .bat + _findpy.bat）
packaging/unix/        Linux / macOS 入口（4 个 .sh + _findpy.sh）
userscript/            油猴脚本，只进 GitHub 发行包
tools/                 内部工具：打包、技能装配、发布对账、风格检查、VT 扫描
docs/                  发布说明与维护笔记
dist/  .cache/         打包产物、嵌入式 Python 缓存（不进仓库）
```

发行包里是摊平的：`SKILL.md`、`config.ini`、`node-pool.json`、`scripts/`、`install.py` 和各平台入口放同一层，解压双击就能跑。技能包（SkillHub 那一份）只有 6 个文件：`SKILL.md`、`install.py`、`config.ini`、`node-pool.json`、`LICENSE.txt`、`scripts/speedtest.py`，定时与本地服务不在里面。

## 📄 License

GPL-3.0，见 [LICENSE.md](LICENSE.md)。
