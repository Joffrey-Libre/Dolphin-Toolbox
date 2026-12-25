# Dolphin Toolbox

**[🇫🇷 Version française](README.md)**

> ⚠️ **Compatibility: Fedora (tested on real machines), Debian 13, Kubuntu 26.04 and Mageia 10 (tested in virtual machines). Ubuntu 26.10: reported working by a user.** Requires KDE Plasma 6 (Dolphin and kdialog). The installer detects the distribution and adapts the package manager (`dnf` or `apt`). See [Requirements](#️-requirements).

A collection of 18 features for the **Dolphin** file manager (KDE Plasma), added directly to the right-click context menu. One-click installer, fully modular — each feature installs independently, pulling in only the system packages it actually needs.

> **Note:** The tool's interface itself (dialogs, buttons, tooltips) is in **French only** — this started as a personal project. This README is provided in English so English-speaking users can still understand what it does and decide whether to use or adapt it.

Born out of daily personal use, designed to stay simple to access while covering some fairly advanced needs (PDF editing, folder syncing, duplicate detection...).

## 📸 Preview — Advanced PDF Editor

The most complete feature of the set: a genuine mini PDF editor built into the right-click menu.

![Main view of the advanced PDF editor](screenshots/01-vue-principale.png)

Page selection with reordering, importing from other PDFs/images/documents, direct scanner input, duplex (recto/verso) merging, and a full viewer (zoom and pan, previous/next page, grayscale / black-and-white / document / **Auto (sharpness: improves a poor photo or scan)** / **Auto (colours kept)** filters, deskew, trim white margins, erase, mirror, undo/redo/revert to original, print, plus two annotation tabs: **Annoter** (fluorescent highlighter, pen, arrow, rectangle, oval, redaction, magnifier and grid) and **Texte** (text, signature, stamp, text correction)):

![Viewer with editing tools](screenshots/02-visionneuse.png)

## ✨ Features

### Advanced PDF Editor
One single window to organise, clean up, annotate, fill in and protect your PDFs. Here is what it can do, by theme.

#### 🗂️ Organise pages
- **Numbered thumbnails** of every page; "final order" as thumbnails or as a list
- **Selection**: Ctrl+A / Ctrl+Shift+A, or with the mouse by dragging a rectangle on the grid background
- **Reorder** by drag-and-drop or with the arrows; distinct markers show moved pages and edited pages
- **Duplicate page** (right-click a thumbnail): keep a page both before *and* after retouching in the same PDF
- **Recto/verso merge**: two pages on one sheet, with a "Trim white margins around the documents" checkbox to enlarge them

#### 📥 Import and scan
- **Import** pages from other PDFs, images or documents (docx/odt/txt via LibreOffice)
- **Drop** files on the window from Dolphin (drag, or copy then Ctrl+V; right-click on the grid background: Add / Paste)
- **Scan** directly (SANE). With "Personnalisé…" (custom), the settings window is asked only once: one name per scanner, glass or feeder source, add a scanner by its address, quick test, named settings; duplex and paper size only appear if the scanner reports them
- **Single-sided feeder**: "Semi-automatic duplex (2 passes)" checkbox — fronts, flip the whole stack, backs put back in order and interleaved; blank backs are flagged, never removed without your approval
- **Automatic straightening** of imported or scanned pages that are upside down or sideways (checkbox in the options), and of slightly tilted scans (ticked automatically with the feeder)
- **Flexible launch**: without a starting PDF through an optional desktop shortcut, or with several files at once (right-click on 2 or more files → "PDF : Assembler dans l'éditeur avancé…"): they arrive in order, ready to be reordered, rotated, trimmed or normalised to A4

#### 👁️ Viewer
- Zoom and pan, previous/next page, **rotate**, **mirror**
- **Straighten**: fine-angle window (−10° to +10°) with live preview, alignment grid and a "Détecter l'inclinaison" (detect tilt) button that measures the angle of the text lines
- **Filters**: Auto "sharpness" (cleaned background and sharp text, even on grey paper or shaded photos), Auto "colours kept" (the same clean-up without turning the page grey), grayscale, black-and-white, whitened document; brightness and contrast with live preview
- **Undo/redo** and revert to original; each page keeps its own history while the viewer is open (adapted to the available memory)
- **Terminer** (Finish) closes while keeping all edits; the active tool stays active from one page to the next (I-beam cursor for text, cross for the others); *Sélection* moves or edits what is placed
- **Paper transparency**: slider that lets the back side show through, table lines protected, "Apply to all pages" button

#### 🧹 Clean up and trim
The **"Nettoyer et rogner"** button (toolbar for ticked pages, viewer for the displayed page) opens a window with five combinable options and a before/after preview:
- **Sharpness**: white paper, sharp text, coloured backgrounds kept clean; with "Couleurs : choix automatique" (ticked by default), a page with a colour logo or stamp stays in colour, a black-and-white letter turns grey
- **Scanner black bands** erased (the page size does not change), and small isolated black marks near the edge whitened
- **Trimming** of scan edges and of white margins, or a **fixed margin** in millimetres
- *Processed pages become images: their text is no longer selectable.*

Other retouching tools: **brightness/contrast**, **deskew** (±10°), **capture or erase a zone** (rectangle, or an adjustable-size brush that picks up the background colour; options "folds / thin lines only (keep the text)" and "on all pages (same zone)"), **copy the text of a zone** (read from the PDF or by OCR, checkable, pasted back with one click using the Text tool), **cropping** with a checkbox to apply the same frame to all pages, and **saving the page as an image** JPG or PNG ("En image" button: quality slider, file size shown live).

#### ✍️ Annotate and correct
The top bar modifies the page (rotate, straighten, flip, "Filtres et luminosité"). The two tabs on the right add elements, all **movable and editable**:
- **Annoter** (annotate): fluorescent highlighter that keeps the text readable, pen, line with adjustable thickness, arrow, rectangle, oval, redaction of sensitive info, magnifier, alignment grid, and a **Table** tool to redraw a pale table (columns, rows, adjustable thickness and opacity)
- **Texte**: free text, **tick marks** (cross, check mark or filled dot placed with a click, to tick a box on a scanned form), stamps such as REÇU / PAYÉ / today's date
- **Signatures**: drawn with the mouse or imported from an image; several, named and saved in `~/.config/dolphin-scripts/signatures/`
- An **Opacity** slider applies to every annotation (except redaction, which always stays opaque); placed texts stay editable when you come back to a page

**Corriger le texte** (fix text): corrects a word, number, date or a whole line in a page (scans included), with live preview, the original font and a thickness setting; the old text is permanently erased. On a scan, the closest font is found automatically; "Chercher plus loin" offers, after a detailed confirmation window (packages, sizes, free space), to install more fonts to compare, removable afterwards through the "Polices ajoutées par l'éditeur de PDF" line of the uninstaller. On Fedora, a missing font is installed with one click.

#### 📝 Forms
The **Formulaire** button (main bar, viewer, or right-click on a thumbnail: "Remplir comme formulaire") fills in a cerfa or any PDF form:
- real form fields (text, checkboxes, radio buttons, lists, one-letter-per-box fields) are filled right on the page, in **light blue** as in form readers: the field being filled is outlined, one-letter-per-box fields are drawn box by box, check boxes use the intended mark (✓, ✕, ●…); without fields, text and crosses can be placed anywhere
- **required fields** outlined in red while empty, a "fields filled" counter and a **Next empty field** button
- a **profile** (name, address…) kept on the computer is inserted with a right click; several people (you, your family) with a free-form memo, contact import (.vcf) and a "Préremplir" (prefill) button
- a **Signature** button places one of your saved signatures
- the result is a new file, flattened (or left editable, your choice)

![A French Cerfa form filled in with the editor (fictitious values)](screenshots/03-formulaire-cerfa.png)

#### 🔒 Finishing and security
- **Finishing**: page numbers (font, distance from the edge, larger preview with magnifier), watermark on all pages or only some (live preview), removal of an existing watermark when it is a separate element of the PDF (for your own documents or with the author's consent)
- **Security**: open password (AES-256), no-print / no-copy / no-edit locks, cleaning of hidden information; a protected PDF is reopened by asking for the password
- **PDF scripts**: the editor never runs a PDF's JavaScript, and on every save it removes dangerous automatic actions (starting a program, a script or address that opens by itself); form calculations and clickable links are kept
- **Compression** and **normalisation to A4** of the final PDF (useful when an imported page has a very different physical size from the rest)
- **Automatic repair** of PDFs with a damaged structure (5 cascading fallback methods); if none succeeds, the editor refuses to open rather than risk an incorrect page count

#### ✉️ E-mail, ODT and printing
- **Courriel** (e-mail): opens the default mail app with the ticked pages attached (PDF); above 5 MB, offers to compress first
- **En ODT**: converts the ticked pages into an editable LibreOffice document (OCR first for a scan)
- **Printing**: a pane with printer (readable names), duplex (if the queue reports it), "Colours closer to the original" level with a test page, **printer calibration** (experimental: a chart printed then scanned on the glass, before/after on your page), copies and pages, a preview of the sheet with scrolling (cropped area greyed, white bands visible); "Whole page" or "Full paper, borderless" (photo paper, one side, slow, when the printer offers it); a network printer whose address has changed is detected and an update is offered (rights requested by the system)

#### 🤖 AI assistant (optional)
The AI functions are gathered under one **IA** button in the viewer: hide personal data, proofread, translate, summarise.
- **Masquage auto** (auto-redact): offers to black out IBANs, phone numbers, e-mails, plates, social-security and card numbers on the page (or all pages), after your validation; with the local AI assistant it also finds names and addresses
- **Relire le texte** (proofread): the OCR of a scan reviewed in a two-pane window (read text on the left, corrected text on the right, changes in colour, right-click to keep the original, take the proposal or fix by hand, scan shown at the spot); digits are never changed without your approval
- **Traduire** (translate): the page or the whole document, into a language of your choice (a foreign-language document is recognised and a translation to French is offered), Fast (default) or Careful (slower) quality, saved as ODT, PDF or text; the original PDF is never modified
- **Résumer le document…** (summarise): document type guessed then confirmed (contract, letter, invoice, medical, manual, custom with your own headings, or accounts report whose totals are recalculated by the program), length of your choice; a dedicated window with the essentials, key points, small print to watch (clickable pages), a risk-word search without AI, and export to PDF. The summary is automatic and must be checked; its headings are designed for contracts; on a long document, the text of a digital PDF is read very quickly and the points are spread over the whole document

*The local assistant is an installer option that sets up Ollama and the model by itself after a confirmation; nothing leaves the computer.*

#### 🎨 Interface
Icon toolbar, **theme that automatically follows KDE's** (light/dark, with an option to force it), numbered thumbnails, status bar, and an **À propos** (About, F1) button with the full list of shortcuts, printable or savable as PDF.

### Dolphin Conversion (native)
- **Convert to PDF/PNG/JPG/GIF/WEBP/ICO** — right-click on an image or document
- **Merge into PDF** — right-click on 2 or more selected PDFs; if they are 2 single-page PDFs (e.g. two passport pages), a *Recto/verso* option puts both on ONE A4 sheet, stacked or side by side, with white-margin trim; other optional checkboxes: *Normalize all pages to A4* (exact A4, portrait/landscape kept) and *Compress the final PDF* (both unchecked by default); compression has 4 levels: Light (300 ppi), Medium (200 ppi), Strong (150 ppi), Maximum (100 ppi) - before/after size is shown. The same choice exists in the PDF editor
- **Combine multiple images into a single PDF** — one image per page, in selection order; phone photos are straightened (EXIF orientation) and the *Put all pages in A4 format* checkbox (checked by default) centers each image on a white A4 page, without enlarging or distorting it. With **exactly 2 images**, a *Recto/verso* option puts them on **a single A4 page** (stacked or side by side, with white-margin trimming): ideal for an ID card or a cheque, no need to open the editor
- **Assemble in the advanced editor** — right-click on 2 or more files (PDFs and/or images): everything is imported into the editor to set the order, rotate, trim and normalize to A4 before creating the PDF

### Virtual PDF Printer
Adds a genuine system printer (`CUPS-PDF`) named "Imprimer_en_PDF_(Boite_a_outils_Dolphin)". Unlike Qt/KDE's native "Print to file (PDF)" option (which only works inside Qt-based applications), this one appears as a real printer and stays **available in absolutely every application**, including non-Qt ones. Each time you print, a window offers the PDF name and folder, and **warns before replacing an existing file**.

### OCR — PDF Text Recognition
Makes a scanned PDF searchable and selectable (text search, copy-paste), via `ocrmypdf`.

### PDF → ODT Conversion
Converts a PDF into an editable LibreOffice document. Each time, offers a choice between keeping the original layout (tables, formatting - text editable block by block) or extracting plain text (no formatting, but fully editable as continuous text). If the PDF is a scan with no usable text, offers to run OCR first (if installed) rather than producing an empty document or one with just a pasted-in image. It also detects PDFs whose hidden text is unreadable (common with PDFs *printed* from another program) and then offers OCR. A "Please wait" window stays on screen during long operations.

### Bulk Image Resizing
Several preset sizes, never upscales beyond the original size (no blurry enlargements).

### Video Processing
Convert to MP4/WEBM/MKV (H.265), extract audio, compress. Automatically adds the RPM Fusion repo and `ffmpeg` if needed.

### Audio Processing
Convert to MP3/OGG/WAV/FLAC, normalize volume, merge multiple files.

### File Checksums
Generate or verify an MD5/SHA checksum — useful for checking a download's integrity.

### Folder Comparison
Compares two folders (even across different drives), visual diff report with thumbnails, PDF export.

### Quick Format
Formats a USB drive, external disk, or SD card, even if unrecognized/corrupted — FAT32/exFAT/ext4/NTFS. With ext4, the drive is immediately writable by your user account (not root-only).

### Clean Filenames and Folder Names
Strips accents, replaces spaces with dashes, removes problematic special characters.

### Duplicate Detection
Scans a folder (via `fdupes`), automatic suggestion of which file to keep, thumbnails (including RAW via `exiftool`), deletes to trash (recoverable).

### Advanced Rename
Stack multiple operations (remove, insert, replace, case, EXIF date, numbering), live preview, conflict-safety checks, ready-to-use templates.

### Contact Sheet
Generates a thumbnail grid (image or PDF) from a folder or selection, RAW supported, auto-splits into multiple sheets if there are too many photos.

### Open in KRename
Launches KRename directly with the selected files (if installed).

### Folder Sync
Mirror or Bidirectional mode, extension-based exclusion filter, visual preview before any change is applied, deletions always go to trash.

### File permissions (administrator)
Right-click a file or folder → "Droits d'accès (administrateur)...": owner, group and permissions of **that item only**, with presets and a "become the owner" button. If the result would stop you from editing the item, a question offers to become the owner, keep the current one, or cancel; items inside system folders (`/etc`, `/usr`…) get a reinforced confirmation. The administrator password is only asked when you apply, after a confirmation summarising the change. A folder's contents are only touched if you tick the dedicated box. System folders, the root and whole home folders are refused.

### Rip an audio CD
For simply backing up your old audio CDs. Dedicated window, launched when an audio CD is inserted (Plasma device action) or from the application menu ("Extraire un CD audio"). Copies the CD to FLAC (default, lossless), WAV, ALAC, Opus, MP3 or Ogg, with a quality choice. Artist, album, year, track titles and cover art are looked up automatically (MusicBrainz and Cover Art Archive: only the disc's table of contents is sent); if nothing is found, titles can be typed by hand. Files go to `Artist/Album (year)/NN - Title` in the chosen folder (configurable, or asked every time), with tags and embedded cover, a `cover.jpg` in the folder, and no existing file is ever overwritten. Lyrics are looked up on LRCLIB (embedded in the files, plus a synced `.lrc`). Options: lyrics, eject when done, secure ripping. The "Nouveau CD" (new CD) button ejects the finished disc and reads the next one by itself; the "Faire une copie" (make a copy) checkbox burns a CD at the end.

### Burn an audio CD
Window "Graver un CD audio" (application menu, or the "Faire une copie" checkbox of the ripper). Add files or an album folder, check the order and titles (album info can be looked up on MusicBrainz), then burn an audio CD with `cdrdao`, titles included (CD-Text). Never on a disc that already holds data; the length is checked against 80 minutes; the disc's track table is read back after burning. A printable A4 PDF cover (front and jewel-case back with the track list). If no CD/DVD drive is detected the installer greys the option out, with an "Installer quand même" (install anyway) checkbox.

### GnuPG encryption
Right-click → "Chiffrer avec GnuPG..." on a file or folder (a folder becomes a `.tar.gpg` archive), with one of your keys (read from GnuPG, so the ones from Kleopatra or KGpg) or a password only; "Déchiffrer avec GnuPG..." on a `.gpg`. A "test this key" button tells whether the password you typed is the right one, and "Gérer mes clés (Kleopatra)" opens Kleopatra to create one. The first time you encrypt, a window explains how it works and the precautions (data permanently unreadable without the key or password, save the password before creating the key, try on a copy first). The installer adds Kleopatra if it is missing. The original is never deleted unless you ask (trash, after verification) and no existing file is overwritten.

## 📖 User guide

An illustrated guide, [`Mode-d-emploi.pdf`](Mode-d-emploi.pdf), covers the whole toolbox and, in detail, the PDF editor (clickable table of contents). It is **in French and in English** in the same file (links on the first page). The installer copies it to `~/Logiciels/dolphin-scripts/`, and the “User guide” button of the editor’s “About” window (F1) opens it.

## 🚀 Installation

**Easiest: double-click `install.sh`** in Dolphin (if Dolphin asks what to do with the file, choose to run it). This double-click worked on every distribution tested. If launching fails (the file opens in a text editor, or nothing happens): right-click `install.sh` → Properties → Permissions → tick “Allow executing file as program”, then double-click again. As a last resort only, use the command line:

```bash
git clone https://github.com/<your-account>/Dolphin-Toolbox.git
cd Dolphin-Toolbox
chmod +x install.sh
./install.sh
```

A graphical window then guides you through: pick which features to install (checkbox list), admin password requested once for system packages.

Each feature only installs the packages it actually needs. The installer automatically copies itself to `~/Logiciels/dolphin-scripts` for permanent access (to uninstall or add features later).

## 📦 Why an installer and not a package?

On Linux, software is usually installed through the distribution's package manager. The Toolbox makes a different choice, for three reasons:
- **Pick and choose**: you tick the features you want (PDF, images, video, CD…), and you can add or remove some later. A package would install everything at once.
- **One version for several distributions** (Fedora, Debian/Ubuntu, Mageia): the installer adapts package names to each one, instead of maintaining one package per distribution and per version.
- **Optional components** that not all repositories provide (ffmpeg via RPM Fusion on Fedora, local AI assistant): they are installed only if you choose them.

If someone wants to package it for their distribution, the GPL-3.0 license allows it.

## 🔍 What the installer actually does

- **Dependencies go through your distribution's package manager** (`dnf` on Fedora, `urpmi` on Mageia, `apt` on Debian and Ubuntu), from its official repositories; the list is shown before installation, and the administrator password is requested by the system (polkit). On Fedora, the **RPM Fusion** repository is added only if you choose video, audio or CD ripping (for `ffmpeg`).
- **The Toolbox's files go into your home folder** (see the table below); only the virtual PDF printer touches the system: its settings (`/etc/cups/cups-pdf.conf`, with a backup), a small notification script (`/usr/local/bin/cups-pdf-notify.sh`) and, if your system uses AppArmor, a rule that allows it.
- **Updates are checked**: the SHA-256 checksum published with each version is mandatory, otherwise the update is refused.
- **Uninstalling removes everything that was added**, feature by feature, and a dated log keeps track of each installation and removal.
- **The code is readable**: `install.sh` and the `scripts/` folder are text files, which you can read before running them if you wish.

## 📍 Where things get installed

The final installation window shows directly where everything was installed, and a **log is saved automatically** in a visible folder, `~/Logiciels/dolphin-scripts/journaux/` (one dated file per installation and per uninstallation, with its exact path shown at the end). It contains the full list of installed files and the technical log, which would otherwise vanish from `/tmp` on reboot. By default:

| What | Where |
|---|---|
| Active scripts (what Dolphin runs on right-click) | `~/scripts/dolphin/` |
| Context-menu entries (one `.desktop` per entry) | `~/.local/share/kio/servicemenus/` |
| Permanent copy of the installer and all its scripts | `~/Logiciels/dolphin-scripts/` |
| PDF editor icon and desktop shortcut (optional) | `~/.local/share/icons/` and your Desktop folder |
| Virtual PDF printer output folder | `~/PDF/` |
| Virtual PDF printer system settings (admin password) | `/etc/cups/cups-pdf.conf` (with `.bak` backup), `/usr/local/bin/cups-pdf-notify.sh` |
| Scanner remembered by the PDF editor | `~/.config/dolphin-scripts/scan_device.txt` |
| **Kept logs** (installation and uninstallation) | `~/Logiciels/dolphin-scripts/journaux/` |
| Raw technical log (temporary, erased on reboot) | `/tmp/install-dolphin-cups.log` |

Replacing a script by hand in `~/scripts/dolphin/` takes effect immediately. The permanent copy is refreshed each time you run the installer from another folder; its `journaux/` subfolder is never touched, neither by an update nor by an uninstallation.

## 🗑️ Uninstallation

Just re-run the installer (`~/Logiciels/dolphin-scripts/install.sh`) and choose "Uninstall features" from the menu — pick individually, nothing is ever removed without explicit confirmation.

## 🖥️ Requirements

- **Fedora or a direct Fedora derivative** (e.g. Nobara), with KDE Plasma (tested on Plasma 6)
- Dolphin as the file manager
- An internet connection for package installation

⚠️ **Fedora** is the reference (tested) distribution. **Debian, Kubuntu 26.04 and derivatives** (via `apt`; Ubuntu 26.10 reported working by a user) and **Mageia 10** (via `urpmi`, package names verified; OCR unavailable) have **experimental** support since 0.10.0: the installer detects the distribution, adapts package names and shows a warning on Plasma 5. KDE (Dolphin and kdialog) is required; without it the installation is refused. Other distributions (openSUSE, Arch…) are not supported.

## 🐧 Manual Installation (other KDE distributions)

The automatic installer (`install.sh`) is Fedora-specific, but the project itself isn't really: the scripts and context-menu entries rely on standard KDE mechanisms shared across distributions. On another KDE Plasma distribution (Mageia, openSUSE, Arch, etc.), a manual install is entirely feasible.

**Fedora itself has been tested under real conditions throughout development, on two different machines running Fedora 44 KDE.** Only this *manual* installation procedure, for *other* KDE distributions, hasn't been personally tested — provided in good faith, please verify on your end.

### 1. Install the required tools

Look for these in your distribution's package manager (exact package names vary between distributions):

| Feature | Required tools/libraries |
|---|---|
| Advanced PDF Editor | `qpdf`, `ghostscript`, `poppler-utils` (provides `pdftoppm`/`pdfinfo`/`pdfimages`), PyQt6 for Python 3, `python3-pymupdf` (PyMuPDF), `sane-backends` (SANE), ImageMagick, LibreOffice |
| Dolphin Conversion (image/PDF) | ImageMagick, `ghostscript`, `poppler-utils` |
| Virtual PDF Printer | `cups`, `cups-pdf`, `system-config-printer` |
| OCR (PDF text recognition) | `ocrmypdf`, Tesseract OCR (+ French language pack) |
| PDF → ODT conversion | `poppler-utils` (text detection via `pdftotext`), LibreOffice; `ocrmypdf` optional (scanned PDFs) |
| Bulk Image Resizing | ImageMagick |
| Video/Audio Processing | `ffmpeg` |
| File Checksums | None - standard system tools (`md5sum`/`sha256sum`) |
| Folder Comparison | ImageMagick, PyQt6 for Python 3, PyQtWebEngine |
| Quick Format | `parted`, `dosfstools`, `exfatprogs`, `e2fsprogs`, `ntfs-3g`, PyQt6 for Python 3 |
| Clean Filenames | None - native bash script |
| Duplicate Detection | `fdupes`, `perl-Image-ExifTool` (exiftool), PyQt6 for Python 3 |
| Advanced Rename | `perl-Image-ExifTool`, PyQt6 for Python 3 |
| Contact Sheet | ImageMagick, `perl-Image-ExifTool`, PyQt6 for Python 3 |
| Open in KRename | `krename` |
| Folder Sync | PyQt6 for Python 3 |
| File permissions (administrator) | PyQt6 for Python 3, `polkit` (pkexec; package `pkexec` on Debian/Ubuntu) |
| Rip and burn an audio CD | PyQt6 for Python 3, `cdparanoia`, `ffmpeg`, `eject`, `cdrdao` |
| GnuPG encryption | PyQt6 for Python 3, `gnupg2` (`gnupg` on Debian), `pinentry-qt` (`pinentry-qt5` or `-qt6` on Mageia), `tar`, `kleopatra` (optional: skipped if the distribution does not provide it) |

### 2. Copy the scripts

```bash
mkdir -p ~/scripts/dolphin
cp scripts/*.py scripts/*.sh ~/scripts/dolphin/
chmod +x ~/scripts/dolphin/*
```

### 3. Create the menu entries

This mechanism is a standard KDE one (not Fedora-specific), identical across distributions. Each feature needs a `.desktop` file in `~/.local/share/kio/servicemenus/`. Example for the Advanced PDF Editor (`pdf-page-picker.desktop`):

```ini
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=application/pdf;
X-KDE-Priority=TopLevel
X-KDE-MinNumberOfUrls=1
X-KDE-MaxNumberOfUrls=1
Actions=pdfPagePicker

[Desktop Action pdfPagePicker]
Name=PDF: Advanced Editor...
Icon=application-pdf
Exec=/home/<your-username>/scripts/dolphin/pdf_page_picker.py %f
```

Adjust `MimeType=` to match the file type the feature targets, `Exec=` to the actual corresponding script, and the path to your own home directory.

### 4. Reload the KDE cache

```bash
kbuildsycoca6 --noincremental   # KDE Plasma 6
# or
kbuildsycoca5 --noincremental   # KDE Plasma 5
killall dolphin
```

## 🙌 Credits

Project designed, directed, and tested under real conditions by **Joffrey** — the idea, the features, the decisions, and all the testing (on his own Fedora machines) are his work. The code was written with the assistance of **Claude** (Anthropic).

## ✅ Official versions

The official versions of the Dolphin Toolbox are published only on this page. The software is free: you may modify and share it under the GPL 3 license. If you distribute a modified version, please state clearly that it is not official and credit the original project.

## 📄 License

Copyright © 2026 Joffrey Debail.

This program is free software: you can redistribute it and/or modify it under the terms of the **GNU General Public License, version 3** (GPL-3.0), as published by the Free Software Foundation. It is distributed in the hope that it will be useful, but **without any warranty**. See the [`LICENSE`](LICENSE) file.
