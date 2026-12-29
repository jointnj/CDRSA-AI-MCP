param([switch]$GuiOnly)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$py = '.\.venv\Scripts\python.exe'
if (!(Test-Path $py)) { throw 'Create .venv and install requirements-win.txt first' }
& $py -c "import tkinter as tk; r=tk.Tk(); r.withdraw(); r.destroy()"
if ($LASTEXITCODE) { throw 'Tcl/Tk runtime is unavailable' }
if (!$GuiOnly) {
    & $py -m PyInstaller --clean --noconfirm --onefile --console --name CDRSA-Check quick_check.py
    if ($LASTEXITCODE) { throw 'Quick check build failed' }
    & $py -m PyInstaller --clean --noconfirm --onefile --console --name CDRSA-AI --copy-metadata mcp --collect-data mcp desktop_server.py
    if ($LASTEXITCODE) { throw 'Service build failed' }
}
& $py -m PyInstaller --clean --noconfirm --onefile --windowed --name CDRSA-AI-Setup --add-data 'dist\CDRSA-AI.exe;.' --add-data 'dist\CDRSA-Check.exe;.' --icon icon.ico desktop_gui.py
if ($LASTEXITCODE) { throw 'GUI build failed' }
Get-FileHash .\dist\CDRSA-AI-Setup.exe
