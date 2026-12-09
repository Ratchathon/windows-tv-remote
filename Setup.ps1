$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$dir = Join-Path $env:LOCALAPPDATA 'RyuTV/tools'
New-Item -ItemType Directory -Force $dir | Out-Null
$hashes=@{multimonitortool="9227764723F4B011F066A88B36B5A64BF81C9E3FA044356E877820319EFE1C58";soundvolumeview="EE2C45553FB9FB31B71DB88B537C18E25C1A387A4A9009D081BDB38265C68E1F"}
foreach ($package in 'multimonitortool','soundvolumeview') {
    $zip = Join-Path $dir "$package.zip"
    Invoke-WebRequest "https://www.nirsoft.net/utils/${package}-x64.zip" -OutFile $zip -UseBasicParsing
    if ((Get-FileHash $zip).Hash -ne $hashes[$package]) { throw "Archive changed: $package. Verify the new release before installing." }
    Expand-Archive -LiteralPath $zip -DestinationPath (Join-Path $dir $package) -Force
}
py -3 -m pip install -r requirements.txt
