<#
.SYNOPSIS
    打发行包：只带该带的东西，并在打包前做几道硬检查。

.DESCRIPTION
    发行包里放什么、不放什么，这里写死，不靠手工挑：

      所有包  SKILL.md / LICENSE.md / config.ini
              node-pool.json（内置池，直接拷，没有生成脚本）

      人用包  scripts/{speedtest,install_schedule,serve_result}.py
              packaging/win 或 packaging/unix 下的双击入口
              userscript/github-enhance.user.js（脚本自带内置池）
              -Bundle 再加 python/（嵌入式解释器）

      技能包不在这个脚本里打：python tools/build_skill_package.py
      （定时脚本会被判高危，技能包只带 speedtest.py）

      不放    memory/ dist/ archive/ docs/ tools/（全部内部）
              speedtest-result.json（我们的测速结果）
              node-pool.user.json（空文件也不发，用户要时自己建）

    打包前的检查：被标记域名命中数必须为 0；不能有 last_* 运行期字段；
    不能出现调度命令字面量；py/sh 无 BOM 且 LF；.bat 必须 CRLF + GBK 且不写 chcp；ps1 带 BOM。

.PARAMETER OutFile
    输出路径，默认 <仓库>/dist/github-download-auto-selector-<version>-<平台>.<后缀>。

.EXAMPLE
    .\tools\build_package.ps1 -Portable
    .\tools\build_package.ps1 -Bundle
    .\tools\build_package.ps1 -Unix
#>
[CmdletBinding()]
param(
    [string]$OutFile,
    [switch]$KeepStage,
    [switch]$Portable,
    [switch]$Bundle,
    [switch]$Unix
)

$ErrorActionPreference = 'Stop'

# PATH 上的 python 可能是 Windows 应用商店的占位符（跑起来 exit 9009）。
# 按「WorkBuddy 自带 -> PATH 上的真实 exe -> py 启动器」找，找不到就返回 $null。
function Resolve-Python {
    $wb = Join-Path $env:USERPROFILE '.workbuddy\binaries\python\versions'
    $curFile = Join-Path $wb 'current'
    if (Test-Path $curFile) {
        $cur = (Get-Content $curFile -Raw).Trim()
        $cand = Join-Path $wb (Join-Path $cur 'python.exe')
        if (Test-Path $cand) { return @{ Exe = $cand; Args = @() } }
    }
    foreach ($c in (Get-Command python.exe, python -CommandType Application -ErrorAction SilentlyContinue)) {
        if ($c.Source -and (Test-Path $c.Source) -and $c.Source -notmatch 'WindowsApps') {
            return @{ Exe = $c.Source; Args = @() }
        }
    }
    $py = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($py) { return @{ Exe = $py.Source; Args = @('-3') } }
    return $null
}
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

# 仓库根 = tools/ 的上一级。运行时代码与数据住在 src/，说明书住在 skill/。
$RepoRoot = Split-Path -Parent $PSScriptRoot
$SrcDir = Join-Path $RepoRoot 'src'
$SkillDir = Join-Path $RepoRoot 'skill'
if (-not (Test-Path $SrcDir)) { throw "找不到 src/ 目录" }
$utf8 = New-Object System.Text.UTF8Encoding($false)

# 版本号从 speedtest.py 的 VERSION 读。三处版本（skill / 测速脚本 / 油猴）由
# check_release.py 校验；这里只是拿它给包命名，不承担「谁是真源」的职责。
$st = Join-Path $SrcDir 'speedtest.py'
if (-not (Test-Path $st)) { throw "找不到 src/speedtest.py" }
$version = ''
foreach ($line in ([System.IO.File]::ReadAllLines($st, [System.Text.Encoding]::UTF8))) {
    if ($line -match '^VERSION\s*=\s*"([^"]+)"') { $version = $Matches[1]; break }
}
if (-not $version) { throw "speedtest.py 里没有 VERSION 常量" }

$root = Join-Path $RepoRoot 'dist/pack'
if (Test-Path $root) { Remove-Item $root -Recurse -Force }

# 解压出来的根目录名跟包名一致：Windows 版的用户会看这个目录
if ($Unix) { $stageName = "github-download-auto-selector-$version-unix" }
elseif ($Bundle) { $stageName = "github-download-auto-selector-$version-windows-x64-full" }
elseif ($Portable) { $stageName = "github-download-auto-selector-$version-windows-x64-lite" }
else { $stageName = 'github-download-auto-selector' }
$stage = Join-Path $root $stageName
New-Item -ItemType Directory -Path (Join-Path $stage 'scripts') -Force | Out-Null

# 1. 内置池：node-pool.json 本身就是发行版用的那一份，直接拷，不再经过生成脚本
$srcPool = Join-Path $SrcDir 'node-pool.json'
if (-not (Test-Path $srcPool)) { throw "找不到 node-pool.json" }
Copy-Item $srcPool (Join-Path $stage 'node-pool.json') -Force

# 2. 其余该带的
# 说明书在 skill/，参数在 src/，协议在仓库根；进包后都摊在同一层
Copy-Item (Join-Path $SkillDir 'SKILL.md') (Join-Path $stage 'SKILL.md') -Force
Copy-Item (Join-Path $SrcDir 'config.ini') (Join-Path $stage 'config.ini') -Force
Copy-Item (Join-Path $RepoRoot 'LICENSE.md') (Join-Path $stage 'LICENSE.md') -Force
# 跨 agent 安装器：把包里这份技能装进本机的 WorkBuddy / QClaw / Claude Code
Copy-Item (Join-Path $SkillDir 'install.py') (Join-Path $stage 'install.py') -Force

if ($Unix) {
    # Linux / macOS：.sh 启动器，打包成 tar.gz（zip 存不住可执行位）
    foreach ($f in (Get-ChildItem (Join-Path $RepoRoot 'packaging/unix') -File)) {
        Copy-Item $f.FullName (Join-Path $stage $f.Name) -Force
    }
} elseif ($Portable -or $Bundle) {
    # Windows 版：给从 GitHub 下载的人。.bat 是双击入口，SkillHub 不收这个扩展名，所以只在这里。
    # 同时带 SKILL.md —— 用户把整个文件夹丢给 AI 助手，助手也能直接用。
    foreach ($f in (Get-ChildItem (Join-Path $RepoRoot 'packaging/win') -File)) {
        Copy-Item $f.FullName (Join-Path $stage $f.Name) -Force
    }
} else {
    throw "技能包不在这里打：python tools/build_skill_package.py --version <版本>"
}

# 运行时脚本：人用包带上定时脚本和本地结果服务（都只服务人/浏览器，不进技能包）
foreach ($f in @('speedtest.py', 'install_schedule.py', 'serve_result.py')) {
    Copy-Item (Join-Path $SrcDir $f) (Join-Path $stage "scripts/$f") -Force
}

# 免依赖版：把嵌入式 Python 塞进 python\ ，用户机器上什么都没有也能跑
if ($Bundle) {
    $cache = Join-Path $RepoRoot '.cache'
    New-Item -ItemType Directory -Path $cache -Force | Out-Null
    $embed = Join-Path $cache 'python-3.13.17-embed-amd64.zip'
    if (-not (Test-Path $embed)) {
        Write-Host "下载嵌入式 Python 3.13.17（约 11 MB）…"
        Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip' -OutFile $embed -UseBasicParsing
    }
    $pyDir = Join-Path $stage 'python'
    New-Item -ItemType Directory -Path $pyDir -Force | Out-Null
    Expand-Archive -Path $embed -DestinationPath $pyDir -Force
}

# 浏览器端：只进 GitHub 发行包，技能包不带。
# SkillHub 把油猴脚本判成风险（注入页面 / 读本地存储 / 发通知），所以送审包里不放它。
# 脚本就是仓库里那一份，直接拷——没有构建步骤，版本号和候选清单都在文件自身。
if ($Portable -or $Bundle -or $Unix) {
    $srcUs = Join-Path $RepoRoot 'userscript/github-enhance.user.js'
    if (-not (Test-Path $srcUs)) { throw "找不到 userscript/github-enhance.user.js" }
    New-Item -ItemType Directory -Path (Join-Path $stage 'userscript') -Force | Out-Null
    Copy-Item $srcUs (Join-Path $stage 'userscript/github-enhance.user.js') -Force
}

# 3. 检查
$problems = @()

# 3.0 跨平台脚本的编码：py/sh 不能带 BOM，sh 必须是 LF（CRLF 在 Linux 上直接报错）
foreach ($f in @('scripts/speedtest.py', 'scripts/install_schedule.py', 'scripts/serve_result.py')) {
    $p = Join-Path $stage $f
    if (Test-Path $p) {
        $bytes = [System.IO.File]::ReadAllBytes($p)
        if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
            $problems += "$f 带 BOM，py/sh 不能带"
        }
        if ([System.Text.Encoding]::UTF8.GetString($bytes) -match "`r`n") {
            $problems += "$f 含 CRLF，不要在 Windows 编辑器里改成 CRLF"
        }
    }
}

# 3.0b .bat 的编码规矩：CRLF + GBK（cp936），不带 BOM，也不写 chcp
#   UTF-8 + chcp 65001 也试过：中文行会被 cmd 读串行，新解压出来的文件大约四次里错一次，
#   报「'问端口和运行方式' 不是内部或外部命令」这种莫名其妙的错。GBK 不换代码页，稳。
foreach ($f in (Get-ChildItem $stage -Filter '*.bat' -Recurse -File)) {
    $b = [System.IO.File]::ReadAllBytes($f.FullName)
    $name = $f.Name
    if ($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF) {
        $problems += ("{0} 带 BOM，cmd 会把第一行读坏" -f $name)
    }
    $lfOnly = 0
    for ($i = 0; $i -lt $b.Length; $i++) {
        if ($b[$i] -eq 10 -and ($i -eq 0 -or $b[$i - 1] -ne 13)) { $lfOnly++ }
    }
    if ($lfOnly -gt 0) {
        $problems += ("{0} 有 {1} 处裸 LF，cmd 会把 set /p 读错行" -f $name, $lfOnly)
    }
    if (@($b | Where-Object { $_ -gt 127 }).Count -gt 0) {
        $gbkText = [System.Text.Encoding]::GetEncoding(936).GetString($b)
        if ($gbkText -match 'chcp\s+65001') {
            $problems += ("{0} 里有 chcp 65001，它后面的 GBK 中文会变成乱码" -f $name)
        } else {
            $strict = New-Object System.Text.UTF8Encoding($false, $true)
            $isUtf8 = $true
            try { $null = $strict.GetString($b) } catch { $isUtf8 = $false }
            if ($isUtf8) { $problems += ("{0} 是 UTF-8，.bat 必须存成 GBK（cp936）" -f $name) }
        }
    }
}

# 3.0c 技能包不能出现调度命令字面量：科恩逐文件判定会把它读成「注册计划任务」
if (-not ($Portable -or $Bundle -or $Unix)) {
    $banned = @('schtasks', 'crontab')
    foreach ($f in (Get-ChildItem $stage -Recurse -File)) {
        $text = [System.IO.File]::ReadAllText($f.FullName, [System.Text.Encoding]::UTF8)
        foreach ($w in $banned) {
            if ($text.ToLower().Contains($w)) {
                $problems += ("{0} 含调度命令字面量 {1}，技能包会因此被判可疑" -f $f.Name, $w)
            }
        }
    }
}

# 3.1 被标记域名一个都不能出现在内置池里
# 备忘表只有我们本地有；别人跑 pack 时缺这个文件，给个提示跳过，不阻断
$denyPath = Join-Path $RepoRoot 'docs/blocked-nodes.md'
if (Test-Path $denyPath) {
    $denyText = [System.IO.File]::ReadAllText($denyPath, [System.Text.Encoding]::UTF8)
    $deny = @([regex]::Matches($denyText, 'https?://([a-zA-Z0-9][a-zA-Z0-9.-]*\.[a-zA-Z]{2,})') |
            ForEach-Object { $_.Groups[1].Value.ToLower() } | Sort-Object -Unique)
    foreach ($f in (Get-ChildItem $stage -Recurse -File)) {
        $text = [System.IO.File]::ReadAllText($f.FullName, [System.Text.Encoding]::UTF8)
        foreach ($d in $deny) {
            if ($text.ToLower().Contains($d)) { $problems += ("{0} 含被标记域名 {1}" -f $f.Name, $d) }
        }
    }
} else {
    Write-Host "[!] 没有 docs/blocked-nodes.md，跳过被标记域名检查" -ForegroundColor Yellow
}

# 3.2 不能有运行期字段
$poolJson = [System.IO.File]::ReadAllText((Join-Path $stage 'node-pool.json'), [System.Text.Encoding]::UTF8)
foreach ($k in @('last_status', 'last_speed_kbps', 'last_checked', 'last_error')) {
    if ($poolJson.Contains($k)) { $problems += "node-pool.json 仍含运行期字段 $k" }
}

# 3.3 包里不该出现用户池（空文件也不发，避免用户以为要填）
if (Test-Path (Join-Path $stage 'node-pool.user.json')) {
    $problems += "node-pool.user.json 不该随包，用户需要时自己建"
}

# 3.4 ps1 必须带 BOM
foreach ($f in (Get-ChildItem $stage -Recurse -Filter *.ps1)) {
    $b = [System.IO.File]::ReadAllBytes($f.FullName)
    if (-not ($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF)) {
        $problems += ("{0} 缺 BOM" -f $f.Name)
    }
}

if ($problems.Count -gt 0) {
    Write-Host "打包中止，先修这些：" -ForegroundColor Red
    $problems | ForEach-Object { Write-Host ("  - " + $_) -ForegroundColor Red }
    throw "发行包检查未通过"
}

# 4. 压缩
if (-not $OutFile) {
    if ($Unix) {
        $name = "dist/github-download-auto-selector-$version-unix.tar.gz"
    } elseif ($Bundle) {
        $name = "dist/github-download-auto-selector-{0}-windows-x64-full.zip" -f $version
    } elseif ($Portable) {
        $name = "dist/github-download-auto-selector-{0}-windows-x64-lite.zip" -f $version
    } else {
        $name = "dist/github-download-auto-selector-skill-{0}.zip" -f $version
    }
    $OutFile = Join-Path $RepoRoot $name
}
New-Item -ItemType Directory -Path (Split-Path -Parent $OutFile) -Force | Out-Null
if (Test-Path $OutFile) { Remove-Item $OutFile -Force }
if ($Unix) {
    # 别吞掉输出：找不到 python 或打包失败时要立刻看见
    $py = Resolve-Python
    if (-not $py) { throw "打包 tar.gz 需要 python，但没找到可用解释器" }
    & $py.Exe @($py.Args) (Join-Path $PSScriptRoot 'make_tar.py') $stage $OutFile
    if ($LASTEXITCODE -ne 0) { throw "make_tar.py 失败（exit $LASTEXITCODE）" }
} else {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::CreateFromDirectory($root, $OutFile)
}

# 不再往容器层 releases\ 回写成品（2026-12-11 定：发行包不留本地，GitHub 是唯一归档）。
# 指纹仍然手工记在 releases/RELEASES.md，上传后删 dist 里的包即可。

$hash = (Get-FileHash $OutFile -Algorithm SHA256).Hash.ToLower()
$files = @(Get-ChildItem $stage -Recurse -File)
Write-Host ""
Write-Host ("发行包：{0}" -f $OutFile)
Write-Host ("文件 {0} 个，{1:N0} 字节" -f $files.Count, (Get-Item $OutFile).Length)
Write-Host ("sha256：{0}" -f $hash) -ForegroundColor Green
$files | ForEach-Object { Write-Host ("  " + $_.FullName.Substring($stage.Length + 1)) }

# 组装目录一套 11 MB 上下（带 python 时更大），留着只会越攒越多。
# 清理失败不该让已经打好的包算失败，所以只提示。
if (-not $KeepStage -and (Test-Path $root)) {
    try { Remove-Item $root -Recurse -Force -ErrorAction Stop }
    catch { Write-Host "[!] 组装目录没删掉，下次打包开头会覆盖：$root" -ForegroundColor Yellow }
}
