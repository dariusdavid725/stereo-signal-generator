$ErrorActionPreference = 'Stop'
$player = (Resolve-Path (Join-Path $PSScriptRoot '.venv\Scripts\pythonw.exe')).Path
$desktop = [Environment]::GetFolderPath('Desktop')
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut((Join-Path $desktop 'Stereo Signal Generator.lnk'))
$link.TargetPath = $player
$link.Arguments = '"' + (Join-Path $PSScriptRoot 'generator.py') + '"'
$link.WorkingDirectory = $PSScriptRoot
$link.IconLocation = (Join-Path $PSScriptRoot 'signal.ico') + ',0'
$link.Description = 'Stereo Signal Generator - Dual-channel audio and XY preview'
$link.Save()
