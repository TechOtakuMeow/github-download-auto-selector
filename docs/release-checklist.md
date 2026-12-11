# 发布清单

一条规矩先记住：**先上 SkillHub 过安全审核，过了才发 GitHub。** 审核不过就停下，按报告改，用同一个版本号重传。

仓库有 CI（`.github/workflows/build-release.yml`）：推 tag 会重打三份人用包并挂 Release。但发版的闸门是 SkillHub 审核，不由 CI 代替；本机仍按下面的顺序走，别跳步。

## 🧭 顺序

| # | 做什么 | 命令 / 判据 |
|---|---|---|
| 1 | 改完自查，提交推送 | `git push origin main` |
| 2 | 写发布说明 | `docs/releases/<tag>.md`，跑 github-markdown 技能里的 `scripts/check_md.py`（语法）+ `tools/check_style.py`（风格）。小节固定 `📥 下载` / `▶️ 运行方式` / `🆕 本次更新` / `⚠️ 已知限制` |
| 3 | 打技能包（唯一要本地装配的） | `python tools/build_skill_package.py`，记下输出的 sha256 与字节数 |
| 4 | **传 SkillHub** | `skillhub publish dist\<包名>.zip --version X.Y.Z --changelog "…"` |
| 5 | **等审核** | `skillhub.cn/dashboard` → 我的 Skills → 查看原因。云鼎、科恩两家都过才算过 |
| 6 | 过了才打 tag | `git tag -a vX.Y.Z -m "…"` + `git push origin vX.Y.Z`。CI 随即打包、建 Release，正文自动取 `docs/releases/<tag>.md` |
| 7 | 等 CI 绿 | Actions 三个 job 全过。人用包只从 CI 出，本地不跑 `build_package.ps1` |
| 8 | 补技能包 | `gh release upload vX.Y.Z` 送审快照。CI 装配的那份只做验证，不上 Release |
| 9 | 核对线上 | `gh api repos/TechOtakuMeow/github-download-auto-selector/releases/tags/vX.Y.Z --jq '.assets[]\|{name,size,digest}'` |
| 10 | **跑 VirusTotal** | 下载线上五件到临时目录，`python tools/vt_scan.py --dir <临时目录> --tag vX.Y.Z`，自动把 VT 结果 + SkillHub 两份报告并成一张表写进 Release 正文 |
| 11 | 记指纹 | `releases/RELEASES.md` 按线上 `digest` 记，不按本地打出来的包 |

第 5 步没过就停。第 10 步不能省——VT 扫描是用户能自己核的唯一凭据。

**为什么人用包不本地打：** CI 和本地用同一个 `build_package.ps1`，但 zip 容器（时间戳、压缩实现）跨平台不同，同一份源码打出来的字节不一样。线上是哪份，指纹和 VT 就必须对哪份，所以统一让 CI 出、按线上核对。本地只在排查打包逻辑时跑一下，跑完删掉。

## 🦠 VirusTotal 怎么跑

```powershell
$env:VT_API_KEY = "你的 key"
python tools/vt_scan.py --dir dist --tag vX.Y.Z
python tools/vt_scan.py --dir dist --tag vX.Y.Z --dry-run   # 只看表格，不提交
```

- 免费额度 4 次/分钟、500 次/天，脚本每次请求间隔 16 秒，别并发跑。
- 已在 VT 库里的文件直接读统计，不重复上传（同一个 sha256 跑第二次很快）。
- 想写入 Release 正文，需要 `~/.workbuddy/gh_token` 或 `GITHUB_TOKEN`。
- **结果块由脚本写，不手写也不手删**：`<!-- vt-scan:start -->` 与 `<!-- vt-scan:end -->` 包住，重复跑原地替换。
- 云鼎的报告链接是带签名的临时地址，含云厂商 Secret ID，所以这个块**只能通过 API 写进 Release 正文，不能提交进仓库**——写进 git 会被 push protection 当成泄露密钥拒推。

## 🔁 审核没过怎么办

打开 `skillhub.cn/dashboard` → 我的 Skills → 不通过的卡片右侧「查看原因」→ 版本历史，两家各给一个链接：

- **云鼎**：`static.cloudsec.tencent.com/...`，静态 HTML，直接读
- **科恩**：`tix.qq.com/search/skill?keyword=<md5>`，纯前端渲染，要浏览器打开

按报告逐条改，**用同一个版本号**重传。平台不会因为不通过就占掉版本号，改了内容才需要换号。

## 🔒 发布前的三条硬规矩

1. **送审包留快照**：上传 SkillHub 的那份 zip 复制一份到 `releases/submitted/`，sha256 记进 `MANIFEST.md`。审核通过后 GitHub 发的必须是同一份内容，否则「审核通过」对应的不是交付物。
2. **审核期间不改文件**：从送审到出结果，不动 `src/` 与 `skill/` 里已送审的内容。改了就得重新送审。
3. **tag 不提前打**：GitHub 上不出现未过审的版本。
