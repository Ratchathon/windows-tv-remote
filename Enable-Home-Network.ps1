#Requires -RunAsAdministrator
param([string]$NetworkName)
$ErrorActionPreference = 'Stop'
if (-not $NetworkName) {
    Get-NetConnectionProfile | Format-Table Name, InterfaceAlias, NetworkCategory
    $NetworkName = Read-Host 'Enter the exact name of your trusted home network'
}
if ([string]::IsNullOrWhiteSpace($NetworkName)) { throw 'A trusted home network must be selected.' }
$network = @(Get-NetConnectionProfile | Where-Object Name -eq $NetworkName)
if ($network.Count -ne 1) { throw 'Expected exactly one matching network profile.' }
Set-NetConnectionProfile -InterfaceIndex $network[0].InterfaceIndex -NetworkCategory Private
$python = (& py -3 -c 'import sys; print(sys.executable)').Trim()
if (-not (Get-NetFirewallRule -Name RyuTV-Private -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -Name RyuTV-Private -DisplayName 'Windows TV Remote home access' -Profile Private -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8765 -RemoteAddress LocalSubnet -InterfaceAlias $network[0].InterfaceAlias -Program $python | Out-Null
}
