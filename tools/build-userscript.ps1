<#
.SYNOPSIS
    把候选节点清单注入油猴脚本，产出 dist/github-enhance.user.js。

.DESCRIPTION
    脚本本体是固定的，注入的只是「候选域名清单」——name + base，不含任何速度或可用性结论。
    速度数据由用户自己跑 speedtest.ps1 -Publish 得到，再导入脚本，不进这个文件。

    为什么清单可以进脚本、速度不能：域名是事实，谁快谁慢取决于每个人的网络。

.PARAMETER Source
    候选来源，默认读 node-pool.json（内置池）。只取 name / base 两个字段。

.EXAMPLE
    .\build-userscript.ps1
#>
[CmdletBinding()]
param(
    [string]$SkillDir,
    [string]$Source = 'node-pool.json',
    [string]$OutFile
)

$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

if (-not $SkillDir) { $SkillDir = Split-Path -Parent $PSScriptRoot }
function Resolve-InSkill([string]$p) {
    if ([System.IO.Path]::IsPathRooted($p)) { return $p }
    return (Join-Path $SkillDir $p)
}

$srcPath = Resolve-InSkill $Source
$tplPath = Resolve-InSkill 'userscript/github-enhance.user.js'
if (-not (Test-Path $srcPath)) { throw "找不到节点池：$srcPath" }
if (-not (Test-Path $tplPath)) { throw "找不到脚本模板：$tplPath" }

$pool = [System.IO.File]::ReadAllText($srcPath, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
$nodes = @($pool.nodes | Where-Object { $_.base -and $_.name } |
        Sort-Object { $_.name } |
        ForEach-Object { $_.name } )

# 生成 JS 数组字面量（只放 name/base）
$lines = @()
foreach ($n in ($pool.nodes | Sort-Object { $_.name })) {
    if (-not $n.base -or -not $n.name) { continue }
    $lines += ('    {{ name: "{0}", base: "{1}" }}' -f $n.name, $n.base)
}
$arrayJs = "[`n" + ($lines -join ",`n") + "`n]"

$js = [System.IO.File]::ReadAllText($tplPath, [System.Text.Encoding]::UTF8)

# 版本号跟项目走：从 SKILL.md 的 frontmatter 取，覆盖脚本模板里的 @version
$skillMd = Join-Path $SkillDir 'SKILL.md'
if (Test-Path $skillMd) {
    $ver = ''
    foreach ($l in [System.IO.File]::ReadAllLines($skillMd, [System.Text.Encoding]::UTF8)) {
        if ($l -match '^version:\s*(\S+)') { $ver = $Matches[1]; break }
    }
    if ($ver) {
        $js = [regex]::Replace($js, '(?m)^//\s*@version\s+\S+$', "// @version      $ver", 1)
        Write-Host ("版本号取自 SKILL.md：{0}" -f $ver) -ForegroundColor DarkGray
    }
}

$pattern = '(?m)^(\s*)const CANDIDATES = /\*INJECT_CANDIDATES\*/ .*;$'
if ($js -notmatch $pattern) { throw "脚本模板里找不到 CANDIDATES 注入点" }
$js = [regex]::Replace($js, $pattern, { param($m) $m.Groups[1].Value + 'const CANDIDATES = ' + $arrayJs + ';' })

if (-not $OutFile) { $OutFile = Join-Path $SkillDir 'dist/github-enhance.user.js' }
New-Item -ItemType Directory -Path (Split-Path -Parent $OutFile) -Force | Out-Null
$utf8 = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($OutFile, $js, $utf8)

$releases = Join-Path (Split-Path -Parent $SkillDir) 'releases'
if (Test-Path $releases) {
    Copy-Item $OutFile (Join-Path $releases (Split-Path -Leaf $OutFile)) -Force
}

$hash = (Get-FileHash $OutFile -Algorithm SHA256).Hash.ToLower()
Write-Host ""
Write-Host ("油猴脚本：{0}" -f $OutFile)
Write-Host ("候选节点 {0} 个（只有 name/base，无速度）" -f @($lines).Count)
Write-Host ("{0:N0} 字节，sha256 {1}" -f (Get-Item $OutFile).Length, $hash) -ForegroundColor Green
