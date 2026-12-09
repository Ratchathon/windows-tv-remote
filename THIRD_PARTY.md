# Third-party assets and tools

## Service logos

The logos in `logos/` identify the websites opened by Windows TV Remote. Brand names and logos belong to their respective owners.

| Local asset | Source |
| --- | --- |
| `youtube.svg`, `netflix.svg`, `prime-video.svg`, `disney-plus.svg`, `hbo-max.svg`, `spotify.svg` | [lg-luma logo collection](https://github.com/ecklf/lg-luma/tree/main/assets/logos), with upstream artwork sources recorded in its [asset credits](https://github.com/ecklf/lg-luma/blob/main/assets.md) |
| `chrome.svg`, `opera.svg` | [Simple Icons](https://github.com/simple-icons/simple-icons), distributed under [CC0](https://github.com/simple-icons/simple-icons/blob/develop/LICENSE.md), subject to each brand's trademark usage rules |

## Downloaded Windows utilities

`Setup.ps1` downloads these utilities from the vendor. Their binaries are kept outside this repository.

- [MultiMonitorTool](https://www.nirsoft.net/utils/multi_monitor_tool.html), by Nir Sofer.
- [SoundVolumeView](https://www.nirsoft.net/utils/sound_volume_view.html), by Nir Sofer.

Refer to the vendor's distribution terms for each utility.

## Python dependencies

Runtime dependencies are pinned in `requirements.txt`. Each retains its own license.

- [qrcode](https://pypi.org/project/qrcode/)
- [Pillow](https://pypi.org/project/pillow/)
- [Playwright](https://pypi.org/project/playwright/) for the retained isolated YouTube implementation and development browser checks
- [uiautomation](https://pypi.org/project/uiautomation/)
- [comtypes](https://pypi.org/project/comtypes/)

The HTTP verification script additionally uses [Requests](https://pypi.org/project/requests/).
