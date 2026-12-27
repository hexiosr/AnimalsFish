param(
    [string]$Python = '',
    [string]$BuildRoot = 'D:\AnimalsFish-build',
    [switch]$ReinstallDeps
)

$ErrorActionPreference = 'Stop'
$srcRoot = $PSScriptRoot

if (-not $Python) {
    $candidate = 'C:\Users\ziphoto\AppData\Local\Programs\Python\Python312\python.exe'
    if (Test-Path $candidate) {
        $Python = $candidate
    } else {
        $cmd = Get-Command python -ErrorAction SilentlyContinue
        if (-not $cmd) { throw '未找到 Python 3.12，请通过 -Python 指定 python.exe 路径' }
        $Python = $cmd.Source
    }
}

& $Python -m PyInstaller --version *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host '未检测到 PyInstaller，正在安装...'
    & $Python -m pip install pyinstaller
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller 安装失败' }
}

$libs = Join-Path $BuildRoot 'pylibs'
if ($ReinstallDeps -and (Test-Path $libs)) {
    Remove-Item -Recurse -Force $libs
}
if (-not (Test-Path (Join-Path $libs 'PySide6'))) {
    Write-Host "安装依赖到 $libs ..."
    New-Item -ItemType Directory -Force -Path $libs | Out-Null
    & $Python -m pip install --no-cache-dir --target $libs -r (Join-Path $srcRoot 'requirements.txt')
    if ($LASTEXITCODE -ne 0) { throw '依赖安装失败' }
    # pip --target 安装的 pywin32 不会自动把运行库放进 win32 目录，这里补一份
    $sys32 = Join-Path $libs 'pywin32_system32'
    if (Test-Path $sys32) {
        foreach ($dst in @((Join-Path $libs 'win32'), $libs)) {
            New-Item -ItemType Directory -Force -Path $dst | Out-Null
            Copy-Item (Join-Path $sys32 '*.dll') $dst -Force
        }
    }
}

$stage = Join-Path $BuildRoot 'stage'
if (Test-Path $stage) { Remove-Item -Recurse -Force $stage }
New-Item -ItemType Directory -Force -Path $stage | Out-Null
Copy-Item (Join-Path $srcRoot 'main.py') $stage
Copy-Item (Join-Path $srcRoot 'src') (Join-Path $stage 'src') -Recurse
Copy-Item (Join-Path $srcRoot 'resources') (Join-Path $stage 'resources') -Recurse
Get-ChildItem $stage -Recurse -Directory -Filter '__pycache__' -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force

$env:ANIMALSFISH_STAGE = $stage
$env:ANIMALSFISH_LIBS = $libs
$env:PYTHONPATH = "$libs;$libs\win32;$libs\win32\lib;$libs\pythonwin"
$env:PYTHONDONTWRITEBYTECODE = '1'

$work = Join-Path $BuildRoot 'work'
$dist = Join-Path $srcRoot 'dist'
if (Test-Path $work) { Remove-Item -Recurse -Force $work }
# 清理旧的单文件 exe 与旧分文件夹产物，保证 dist 下只有当前这一版
$oldExe = Join-Path $dist 'AnimalsFish.exe'
if (Test-Path $oldExe) { Remove-Item -Force $oldExe }
$oldFolder = Join-Path $dist 'AnimalsFish'
if (Test-Path $oldFolder) { Remove-Item -Recurse -Force $oldFolder }
$spec = Join-Path $srcRoot 'packaging\AnimalsFish.spec'
& $Python -m PyInstaller --noconfirm --clean --distpath $dist --workpath $work $spec
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller 打包失败' }

$outFolder = Join-Path $dist 'AnimalsFish'
$outExe = Join-Path $outFolder 'AnimalsFish.exe'
if (-not (Test-Path $outExe)) { throw "未找到打包产物: $outExe" }

# 清理中间文件，保留 pylibs 以便下次增量复用
Remove-Item -Recurse -Force $work, $stage -ErrorAction SilentlyContinue
$total = (Get-ChildItem $outFolder -Recurse -File | Measure-Object -Property Length -Sum).Sum
Write-Host "打包完成（分文件夹版）: $outExe"
Write-Host "整个 AnimalsFish 文件夹需一起保留，总大小 $([math]::Round($total / 1MB, 1)) MB"