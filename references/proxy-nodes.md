# GitHub 加速节点全表

本文件是**记录**，不参与决策。Agent 选节点只看 `node-pool.json`（数组顺序 + 本机测出来的 last_status）。

节点总数 **69**，最近整理 2026-12-06。**本表不含任何速度或排名**——谁快谁慢取决于你自己的网络，装完跑一次测速。

**收录原则：找到就记，不因当前不可用而删。** 失败节点留在池里，下次重测可能复活；你这边连不上的，换个网络环境可能就是通的。

**例外：被安全情报判为可疑的域名不进表、不进池**（m ≥ 5 或 s ≥ 5）。2026-12-06 有两批共 8 个域名因此移出（两份审核报告累计），移出的域名与依据记在 `references/flagged-nodes.md`。

测速素材：`who-ate-my-rice-v1.1.0-windows-x64-full.zip`（10.5 MB，自己仓库的冷门 release，避开 CDN 缓存假速度）

## A. 完整能下完的节点

| # | 节点 | base | 备注 |
|---|---|---|---|
| 1 | github.mlmle.cn | `https://github.mlmle.cn/` |  |
| 2 | gh.idayer.com | `https://gh.idayer.com/` |  |
| 3 | ghproxy.monkeyray.net | `https://ghproxy.monkeyray.net/` |  |
| 4 | github.boki.moe | `https://github.boki.moe/` |  |
| 5 | gg.z321.cc.cd | `https://gg.z321.cc.cd/` |  |
| 6 | ghfast.top | `https://ghfast.top/` |  |
| 7 | gh.chjina.com | `https://gh.chjina.com/` |  |
| 8 | github.ednovas.xyz | `https://github.ednovas.xyz/` |  |
| 9 | github.tianrld.top | `https://github.tianrld.top/` |  |
| 10 | github.788787.xyz | `https://github.788787.xyz/` |  |
| 11 | gitproxy.mrhjx.cn | `https://gitproxy.mrhjx.cn/` |  |
| 12 | github.880824.xyz | `https://github.880824.xyz/` |  |
| 13 | cdn.crashmc.com | `https://cdn.crashmc.com/` |  |
| 14 | fastgit.cc | `https://fastgit.cc/` |  |
| 15 | free.cn.eu.org | `https://free.cn.eu.org/` |  |
| 16 | rapidgit.jjda.de5.net | `https://rapidgit.jjda.de5.net/` |  |
| 17 | getgit.love8yun.eu.org | `https://getgit.love8yun.eu.org/` |  |
| 18 | ggg.clwap.dpdns.org | `https://ggg.clwap.dpdns.org/` |  |
| 19 | github.ihnic.com | `https://github.ihnic.com/` |  |
| 20 | ghproxy.xzhouqd.com | `https://ghproxy.xzhouqd.com/` |  |
| 21 | gh.monlor.com | `https://gh.monlor.com/` |  |
| 22 | github.cnxiaobai.com | `https://github.cnxiaobai.com/` |  |

## B. 轻量探测通过、尚未测速

用 70 KB 的 lite 包验证「格式对、能拿到正确大小」，没跑 10.5 MB 全量测速。下次 `-UpdatePool` 会补速度。

| 节点 | base | 来源 | 备注 |
|---|---|---|---|
| api.gitproxy.dev | `https://api.gitproxy.dev/` | QQday 榜单(qqday) |  |
| cfgh.ikgy.top | `https://cfgh.ikgy.top/` | QQday 榜单(qqday) | 轻量文件可通，但 10.5MB 完整包曾截断，需复测 |
| gh.07150721.xyz | `https://gh.07150721.xyz/` | QQday 榜单(qqday) |  |
| gh.198962.xyz | `https://gh.198962.xyz/` | QQday 榜单(qqday) |  |
| gh.996986.xyz | `https://gh.996986.xyz/` | QQday 榜单(qqday) |  |
| gh.acmsz.top | `https://gh.acmsz.top/` | QQday 榜单(qqday) |  |
| gh.dpik.top | `https://gh.dpik.top/` | QQday 榜单(qqday) |  |
| gh.inkchills.cn | `https://gh.inkchills.cn/` | QQday 榜单(qqday) |  |
| gh.noki.icu | `https://gh.noki.icu/` | QQday 榜单(qqday) | 轻量文件可通，但 10.5MB 完整包曾截断，需复测 |
| gh.nxnow.top | `https://gh.nxnow.top/` | QQday 榜单(qqday) |  |
| ghm.078465.xyz | `https://ghm.078465.xyz/` | QQday 榜单(qqday) |  |
| ghproxy.053000.xyz | `https://ghproxy.053000.xyz/` | QQday 榜单(qqday) |  |
| git.820828.xyz | `https://git.820828.xyz/` | QQday 榜单(qqday) |  |
| git.951959483.xyz | `https://git.951959483.xyz/` | QQday 榜单(qqday) |  |
| github-proxy.lixxing.top | `https://github-proxy.lixxing.top/` | QQday 榜单(qqday) |  |
| github.boringhex.top | `https://github.boringhex.top/` | QQday 榜单(qqday) |  |
| github.chenc.dev | `https://github.chenc.dev/` | QQday 榜单(qqday) |  |
| github.crdz.eu.org | `https://github.crdz.eu.org/` | QQday 榜单(qqday) |  |
| github.ikgy.top | `https://github.ikgy.top/` | QQday 榜单(qqday) |  |
| github.tbap.top | `https://github.tbap.top/` | QQday 榜单(qqday) |  |
| github.zzrbk.xyz | `https://github.zzrbk.xyz/` | QQday 榜单(qqday) |  |
| gp.871201.xyz | `https://gp.871201.xyz/` | QQday 榜单(qqday) |  |
| proxy.baguoyuyan.com | `https://proxy.baguoyuyan.com/` | QQday 榜单(qqday) |  |

## C. 格式不兼容（脚本跳过，需按说明人工拼）

| 节点 | 用法 | 说明 |
|---|---|---|
| cors.isteed.cc | `https://cors.isteed.cc/` | 无协议头形式 https://cors.isteed.cc/github.com/... |
| down.npee.cn | `https://down.npee.cn/` | 查询参数形式 /?https://github.com/... |
| moeyy.cn | `https://moeyy.cn/gh-proxy/` | 功能全（含 API/Clone/Release），但路径非标准拼接 |
| raw.ihtw.moe | `https://raw.ihtw.moe/` | 仅 raw，且无协议头 |
| xget.xi-xu.me | `https://xget.xi-xu.me/` | 走 /gh/{owner}/{repo} 专用路径 |

## D. 上次检查失败（保留，下次重测可能恢复）

| 节点 | base | 失败原因 | 检查日期 |
|---|---|---|---|
| gh.h233.eu.org | `https://gh.h233.eu.org/` | - | 2026-12-06 |
| gh.jasonzeng.dev | `https://gh.jasonzeng.dev/` | - | 2026-12-06 |
| gh.padao.fun | `https://gh.padao.fun/` | URLError:Tunnel connection failed: 502 Bad Gatewa | 2026-12-06 |
| gh.qfmc0721.cc | `https://gh.qfmc0721.cc/` | URLError:Tunnel connection failed: 502 Bad Gatewa | 2026-12-06 |
| gh.sixyin.com | `https://gh.sixyin.com/` | URLError:[SSL: CERTIFICATE_VERIFY_FAILED] certifi | 2026-12-06 |
| gh.xxooo.cf | `https://gh.xxooo.cf/` | - | 2026-12-06 |
| gh.zwy.one | `https://gh.zwy.one/` | - | 2026-12-06 |
| ghp.keleyaa.com | `https://ghp.keleyaa.com/` | - | 2026-12-06 |
| ghproxy.cxkpro.top | `https://ghproxy.cxkpro.top/` | - | 2026-12-06 |
| ghproxy.homeboyc.cn | `https://ghproxy.homeboyc.cn/` | http_403 | 2026-12-06 |
| ghpxy.hwinzniej.top | `https://ghpxy.hwinzniej.top/` | - | 2026-12-06 |
| git.669966.xyz | `https://git.669966.xyz/` | http_502 | 2026-12-06 |
| git.yylx.win | `https://git.yylx.win/` | - | 2026-12-06 |
| github.akams.cn | `https://github.akams.cn/` | http_404 | 2026-12-06 |
| github.geekery.cn | `https://github.geekery.cn/` | - | 2026-12-06 |
| github.tbedu.top | `https://github.tbedu.top/` | - | 2026-12-06 |
| hydra.javad.dev | `https://hydra.javad.dev/` | http_404 | 2026-12-06 |
| mirror.houlang.cloud | `https://mirror.houlang.cloud/` | size_3914 | 2026-12-06 |
| wget.la | `https://wget.la/` | - | 2026-12-06 |

## E. 另一种思路（不是前缀代理，不进池）

| 服务 | 形态 | 适用 |
|---|---|---|
| gitclone.com | `git config url."https://gitclone.com".insteadOf https://` | 只做 clone，缓存型，首次慢 |
| cdn.jsdelivr.net | `https://cdn.jsdelivr.net/gh/{u}/{r}@{b}/{path}` | 只取仓库单文件，不能下 release |
| bgithub.xyz / kkgithub.com / github.ur1.fun / m.bdnb.cn | 替换 github.com 域名 | 网页浏览镜像，不是文件代理 |
| mirrors.tuna.tsinghua.edu.cn/github-release | 按项目名检索 | 只覆盖被收录的 Release，学术场景 |
