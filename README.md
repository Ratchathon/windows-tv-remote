<div align="center">
  <img src="icon.png" width="88" alt="Windows TV Remote icon">
  <h1>Windows TV Remote</h1>
  <p><strong>One PC. One TV. Your phone in control.</strong></p>
  <p>A personal Windows TV launcher with an iPhone remote, reversible display switching, and streaming in a single Chrome tab.</p>
  <p><a href="#the-experience">Experience</a> · <a href="#getting-started">Setup</a> · <a href="#how-it-works">Architecture</a> · <a href="#tested-on-real-hardware">Testing</a></p>
</div>

![Windows TV Remote launcher with six streaming shortcuts and display controls](docs/images/tv-launcher.png)

## Why I built this

I wanted to watch from bed using the PC and TV I already owned. My setup has a Windows desktop, an LG Full HD TV, two PC monitors, and an iPhone. Starting a movie meant changing screens, choosing HDMI audio, opening a browser, and keeping a mouse nearby.

Windows TV Remote brings those steps into one place. I can switch to the TV from my phone, choose a service, control playback, and return to my original desktop layout afterward. The project grew through testing on that physical setup and improving the parts that felt awkward from the sofa.

## The experience

- **TV Mode** saves the desktop layout, keeps the LG active, disables the PC monitors, and selects HDMI audio.
- **PC Mode** restores the saved layout and audio profile. The display check compares positions, resolution, refresh rate, primary display, rotation, and scaling.
- **One Chrome tab** moves between the launcher, YouTube, Netflix, Prime Video, Disney+, HBO Max, and Spotify. Home returns to the launcher in the same tab. Chrome uses the regular browser profile and its existing sign-ins.
- **A phone remote** provides a D-pad, OK, back, playback, volume, mute, video fullscreen through the F key, a touchpad, scrolling, text entry, and app shortcuts.
- **Directional browsing** selects video cards through Windows accessibility APIs, moves between rows, and attempts to reveal the selected card when it leaves the visible area.
- **Recovery controls** include a rollback watchdog, an emergency keyboard shortcut, and a separate restore script.
- **An iPhone Home Screen shortcut** opens the remote through Safari on the home network. The interface includes pairing and connection status.

<p align="center">
  <img src="docs/images/phone-remote.png" width="280" alt="Phone remote with D-pad, playback and volume controls">
  &nbsp;&nbsp;
  <img src="docs/images/phone-apps.png" width="280" alt="Phone app shortcuts and keyboard controls">
</p>

<sub>Screenshots render the actual local UI. Connection status in these previews is simulated. Streaming accounts, browser profiles, and pairing codes are excluded.</sub>

## Built around a real setup

| Component | Development setup |
| --- | --- |
| Host | Windows desktop with an NVIDIA GeForce GTX 1080 Ti |
| TV | LG 42LB620T-TA, 1920 × 1080 |
| PC monitors | Acer VG270 M3 and AOC 24B3HM |
| Phone | iPhone using Safari on the same LAN |
| Main browser | Google Chrome |
| Agent | Python 3.14 in the logged-in Windows session |

**Current status — personal hardware prototype.** The display identifiers are tailored to the development machine. A different PC needs device detection and configuration changes before TV Mode is used. Site navigation depends on the accessibility information each streaming website exposes.

## Getting started

### 1. Check the requirements

Use Windows with Python 3 and Google Chrome installed. Keep the PC logged in and connected to the same trusted home network as the phone. The PC must stay awake during streaming.

The current code expects Chrome at `%ProgramFiles%\Google\Chrome\Application\chrome.exe`. Opera has a separate shortcut when installed in `%LOCALAPPDATA%\Programs\Opera\opera.exe`.

Before using another machine, review the target TV identifier in `modes.py`, the expected monitor identifiers in `tv()`, and the network selection in `Enable-Home-Network.ps1`. Use read-only enumeration to identify the devices before making display changes.

### 2. Install dependencies

Open PowerShell in the project folder and run

```powershell
powershell -ExecutionPolicy Bypass -File .\Setup.ps1
```

Setup installs the Python packages in `requirements.txt` and downloads MultiMonitorTool and SoundVolumeView from NirSoft into `%LOCALAPPDATA%\RyuTV\tools`. The downloaded archives must match the SHA-256 values pinned in `Setup.ps1`. If an upstream archive changes, setup stops for verification.

### 3. Start Windows TV Remote

```powershell
.\Start-Ryu-TV.cmd
```

The agent opens the TV launcher in Chrome and serves the remote on TCP port `8765`. Keep the agent running while using the remote. Closing the Chrome window leaves the agent running. Starting the agent again opens the launcher through the existing instance.

### 4. Connect the iPhone

Run `Enable-iPhone.cmd` once and accept the Windows administrator prompt. Enter the exact name of your trusted home network when asked. This changes only the selected network profile to Private and adds an inbound firewall rule for the Python executable, TCP `8765`, and the local subnet. Select your own home network during setup.

1. On the PC launcher, select **จับคู่ iPhone** to display the QR code and short-lived PIN.
2. Connect the phone to the home Wi-Fi and open the QR address in Safari.
3. Enter the PIN to pair.
4. In Safari, choose **Share → Add to Home Screen**, then open Windows TV Remote from its icon.

The address uses the PC's LAN IP. After an IP change, restart the agent and reopen the address shown by its QR code.

### 5. Enter TV Mode

Select **โหมดทีวี** on the remote. When the LG shows the picture, confirm it within **25 seconds**. Without confirmation, the watchdog restores the desktop configuration.

The agent remembers a confirmed desktop profile. Later switches with that same profile keep TV Mode active without repeating confirmation. A changed profile requires confirmation again.

Return through **โหมดพีซี**, or use one of the recovery options below.

## Controls from the sofa

| Control | Behavior |
| --- | --- |
| Home | Returns the owned Chrome tab to Windows TV Remote |
| D-pad + OK | Selects and activates accessible video cards and controls on supported sites |
| Back | Sends browser Back |
| Play / pause, mute, next | Sends Windows media keys |
| Video fullscreen | Sends **F** to the focused browser player |
| Volume | Changes the default Windows output volume |
| Touchpad | Relative mouse movement, with tap to click |
| Scroll buttons | Scrolls the focused page |
| Keyboard | Text entry in the focused browser field |
| Sleep timer | Schedules Windows sleep, with cancellation |
| Shutdown | Requires a second confirmation before shutting down the PC |

For Netflix and Prime Video, OK opens the selected title and attempts to activate a visible **Play**, **Resume**, or **Watch now** button when one is available. Website layout, player state, account access, and accessibility support affect this behavior.

The remote also presents address/search, replacement, and insertion options. The current submit handler sends text to the focused field. Address/search replacement needs further integration with those options. The backend contains the corresponding editing commands in `keyboard_input.py`.

## Display recovery

- Press **Ctrl + Alt + Shift + F12** to restore the saved desktop layout.
- Run **`Restore-Displays.cmd`** independently of the launcher.
- An unconfirmed switch rolls back after 25 seconds through a separate watchdog process.
- The watchdog also attempts restoration if the agent process exits unexpectedly while TV Mode is active.
- Controlled exit and startup attempt restoration of an unfinished TV session.

Profiles live in `%LOCALAPPDATA%\RyuTV`. Keep that directory intact until displays have been restored. Whether a disabled monitor physically enters standby depends on the monitor hardware. Power and sleep controls operate the Windows PC. Physical TV power control depends on separate hardware support.

## How it works

```mermaid
flowchart LR
    Phone["iPhone remote"] -->|"LAN HTTP · paired token"| Agent["Python Windows agent"]
    Agent --> Chrome["One Chrome tab"]
    Chrome --> Sites["Official streaming websites"]
    Agent --> Displays["Windows display configuration"]
    Agent --> Audio["Windows audio endpoints"]
    Agent --> Input["Windows input and accessibility APIs"]
    Watchdog["Independent rollback watchdog"] --> Displays
```

| File | Responsibility |
| --- | --- |
| `standby.py` | Quiet login startup with network retry |
| `agent.py` | HTTP routes, pairing, command validation, timers, emergency hotkey, agent lifecycle |
| `modes.py` | Persistent display/audio profiles, confirmation, serialized switches, recovery watchdog |
| `display_transaction.py` | Single display transaction using QueryDisplayConfig / SetDisplayConfig |
| `tv_window.py` | Owns one Chrome window and navigates its current tab |
| `site_navigation.py` | Accessible card selection, row movement, carousel scrolling, title activation |
| `youtube_keys.py` | YouTube-specific video card navigation |
| `keyboard_input.py` | Unicode input and browser editing shortcuts |
| `tv_exit.py` | Mouse-accessible return control on the TV |
| `launcher.html` / `remote.html` | TV interface and mobile remote |
| `youtube_window.py` / `youtube/` | Earlier isolated YouTube browser approach, retained as source history |

The launcher opens official service websites directly in Chrome. Streaming subscriptions and sign-ins are handled by those services. Protected playback uses the browser's supported playback path.

## Local access and pairing

Pairing uses a short-lived six-digit code and a revocable token. Tokens are stored as hashes on the PC, and the paired phone keeps its session token in browser storage. The agent rate-limits pairing attempts, checks request origins and hosts, restricts clients to the local subnet or loopback, and accepts a fixed set of commands.

The current transport is **HTTP on a trusted LAN**. Traffic is unencrypted. Use the narrow Private-network firewall rule and keep the service within the home network. The Home Screen entry is a LAN shortcut with standalone metadata. Offline operation and service-worker installation have not been validated.

## Tested on real hardware

These results combine development checks and user feedback from the development setup. Coverage varies by feature.

| Area | Evidence and status |
| --- | --- |
| Three-display detection | Passed on the development PC |
| TV-only display switching | Passed on physical displays |
| Desktop restoration | Passed with configuration comparison across repeated switching during development |
| Confirmation timeout | Passed rollback testing |
| Emergency hotkey | Passed on the development PC |
| HDMI endpoint, volume, mute | Passed Windows endpoint and state checks |
| Single Chrome tab | Passed launcher → YouTube → Netflix → Home checks |
| Pairing and remote access | API checks passed; user reported working phone and tablet control |
| Unauthorized commands and origins | Rejected in HTTP handler checks |
| Sleep cancellation and shutdown guard | Passed without intentionally shutting down the PC |
| Card navigation | Live site checks and controlled Chrome fixtures passed for selected flows |
| Latest carousel visibility fixes | Passed controlled horizontal and vertical clipping checks; full account-by-account validation remains ongoing |
| iPhone touchpad change | Passed simulated touch-event checks; device-specific behavior still needs confirmation |
| Paid playback, physical standby, fresh login | Full acceptance coverage remains incomplete |

Run the HTTP checks after installing the optional `requests` test dependency

```powershell
py -3 -m pip install requests==2.34.2
py -3 verify_remote.py
```

`verify_displays.py` performs real display switching and timeout recovery. Run it only on the configured display setup with the emergency restore command available.

## Known edges

- Display configuration currently contains machine-specific values. The firewall script asks you to select your own trusted home network.
- Netflix, Prime Video, HBO Max, and other sites can change their accessible structure. Navigation remains an active part of development.
- Card selection currently combines accessibility focus with pointer positioning. A persistent TV-style focus border across every external service is still a future improvement.
- F-based fullscreen and Windows media keys depend on the active player and focused window.
- The phone interface is Thai-first. The source is documented here in English for readers exploring the project.
- Setup delivers Python source and Windows scripts. A compiled executable and general-purpose installer are future work.

## Start at login and uninstall

Enable quiet standby after Windows sign-in. The remote starts in the background and waits for network readiness; Chrome opens when requested through the remote or start script. Windows must be signed in to control the interactive desktop.

```powershell
powershell -ExecutionPolicy Bypass -File .\Login.ps1
```

Disable it

```powershell
powershell -ExecutionPolicy Bypass -File .\Login.ps1 -Disable
```

To uninstall, restore PC Mode, stop the agent, disable login startup, and remove the project folder and `%LOCALAPPDATA%\RyuTV`. Remove the firewall rule from an elevated PowerShell window with

```powershell
Remove-NetFirewallRule -Name RyuTV-Private
```

## Reuse and building on this project

The original project code and documentation are released under the [MIT License](LICENSE). You can use, modify, distribute, and build commercial projects with that code while keeping the copyright and license notices in copies or substantial portions.

The license supplies the software as-is and includes warranty and liability disclaimers. Third-party assets and utilities retain their own terms, listed in [THIRD_PARTY.md](THIRD_PARTY.md). Permission to reuse the source does not grant ownership of streaming brands or access to their content.

Start with [the adaptation guide](docs/ADAPTING.md) when using another PC. Test display restoration on your own hardware before relying on TV Mode. Site behavior and device compatibility require verification on each setup.

Local browser profiles, account credentials, pairing tokens, logs, and saved display/audio profiles are excluded from the repository. Screenshots show only the project UI with preview connection state.

## Credits

Built by [Ratchathon](https://github.com/Ratchathon). The project combines Python, Windows display/input/accessibility APIs, HTML/CSS/JavaScript, Google Chrome, and NirSoft's display and audio utilities. Brand assets and dependency sources are listed in [THIRD_PARTY.md](THIRD_PARTY.md).
