# FPP Now Playing Display

A standalone Falcon Player (FPP) plugin for a small LED matrix that shows the current song, artist, and playback progress from a local or networked FPP show player.

![Reference build on a TV stand](docs/completed-ticker.jpg)

![Simulated 128×32 playback display](docs/preview-playing.png)

*Reference build and simulated appearance from the original working ticker. The new plugin uses the same rendering approach, with configurable fonts and colors.*

## Status: private beta

The original companion script is working on a Raspberry Pi 2 Model B with two 64×32 RGB panels. This **new plugin** packages that approach with its own FPP settings page, installer, and service. It targets FPP 10.4 or later on Raspberry Pi, but installation, web integration and output still need to be verified on a real FPP installation before public release. FPP 10.4's bulk RGB overlay API is required.

This plugin is independent of Matrix Scroller. It does not need MultiSync, copied FSEQ files, audio files on the display Pi, or internet access during playback.

## Features

- Read status directly from a local or remote FPP player via HTTP(S).
- Centered title and artist, automatic text fitting, optional condensed font, and selectable colors.
- One-pixel progress bar by default; configurable thickness and colors.
- Filename parsing by default; optional ID3 metadata with filename fallback.
- Configurable idle message and optional display of animation-only sequences.
- Detect local model dimensions and render a preview of the last frame sent.
- Connection test, playback status, persistent settings, and automatic service startup.
- Starts with output disabled. No changes to other plugins or services.

## Prepare the hardware and FPP

1. Install FPP on the display Raspberry Pi.
2. Wire and configure your HUB75 matrix according to your panel and adapter documentation. Use an appropriately rated 5 V supply, suitable wiring and a common ground.
3. In FPP, configure the LED panel channel output for your physical layout. For two 64×32 panels side by side, use 128×32 overall and 12,288 RGB channels. Set a suitable brightness.
4. In **Input/Output Setup → Pixel Overlay Models**, enable auto-created overlays or create a matching RGB model; the reference build names it `Ticker`. Test the LED panels using FPP first, then stop the test pattern.
5. Give your main FPP show player a stable IP address or hostname. The display Pi must be able to reach the main player's HTTP API across any VLANs. The display Pi does not need to be in Remote mode.

## Private beta installation

Only install on the display Pi, not the main show player. This repository is initially private. If your FPP Plugin Manager supports authenticated private repositories and is configured with your own GitHub credentials, you can install from its plugin metadata URL:

`https://raw.githubusercontent.com/rschandl/fpp-now-playing-display/main/pluginInfo.json`

Otherwise, the following manual method avoids giving FPP a GitHub token. On GitHub, choose **Code → Download ZIP** and extract the ZIP on your computer. Copy the extracted folder (normally `fpp-now-playing-display-main`) to the Pi using an SFTP client, or Windows PowerShell with OpenSSH:

```powershell
scp -r "$HOME\Downloads\fpp-now-playing-display-main" fpp@FPP-Ticker:/home/fpp/
ssh fpp@FPP-Ticker
```

Adjust the extracted folder path and hostname as needed. On the Pi, with the normal FPP media directory layout, run:

```bash
sudo apt-get update
sudo apt-get install -y python3-pil fonts-urw-base35 fonts-dejavu-core
mkdir -p /home/fpp/media/plugins
# Only for a fresh install; stop if this destination already exists.
test ! -e /home/fpp/media/plugins/fpp-now-playing-display && \
  mv /home/fpp/fpp-now-playing-display-main /home/fpp/media/plugins/fpp-now-playing-display
cd /home/fpp/media/plugins/fpp-now-playing-display
sudo bash scripts/fpp_install.sh
```

If FPP media storage is in a different location, adjust the paths. The ZIP method does not create a Git checkout for Plugin Manager updates. Once the plugin is publicly released, prefer the standard Plugin Manager installation and update path.

## Configure

Open **Content Setup → Now Playing Display** on the display Pi, refreshing the page after installation.

1. Leave **Enable output** unchecked at first.
2. **Remote FPP** is selected by default. Enter your main player's IP address or base URL (or choose local FPP if appropriate). The remote address is required before testing or enabling output.
3. Choose the local pixel overlay model, such as `Ticker (128 × 32)`.
4. Click **Test connection**. This checks both APIs and model dimensions without sending pixels.
5. Choose Filename metadata and **Title - Artist** if your files use this convention; for example, `Carol of the Bells - Capital Kings.mp3`.
6. Leave auto sizing and the progress bar enabled. Text defaults to white. Choose a font (Nimbus Sans Regular or Bold are good starting points) and set your idle message.
7. Stop any other process writing to that model (including Matrix Scroller output on **both** FPP devices if previously configured).
8. Enable output, save settings, and start a song on your main player. The settings page should show the rendered frame, status and progress.

![Simulated idle display](docs/preview-idle.png)

### Migrating from the original companion script

Keep your existing working setup intact until the new plugin passes the connection test. On the display Pi, inspect the old service:

```bash
systemctl status ticker-companion.service
```

If that is the service used by your existing installation, stop it before enabling the new plugin:

```bash
sudo systemctl disable --now ticker-companion.service
```

The plugin refuses to enable if it detects either known legacy companion service, but it cannot identify every possible competing writer. Only one application should control the overlay. If you want to roll back, first disable the new plugin's output or stop its service, then restart the original service:

```bash
sudo systemctl stop fpp-now-playing-display.service
sudo systemctl enable --now ticker-companion.service
```

Use your actual old service name if different. Neither the installer nor uninstaller changes the old service.

## Troubleshooting

```bash
systemctl status fpp-now-playing-display.service
sudo journalctl -u fpp-now-playing-display.service -n 60 --no-pager
cat /home/fpp/media/logs/plugin-fpp-now-playing-display.log
```

- If the page doesn't load, verify the service is active and refresh the FPP page.
- If the model list is empty, configure and test the local RGB overlay.
- If it shows idle, check that the main player is playing media and that its `/api/fppd/status` endpoint is reachable from the display Pi. Animation-only sequences are idle by default.
- If green appears blue and blue appears green, disable the plugin output and test red, green, and blue using FPP Display Testing. If the same mismatch occurs, check the LED panel channel output color order (e.g. RGB vs RBG) and any per-panel overrides. Change the order in FPP rather than compensating in the plugin; the renderer sends standard RGB bytes. Turn test mode off before re-enabling plugin output.
- If songs alternate with another message, stop the other overlay writer rather than changing the poll interval.
- The live preview shows pixels rendered by this service, not a camera image or proof that the hardware received them.

Settings live under FPP's `plugindata/fpp-now-playing-display/config.json`. They are preserved during a normal update/reinstall; uninstall removes them. For a manually installed beta, disable output, run `sudo bash scripts/fpp_uninstall.sh` from the plugin folder, then remove that folder if desired. The original companion service and Matrix Scroller remain untouched.

## Hardware reference and enclosure

The reference build uses a Pi 2 Model B, Seengreat RGB matrix adapter, two nominal 160×80 mm P2.5 64×32 panels, and an external power supply. See [enclosure notes](docs/ENCLOSURE.md) for the LEDBox parametric design and measurements. No proprietary CAD files are redistributed.

## Development

Install Python 3, Pillow and URW or DejaVu fonts. Run the mock/API-independent tests:

```bash
python3 -m unittest discover -s tests -v
```

The service uses FPP's existing local API and exposes a private Unix socket to the FPP settings page; it does not add a network listener or telemetry. Source and image rendering are local to the display device. This is a community project, not an official FPP plugin. Thanks to [Falcon Player](https://github.com/FalconChristmas/fpp), Matrix Scroller (which inspired the original project), and the [LEDBox](https://github.com/eehackspace/LEDBox) enclosure designer.

MIT license.
