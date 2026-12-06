# 三分钟用起来

刚解压完这个包，按三步走。卡住了直接跳到最后一节。

> 如果你没有 AI 助手、只想在浏览器里加速 GitHub 下载，去下 `-windows-x64-full`（或 `-lite`），解压后先看 `0-使用说明.txt`，双击 `.bat` 就行。

## 📁 第一步：放到 skills 目录

整个文件夹（不是里面散着的文件）放进你所用 Agent 的 skills 目录，然后**重启会话**——不重启读不到 `SKILL.md`。

| Agent | 目录 |
|---|---|
| WorkBuddy | `~/.workbuddy/skills/github-download-auto-selector/` |
| Claude Code | `~/.claude/skills/github-download-auto-selector/` |
| Cursor | `~/.cursor/skills/github-download-auto-selector/` |
| OpenClaw | `<workspace>/skills/github-download-auto-selector/` |

## 🩺 第二步：自检

```bash
python3 scripts/doctor.py     # Windows 把 python3 换成 python
```

它会验六件事：运行环境、文件齐不齐、节点池、直连 GitHub、测速素材、随机三个节点能不能连。

看到 **全部通过** 或 **能用，N 处注意** 就可以往下走。出现 `[FAIL]` 时每条后面都有 `→` 给下一步。

## ⚡ 第三步：测一次速

```bash
python3 scripts/speedtest.py
```

- 全部节点、每节点下完整测试文件，流量上限约 800 MB，3–5 分钟。**跑之前会要求确认一次，别在手机热点上跑。**
- 参数都在 `config.ini`：轮数、并发、速度阈值、T1 判定、素材地址，每项都有注释。
- 不想每次手动导入结果：双击 `4-本地服务.bat`，把它打出的地址填进油猴菜单「🔗 本机结果地址」。
- 跑完会打出可用节点排行，结果写进 `speedtest-result.json`（候选池不动）。
- 想省流量：`--sample-mb 4`（每个节点最多下 4 MB）。
- 这轮测得不好：`--rollback` 还原上一份。

> 脚本只用 Python 3.8+ 和标准库，不需要 pip 装东西。装了 WorkBuddy 的机器上直接让助手跑就行；要自己敲命令而机器上没有 Python，`winget install Python.Python.3.12`。
>
> 机器上确实一个 Python 都没有（比如没装 WorkBuddy）：Windows `winget install Python.Python.3.12`，macOS `brew install python`，Linux 用发行版包管理器。

## ✅ 之后怎么用

对助手说目标就行：

> 这个 release 下不动，用加速节点拉下来，拉完校验 sha256。

想在网页上点下载也加速，就要装浏览器端：脚本不在这个包里（技能包不带它），去 [Releases](https://github.com/TechOtakuMeow/github-download-auto-selector/releases) 下载 `github-enhance.user.js`，装好 Tampermonkey 后拖进浏览器。装完点油猴图标 → 「📥 导入测速结果」→ 选 `speedtest-result.json`。

## ❓ 卡住了

| 症状 | 原因 | 怎么办 |
|---|---|---|
| `python` 不是内部或外部命令 | 没装或不在 PATH | `winget install Python.Python.3.12`，装完重开终端；或让助手代跑 |
| 助手说「没有这个技能」 | 会话没重启，或文件夹套了一层 | 确认路径是 `skills/github-download-auto-selector/SKILL.md`，重启会话 |
| 节点全是 `FAIL` / `连不上` | 网络或代理把节点挡了 | 先跑 `doctor.py`，再看是不是开了全局代理 |
| 节点全是 `SLOW` | 阈值 150 KB/s 对你这段网络偏高 | 加 `--speed-limit 60`，或换个时间段重测 |
| 测速跑一半卡住 | 单个节点不吐数据 | 正常，45 秒超时会跳过它；觉得慢就 `--concurrency 8` |

还有问题，把 `doctor.py` 的完整输出贴出来——比描述「不能用」有用得多。
