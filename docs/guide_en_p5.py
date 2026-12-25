# -*- coding: utf-8 -*-
"""English guide, part 5: shortcuts, language and updates, troubleshooting, about."""


def partie(a, fig, astuce, attention, version, tables_raccourcis):
    a(f'''<section class="chap" id="en-raccourcis"><h1>Shortcuts and cheat sheet</h1>
<p>This list is the one in the editor’s <b>Shortcuts</b> window: <b>F1</b> key (“About”), then the “Shortcuts” button.
This window also lets you <b>print it on an A4 page</b> or <b>save it as a PDF</b>.</p>
{fig("22-raccourcis.png", "The “Shortcuts” window: the full list, with “Print” and “Save as PDF”.", 70)}
{tables_raccourcis}

<h2>Quick recipes</h2>
<table class="liste">
<tr><th>I want to…</th><th>The way</th></tr>
<tr><td>Send a clean scan</td><td>Viewer → Straighten (Detect) → Clean and trim → Save</td></tr>
<tr><td>Make a scan searchable</td><td>Right-click → OCR: searchable text</td></tr>
<tr><td>Hide my IBAN before sending</td><td>Viewer → Hiding → check the list → Hide</td></tr>
<tr><td>Sign a contract</td><td>Viewer → Text tab → Signature → click where you want it</td></tr>
<tr><td>Number a file</td><td>Finishing → Number the pages</td></tr>
<tr><td>Shrink a PDF that is too heavy</td><td>Tick “Compress”, choose the level, Create the PDF</td></tr>
<tr><td>Put the front and back of an ID on one sheet</td><td>Tick the two pages → Front/back</td></tr>
<tr><td>Send a PDF by e-mail</td><td>Tick the pages → Email (beyond 5 MB, it offers to compress first)</td></tr>
<tr><td>Translate a foreign letter</td><td>Viewer → Translate (AI)</td></tr>
<tr><td>Fill in a tax form</td><td>Form → profile → Save as…</td></tr>
</table>
<p class="retour"><a href="#sommaire-en">↑ Contents</a></p></section>''')

    a(f'''<section class="chap" id="en-langue-maj"><h1>Language, updates and support</h1>
<h2>Choosing the language</h2>
<p>At the start of the installation, a small window offers <b>Français</b> or <b>English</b>. This choice is remembered: all the tool windows are then displayed in that language.</p>
{fig("50-choix-langue.png", "The language choice, offered once at the start of the installation.", 55)}
<p>You can change it at any time: in the status bar of the PDF editor, the <b>Language:</b> list lets you switch from one language to the other. The change applies <b>the next time</b> the tool is opened; windows already open do not change.</p>
<h2>Checking for updates</h2>
<p>In the “About” window (F1 key), the <b>Check for updates</b> button checks whether a more recent version exists. A discreet check also takes place at most once a day; you can turn it off. Nothing is ever installed without your agreement: the editor informs you (with what is new in the version), and you decide.</p>
<p>When a new version is published, a <b>banner</b> appears at the very top of the editor, with two buttons: <b>Update</b> and <b>Later</b>. If you choose “Later”, the banner closes; it comes back about a week later if the update has not been done (or straight away if an even newer version is published). In the meantime, you can always start it yourself from “About” (F1), <b>Check for updates</b> button, or with the small “Update … available” button placed next to “About”.</p>
{fig("53-bandeau-mise-a-jour.png", "The banner announcing a new version (example). “Later” closes it without installing anything.", 85)}
<p>If you accept, a progress bar first follows the download (Cancel button to stop it). Then a small “Update in progress” window replaces the functions <b>already installed</b> with their new version, without asking you anything else: no choices to make again, and the administrator password is only requested if the new version needs a missing component. Your settings and signatures are kept. The downloaded file is checked against its checksum (SHA-256) when one is published, and refused if it does not match. At the end, a <b>Restart the editor</b> button reopens it straight away; <b>Later</b> simply closes the window. To add a function you did not have, run the full installer as usual.</p>
<p>When an update changes something visible (a button renamed or moved, for example), a small <b>“What's new”</b> window presents it at the next launch, with a picture. It is shown only once.</p>
<h2>Reporting a problem</h2>
<p>The <b>Report a problem</b> button (“About” window) opens a form. <b>Nothing is sent automatically</b>: you describe the problem, you see the exact list of attached information (version, system, installed components, error logs), with the names of your folders and files hidden. The report is always complete, because without this information the problem cannot be fixed. The contents of your documents are never sent. You can add images, save the report in a compressed file, then send it yourself by e-mail, or attach it to a report on the project page.</p>
{fig("51-signaler-probleme.png", "The “Report a problem” window: everything that will be attached is visible before sending.", 85)}
<p class="retour"><a href="#sommaire-en">↑ Contents</a></p></section>''')

    a(f'''<section class="chap" id="en-depannage"><h1>Troubleshooting</h1>
<table class="liste">
<tr><th>Problem</th><th>Lead</th></tr>
<tr><td>The entries do not appear in the right-click menu</td><td>Restart Dolphin (or close it and reopen it). Check that the function is ticked in the installer.</td></tr>
<tr><td>“The program does not start” / message about PyQt6</td><td>Run <code>install.sh</code> again: it installs the missing components (package <code>python3-pyqt6</code>).</td></tr>
<tr><td>The scanner is not found</td><td>Check that it is on and ready; with USB, try another cable or port; on a network, it must be on the same network as the computer. If needed, install the SANE package by running the installer again, then click “Try again”.</td></tr>
<tr><td>“Fix the text” refuses a scan</td><td>OCR is needed: package <code>tesseract</code> and its language data. Run the installer again.</td></tr>
<tr><td>The original font is not recognised</td><td>Choose it in the “Font” list, or use “Where to find it?” then “Add a font file…”.</td></tr>
<tr><td>A PDF opens with an unexpected number of pages</td><td>The editor tries five repairs; if none succeeds, it refuses to open the file rather than risk a wrong result.</td></tr>
<tr><td>The AI buttons do not respond</td><td>Check that the AI assistant was installed, and that the <code>ollama</code> service is running (<code>systemctl status ollama</code>). Run the installer again if needed.</td></tr>
<tr><td>Calibration: “the sheet cannot be used”</td><td>Check that the four black corners are on the glass, that the sheet is flat, the lid closed, the glass clean, and that the scan is in colour at 300 dpi without automatic enhancement. Then “Scan again”.</td></tr>
<tr><td>Translation is slow</td><td>Use the “Fast” quality. The first request is longer (model loading).</td></tr>
<tr><td>I forgot the password of a PDF I protected</td><td>It cannot be recovered: it is saved nowhere. Go back to the original file.</td></tr>
</table>
<h2 id="en-imprimante-reseau">Network printer: nothing comes out any more?</h2>
<p>On a home network, the router may give the printer a <b>new address</b> after an outage: the print queue keeps the old one, and the page no longer comes out, without a clear message. The print panel detects it:</p>
<ul>
<li>The editor finds the printer by its model and offers “<b>Update</b>” with an explanation. Nothing is changed without your agreement.</li>
<li>The change requires administrator rights: the system shows its own password window (<b>the editor never sees the password</b>), only when a change is necessary.</li>
<li>The old address is kept, and “<b>Cancel the change</b>” puts it back.</li>
<li>A configuration file (<code>.ppd</code>) whose group is not <code>lp</code> also prevents printing: the editor spots it and offers to repair it.</li>
</ul>
{astuce("So it does not happen again.", "In your router’s interface, <b>reserve the address</b> of the printer (DHCP reservation, from its MAC address): it will always keep the same one.")}

<h2 id="en-vitre-chargeur">Scanner: glass or feeder?</h2>
<ul>
<li><b>Glass</b>: one sheet at a time, <b>face down</b>, set against the corner mark. For fragile originals, book pages, photos, cards.</li>
<li><b>Feeder</b> (top tray): a stack of sheets, <b>face up</b>, well aligned; choose the “Feeder” source. Each sheet becomes a page. A scanner without automatic double-sided scanning scans only one side: turn the stack over for the backs.</li>
<li><b>To avoid in the feeder</b>: staples, paper clips, crumpled, torn or glued sheets, very thin or very thick paper, photos, sticky notes, documents still damp with glue or ink.</li>
<li>If scanning fails with the feeder, check that it really contains sheets, then try again with “Test”.</li>
<li>A scanner that the editor does not show in full (no double-sided option, no format choice) does not offer them because <b>its driver does not announce them</b>.</li>
</ul>

<h2>Where to look for the cause of a failure?</h2>
<p>Each installation and uninstallation writes a dated log in <code>~/Logiciels/dolphin-scripts/journaux/</code>. In case of a problem, this is the first place to look, and the file to attach if you ask for help.</p>
<p class="retour"><a href="#sommaire-en">↑ Contents</a></p></section>''')

    a(f'''<section class="chap" id="en-annexes"><h1>About</h1>
{fig("16-a-propos.png", "The “About” window (F1 key): version, functions, shortcuts, “User guide” button.", 60)}
<p>Dolphin Toolbox — version {version}. Created by Joffrey, with the help of Claude (Anthropic).</p>
<p>Components used: PyQt6, qpdf, Ghostscript, PyMuPDF, poppler, ImageMagick, SANE, Tesseract; for the AI assistant, Ollama.</p>
<p>This project is a personal project, shared freely: use it, modify it, adapt it as you wish.
The screenshots in this guide show fictional documents.</p>
<p>This user guide also exists <b>in French</b>, in the same file: click “Français” on the cover page (or “Version française” at the top of the contents).</p>
<p>This guide is regenerated with each version from the script <code>docs/generer_guide.py</code>.</p>
<h2>Supporting the project</h2>
<p>The <b>♥</b> button, at the bottom of the editor, opens the “Support the project” window. It is <b>entirely optional</b>: every feature stays available to everyone. The <b>Donate</b> button opens a PayPal page in your browser; you can also point your phone at the QR code. This window appears by itself only once.</p>
{fig("52-soutenir-projet.png", "The “Support the project” window.", 80)}
{fig("55-page-de-don.png", "The PayPal page that opens (shown here in French): you choose the amount.", 60)}
<p class="retour"><a href="#sommaire-en">↑ Contents</a></p></section>''')
