# Advanced PDF Editor

**[🇫🇷 Version française](README.md)**

A complete PDF editor **in a single file** (AppImage), for all recent Linux distributions and all desktops (GNOME, Cinnamon, Xfce, KDE…). Nothing to install for the editor itself: download it, run it. It also comes as **.deb and .rpm packages**, to install it like ordinary software.

On KDE Plasma, the **[Dolphin Toolbox](https://github.com/Joffrey-Libre/Dolphin-Toolbox)** builds the same editor into Dolphin's right-click menu and adds other tools.

## What it can do

Organize, clean up, annotate, fill in and protect your PDFs in a single window: page thumbnails and reordering, import of PDFs, images and documents, scanning, front/back merging, scan filters and straightening, cropping, eraser, highlighter, pen, text, signature, stamp, text correction, masking, page numbering, compression, password protection, printing, conversion to ODT, and text recognition (OCR) in French, English and about forty other languages.

![A French Cerfa form filled in with the editor (fictitious values)](screenshots/formulaire-cerfa.png)

The illustrated details are in the **user guide** (PDF, French and English), included in the AppImage and available with each release.

## Download and run

1. Download `Editeur-PDF-avance-X.Y.Z-x86_64.AppImage` from the [releases page](../../releases), with its `.sha256` file.
2. Check it (optional, recommended), in the download folder:
   ```
   sha256sum -c Editeur-PDF-avance-X.Y.Z-x86_64.AppImage.sha256
   ```
3. Make it executable: right-click → Properties → Permissions → "Allow executing" (on Linux Mint: "Allow executing file as program"), or:
   ```
   chmod +x Editeur-PDF-avance-X.Y.Z-x86_64.AppImage
   ```
4. Double-click it, or run it in a terminal.

Updates: at most once a day, the editor looks on GitHub for a newer version and announces it with a banner; the **Download** button fetches the new file into the folder you choose after checking its checksum, and you then replace the old file yourself. Nothing is downloaded without your click, and the check can be turned off in “About” (F1). This only exists from 0.1.14: before that, download the new version by hand.

## .deb and .rpm packages

The same editor, with the same content, comes as a package: it installs into the applications menu and shows up in the software centre. Download the package for your distribution from the [releases page](../../releases), with its `.sha256` file, then double-click it.

- **`.deb`**: Debian, Ubuntu, Linux Mint, Zorin OS… On the command line:
  ```
  sudo apt install ./editeur-pdf-avance_X.Y.Z-1_amd64.deb
  ```
- **`.rpm`**: Fedora, Mageia, openSUSE… On Fedora, on the command line:
  ```
  sudo dnf install ./editeur-pdf-avance-X.Y.Z-1.x86_64.rpm
  ```
  On Mageia, with urpmi, the distribution's own tool (root password requested):
  ```
  su -c "urpmi ./editeur-pdf-avance-X.Y.Z-1.x86_64.rpm"
  ```
  On openSUSE:
  ```
  sudo zypper install --allow-unsigned-rpm ./editeur-pdf-avance-X.Y.Z-1.x86_64.rpm
  ```

Updates: the editor announces new versions and opens their page; install the new package over the old one. Uninstalling: with the software centre, or `sudo apt remove editeur-pdf-avance` / `sudo dnf remove editeur-pdf-avance` (on Mageia: `su -c "urpme editeur-pdf-avance"`). The packages are not signed (there is no repository): check their checksum as for the AppImage.

Tested by the author: `.deb` on Debian 13, Kubuntu 26.04 and Linux Mint 22.3; `.rpm` on Fedora 45, Mageia 10 and openSUSE Leap 16.1.

These packages reuse the content of the tested AppImage as is: the editor and its own components (Python, Qt, Tesseract, Ghostscript…) are installed together in `/opt/editeur-pdf-avance`. This is what allows a single package for all distributions, but these components do not benefit from your distribution's updates: they are updated with each new version of the editor. So they are not packages built according to the rules of the official repositories.

## First launch

An assistant detects what your computer already has (LibreOffice, SANE scanning, CUPS printing, OCR languages) and only offers to add what is missing, from your distribution's official repositories. This is **optional** and asks for **your administrator password**, requested by the system itself (polkit). The **Uninstall…** button then removes the added components and/or the editor, with a readable log. Your documents are never touched.

## Minimum requirements and distributions

You need a computer from about 2011 or later: 64-bit processor (Intel or AMD) with SSE4.2 instructions. Some AMD processors from 2011 and 2012 do not have them. If the computer or the distribution is too old, a message explains it at launch.

The editor (AppImage, .deb and .rpm) needs a recent distribution (system library glibc 2.38 or later): Ubuntu 24.04 and derivatives (Linux Mint 22, Zorin OS, Kubuntu…), Debian 13, Fedora 39 or later, openSUSE Leap 16, Mageia 10, Arch Linux and Manjaro. It does not start on older systems (Debian 12, Ubuntu 22.04, Linux Mint 21…).

AppImage tested by the author on Fedora 44, Debian 13, Kubuntu 26.04, Mageia 10, Manjaro, openSUSE Leap 16.1, Linux Mint 22.3 and Zorin OS 18; by users on Linux Mint 23, LMDE 7 and openSUSE Tumbleweed. Automatic installation of components works on the Fedora, Debian/Ubuntu, Mageia, openSUSE and Arch families, with a button to copy the command if you prefer to install them yourself. On read-only systems (Fedora Silverblue or Kinoite, openSUSE MicroOS), the assistant shows the suitable command to copy; elsewhere, the list to install yourself.

## What about Windows?

An official Windows version of the editor is planned. I first wanted a stable and complete Linux version, as intended from the start. Work on Windows has now begun, alongside the Linux versions. It will take time, and no date is set: it will only be released once every feature works as well as it does on Linux.

## What is not included

- The **AI assistant** (reserved for the full Toolbox).
- **Dolphin's right-click menu**: that is the Dolphin Toolbox's role.

## Security

The editor never runs the scripts contained in a PDF and, when saving, removes dangerous automatic actions (starting a program, script on opening…). See [`SECURITY.md`](SECURITY.md). To report a security issue, use the repository's **Security** tab.

## Building the AppImage yourself

See [`construire_appimage.md`](construire_appimage.md) and the `construire_appimage.py` script. Automated tests are in `tests/auto` (`bash tests/auto/run_all.sh`).

## Official versions

The official versions of the Advanced PDF Editor are published only on this page. The software is free: you may modify and share it under the GPL 3 license. If you distribute a modified version, please state clearly that it is not official and credit the original project.

## License

Copyright © 2026 Joffrey Debail.

This program is free software: you can redistribute it and/or modify it under the terms of the **GNU General Public License, version 3** (GPL-3.0), published by the Free Software Foundation. It is distributed in the hope that it will be useful, but **without any warranty**. See [`LICENSE`](LICENSE).

The free components by other authors bundled in the AppImage, their licenses and where to find their sources are listed in [`LICENCES-ET-SOURCES.md`](LICENCES-ET-SOURCES.md).
