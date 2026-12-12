# v0.3.2 distribution update

Run the native build workflow from the Actions tab or open a pull request.
All four targets run automated tests and a packaged offscreen GUI smoke test.
Linux uses Ubuntu 24.04 x64 and produces a TAR.GZ containing START-EXHIBITION
and its adjacent runtime libraries. Extract the entire folder on a filesystem
supporting executable permissions and symbolic links; no Python install is needed.
On Linux use `./build-portable.sh` or `python build_native.py --smoke`.
Tagged releases produce drafts with source, binaries and SHA256SUMS.txt;
review licensing and native testing before publishing. See CODE-SIGNING.md.

# Strata 0.3.2 — native build kit

This is the full 0.3.0 application plus native portability changes and a custom icon. It is source code, NOT a precompiled EXE or APP. Build on the target OS or use the included GitHub Actions workflow. The application is offline at runtime; building downloads Python dependencies. No Windows/macOS binaries were produced or tested in the Linux authoring environment.

## Fastest route from Ubuntu: GitHub Actions

1. Extract this ZIP. Create a new **private** GitHub repository, with the contents of `strata-v0.3.2` at the repository root. Include the hidden `.github/workflows/native-builds.yml` file. Do not upload real archaeological photographs, staff PIN settings or sensitive metadata. The included collection is synthetic demo data.
2. In GitHub, open Actions → Strata native builds → Run workflow. The workflow builds Windows x64, Apple Silicon Mac and Intel Mac separately. If Actions is disabled, enable it for the repository. Hosted runner usage is subject to your account's limits and billing.
3. When the jobs succeed, download their Artifacts. GitHub wraps each artifact in an outer ZIP; extract it to obtain the actual distribution ZIP (and, on Macs, DMG). Each build runs the unit suite and an offscreen startup, icon and photo-decode smoke test. This is not a real projector test.
4. Do not distribute an unsuccessful build. Test each output on a clean representative museum PC/Mac without Python installed. The binaries are unsigned for distribution (macOS ad hoc signing by PyInstaller is not Developer ID notarization).

## Build locally on Windows (x64)

Install 64-bit Python 3.12 from python.org, including its Python Launcher. Extract the source kit into a writable folder. Open Command Prompt in that folder:

```
build-windows.cmd
```

The script creates a virtual environment, installs build dependencies, runs tests and builds the package. The output is `releases/Strata-0.3.2-Windows-x64.zip`. It contains one `START EXHIBITION.exe` and adjacent collection/configuration/branding folders. No Python install is needed on the target museum PC. A one-file executable extracts its runtime to the user's temporary folder; it may start slowly from USB and requires local temp space. Windows SmartScreen or an organization's removable-media execution policy may block unsigned software; have museum IT approve the application or sign it with an appropriate code-signing certificate. Do not disable security protections.

## Build locally on macOS

Install a native Python 3.12 build (python.org or Homebrew). For Intel, use an Intel Mac and x86_64 Python; for Apple Silicon, use arm64 Python without Rosetta. Open Terminal in the source folder:

```
bash build-macos.sh
```

The script produces a ZIP and read-only DMG in `releases/`. The app is a native onedir `.app` bundle (not a one-file executable). The PyInstaller bootloader bundles Python, Qt and Pillow. Use a current supported macOS installation; precise minimum OS version has not been validated.

The app is not Developer ID signed/notarized. Gatekeeper or museum management policies may prevent it from opening. For broad unattended distribution arrange Developer ID signing and notarization and test on clean Macs; do not disable Gatekeeper. If macOS translocates the app away from its data, Strata requests the folder containing Collections and Configuration. For a writable package, unzip to a native Mac filesystem (APFS or HFS+) and keep the app alongside its data. Do not directly extract the `.app` onto exFAT: Qt framework symlinks cannot be reliably preserved. The DMG can reside on exFAT and be mounted by Finder. Launch the app inside the mounted DMG; settings changes on read-only volumes use local per-package storage. The disk image should contain the exhibition data before delivery, or staff can add an external folder in Settings. Copy the entire ZIP to a Mac filesystem before extracting; use Finder Archive Utility or `ditto -x -k`.

## Prepare your museum data

Use a package root containing these three directories:

```
Collections/
Configuration/settings.json
Configuration/exhibitions.json  (if you have playlists)
Branding/museum-logo.png        (optional)
```

Copy approved photos into Collections and use relative image directory references in settings (e.g., `"image_dirs": ["Collections"]`). Playlists/favorites should also reference relative paths such as `Collections/Site A/image.jpg`. Absolute Linux paths are not portable to Windows or macOS: reconfigure these before packaging. Never copy restricted imagery or GPS/archaeological site data to a public USB merely because the app can hide it.

Windows: after extracting the built ZIP, replace the demo Collections and configuration with your prepared folders. Keep the executable beside them. For macOS: extract the ZIP onto APFS/HFS+, replace demo data, then optionally create a new DMG from that folder on a Mac:

```
hdiutil create -volname 'Strata Exhibition' -srcfolder '/path/to/prepared/package' -format UDZO Strata-Exhibition.dmg
```

Alternatively, build directly on the target OS using your prepared root, not the source tree:

```
build-windows.cmd --data-dir "D:\My Exhibition" --output "D:\Builds"
bash build-macos.sh --data-dir '/path/to/prepared/package' --output '/path/to/builds'
```

Do not use GitHub to build with private exhibition data. A successful build can be reused for many exhibitions. On writable media, config and playlists are saved alongside the application. On read-only media they are read from the package and changes are written to local per-package settings. Those local changes are not transported to another machine; prepare the final settings in the source package before building a DMG. A mount path change can change the local override identity. `--data-dir` is an optional explicit path for advanced operators.

## Ubuntu update and icon

Use the original `./install.sh` and `./start-strata.sh`. To add an application menu entry for your installed source copy, run `./install-desktop.sh`. To build a Linux portable executable, use `./build-portable.sh`. Copy your previous `Configuration` (settings and exhibitions) and any custom `Collections`/`Branding` data before launching. Existing system library requirements still apply.

## Validation checklist

- Open the app from a USB on a clean target system; verify native icon and no console window.
- Verify captions on TIFF/JPEG/PNG, both automatic and custom metadata selection.
- Verify slideshow, arrows, pause, playlist ordering, restart and kiosk PIN unlock.
- Verify a real projector, unplug/reconnect, display scaling, keyboard/clicker, and actual sleep inhibition (best effort).
- Verify copied/moved package, writable and read-only config, and multi-hour playback.
- Verify signing and museum security approval before unattended public use.

Icon files: `assets/strata.png`, `assets/strata.ico`, `assets/strata.icns`. The icon uses a golden ruin above three earth strata to match the existing palette. The custom icon is embedded in native packages and loaded in the Qt application. Museum branding remains independent.
