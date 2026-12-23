# ShowMarquee

**A now-playing LED display for Falcon Player (FPP).**

Turn an LED matrix into a compact now-playing sign for your holiday light show. This standalone [Falcon Player (FPP)](https://github.com/FalconChristmas/fpp) plugin displays the current song, artist, and playback progress from your show player — ideal for a mantel, TV stand, or indoor viewing area.

![Reference build on a TV stand](docs/completed-ticker.jpg)

![Simulated 128×32 playback display](docs/preview-playing.png)

*Completed reference build and simulated 128 × 32 LED display. Colors, fonts, and layout are configurable.*

## Compatibility

The plugin has been installed through FPP Plugin Manager using the metadata URL on a fresh FPP 10.4 installation and tested on a Raspberry Pi 2 Model B with two 64 × 32 HUB75 panels. It is currently in public beta; other Pi models, panel combinations, and FPP versions have not yet been individually verified. FPP 10.4 or later with the bulk RGB overlay API is required.

The display reads playback status over your local network and renders it directly to its FPP pixel overlay. No additional plugins, MultiSync, copied FSEQ files, audio files on the display Pi, or internet access during playback are required.

## Features

- Read status directly from a local or remote FPP player via HTTP(S).
- Centered title and artist, automatic text fitting, optional condensed font, and selectable colors.
- One-pixel progress bar by default; configurable thickness and colors.
- Filename parsing by default; optional ID3 metadata with filename fallback.
- Configurable idle message and optional display of animation-only sequences.
- Detect local model dimensions and render a preview of the last frame sent.
- Connection test, playback status, persistent settings, and automatic service startup.
- Starts with output disabled. No changes to other plugins or services.

## Sample hardware and parts list

The reference build uses two P2.5 RGB LED panels side by side in a 3D-printed case. Each panel is approximately 160 × 80 mm, for a combined active display of approximately 320 × 80 mm (12.6 × 3.1 in) and a resolution of 128 × 32.

### Electronics

| Qty | Component | Reference / purchase link |
| --- | --- | --- |
| 1 | Raspberry Pi | Raspberry Pi 2 Model B (tested); other FPP-supported models may work. |
| 1 | microSD card | 16 GB or larger is a suggested starting size; use a reliable card compatible with FPP. |
| 2 | P2.5 64 × 32 HUB75 RGB LED panels | [Amazon – 64 × 32 LED matrix](https://www.amazon.com/dp/B0BRBGHFKQ) |
| 1 | HUB75 Raspberry Pi matrix adapter | [Amazon – RGB matrix adapter board](https://www.amazon.com/dp/B0FBKYYP15) |
| 1 | External regulated 5 V DC power supply | [Amazon – BTF-LIGHTING 5 V, 10 A, 50 W power adapter (ETL Listed, Class 2)](https://www.amazon.com/dp/B0G4KXT4BL). This is the reference build's supply, not a universal recommendation; size for the combined maximum current of your panels and electronics, with headroom. Check supply, connector, and adapter ratings. |
| As needed | HUB75 ribbon cables, 5 V power leads, and mounting hardware | Check which items come with the panels/adapter; use appropriately rated cables and connectors. |
| 1 | Network connection | Ethernet cable or a supported Wi-Fi adapter if the Pi lacks built-in Wi-Fi. |

### Enclosure and assembly

| Qty | Component | Reference / purchase link |
| --- | --- | --- |
| 1 spool | Black PETG filament | [Amazon – ELEGOO Rapid PETG, 1.75 mm, 1 kg](https://www.amazon.com/dp/B0CPF7FDTG) |
| 1 sheet | Smoke-grey polycarbonate front cover | [Amazon – Robosource tinted polycarbonate, 1/16 in (approx. 1.6 mm)](https://www.amazon.com/dp/B09SFCN4B5); cut to fit the enclosure and verify the selected thickness. |
| As needed | Metric brass heat-set inserts | [Amazon – Kadrick M2–M5 insert assortment](https://www.amazon.com/dp/B0D5V3TZLB); select the inserts matching the design. |
| 2 | M5 × 300 mm stainless-steel threaded rods (M5-0.8) | [Amazon – 4-pack of fully threaded 304 stainless steel rods with nuts](https://www.amazon.com/dp/B0C94WXMRD). Cut to the assembled case dimensions; verify against the CAD model. |
| 4 each | M5 nuts and washers | Nuts are included with the linked threaded rods; provide washers separately if not included. Verify against the case design. |
| As needed | M3 screws and standoffs | Verify the length, hole locations, and thread sizes on your own panels and Pi. |

These are example components, not a mandatory shopping list. Check the product variant, panel scan type, adapter pinout, physical dimensions, and power ratings before purchasing. The listed adapter is a HUB75 interface for the Raspberry Pi; a Pico microcontroller alone cannot run this FPP plugin.

### 3D-printable enclosure

The case is based on the [LEDBox enclosure](https://github.com/eehackspace/LEDBox), also available on [Printables](https://www.printables.com/model/1871895). Download and customize the parametric model for your panels, adapter, and external power supply. See the [enclosure guide](docs/ENCLOSURE.md) for sizing, locator pins, threaded rods, and printing notes. The CAD files are available from the designer, not redistributed here.

## Prepare the hardware and FPP

Install [Falcon Player](https://github.com/FalconChristmas/fpp/releases) on the display Raspberry Pi and connect it to your network. Wire the HUB75 matrix according to the panel and adapter documentation, with an appropriately rated 5 V supply, wiring and connectors. Give your main show player a stable IP address or hostname. The display Pi must be able to reach its HTTP API; it does not need to be in Remote mode.

### Step 1 — Configure the LED panel output

On the display Pi, open **Input/Output Setup → Channel Outputs → LED Panels**. If necessary, click **Add Panel Matrix** and select **Hat/Cap/Cape**.

This example is for the two 64 × 32 P2.5 panels listed above, connected to one HUB75 output and daisy-chained side by side. Adapt the settings if using different hardware.

| Setting | Example value |
| --- | --- |
| Enable LED Panel Matrix | Enabled |
| Matrix Name | Marquee |
| Connection Type | Hat/Cap/Cape |
| Wiring Pinout | Standard |
| Panel Layout | W: 2, H: 1 |
| Start Channel | 1 |
| Channel Count (calculated) | 12,288 (4,096 RGB pixels) |
| Model Start Corner | Top Left |
| Matrix Gamma | 2.2 |
| Brightness | Start at 20–30%; adjust within the panel, wiring and power supply ratings |
| Single Panel Size (WxH) | 64 × 32, 1/16 Scan |
| Panel Row Address Type | Standard |
| LED Panel Type | Standard |
| Default Panel Color Order | RBG for the reference panels |
| Color Depth | 8 Bit |
| GPIO Slowdown | 1 as a starting point for the Pi 2 Model B (multicore) |
| Use CPU PWM | Unchecked |
| Advanced Layout | Unchecked |

The overall resolution is 128 × 32. Both panels should be assigned to the same output (O-1), one as P-1 and the other as P-2, with color order C-Def. Match the arrows and panel numbering to the physical orientation and cable chain; the front and back views reverse the apparent left/right order.

The referenced panels use RBG, not RGB. If you are using a different panel, test red, green and blue and select the appropriate order. Wiring pinout, slowdown, scan rate and panel type can also vary by hardware.

Save the settings and restart FPPD if prompted.

### Step 2 — Verify the matrix

Use the **Testing** dropdown on the LED Panel Matrices page, or **Status/Control → Display Testing**, to test the output at a modest brightness. Verify both panels light up, primary colors display correctly, and the panel order/orientation matches the physical assembly. Turn testing off when finished.

### Step 3 — Verify the pixel overlay model

Open **Input/Output Setup → Pixel Overlay Models** and enable **Create Overlays Automatically From Outputs**. With the example channel output, FPP should automatically create the following model:

| Setting | Expected value |
| --- | --- |
| Model Name | Marquee |
| Type | Channel |
| Start Channel | 1 |
| Channel Count | 12,288 |
| Channels per Node | 3 |
| Orientation | Horizontal |
| Start Corner | Top Left |
| Strings | 32 |
| Strands | 1 |
| Resulting resolution | 128 × 32 |

There is no need to add a duplicate manual overlay. The model name is customizable; select the corresponding model when configuring ShowMarquee.

For more details on other hardware configurations, see the [FPP Channel Outputs manual](https://manual.falconplayer.com/054-channel-outputs/).

## Installation

Install ShowMarquee on the FPP device that drives the LED display. It does not need to be installed on your main show player.

1. In FPP, set the UI level to **Developer** (under Settings).
2. Navigate to **Content Setup → Plugin Manager**.
3. Paste this metadata URL into the search field:

   ```text
   https://raw.githubusercontent.com/rschandl/fpp-show-marquee/main/pluginInfo.json
   ```

4. Select **Install** on the ShowMarquee card and review the privacy disclosure.
5. Wait for installation to complete. FPP installs the required system packages and starts ShowMarquee's local service. Output starts disabled on a fresh installation.
6. Refresh the FPP interface and open **Content Setup → ShowMarquee**.

No GitHub account or token is required. The display device needs internet access during installation and updates, but not during ordinary playback. Installation through Plugin Manager using the metadata URL has been successfully tested on a fresh FPP 10.4 installation. Updates and reinstall configuration retention remain to be validated during public beta.

<details>
<summary>Alternative: manual installation for troubleshooting</summary>

Use this only if the standard Plugin Manager installation is unavailable. On GitHub, choose **Code → Download ZIP** and extract the archive. Copy the extracted folder to the display Pi with SFTP or SCP, then run these commands on a standard FPP installation:

```bash
sudo apt-get update
sudo apt-get install -y python3-pil fonts-urw-base35 fonts-dejavu-core
```

For a fresh install only, after confirming that `/home/fpp/media/plugins/fpp-show-marquee` does not exist:

```bash
mkdir -p /home/fpp/media/plugins
mv /home/fpp/fpp-show-marquee-main /home/fpp/media/plugins/fpp-show-marquee
cd /home/fpp/media/plugins/fpp-show-marquee
sudo bash scripts/fpp_install.sh
```

Adjust paths for your FPP media storage location. A ZIP-based installation does not create a Git checkout for Plugin Manager updates; prefer installation through Plugin Manager for normal update support.

</details>

## Configure

Open **Content Setup → ShowMarquee** on the display Pi, refreshing the page after installation.

1. Leave **Enable output** unchecked at first.
2. **Remote FPP** is selected by default. Enter your main player's IP address or base URL (for example, `http://192.0.2.10` is a placeholder; use your actual player's address), or choose local FPP if appropriate. The remote address is required before testing or enabling output.
3. Choose the local pixel overlay model, such as `Marquee (128 × 32)`.
4. Click **Test connection**. This checks both APIs and model dimensions without sending pixels.
5. Choose Filename metadata and **Title - Artist** if your files use this convention; for example, `Carol of the Bells - Capital Kings.mp3`.
6. Leave auto sizing and the progress bar enabled. Text defaults to white. Choose a font (Nimbus Sans Regular or Bold are good starting points) and set your idle message.
7. Ensure no other application or plugin is writing to the selected pixel overlay model.
8. Enable output, save settings, and start a song on your main player. The settings page should show the rendered frame, status and progress.

![Simulated idle display](docs/preview-idle.png)

## Troubleshooting

```bash
systemctl status fpp-show-marquee.service
sudo journalctl -u fpp-show-marquee.service -n 60 --no-pager
cat /home/fpp/media/logs/plugin-fpp-show-marquee.log
```

- If the page doesn't load, verify the service is active and refresh the FPP page.
- If the model list is empty, configure and test the local RGB overlay.
- If it shows idle, check that the main player is playing media and that its `/api/fppd/status` endpoint is reachable from the display Pi. Animation-only sequences are idle by default.
- If green appears blue and blue appears green, disable the plugin output and test red, green, and blue using FPP Display Testing. If the same mismatch occurs, check the LED panel channel output color order (e.g. RGB vs RBG) and any per-panel overrides. Change the order in FPP rather than compensating in the plugin; the renderer sends standard RGB bytes. Turn test mode off before re-enabling plugin output.
- If songs alternate with another message, stop the other overlay writer rather than changing the poll interval.
- The live preview shows pixels rendered by this service, not a camera image or proof that the hardware received them.

Settings live under FPP's `plugindata/fpp-show-marquee/config.json`. They are preserved during a normal update/reinstall; uninstall removes them. For a manually installed copy, disable output, run `sudo bash scripts/fpp_uninstall.sh` from the plugin folder, then remove that folder if desired. Other plugins and services remain untouched.

## Development

Install Python 3, Pillow and URW or DejaVu fonts. Run the mock/API-independent tests:

```bash
python3 -m unittest discover -s tests -v
```

The service uses FPP's existing local API and exposes a private Unix socket to the FPP settings page; it does not add a network listener or telemetry. Source and image rendering are local to the display device. This is a community project, not an official FPP plugin. Thanks to the [Falcon Player](https://github.com/FalconChristmas/fpp) community and the [LEDBox](https://github.com/eehackspace/LEDBox) enclosure designer.

MIT license.
