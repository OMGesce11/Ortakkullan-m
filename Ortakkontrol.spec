# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec: Ortak Kontrol ana bilgisayar uygulamasi
# Kullanim: pyinstaller Ortakkontrol.spec --noconfirm

block_cipher = None

extra_hidden = []
extra_binaries = []
try:
    from PyInstaller.utils.hooks import collect_submodules, collect_dynamic_libs
    for _mod in ("aiortc", "av", "pylibsrtp", "pyee", "aioice", "cryptography"):
        try:
            extra_hidden += collect_submodules(_mod)
        except Exception:
            pass
    try:
        extra_binaries += collect_dynamic_libs("av")
    except Exception:
        pass
except Exception:
    pass

a = Analysis(
    ["server.py"],
    pathex=[],
    binaries=extra_binaries,
    datas=[("index.html", ".")],
    hiddenimports=[
        "gui",
        "tkinter",
        "uvicorn.logging",
        "uvicorn.loops",
        "uvicorn.loops.auto",
        "uvicorn.loops.asyncio",
        "uvicorn.protocols",
        "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.http.h11_impl",
        "uvicorn.protocols.websockets",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.protocols.websockets.wsproto_impl",
        "uvicorn.lifespan",
        "uvicorn.lifespan.on",
        "mss",
        "PIL._tkinter_finder",
        "pycloudflared",
    ] + extra_hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="Ortakkontrol",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    icon="assets/icon.ico" if __import__("os").path.exists("assets/icon.ico") else None,
)
