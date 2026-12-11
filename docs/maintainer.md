# 维护笔记（不进发行包）

开发者自己看的：池子怎么改、包怎么打、编码什么规矩。用户文档在 `README.md`。

## 🗂 两个池，没有第三个

| 文件 | 角色 | 随包 |
| --- | --- | --- |
| `node-pool.json` | 内置池，只放过了安全情报的节点 | 是 |
| `node-pool.user.json` | 用户池，自己加的，默认不存在 | 否 |

- **加节点**：直接改上面两个文件，一条只写 `base`（代理站根地址 + 结尾斜杠），显示名自动从地址推出来。没有生成脚本，测速跑的就是两者的并集。
- **池子只存候选**：不写 `last_*`、不写速度。测出来 `fail` 也留着——今天不通的节点，换个网络可能就通了。
- **被情报命中的域名不进内置池**：名单与判定理由记 `docs/blocked-nodes.md`，这类只放用户池。

## 🗃 仓库结构

GitHub 仓库是完整项目；SkillHub 上架的只是子集。代码只有一份，住在 `src/`；技能包由 `build_skill_package.py` 从 `src/` 挑脚本装配。

```
src/                   全部运行时代码 + 它读的数据
  speedtest.py         测速本体
  install_schedule.py  注册定时任务（只进 GitHub 包）
  serve_result.py      本机结果服务（只进 GitHub 包）
  config.ini           测速参数，用户可改
  node-pool.json       内置池，随包
skill/                 技能源：SKILL.md + install.py，脚本由构建从 src/ 挑
packaging/             发行包里的入口脚本，构建时按平台拷进包根
  win/                 .bat 双击入口（4 个）+ _findpy.bat + README.txt
  unix/                .sh 入口（4 个）+ _findpy.sh + README.txt
userscript/            油猴脚本，只进 GitHub 发行包
tools/                 内部工具，不随包（打包 / 技能装配 / 对账 / 风格检查 / VT）
docs/                  维护笔记、被标记域名表、发布说明
dist/   .cache/        打包产物与嵌入式 Python 缓存（不进仓库）
```

## 📦 打包

人用包只从 CI 出（推 tag 触发），本地不手工打。CI 跑的也是 `tools/build_package.ps1`：直接拷 `node-pool.json`（它就是发行版用的那份），再检查被标记域名 0 命中、无 `last_*` 字段、无空用户池、无调度命令字面量、py 不带 BOM、bat 编码合规，任一项不过直接中止。

SkillHub 的技能包走 `python tools/build_skill_package.py`：上架清单（`INCLUDE` / `DATA`）写在脚本头部，只有 `speedtest.py` 与 `config.ini`、`node-pool.json` 进包；`install_schedule.py`（调 schtasks，逐文件扫描判高危）和 `serve_result.py`（起本地端口）只进 GitHub 包。发版时加 `--install` 把装配好的技能复制到 `~/.workbuddy/skills/`。

包里只放一份 `README.txt`（约 3.5 KB：先跑测速、三种用法、每个文件干什么、六条常见问题，末尾挂项目主页），长说明只维护仓库里的 `README.md`——那份服务 GitHub 页面，不在包里重复，免得两处不同步。

编码规矩：

- `.py`：UTF-8 无 BOM、LF
- `.bat`：CRLF + GBK（cp936）、无 BOM，且不写 `chcp`——换了代码页，后面的中文会被 cmd 读串行
- `.sh`：LF，保住执行位
- `.ps1`：带 BOM

## 📁 工作目录约定

```
github-download-auto-selector/
├── project/            git 仓库本体
├── releases/           送审快照与指纹索引（成品不留本地，GitHub 是唯一归档）
└── .workbuddy/memory/  开发记录（不进仓库）
```
