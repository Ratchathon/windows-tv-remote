# Adapt Windows TV Remote to another PC

The published source captures a working personal setup. Configure your own devices before enabling TV Mode.

## Identify the displays without switching

Run setup to download the utilities. Export the monitor list with

```powershell
$tool = Join-Path $env:LOCALAPPDATA 'RyuTV\tools\multimonitortool\MultiMonitorTool.exe'
& $tool /scomma "$env:TEMP\tv-remote-displays.csv"
Import-Csv "$env:TEMP\tv-remote-displays.csv" |
    Select-Object Name, 'Short Monitor ID', 'Monitor Name', Active, Resolution, Frequency
```

Confirm the target TV physically. In `modes.py`, update `TV`, the complete expected display set in `tv()`, and the HDMI audio endpoint selection. The current matching logic assumes distinct short monitor IDs. If two displays share an ID, extend enumeration to a stable unique device path or serial before switching.

Keep the complete original display/audio profiles available. Confirm that `Restore-Displays.cmd` and the emergency shortcut can return your own configuration. Repeatedly test PC Mode, confirmation timeout, and crash recovery on your hardware. `verify_displays.py` changes real displays and assumes a three-display setup; adapt its assertions if your topology differs.

## Select your own home network

`Enable-iPhone.cmd` opens the network setup script as administrator. The script asks for your trusted home network's exact profile name. An elevated PowerShell can also provide it explicitly

```powershell
.\Enable-Home-Network.ps1 -NetworkName 'Your home network'
```

Use a trusted private network. The remote travels over unencrypted HTTP. The server validates allowed commands and paired sessions, but pairing does not encrypt network traffic.

## Check paths and runtime behavior

- Update the Chrome and optional Opera executable paths if your installation differs.
- Check that the Python executable selected by the startup shortcut matches the interpreter that has the dependencies installed.
- Keep TCP port `8765` available, or update the server and firewall configuration together.
- Pair your own phone. Test reconnect, tap, drag, keyboard, volume, and each service you plan to use.
- Verify paid playback through your own authorized service accounts. Website layouts and accessible controls change over time.
- Review the text submit handler in `remote.html` when extending address/search or replacement behavior. Its options need further backend integration.

## Keep your fork free of local account data

Runtime files are stored in `%LOCALAPPDATA%\RyuTV`. Keep that directory, your browser user data, PINs, tokens, private keys, logs, and service credentials out of Git. Use sample values when reporting bugs. Inspect screenshots for personal account details before publishing them.

Preserve `LICENSE` when redistributing original project code. Review `THIRD_PARTY.md` for asset and utility terms. Reusing this code requires testing the resulting application on the hardware and network where it will run.
