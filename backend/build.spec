# -*- mode: python ; coding: utf-8 -*-
import os
import sys

block_cipher = None

# Get the absolute path to the frontend/out directory
# Assuming the spec file is in the backend directory
frontend_out = os.path.abspath(os.path.join(os.getcwd(), '..', 'frontend', 'out'))

added_files = [
    (frontend_out, 'frontend/out'),
]

# Hidden imports for FastAPI, Uvicorn, and Paramiko
hidden_imports = [
    'uvicorn.logging',
    'uvicorn.protocols',
    'uvicorn.protocols.http',
    'uvicorn.protocols.http.h11_impl',
    'uvicorn.protocols.websockets',
    'uvicorn.protocols.websockets.wsproto_impl',
    'uvicorn.lifespan',
    'uvicorn.lifespan.on',
    'paramiko',
    'paramiko.ed25519key',
    'paramiko.agent',
    'pywebview',
    'clr_loader',
    'pythonnet',
]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=added_files,
    hiddenimports=hidden_imports,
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
    name='Pilot',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
