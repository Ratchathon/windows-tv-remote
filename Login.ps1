param([switch]$Disable)
$ErrorActionPreference = 'Stop'
$startup = [Environment]::GetFolderPath('Startup')
$path = Join-Path $startup 'Windows TV Remote.lnk'
$previous = Join-Path $startup 'Ryu TV.lnk'
if (Test-Path -LiteralPath $previous) { Remove-Item -LiteralPath $previous }
if ($Disable) {
    if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path }
    return
}
$python = (& py -3 -c 'import sys; print(sys.executable)').Trim()
if ($LASTEXITCODE -ne 0) { throw 'Python 3 was not found.' }
$pythonw = Join-Path (Split-Path $python) 'pythonw.exe'
if (-not (Test-Path -LiteralPath $pythonw)) { throw 'pythonw.exe was not found next to Python.' }
$link=(New-Object -ComObject WScript.Shell).CreateShortcut($path)
$link.TargetPath=$pythonw
$link.Arguments='"'+(Join-Path $PSScriptRoot 'standby.py')+'"'
$link.WorkingDirectory=$PSScriptRoot
$link.WindowStyle=7
$link.Description='Start the phone remote quietly after Windows sign-in'
$link.Save()
