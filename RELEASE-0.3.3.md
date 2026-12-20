# Strata 0.3.3 — client USB edition

- Single shared Windows/Linux USB package (x64), with one set of collections, settings and branding.
- Linux now bundles its runtime in one executable, avoiding symbolic-link-dependent files on shared USB filesystems. Windows remains a single EXE.
- Native builds launch from a relocated demo USB-style folder without an explicit data-path argument; the combined ZIP is additionally unpacked and smoke-tested on Linux.
- Screenshot-based visitor and staff guide available on GitHub and as an offline START HERE.html in the Windows/Linux packages.
- Settings saves folder references inside the package with cross-platform forward slashes and recognizes older relative Windows separators.
- GitHub Actions builds both Windows and Linux in the same workflow; macOS builds are retained and tagged releases include the combined ZIP.

The executables require compatible desktop operating systems and permission to execute from removable media and temporary storage. Signed Windows builds require configured signing. Review licensing, test on the client's actual hardware and obtain IT approval before delivery.
