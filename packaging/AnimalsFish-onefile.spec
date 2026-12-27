# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for AnimalsFish 0.1.0 single-file build (no-update build).
# build.ps1 -OneFile sets ANIMALSFISH_STAGE and ANIMALSFISH_LIBS before invoking PyInstaller.
import os
from PyInstaller.utils.hooks import collect_all

stage = os.environ.get('ANIMALSFISH_STAGE') or os.path.join(SPECPATH, '..', 'stage')
pylibs = os.environ.get('ANIMALSFISH_LIBS') or os.path.join(SPECPATH, '..', 'pylibs')
stage = os.path.abspath(stage)
pylibs = os.path.abspath(pylibs)
version_file = os.path.join(SPECPATH, 'version_info.txt')

datas = [(os.path.join(stage, 'resources'), 'resources')]
binaries = []
hiddenimports = [
    'win32api', 'win32con', 'win32gui', 'win32process', 'win32clipboard',
    'win32timezone', 'win32com', 'win32com.client', 'pythoncom', 'pywintypes',
    'wmi', 'pygame', 'pynput.keyboard', 'pynput.mouse',
    'rapidfuzz', 'pyclipper', 'shapely', 'opencc', 'yaml', 'mss',
]
for pkg in ['qfluentwidgets', 'qframelesswindow', 'rapidocr_onnxruntime', 'opencc', 'onnxruntime']:
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    [os.path.join(stage, 'main.py')],
    pathex=[
        stage, pylibs,
        os.path.join(pylibs, 'win32'),
        os.path.join(pylibs, 'win32', 'lib'),
        os.path.join(pylibs, 'pythonwin'),
    ],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'scipy', 'pytest', 'IPython', 'notebook'],
    noarchive=False,
)
def _drop_webengine(items):
    filtered = []
    for item in items:
        name = str(item[0]).replace('\\', '/').lower()
        if 'webengine' in name:
            continue
        filtered.append(item)
    return filtered

a.binaries = _drop_webengine(a.binaries)
a.datas = _drop_webengine(a.datas)

pyz = PYZ(a.pure)
# 单文件版（onefile）：所有依赖打进一个 exe，启动时解压到临时目录运行
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='AnimalsFish',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(stage, 'resources', 'favicon.ico'),
    version=version_file,
)