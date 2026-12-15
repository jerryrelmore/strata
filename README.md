# Strata — Deep Time Software

**Preserving the past. Engineering the future.**

Version 0.3.2 · Copyright © 2026 Jerry Elmore · GPL-3.0-or-later

See [release notes](RELEASE-0.3.2.md), [license](LICENSE), [third-party notices](THIRD-PARTY.md),
[build instructions](CROSS-PLATFORM-BUILD.md) and [code signing](CODE-SIGNING.md).

# Strata 0.3.2 cross-platform build kit

**Start with [CROSS-PLATFORM-BUILD.md](CROSS-PLATFORM-BUILD.md)** for Windows/macOS native build instructions and icon integration. Below is the inherited Ubuntu and application documentation for 0.3.0.

# Strata 0.3.0 — Ubuntu development release

Strata is an offline Qt 6 desktop viewer for archaeological photo collections. This development build prioritizes the core exhibition workflow and configurable image directories. The charcoal, cream and brass interface is inspired by the approved concept mockups; it is not a pixel-identical implementation of the mockups.

<!-- strata-screenshots:start -->
## Screenshots

Actual Strata application captures, rendered on Ubuntu with the bundled synthetic
calibration images. These are not design mockups or genuine archaeological photographs.
The interface may vary slightly on Windows and macOS.

### Main menu

![Strata main menu with slideshow, browsing and settings controls](docs/screenshots/home.png)

### Collection browser

![Strata collection browser with thumbnails, search, image and metadata caption](docs/screenshots/browser.png)

### Full-screen exhibition

![Strata presentation showing an image and its embedded description](docs/screenshots/presentation.png)

<details>
<summary>Exhibition settings and About Strata</summary>

### Settings

![Strata settings with configurable image directories and metadata caption sources](docs/screenshots/settings.png)

### About Strata

![Strata About dialog with Deep Time Software branding and GPL license information](docs/screenshots/about.png)

</details>

[Regenerate screenshots](.github/workflows/screenshots.yml) using the actual Qt interface.
<!-- strata-screenshots:end -->

## Install on Ubuntu 26.04 (desktop)

Extract the archive, open a terminal in `strata-v0.3.0`, and run:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip libgl1 libegl1 libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 libxcb-xinerama0 libxcb-render-util0
./install.sh
./start-strata.sh
```

Internet is needed for the initial installation only. On a system without a compatible binary wheel for its Python version, install a supported Python version and use it to create `.venv`, then rerun the installation. Qt normally works with the Ubuntu desktop's Wayland or X11 session. If it reports a platform-plugin error, try `QT_QPA_PLATFORM=xcb ./start-strata.sh` under a graphical session and inspect `QT_DEBUG_PLUGINS=1` for missing dependencies.

## Choose image directories

On the home screen click **Settings**. In **Image directories**, click **Add folder…** and choose a local folder, external drive, mounted network share, or USB folder. Repeat to add additional locations. Select an entry and click **Remove selected** to remove it from the catalog (this never deletes photographs). Remove the bundled `Collections` entry if you do not want the sample images. Click **Save** to rescan. **Restore default** resets only the directory list to `Collections`. Use **Refresh folders** on the browser after adding files or reconnecting a drive.

The application scans folders recursively and ignores duplicate paths when selected folders overlap. Folder paths inside the application directory are saved as relative paths for portability; external paths are saved as absolute paths. Absolute Linux paths need to be updated if a drive's mount point changes. Settings persist in `Configuration/settings.json`, next to the application. For manual editing while Strata is closed:

```json
"image_dirs": [
  "Collections",
  "/data/archaeology/site-a",
  "/media/your-user/PHOTO_USB/Archive"
]
```

This is a fragment of the settings object, not an entire JSON document. The application does not copy, move or overwrite source images. A local SQLite metadata cache is stored under the OS user cache location; it is optional and regenerated as required. The app can scan without it if the cache location cannot be opened. No network calls are made by the viewer.

## Upgrade from v0.1.0

Extract v0.3.0 beside your existing installation, not on top of it. With the old app closed, copy the old `Configuration/settings.json` into the new `Configuration/` folder. Existing settings are preserved and the new caption source defaults to Auto when absent. Copy your own Branding and Collections files if you store them inside the application directory; absolute image paths continue to work, but relative paths resolve against the new directory. Install and launch normally. Keep the previous release as a backup until you finish testing.

## Choose caption metadata

Open **Settings → Caption metadata field**. Select Auto to preserve the original ImageDescription → PNG Description → IPTC Caption → XMP Description priority, or select one specific source. The choices include EXIF ImageDescription, UserComment, Artist, Copyright, DateTimeOriginal, DocumentName, the five Windows XP text fields, PNG Description, IPTC Caption and XMP Description. Choose **Custom EXIF field…** to enter a known Pillow EXIF tag name or a numeric tag ID (decimal or hexadecimal), e.g. `ImageUniqueID`, `37510`, or `0x9286`. Custom EXIF lookup covers the primary IFD, ExifIFD and TIFF tags; specialized GPS, maker-note and arbitrary XMP/IPTC fields are not supported. Binary and complex values may not have a meaningful text representation.

Specific-source mode does not silently substitute another metadata field. If the selected field is absent or cannot be decoded, the caption is blank unless **Use filename if caption is missing** is enabled. Click Save to rebuild the active catalog and update captions and caption search. Source-specific SQLite cache keys prevent old captions from reappearing when switching fields. No image metadata is modified. UserComment handles ASCII, Unicode (BOM or EXIF byte order) and JIS prefixes; Windows XP text fields are decoded as UTF-16LE.

The setting is stored as `"caption_field": "UserComment"` in `Configuration/settings.json` (or `"Auto"` for the original behavior).

## Presentation

- **Start Slideshow**: launches full-screen slideshow on the configured screen.
- **Browse Collection**: thumbnails, search by caption or filename, manual navigation, center zoom and full-screen projection. Gallery pages contain up to 48 thumbnails, generated in the background.
- **Choose Collection**: selects a collection (first-level subdirectory of an image root; files directly in the root use the root name). With multiple roots the root path disambiguates collections.
- **Settings**: timing, looping, shuffle, caption size/opacity/position, display selection, filename fallback, reading time, title and museum name, autostart.
- **Project / Full screen**: opens a separate presentation window. Use the OS's extended desktop mode, and select the projector in Settings for independent controls on the laptop. Test display selection on your actual hardware.
- On the projection window the controls hide after three seconds and return with mouse motion.

| Key | Action |
|---|---|
| Left / Right | Previous / next |
| Page Up / Page Down | Presentation clicker navigation |
| Space | Pause / play |
| Up / Down | Increase / decrease caption size |
| C | Toggle captions |
| Home / End | First / last photograph |
| F | Open or close projection |
| Esc | Close projection or return home |

The application preserves image aspect ratio, applies EXIF orientation, attempts ICC-to-sRGB conversion when supported, and decodes images to a maximum edge of 4096 pixels for presentation. It supports JPEG, PNG and TIFF (first page of multipage TIFF), and reads the selected caption metadata field (Auto uses tag 270 first, then PNG Description, IPTC caption and XMP description as fallbacks). Missing captions are blank unless filename fallback is enabled. Caption display size scales with screen width; unusually long captions can exceed the available overlay area and may clip. Use Below image or smaller captions when necessary. Very large images may be rejected by Pillow's image-size safety limit; prepare presentation copies of oversized archival scans.

Three explicitly labeled synthetic calibration images are included to verify captions in all three formats. Delete the demo folder or remove it from the configured image roots before public exhibition. No genuine archaeological photographs are included.

## Portable Ubuntu build (optional)

```bash
./build-portable.sh
```

The script uses PyInstaller to create `portable/START-EXHIBITION` with its adjacent collections and configuration. Keep those adjacent folders together and make sure the USB filesystem/mount permits executable files. This is a build recipe, not a verified compiled binary. Linux executables are not universal across distributions or architectures, and Qt still needs compatible host graphics/system libraries. Test on the actual target Ubuntu computers before distribution. Windows and macOS builds require separate native build/test environments and are deferred until the interface is approved.

## Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Release checks: 29 automated catalog/configuration, exhibition and kiosk tests passed in the creation environment and all Python source compiled. Qt bindings could not be installed there, so GUI startup, rendering, screen selection, crossfade, keyboard shortcuts and portable packaging remain unverified. Test the GUI with the sample collection first. Not yet implemented: separate Collection Builder, guaranteed OS-level sleep inhibition, pan controls, multi-page TIFF presentation, prefetch of the next image, code signing and other-platform packages. The viewer uses a bounded cache of recently decoded images and background decode rather than prefetch. For unattended playback, disable sleep/screensaver in Ubuntu settings. Settings write errors are shown rather than silently ignored.

## v0.3.0: curator tools

In **Browse Collection → Exhibitions**, choose Manage playlists / virtual collections. Add the current photo, all filtered photos, or a title/information slide. Move items up or down, assign an exact per-slide duration (0 = default), then Save. Select the named exhibition from the Collection dropdown. Playlist order is preserved even if shuffle is enabled. Favorite the current photo and select Favorites in the same dropdown. A playlist stores references, never copies or moves photographs. Missing references are skipped. To compare two photos, select one in the browser then choose Compare two photographs and select the second file.

In Settings, type a multi-line caption template such as:
```
{ImageDescription}
Photographer: {Artist}
Date: {DateTimeOriginal}
```
A blank template restores the configured single caption field. Known metadata names and custom numeric EXIF tags work; lines whose fields are all empty are omitted. Optional caption line styles are entered one per **displayed** line as percentage of base text size plus hex color (e.g. `125 #e0bc84`, `85 #fff8ec`). Position is shared by the caption block; this is not a freeform label designer. Long title/body text can clip; preview before distribution. The safe margin setting gives projectors an adjustable border.

Use Metadata discovery / validation to inspect field coverage and sample values across all indexed photos (including initial scan failures). Optional full decode detects more damaged files but takes longer. Export the report as JSON. It may contain sensitive site details; review before sharing. Configuration export/import includes settings, playlist paths and favorites, not photos. Copy the photo folders as well; absolute paths must be updated on a different computer. Keep `Configuration/exhibitions.json` and `settings.json` when upgrading. The import operation replaces the current settings and playlist data after confirmation. There is no separate Studio application yet.

## v0.3.0: unattended kiosk operation

1. Create a named playlist in Browse Collection → Exhibitions and select it in the Collection dropdown. If no playlist is selected, the kiosk uses all scanned photographs.
2. In Settings select **Exhibition** (automatic playback; visitor navigation disabled) or **Interactive** (visitor arrows and pause/play enabled). Off retains the normal staff/presenter experience with independent projector controls.
3. Set a staff PIN (4–12 digits; prefer 6 or more), set the idle delay and optionally configure the schedule below. Save. Kiosk starts automatically after scanning at future launches; click Kiosk in the browser to re-enter after staff unlock. On the projected screen press **Ctrl+Shift+U** or move the mouse and click **Staff unlock**. Enter the PIN to return to staff controls. To disable kiosk startup permanently, set Kiosk mode to Off and save.
4. Interactive navigation pauses the automatic slide sequence. After the configured time without keyboard, touch or mouse activity, playback resumes. Exhibition mode ignores visitor navigation; both kiosk modes prevent normal in-app exit without unlocking. Kiosk always loops, independent of the ordinary Loop setting.

This is an application-level convenience lock, **not a secure OS lockdown**. A visitor with OS access can still use system shortcuts, terminate the app or inspect/edit configuration files. Do not store restricted archives on a public kiosk. Use a dedicated restricted desktop account and OS kiosk policy if necessary. The PIN is salted PBKDF2-hashed, not stored as plaintext, and is excluded from exported exhibition configuration. If you forget it, close the process and set `kiosk_mode` to `Off` in Configuration/settings.json; set a new PIN in Settings.

### Opening hours and scheduled playlists

Enter one row per slot, using 24-hour local system time, exactly three-letter English day abbreviations, no spaces between comma-separated days, and the exact playlist name:
```
Mon,Tue,Wed,Thu,Fri 09:00-12:00 | Excavations
Mon,Tue,Wed,Thu,Fri 12:00-17:00 | Artifacts
Sat 10:00-15:00 | Weekend collection
```
`*` means all days; a row without `| Playlist` uses all scanned photos. Overnight slots are supported (e.g. `Fri 20:00-02:00 | Night exhibit`); the start day is Friday and the slot ends Saturday. The first matching row wins, closing times are exclusive, and outside all slots a closed message replaces the photographs. Opening hours do not power off the computer or projector. A missing playlist or unavailable collection displays an error rather than falling back to an unintended collection. Missing media is retried periodically. Enable scheduling only after creating the named playlists.

### Reliability and startup

- Kiosk stores the last displayed slide locally in the user's app-data folder, keyed by the installation path. It restores the last photo or title slide on the next launch when the playlist matches. Moving the installation or changing the USB mount path creates a different recovery state. Source photographs remain untouched.
- Kiosk rechecks the screen selection when a display is attached or removed. Test on actual hardware: a display index may be reassigned, and Wayland compositors control window placement.
- Low-performance mode disables crossfade and limits decode output to 2048 pixels per edge. Projector safe margin helps avoid overscan. Background decode and bounded cache remain active.
- Desktop inhibition is best effort: freedesktop DBus (when QtDBus is available), X11 xdg-screensaver and systemd-inhibit. GNOME/Wayland policies can still dim, lock or suspend the display. Verify with the real museum desktop and configure its power/lock settings separately.
- Diagnostics are available in Browse Collection → Exhibitions → Exhibition diagnostics. Rotating application logs and local checkpoints are separate from the USB. The optional watchdog writes its own log under `${XDG_STATE_HOME:-$HOME/.local/state}/strata/`.
- The watchdog restarts the development application on abnormal exit, with a five-second delay and a limit of five consecutive failures within short runs. It stops on a normal exit. To start it manually:
```
./run-exhibition.sh
```
- To install a desktop-login autostart entry (development install only; no administrator privileges):
```
./install-autostart.sh
```
Remove `~/.config/autostart/strata-exhibition.desktop` (or the corresponding XDG_CONFIG_HOME path) to disable. This does not configure automatic OS login, BIOS power-on recovery or a hardware watchdog. Enable login autostart only on the intended museum computer. A prepared portable executable is still a separate packaging task.

### Acceptance checks on Ubuntu

Test with the demo folder first: create a playlist with a title and two photos, set durations, change caption template, restart to confirm settings and favorites persist, verify PIN unlock, test an opening/closing boundary, manually pause and wait for idle resume, kill the process from a separate terminal when launched through the watchdog, and reconnect a projector. Test a full opening day with your actual TIFF scans before distributing to museums. The Qt GUI and portable build were not executable in the creation environment, so these checks are not represented as passed.
