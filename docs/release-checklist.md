# 发布清单

一条规矩先记住：**先上 SkillHub 过安全审核，过了才发 GitHub。** 审核不过就停下，按报告改，用同一个版本号重传。

仓库有 CI（`.github/workflows/build-release.yml`）：推 tag 会重打三份人用包并挂 Release。但发版的闸门是 SkillHub 审核，不由 CI 代替；本机仍按下面的顺序走，别跳步。

## 🧭 顺序

| # | 做什么 | 命令 / 判据 |
|---|---|---|
| 1 | 改完自查，提交推送 | `git push origin main` |
| 2 | 写发布说明 | `docs/releases/<tag>.md`，跑 github-markdown 技能里的 `scripts/check_md.py`（语法）+ `tools/check_style.py`（风格）。小节固定 `📥 下载` / `▶️ 运行方式` / `🆕 本次更新` / `⚠️ 已知限制` |
| 3 | 打技能包 | `python tools/build_skill_package.py`，记下输出的 sha256 与字节数 |
| 4 | **传 SkillHub** | `skillhub publish dist\<包名>.zip --version X.Y.Z --changelog "…"` |
| 5 | **等审核** | `skillhub.cn/dashboard` → 我的 Skills → 查看原因。云鼎、科恩两家都过才算过 |
| 6 | 过了才打 tag | `git tag -a vX.Y.Z -m "…"` + `git push origin vX.Y.Z` |
| 7 | **对账** | `python tools\check_release.py --version X.Y.Z`：本地技能包的 sha256 必须等于 MANIFEST 里送审那份。不一致就停 |
| 8 | 建 Release、传资产 | 正文用 `docs/releases/<tag>.md`；资产 = 技能包（与 SkillHub 同一份）+ 油猴脚本 + 两个 Windows 包 + unix 包，共五个 |
| 9 | **跑 VirusTotal** | `python tools/vt_scan.py --dir dist --tag vX.Y.Z`，自动把 VT 结果 + SkillHub 两份报告并成一张表写进 Release 正文 |

第 5 步没过就停。第 9 步不能省——VT 扫描是用户能自己核的唯一凭据。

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
