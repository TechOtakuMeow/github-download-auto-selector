# 进不了内置池的域名（备忘）

这些节点没死，速度也不差——是**安全情报把它们判为可疑**，所以只放在我们自己的 `node-pool.user.json` 里，不进 `node-pool.json`（内置池），也不随包分发。这份表只是备忘：改名、复查评分时用。

| 域名 | base | 情报评分 | 提供方 |
| --- | --- | --- | --- |
| edgeone.gh-proxy.org | `https://edgeone.gh-proxy.org/` | m=8 / s=2 | gh-proxy.com |
| cdn.gh-proxy.org | `https://cdn.gh-proxy.org/` | m=8 / s=1 | gh-proxy.com |
| ghproxy.it | `https://ghproxy.it/` | m=16 / s=2 | @yionchilau |
| gh-proxy.org | `https://gh-proxy.org/` | m=8 / s=3 | gh-proxy.com |
| gh.ddlc.top | `https://gh.ddlc.top/` | m=8 / s=5 | @mtr-static-official |
| ghfile.geekertao.top | `https://ghfile.geekertao.top/` | m=10 / s=2 | ghfile.geekertao.top |
| gh-proxy.com | `https://gh-proxy.com/` | m=7 / s=1（h=54 / u=31） | 公开节点列表 |
| ghproxy.net | `https://ghproxy.net/` | m=5 / s=3（h=55 / u=30） | ghproxy.net |
| gh.sixyin.com | `https://gh.sixyin.com/` | —（科恩判域名可疑，未给引擎数） | 科恩复核 |
| gh.xxooo.cf | `https://gh.xxooo.cf/` | —（科恩判域名可疑，未给引擎数） | 科恩复核 |
| ghproxy.053000.xyz | `https://ghproxy.053000.xyz/` | —（科恩判域名可疑，未给引擎数） | 科恩复核 |

`m` / `s` / `h` / `u` 是 VirusTotal 口径的**引擎计数**，不是 0–10 的评分：

| 字段 | 含义 |
| --- | --- |
| `m` | 判为 malicious（恶意）的引擎数 |
| `s` | 判为 suspicious（可疑）的引擎数 |
| `h` | 判为 harmless（无害）的引擎数 |
| `u` | 判为 undetected（未检出）的引擎数 |

四个数相加恒等于检测引擎总数。本表里 gh-proxy.com 是 7+1+54+31 = 93，ghproxy.net 是 5+3+55+30 = 93，对得上，所以这个解释站得住。

池子的准入线是：**m ≥ 5 或 s ≥ 5 一律不进池**——即「至少 5 家引擎判恶意或可疑」，不是「评分到 5 分」。

（2026-12-06 更正：早先这里写成「m/s 是恶意/可疑评分，h/u 是命中数与关联 URL 数」，是猜的，错了。腾讯 TIX 自己的 API 里根本没有这四个字段，它用 `result`（black/white/suspicious/info）+ `threat_level`（0–5）表达判定。）

前 6 个是 1.0.1 之前移出的，后 2 个是 1.0.2 按第二份审核报告（3094874）移出的。两次都是先漏后补——第一次只看到点名的那几个，没意识到同一批域名里还有评分没公开的。

## 为什么移出

SkillHub 每次上传都会跑一遍安全审核，判「可疑风险」的命中的都是同一件事：池内存在被信誉情报标记的域名，而技能默认取首个可用节点。

- 2026-12-06 报告 3094708（1.0.0，58 分）：点出 6 个域名，另外指出 digest 与下载物同源、校验失效。
- 2026-12-06 报告 3094874（1.0.1，62 分）：点出 `gh-proxy.com`、`ghproxy.net` 两个漏网的，并指出 `SKILL.md` 声称「m ≥ 5 或 s ≥ 5 不进池」与池内实际不符。

其余检测面每次都是安全：命令执行、数据外传、文件访问、Prompt 注入、远程脚本执行、编码混淆、其他，0 项恶意检出。

那次审核还指出了一个真缺陷：校验用的 `digest` 原本也从加速节点取，等于让同一个第三方既送快递又写签收单。该问题已独立修复（见 `SKILL.md` 的「校验」一节），与本节无关。

## 想继续用怎么办

不用额外操作。它们在我们的 `node-pool.user.json`（用户池）里，测速时自动跟内置池合并——**默认就在用**，速度最快的那几个照常参与。

这个文件不进发行包（`tools/build_package.ps1` 只带 `skill/` 与 `packaging/` 里的东西），但留在仓库里当维护备忘。打包脚本会读它，确认内置池里没有这些域名。

自己权衡：域名被情报标记，通常意味着历史上出现过劫持、投毒、钓鱼，或与其他恶意基础设施共 IP。下载敏感文件时不要走。

## 备注

- 情报评分会变，域名也会换手。隔一段时间可以重新查，评分降下来了再挪回池子。
- `tools/build_package.ps1` 会读这份表做检查：内置池里出现任何一条就中止打包。
