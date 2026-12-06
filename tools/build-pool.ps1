<#
.SYNOPSIS
    从全量源数据生成内置池 / 我们自己的用户池 / 发行版池。

.DESCRIPTION
    三个文件的关系：

      references/node-pool-full.json    全量源数据，所有找到的节点都在，不随包
      node-pool.json                    内置池：公开、过得了审的公益节点，随包发布
      node-pool.user.json               我们自己的用户池：被情报命中、不适合公开的节点，
                                        只在本机用，不进包也不进仓库（.gitignore 已排除）

    池子只做存储。它记的是「有哪些节点」，不记「哪个快」——速度写在 speedtest-result.json，
    运行时不会回写这里。所以这里没有任何 last_* 字段，脚本也不会改它。

    三种输出：

      默认            内置池 → node-pool.json
      -UserPool       用户池 → node-pool.user.json（被情报命中的节点）
      -ForRelease     发行版 → 交给 pack.ps1

.PARAMETER UserPool
    生成我们自己的用户池：只写被情报命中的节点，不随包、不进仓库。

.PARAMETER ForRelease
    生成发行版池：与内置池同内容，供 pack.ps1 打包用。

.PARAMETER OutFile
    输出路径，默认按类型自动命名。

.EXAMPLE
    .\build-pool.ps1
.EXAMPLE
    .\build-pool.ps1 -UserPool
.EXAMPLE
    .\build-pool.ps1 -ForRelease -OutFile .\dist\node-pool.json
#>
[CmdletBinding()]
param(
    [switch]$UserPool,
    [switch]$ForRelease,
    [string]$SkillDir,
    [string]$OutFile,
    [string]$FullPool = 'references/node-pool-full.json',
    [string]$Denylist = 'references/flagged-nodes.md'
)

$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

if (-not $SkillDir) { $SkillDir = Split-Path -Parent $PSScriptRoot }
function Resolve-InSkill([string]$p) {
    if ([System.IO.Path]::IsPathRooted($p)) { return $p }
    return (Join-Path $SkillDir $p)
}

$fullPath = Resolve-InSkill $FullPool
$denyPath = Resolve-InSkill $Denylist
if (-not (Test-Path $fullPath)) { throw "找不到全量池：$fullPath" }
if (-not (Test-Path $denyPath)) { throw "找不到情报名单：$denyPath" }

$utf8 = New-Object System.Text.UTF8Encoding($false)
$pool = [System.IO.File]::ReadAllText($fullPath, [System.Text.Encoding]::UTF8) | ConvertFrom-Json

# 名单里的域名：从 flagged-nodes.md 的 URL 里抠出来
$denyText = [System.IO.File]::ReadAllText($denyPath, [System.Text.Encoding]::UTF8)
$deny = @([regex]::Matches($denyText, 'https?://([a-zA-Z0-9][a-zA-Z0-9.-]*\.[a-zA-Z]{2,})') |
        ForEach-Object { $_.Groups[1].Value.ToLower() } | Sort-Object -Unique)
Write-Host ("情报名单：{0} 个域名" -f $deny.Count) -ForegroundColor DarkGray

function Get-HostOf($n) {
    try { return ([uri]$n.base).Host.ToLower() } catch { return '' }
}

$hit = @($pool.nodes | Where-Object { $deny -contains (Get-HostOf $_) })
$clean = @($pool.nodes | Where-Object { $deny -notcontains (Get-HostOf $_) })

# 一个节点只留「它是什么」：名字、站根地址，以及用得上的少量标注。
# region 是「未标注」时不写；style 只在非默认拼法（custom）时写；note 只给 custom 用。
function Get-Node($n) {
    $o = [ordered]@{ name = $n.name; base = $n.base }
    if ($n.region -and "$($n.region)" -ne '未标注') { $o.region = $n.region }
    if ($n.style -and "$($n.style)" -ne 'origin') { $o.style = $n.style }
    if ($n.note) { $o.note = $n.note }
    return $o
}

function Write-Pool([string]$path, $nodes, [string]$description) {
    # 中性顺序：按名称排。数组顺序不代表任何推荐
    $body = @($nodes | Sort-Object { $_.name } | ForEach-Object { Get-Node $_ })

    $obj = [ordered]@{
        schema_version = 3
        description    = $description
        source         = $pool.source
        created        = $pool.created
        updated        = (Get-Date).ToString('yyyy-MM-dd')
        nodes          = $body
    }
    $json = $obj | ConvertTo-Json -Depth 6
    $json = $json.Replace([string]([char]13) + [char]10, [string]([char]10))
    # ConvertTo-Json 会把中文转成 \uXXXX，还原回去
    $json = [regex]::Replace($json, '\\u([0-9a-fA-F]{4})', {
            param($m)
            [string][char][Convert]::ToInt32($m.Groups[1].Value, 16)
        })
    [System.IO.File]::WriteAllText($path, $json, $utf8)
    Write-Host ("写入 {0}：{1} 个节点" -f (Split-Path -Leaf $path), @($body).Count)
}

if ($UserPool) {
    $out = if ($OutFile) { Resolve-InSkill $OutFile } else { Join-Path $SkillDir 'node-pool.user.json' }
    Write-Pool $out $hit (
        "用户池（本机自用）：被安全情报命中、不适合公开的节点。" +
        "不随包、不进仓库。运行时与内置池合并去重，先出现的优先。")
    Write-Host "这个池子不能拿去送审，别提交进 git" -ForegroundColor Yellow
} elseif ($ForRelease) {
    $out = if ($OutFile) { Resolve-InSkill $OutFile } else { Join-Path $SkillDir 'node-pool.release.json' }
    Write-Pool $out $clean (
        "GitHub 加速节点池（候选清单）。加速 URL = base + 完整原始 URL。" +
        "只列节点，不含任何速度或可用性结论——谁快谁慢要自己测，测完写 speedtest-result.json。")
} else {
    $out = if ($OutFile) { Resolve-InSkill $OutFile } else { Join-Path $SkillDir 'node-pool.json' }
    Write-Pool $out $clean (
        "GitHub 加速节点池（内置池）。公开、过得了安全审核的公益节点，只做存储。" +
        "加速 URL = base + 完整原始 URL。不含速度结论，运行时不会被改写。")
    Write-Host ("内置池 {0} 个 / 命中情报 {1} 个 / 全量 {2} 个" -f $clean.Count, $hit.Count, @($pool.nodes).Count)
}
