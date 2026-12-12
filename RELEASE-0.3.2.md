# Strata 0.3.2 — Deep Time Software

- Publisher branding, About dialog, offline license viewer and existing icon.
- GPL-3.0-or-later, copyright and third-party notices.
- Windows version resource and macOS bundle version information.
- Native Linux x64 packaging on Ubuntu 24.04, alongside Windows and both Mac architectures.
- Optional Azure signing on version tags, timestamp verification, draft releases and SHA-256 checksums.
- Python dependency inventory (not an exhaustive binary SBOM).

Test all four platforms before release. Public distribution requires a completed
dependency license and corresponding source audit. Windows signing is off until
configured; macOS ad-hoc signing is not notarization.
