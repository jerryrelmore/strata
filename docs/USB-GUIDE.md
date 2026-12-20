# Strata: USB installation & visitor guide

**Deep Time Software · Windows & Linux · Version 0.3.3**

Strata is an offline exhibition viewer for photographs, scans and their embedded captions. You do not need Python, an installer, a Strata account or an internet connection to run the supplied executables. This guide applies to the **USB Windows + Linux (64-bit Intel/AMD)** package. The screenshots show the actual application on Ubuntu using synthetic sample images; the controls are the same on Windows, although the window borders and fonts may look different.

## 1. If you received a prepared USB drive

1. Plug the USB drive into your computer. Wait for it to appear.
2. Open it using **File Explorer** in Windows or **Files** in Ubuntu/Linux.
3. Open the **Strata** folder (or the similarly named folder your museum supplied).
4. Double-click **START HERE.html** to read this guide at any time, even offline.
5. Follow the launch instructions for your computer below. Leave the USB plugged in during the exhibition.

You do not need to copy the program to your computer. Do not try to open it directly from a ZIP archive.

## 2. Windows 64-bit: start Strata

1. Press **Windows key + E** to open File Explorer.
2. Select **This PC**, then your USB drive (for example, `E:`).
3. Open the **Strata** folder.
4. Double-click **START EXHIBITION.exe** (Windows may hide the .exe extension; look for the Strata icon). Wait for the first scan; USB drives can be slower than internal disks.
5. When the main menu appears, choose **Start Slideshow** or **Browse Collection**.

If Windows displays a SmartScreen or organizational security warning, contact the person who supplied the drive or your IT administrator to verify and approve the executable. Do not disable antivirus or operating-system security. The unsigned build may not run on every managed PC.

## 3. Linux 64-bit (Ubuntu desktop): start Strata

1. Open **Files** and select the USB drive in the sidebar.
2. Open the **Strata** folder. Use the file without the .exe extension, named **START-EXHIBITION**.
3. If the file manager supports launching executable files, double-click **START-EXHIBITION**. If offered **Run**, select it. Some file managers do not launch binaries by double-clicking.
4. The dependable alternative is to right-click inside the Strata folder and choose **Open in Terminal** (or use your file manager's terminal option). In that terminal, type the following and press Enter:

```bash
chmod +x ./START-EXHIBITION
./START-EXHIBITION
```

If the drive is formatted as exFAT, Linux may manage permissions at mount time, and chmod may have no effect. If you get Permission denied, contact IT to check whether the USB mount allows execution. Some managed computers deliberately prohibit executing removable-media programs. Do not bypass that policy.

The Linux build targets Ubuntu 24.04 x86-64 and should be tested on your exact desktop (including Ubuntu 26.04). It bundles Python and Qt, but needs compatible Linux system/graphics libraries, a graphical desktop and executable temporary storage. It is not an ARM executable. See **Troubleshooting** below if the application will not start.

## 4. The main menu

Once the application has indexed the exhibition, the main menu shows the photograph and collection counts.

![Actual Strata main menu: Start Slideshow, Browse Collection, Choose Collection, Settings and Exit](screenshots/home.png)

- **Start Slideshow** — display the exhibition full screen.
- **Browse Collection** — look through individual photographs and captions.
- **Choose Collection** — switch to a collection or prepared exhibition playlist.
- **Settings** — change exhibition options (staff).
- **Exit** — close Strata so you can safely remove the USB.

If your museum has enabled kiosk mode, a full-screen exhibition may open immediately rather than displaying this menu.

## 5. Browse and present photographs

Choose **Browse Collection**. Select a thumbnail, search by caption or filename, or select a collection from the dropdown. The selected photograph and caption appear in the viewer. Use **Refresh folders** if newly added photographs are not visible.

![Actual Strata collection browser with thumbnails, search controls and selected photograph](screenshots/browser.png)

Choose **Start Slideshow** from the main menu or use the projection controls in the browser. The presentation fills the selected display. The controls disappear after a few seconds; move the mouse to reveal them.

![Actual full-screen Strata presentation with a caption over a synthetic sample image](screenshots/presentation.png)

- **Left / Right**: previous or next photograph.
- **Space**: pause or resume automatic playback.
- **Page Up / Page Down**: navigate with a compatible presentation clicker.
- **C**: show or hide captions; **Up / Down**: adjust caption size.
- **Esc**: close the normal presentation or return to the main menu.

In a locked kiosk exhibition, some controls are intentionally unavailable. Museum staff can press **Ctrl+Shift+U** or choose **Staff unlock**, then enter the staff PIN. Ask staff for assistance rather than attempting to exit a locked exhibition.

## 6. Finish and unplug

1. Return to the main menu (staff unlock first if necessary), then choose **Exit**. Close any other window or terminal using the USB drive.
2. In Windows use the **Safely Remove Hardware / Eject** option. In Linux use the eject icon beside the drive in Files.
3. Wait until the computer says it is safe to remove the drive, then unplug it.

Settings and playlists travel with a writable USB. A read-only drive uses local settings overrides instead; changes on that computer do not travel. Strata does not modify the original photographs. The app uses temporary runtime files and local metadata caches, logs and playback checkpoints; it is portable, not a zero-trace application.

## 7. Staff only: install onto your own USB drive

Use these steps if you are preparing a new exhibition, rather than receiving an already prepared drive.

1. Download the release asset named **Strata-0.3.3-USB-Windows-Linux-x64.zip** from the Strata GitHub Releases page, or use the reviewed equivalent artifact from GitHub Actions. Do not download the source code ZIP or copy just one executable. If using Actions, extract the outer artifact ZIP first to reveal the distribution ZIP.
2. Choose a USB drive with sufficient room for both binaries, your photographs and spare capacity. A USB 3 drive or external SSD is preferable for large TIFF collections. exFAT is a useful shared filesystem for current Windows and Linux, where local policy permits executables; avoid FAT32 for individual files over 4 GB. **Formatting erases the drive. Back up existing files and check the selected drive first.** A drive that is already suitable need not be reformatted.
3. On Windows, right-click the downloaded distribution ZIP, select **Extract All**, choose the USB drive as the destination and select Extract. On Ubuntu, open the ZIP with Archive Manager, select **Extract**, and choose the USB drive; alternatively extract to your Downloads folder and copy the entire Strata folder to the drive.
4. Your USB should look like the example below. Keep both executables, the three data folders and the documentation together. Additional licensing and icon files and the matching Strata source archive are included in the workflow-built USB package.

```text
USB drive/
  Strata/
    START HERE.html
    READ ME.txt
    START EXHIBITION.exe     (Windows)
    START-EXHIBITION         (Linux)
    Collections/
      DEMO - Synthetic test images/
    Configuration/
      settings.json
    Branding/
    Licenses/
    Source/                  (Strata source archive)
    LICENSE
```

5. Test the demo slideshow once on each operating system before adding client photographs. The sample images are synthetic and not part of the museum's real collection. Leave time for the first scan.
6. Close Strata. Remove the **DEMO - Synthetic test images** folder from Collections after testing and copy the client-approved photographs into subfolders of **Collections**, e.g. Collections/Excavations and Collections/Artifacts. JPEG, PNG and TIFF are supported (first page only for multipage TIFFs). Keep a separate backup of the original photographs.
7. Reopen Strata. Select **Settings** and confirm that **Image directories** includes Collections. To change the folder list choose **Add folder…**, **Remove selected** or **Restore default**; then choose **Save**.

![Actual Strata settings showing Image directories and caption options](screenshots/settings.png)

For a drive shared across Windows and Linux, keep image directories and playlist photos inside the Strata folder. Use relative paths like `Collections/Excavations`, not `E:\Photos` or a fixed Linux mount path. The default Collections setting scans all its subfolders, so adding subdirectories does not require a separate path for each. The drive letter or Linux mount point may change; relative paths continue to work.

8. In Settings, enter your museum name/title if desired, select **Caption metadata field** (Auto is a good starting point), choose the slide duration and caption appearance, and select Save. Connect a projector using the extended desktop display mode and select the intended display. Preview the captions and slides before opening to the public.
9. For an automatic display, create the required playlist in **Browse Collection → Exhibitions**, then select it in the Collection dropdown. In Settings, set kiosk mode to Exhibition (automatic playback) or Interactive (visitor navigation), set a staff PIN, and save. Confirm you can unlock and exit. Kiosk mode is not operating-system-level lockdown.
10. Close and reopen the app on each operating system to verify the same photos, settings and playlists load. Test after unplugging and reconnecting on a different machine. Never put restricted archaeological imagery, sensitive embedded metadata or access-controlled files on a public USB; Strata does not secure the underlying files.

## 8. Troubleshooting

- **Nothing happens on launch:** wait for USB and runtime initialization, verify that the correct executable was selected, that the ZIP is fully extracted, and that the USB is not blocked by IT. Both single-file executables unpack runtime components temporarily on the host and require free temporary space.
- **Linux reports a missing library or Qt platform plugin:** the target needs a desktop session and compatible graphics libraries. Ask IT to install any missing libraries for its distribution. On Ubuntu 24.04 the build runner uses libgl1, libegl1, libxkbcommon-x11-0, libxcb-cursor0, libxcb-icccm4, libxcb-keysyms1, libxcb-shape0, libxcb-xinerama0 and libxcb-render-util0. An X11/Wayland-compatible session is required. For diagnosis, launch from Terminal as described above and share the error with IT. No Python install is needed.
- **No photographs:** confirm the images are in Collections, check Settings → Image directories, save, then use Refresh folders. Keep collection folders and both executables together.
- **Missing or incorrect caption:** check Caption metadata field in Settings. Auto reads the supported embedded description fields; it does not invent captions. Select another field or enable filename fallback if appropriate.
- **Wrong projector or clipped text:** select the right display in Settings, adjust caption size and safe margin, and test with the real projector. Use low-performance mode for older machines.
- **Settings did not travel:** use writable media and relative image directories; read-only configurations fall back to local per-package settings. Use the original writable USB to prepare shared settings, and close both instances before editing.
- **Strata version:** choose About Strata on the main menu. The About dialog shows the version, publisher and license.

![Actual Strata About dialog with the Deep Time Software publisher and open-source license (previous capture shows version 0.3.2)](screenshots/about.png)

## 9. Staff handoff checklist

- [ ] Correct Windows and Linux executables are present on the same USB drive.
- [ ] Offline guide opens in a browser without internet.
- [ ] Both programs start directly from the USB on the client's approved computers; no local installation required.
- [ ] Demo images are removed and approved client photographs, captions, ordering and playlists are verified.
- [ ] Settings follow the USB after reconnecting; projector, clicker, kiosk unlock and a full exhibition-length playback are tested.
- [ ] Client has a backup of the exhibition and knows how to exit and safely eject.
- [ ] Review the supplied license, corresponding source and dependency notices; verify signatures or obtain IT approval before redistribution.

**Deep Time Software — Preserving the past. Engineering the future.** Strata is released under GPL-3.0-or-later; see the included LICENSE and third-party notices.
