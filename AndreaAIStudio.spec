from PyInstaller.utils.hooks import collect_data_files
datas=collect_data_files("andrea_ai_studio")
a=Analysis(["src/andrea_ai_studio/__main__.py"],pathex=["src"],binaries=[],datas=datas,hiddenimports=[],hookspath=[],hooksconfig={},runtime_hooks=[],excludes=[],noarchive=False)
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,[],exclude_binaries=True,name="AndreaAIStudio",debug=False,bootloader_ignore_signals=False,strip=False,upx=True,console=False)
coll=COLLECT(exe,a.binaries,a.datas,strip=False,upx=True,name="AndreaAIStudio")
