# -*- coding: utf-8 -*-
"""English text of the user guide (HTML). Same structure as contenu_guide.py (French); the <h1>/<h2> titles feed the table of contents.
Screenshots come from docs/captures_en/ (taken with the English interface and fictional documents)."""
import html as _h


def _raccourcis_du_code_en():
    """Shortcuts come from the editor's single list SHORTCUT_SECTIONS, translated with the editor's own catalogue."""
    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
    from contenu_guide import _raccourcis_du_code
    import i18n_en
    cat = getattr(i18n_en, "CATALOGUE", {})
    tr = lambda t: cat.get(t, t)
    return [(tr(titre), [(tr(touches), tr(quoi), q) for touches, quoi, q in lignes]) for titre, lignes in _raccourcis_du_code()]


def _tables_raccourcis():
    out = []
    for titre, lignes in _raccourcis_du_code_en():
        out.append(f"<h2>{_h.escape(titre)}</h2>\n<table class=\"liste\">\n<tr><th>Key</th><th>Action</th></tr>")
        for touches, quoi, _q in lignes:
            out.append(f"<tr><td>{_h.escape(touches)}</td><td>{_h.escape(quoi)}</td></tr>")
        out.append("</table>")
    return "\n".join(out)


def fig(nom, legende, largeur=100):
    return (f'<figure style="width:{largeur}%"><img src="captures_en/{nom}" alt="{legende}">'
            f'<figcaption>{legende}</figcaption></figure>')


def astuce(titre, texte):
    return f'<div class="note"><b>{titre}</b> {texte}</div>'


def attention(texte):
    return f'<div class="warn"><b>Good to know.</b> {texte}</div>'


def corps(version):
    P = []
    a = P.append

    # ───────────────────────── 1. Welcome
    a(f'''<section class="chap" id="en-bienvenue"><h1>Welcome</h1>
<p>The <b>Dolphin Toolbox</b> adds useful everyday functions to your <b>Dolphin</b> file manager (KDE Plasma), right in the
right-click menu: convert or merge PDFs, make a scan readable, resize photos, compare two folders, format a USB stick…
Its main tool is an <b>advanced PDF editor</b>, which takes up most of this guide.</p>

<h2>How to read this guide</h2>
<ul>
<li>You just want to <b>install</b> the toolbox: read the chapter “Installing and uninstalling”.</li>
<li>You want to know what the <b>right-click menu</b> can do: see “The right-click functions”.</li>
<li>You want to <b>edit a PDF</b>: read the chapters about the editor, in order the first time.
You can then come back to the page you need using the clickable table of contents.</li>
<li>Something went wrong? Go straight to “Troubleshooting”.</li>
</ul>
{astuce("Tip.", "This document is interactive: every line of the table of contents is a link, the bookmarks of your PDF reader let you navigate, and the “↑ Contents” link at the top of each chapter brings you back here.")}

<h2>What the toolbox contains</h2>
<table class="liste">
<tr><th>Family</th><th>Functions</th></tr>
<tr><td><b>PDF</b></td><td>PDF conversion and merging · virtual PDF printing · OCR (searchable text) · PDF to ODT · <b>advanced PDF editor</b> · Desktop shortcut · local AI assistant (optional)</td></tr>
<tr><td><b>Images</b></td><td>Bulk resizing · photo contact sheet</td></tr>
<tr><td><b>Video and audio</b></td><td>Conversion, audio extraction, compression · conversion, volume normalisation, merging · audio CD ripping and burning</td></tr>
<tr><td><b>Files and folders</b></td><td>Checksums (MD5, SHA) · file name cleaning · duplicate detection · advanced renaming · opening in KRename · folder synchronisation · file permissions · GnuPG encryption · folder comparison · quick formatting of a USB stick or SD card</td></tr>
</table>
<p>Each function is <b>independent</b>: you only install what you need, and the installer
only downloads the system packages it requires.</p>

<h2>Supported distributions</h2>
<p>Fedora (tested in real conditions), Debian 13, Kubuntu 26.04 and Mageia 10 (tested in a virtual machine). Ubuntu 26.10:
installation was reported as working by a user. KDE Plasma 6 is required (Dolphin and kdialog). The installer recognises the distribution and adapts
the package command (<code>dnf</code> on Fedora, <code>urpmi</code> on Mageia, <code>apt</code> on Debian and Ubuntu) and the package names: for example, for permissions, <code>polkit</code> on Fedora and Mageia, <code>pkexec</code> on Debian and Ubuntu; for encryption, <code>gnupg</code> on Debian and <code>pinentry-qt5</code> or <code>pinentry-qt6</code> on Mageia. Kleopatra is optional: if the distribution’s repository does not offer it, the installation goes on without it and password-only encryption remains possible.</p>
<p>On Mageia, two components are missing from the repositories: <code>ocrmypdf</code> and <code>PyMuPDF</code>. The PDF editor works without them; only the “OCR” entry of the right-click menu and the profile suggestions in non-editable forms are not offered. The <code>ffmpeg</code> from the main repositories is enough for audio, CD extraction and WebM video; for video conversions to MP4 (H.264) and H.265, enable the “Tainted” repository in the Mageia Control Center (“Manage software sources”), then update <code>ffmpeg</code>.</p>
<p>If a package does not exist in your computer's software sources (possible if some sources are disabled), the installation goes on with everything else: the final summary lists the missing packages and the command to check your sources (<code>dnf repo list --all</code> or <code>apt policy</code>). Once the sources are fixed, run the installer again: it adds what is missing.</p>
</section>''')

    # ───────────────────────── 2. Install
    a(f'''<section class="chap" id="en-installer"><h1>Installing and uninstalling</h1>
<h2>Starting the installation</h2>
<p>The simplest way: <b>double-click the <code>install.sh</code> file</b> in Dolphin, in the toolbox folder. If Dolphin asks what to do with the file, choose to <b>run</b> it. This double-click worked on all the tested distributions (Fedora, Debian 13 and Mageia 10): no command to type.</p>
<p>A graphical window takes over. It guides you in four steps: <b>Welcome</b>, <b>Choice of features</b>,
<b>Password</b> (asked only once, for system packages), then <b>Installation</b> and <b>Done</b>.</p>
<ul>
<li>Each feature is ticked <b>one by one</b>. A “Qt” badge means it needs the Python/Qt components
(a small download).</li>
<li>Nothing is ticked by default: you decide.</li>
<li>The final window shows <b>where everything was installed</b>.</li>
</ul>
<h3>If double-clicking does nothing</h3>
<p>This happens when the file has lost its execute permission (some extraction tools remove it): it then opens in a text editor, or nothing happens. No need for the terminal: <b>right-click <code>install.sh</code> → Properties → “Permissions” tab</b>, then tick <b>“Is executable”</b> (the box circled in red below). Confirm with “OK”, then double-click the file again.</p>
{fig("40-droit-executer.png", "Right-click install.sh, Properties, “Permissions” tab: the box to tick is circled in red.", 60)}
<p><b>Last resort only</b> (if even that is not enough), open a terminal in the toolbox folder and type:</p>
<pre>chmod +x install.sh
./install.sh</pre>
<p>This command line does the same thing as the ticked box, then starts the same installation: the result is identical.</p>

<h2>Where things are</h2>
<table class="liste">
<tr><th>Item</th><th>Location</th></tr>
<tr><td>Scripts run by the right-click menu</td><td><code>~/scripts/dolphin/</code></td></tr>
<tr><td>Right-click menu entries</td><td><code>~/.local/share/kio/servicemenus/</code></td></tr>
<tr><td>Permanent copy of the installer (to add or remove functions later)</td><td><code>~/Logiciels/dolphin-scripts/</code></td></tr>
<tr><td>This user guide</td><td><code>~/Logiciels/dolphin-scripts/Mode-d-emploi.pdf</code></td></tr>
<tr><td>Installation and uninstallation logs</td><td><code>~/Logiciels/dolphin-scripts/journaux/</code></td></tr>
<tr><td>Output folder of the virtual PDF printer</td><td><code>~/PDF/</code></td></tr>
<tr><td>Signatures and profiles of the editor</td><td><code>~/.config/dolphin-scripts/</code></td></tr>
</table>
{astuce("Good to know.", "After an installation, restart Dolphin if the new entries do not appear right away in the right-click menu.")}

<h2>The AI assistant (optional)</h2>
<p>A box lets you install the <b>local AI assistant</b>: the installer sets up Ollama and a language model
(a download of about 10 GB, after confirmation). Everything then runs <b>on your computer</b>:
no document leaves for the Internet. The editor uses it to spot the names and addresses to hide,
proofread the text read by OCR and translate a document. See the chapter “The AI assistant”.</p>

<h2>Adding or removing functions</h2>
<p>Simply run <code>~/Logiciels/dolphin-scripts/install.sh</code> again: the menu offers to install other functions
or to <b>uninstall</b> those you no longer need. Nothing is ever removed without confirmation. Uninstalling
also offers to remove the system packages the installer had added itself and that nothing uses any more;
no box is ticked by default.</p>
{attention("The <code>journaux/</code> sub-folder is never erased, neither by an update nor by an uninstallation: it is your trace in case of a problem.")}
<p class="retour"><a href="#sommaire-en">↑ Contents</a></p></section>''')

    # ───────────────────────── 3. Right-click
    a('''<section class="chap" id="en-clicdroit"><h1>The right-click functions</h1>
<p>In Dolphin, right-click one or more files: the toolbox entries appear depending on the type of file chosen. Each function opens a small window
that asks what it needs, then works and tells you when it is finished. Your original files are never overwritten.</p>

<h2>PDF and documents</h2>
<h3>Convert and merge</h3>
<ul>
<li><b>Convert to PDF / PNG / JPG / GIF / WEBP / ICO</b>: right-click an image or a document. The type is recognised from the file’s <b>content</b>, not only its extension: a web page (HTML) saved without an extension, like some KMyMoney exports, is converted to PDF. The final message says what was really created, and names the refused files.</li>
<li><b>Merge into PDF</b>: select at least two PDFs. If they are two one-page PDFs (the two sides of a passport, for example),
the <i>Front/back</i> option puts them on <b>a single A4 sheet</b>, one above the other or side by side, with the white margins trimmed.
Two optional boxes: <i>Normalise all pages to A4</i> and <i>Compress the final PDF</i>.</li>
<li><b>Combine several images into one PDF</b>: one image per page, in the order of selection. Phone photos are straightened
(EXIF orientation). The <i>Set all pages to A4</i> box centres each image on a white page without enlarging or distorting it.</li>
<li><b>Assemble in the advanced editor</b>: select at least two files (PDFs and/or images); everything arrives in the editor, where you choose the order,
rotate, crop, before creating the PDF.</li>
</ul>
<h3>Make a scan usable</h3>
<ul>
<li><b>OCR: searchable text</b>: a scanned PDF becomes searchable (text search, copy and paste), thanks to <code>ocrmypdf</code>.
On Mageia, this package does not exist: the “OCR” entry of the right-click menu on a PDF is therefore not offered, but the PDF editor still does OCR (with Tesseract) on a scanned page.</li>
<li><b>PDF to ODT</b>: creates an editable LibreOffice document. Each time, you choose between <i>keeping the layout</i> (tables, formatting)
or <i>extracting plain text</i>. If the PDF is a scan without text, the tool offers to run OCR first rather than produce an empty document.</li>
</ul>
<h3>Print to PDF</h3>
<p>A real system printer, named “Imprimer_en_PDF_(Boite_a_outils_Dolphin)”, is added. Unlike the “Print to file” option
of Qt/KDE, it is available in <b>all</b> applications, including those that do not use Qt. PDFs arrive in <code>~/PDF/</code>.</p>

<h2>Images</h2>
<ul>
<li><b>Bulk resize</b>: several preset sizes; never a blurry enlargement (an image is not enlarged beyond its original size).</li>
<li><b>Contact sheet</b>: a grid of thumbnails (image or PDF) from a folder or a selection, RAW files supported;
if there are too many photos, the sheet is split into several readable pages.</li>
</ul>

<h2>Video and audio</h2>
<ul>
<li><b>Video</b>: convert to MP4, WEBM or MKV (H.265), extract the audio, compress. The installer adds the RPM Fusion repository and <code>ffmpeg</code> if needed.</li>
<li><b>Audio</b>: convert to MP3, OGG, WAV or FLAC; normalise the volume; merge several files.</li>
<li><b>Extract and burn an audio CD</b>: copies a CD to FLAC, MP3, Opus… with titles, cover art and lyrics found automatically, then burns a CD again if you wish, with the cover to print (see “Ripping an audio CD: step by step” and “Burning an audio CD: step by step” further on). The installer adds <code>cdparanoia</code>, <code>ffmpeg</code>, <code>eject</code> and <code>cdrdao</code>. If no CD/DVD drive is detected, the option is greyed out with an explanation, and an “Install anyway” box lets you install it regardless (an external drive plugged in later, for example).</li>
</ul>

<h2>Files and folders</h2>
<ul>
<li><b>Checksums</b>: generates or checks an MD5/SHA checksum, handy to verify a download. Paste the checksum published by the site: the tool tells you whether it matches.</li>
<li><b>Clean file names</b>: removes accents, replaces spaces with hyphens, removes problematic characters.</li>
<li><b>Duplicate detection</b>: scans a folder, automatically suggests the file to keep, shows thumbnails (RAW included) and sends to the trash whatever you delete.</li>
<li><b>Advanced rename</b>: stack several operations (delete, insert, replace, upper/lower case, shooting date, numbering) with a live preview,
protection against name conflicts and ready-made templates.</li>
<li><b>Open in KRename</b>: starts KRename with the selected files (if installed).</li>
<li><b>Folder synchronisation</b>: <i>Mirror</i> or <i>Two-way</i> mode, exclusion filter by extension, visual preview before anything is confirmed; deletions always go to the trash.</li>
<li><b>Permissions (administrator)</b>: right-click a file or a folder. The window shows the owner, the group and the current permissions; you tick the permissions you want (or a preset: “Private (only me)”, “Readable by everyone”, “Editable by my group”, “Make executable”), or “Become the owner”. If you could no longer edit the item after the change (this is what the padlock in Dolphin indicates), a question offers to become its owner, to keep the current one or to cancel; items in system folders ask for stronger confirmation. The administrator password is only asked when you confirm, after a summary of the change. Only the clicked item is modified; the “Also apply to all contents” box extends the change to the whole folder (files then lose their execute permission, the window reminds you). System folders, the root and whole home folders are refused.</li>
<li><b>Rip an audio CD</b>: dedicated window, started when an audio CD is inserted (action offered by Plasma) or from the applications menu. Copies to FLAC (default, lossless), WAV, ALAC, Opus, MP3 or Ogg Vorbis, with titles and cover art found automatically.</li>
<li><b>GnuPG encryption</b>: “Encrypt with GnuPG...” on a file or a folder (a folder becomes a “.tar.gpg” archive). Choose one of your keys, read from GnuPG (those of Kleopatra or KGpg), or a password only; “Test this key” checks the key’s password; “Manage my keys (Kleopatra)” opens Kleopatra to create one, and the list updates when you come back. The very first time you encrypt, a window explains how it works and the precautions to take; a box lets you stop showing it. The installation adds Kleopatra if it is missing. A key of which you only have the public part is flagged: you would not be able to read the file back. “Decrypt with GnuPG...” on a “.gpg” file restores it next to it, without overwriting anything. The original stays in place, unless you tick the box to move it to the trash (after the encrypted file has been checked). Without the private key or the password, encrypted data is permanently unreadable.</li>
<li><b>Folder comparison</b>: compares two folders (even on different disks) and produces a visual report of the differences, with thumbnails and PDF export.</li>
<li><b>Quick format</b>: formats a USB stick, an external disk or an SD card, even if unrecognised or corrupted (FAT32, exFAT, ext4, NTFS). With ext4, the stick is directly usable by your account.</li>
</ul>
''')
    import guide_en_p2, guide_en_p3, guide_en_p4, guide_en_p5
    guide_en_p2.partie(a, fig, astuce, attention, version)
    guide_en_p3.partie(a, fig, astuce, attention, version)
    guide_en_p4.partie(a, fig, astuce, attention, version)
    guide_en_p5.partie(a, fig, astuce, attention, version, _tables_raccourcis())
    return "\n".join(P)
