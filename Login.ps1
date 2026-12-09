param([switch]$Disable)
$path = Join-Path ([Environment]::GetFolderPath('Startup')) 'Ryu TV.lnk'
if ($Disable) { if(Test-Path $path){Remove-Item -LiteralPath $path};return }
$link=(New-Object -ComObject WScript.Shell).CreateShortcut($path)
$link.TargetPath=(Get-Command python.exe).Source
$link.Arguments='"'+(Join-Path $PSScriptRoot 'agent.py')+'"'
$link.WorkingDirectory=$PSScriptRoot
$link.WindowStyle=7
$link.Save()
