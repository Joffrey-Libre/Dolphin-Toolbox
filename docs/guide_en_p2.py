# -*- coding: utf-8 -*-
"""English guide, part 2: end of the right-click chapter, then the editor basics."""


def partie(a, fig, astuce, attention, version):
    a(f'''<h3>Permissions: step by step</h3>
<p>Right-click a file or a folder, then “Permissions (administrator)...”. The window shows the owner, the group and the current permissions, and <b>only changes that item</b>. Nothing is applied until you click “Apply…”: the administrator authorization is only asked at that moment, after a summary of the change, through your system’s authentication window (the software does not see your password; without that window, it asks for it itself).</p>
{fig("41-droits-fenetre.png", "The permissions window of a file (fictional accounts and file): owner, group, read, write and execute permissions, preset buttons.", 62)}
<ul>
<li><b>The boxes</b>: three rows (the owner, the group, others), three columns (read, write, execute; for a folder, “Enter”). Hover a button to see an explanation.</li>
<li><b>The presets</b>: “Private (only me)”, “Readable by everyone”, “Editable by my group” and “Make executable” tick the right boxes in one click; you can then adjust them.</li>
<li><b>Become the owner</b>: chooses your account as the owner. Useful for a file created by the administrator that you can no longer edit (Dolphin then shows a padlock on it).</li>
</ul>
{fig("42-droits-avertissement.png", "If the result would prevent you from opening or editing the file, a question is shown before applying.", 50)}
<p>This question appears when the chosen owner is not you and neither your group nor “others” have the necessary permissions. Three answers: <b>become the owner</b> (the window carries on), <b>keep the other owner</b> (you keep your choice) or <b>cancel</b>.</p>
{attention("For an item located in a system folder (for example under <code>/etc</code> or <code>/usr</code>), a stronger warning is shown, with “Cancel” as the default choice: a wrong setting can prevent the computer from starting. After each change, a window tells you whether the permissions were applied, with the permissions before and now.")}

<h3>Ripping an audio CD: step by step</h3>
<p><b>Back up your old CDs, simply.</b> This tool will probably be needed only rarely: it is in the toolbox for those who still own audio CDs and want to keep them on the computer, without fuss. One click is enough to copy a disc, with its titles and cover art; and if you wish, you can burn it again afterwards on a blank CD.</p>
<p><b>If the option is greyed out during installation.</b> The installer looks for a CD/DVD drive on the computer. If it finds none, the option is greyed out, because it would be useless, and it says why.</p>
{fig("48-installeur-sans-lecteur.png", "No drive detected: the option is greyed out, with the reason and a box to install it anyway.", 62)}
<p>It can still be useful to force it, by ticking “Install anyway”: for example if you plug in an external (USB) drive later, if a drive is not recognised yet, or if you are preparing the installation for another use. Without a drive, the tool installs but will find no disc to read until a drive is plugged in.</p>
<p>Insert an audio CD: Plasma offers “Rip with Dolphin Toolbox”. If the CD is already in the drive, open “Rip an audio CD” from the applications menu. The window reads the CD, then finds the artist, album, year, titles and cover art by itself.</p>
{fig("45-extraction-cd.png", "The ripping window (fictional album): titles and cover art found, settings in a few clicks.", 62)}
<ul>
<li><b>Format and quality</b>: FLAC keeps exactly the sound of the CD (recommended for archiving); WAV and ALAC are also lossless. MP3, Opus and Ogg are lighter: then choose the quality (maximum, high or compact). A format greyed out with “encoder missing” needs the full version of ffmpeg; FLAC is always possible.</li>
<li><b>Destination folder</b>: “Change…” chooses where to store the music; the preview shows the exact path of a file. The “Ask me for the folder every time” box opens a folder choice when ripping.</li>
<li><b>Titles</b>: double-click a title to correct it; “Fix titles” changes the artist, the album or the year. If the CD is unknown or there is no Internet, the tracks are called “Track 01…” and you type the titles. If the search service did not answer, the window says so: one click on “New CD” repeats the search (an answer found is kept for that CD). Several possible albums: a menu lets you pick the right one. If no cover art is found, “Choose a cover…” lets you indicate a JPG or PNG image.</li>
<li><b>Options</b>: lyrics (searched on the open LRCLIB database, embedded in the files, with a synchronised “.lrc” file when it exists; not every title has them), cover art (embedded in the files and saved as “cover.jpg”), eject the CD at the end, reinforced verification (slower, better at spotting scratches). Untick tracks to rip only some of them.</li>
<li><b>Chaining several CDs</b>: “New CD” ejects the finished disc, resets the screen (the chosen format and folder are kept), then reads the next CD by itself as soon as it is inserted. No need to restart the window.</li>
<li><b>Make a copy</b>: this box (greyed out if there is no burner, with the reason in a tooltip) ejects the original CD at the end of the ripping, creates the cover as a PDF in the album folder, then a window asks you to insert a blank CD to burn it. For a faithful copy, keep a lossless format (FLAC or WAV).</li>
<li>Nothing is ever overwritten: an existing file gets a number. An unreadable track is flagged, the others are ripped. At the end, a summary offers to open the folder.</li>
<li><b>Scratched or dirty disc</b>: if reading a track makes no progress at all, it is abandoned after a while and the ripping goes on with the next ones (a slow track that does progress is never cut). If it had already been read almost to the end, what was read is kept and the track is flagged “incomplete”: only the last seconds are missing. The “Cancel” button always keeps the tracks already finished and shows their folder. A gentle cleaning of the disc often helps.</li>
</ul>
{astuce("Why FLAC?", "MP3 removes part of the sound to reduce the size, permanently. FLAC is lossless compression: the file is smaller than the CD but gives back exactly the same sound, and you can always convert it later to MP3 or Opus.")}
{attention("Only the disc’s table of contents (number of tracks and durations) is sent to the MusicBrainz and Cover Art Archive databases to find the album. Nothing personal is transmitted.")}

<h3>Burning an audio CD: step by step</h3>
<p>Two ways to burn. Right after a ripping: tick “Make a copy (burn a CD at the end)”. Or from music already on the computer: open “Burn an audio CD” from the applications menu, then add files or an album folder (FLAC, MP3, WAV, Ogg, Opus, M4A…).</p>
{fig("46-graver-cd.png", "The burning window (fictional album): tracks in CD order, remaining time, cover art.", 62)}
<ul>
<li><b>Tracks</b>: “Move up” and “Move down” change the order, “Remove” takes a track off the list (the file is not erased), a double-click corrects a title or an artist. The total duration is compared with the 80 minutes of a CD: in red, it shows what is too much and burning is blocked.</li>
<li><b>Look up album info</b>: searches the Internet for the exact album name, the titles and the cover art, so that the name shows up later on the CD player (CD-Text). If several albums match, you choose the right one. Only the artist, the album and the number of tracks are sent.</li>
<li><b>Burning</b>: the tracks are converted to the audio CD format (WAV 44.1 kHz, 16 bits), then burned with the titles. A window asks you to insert a blank CD (CD-R); a disc that already contains data is never burned. At the end, the disc’s track table is read back and compared with what was supposed to be burned. The “Slow” option is sometimes read better by old car radios.</li>
<li><b>PDF cover</b>: an A4 page to print and cut out, with the front (12 × 12 cm) and the back of the jewel case (list of tracks and durations, spine included). The back’s background is the enlarged, blurred cover, darkened with white text; if the cover is light, it is lightened and the text turns black to stay readable. “PDF cover only…” creates it without burning.</li>
</ul>
{fig("47-pochette-pdf.png", "The cover to print (fictional album): front at the top, back of the case at the bottom.", 48)}
{attention("CD-Text is only displayed by players that support it (many car radios and hi-fi systems, but not all). A burned CD remains readable everywhere, even if no title is shown. Burning could not be tried with a real burner before this version was published: try first with a cheap CD-R.")}

<h3>GnuPG encryption: step by step</h3>
<p>Right-click a file or a folder, then “Encrypt with GnuPG...”. The very first time you encrypt, a window explains how it works and the precautions to take; a box lets you stop showing it.</p>
{fig("43-chiffrer-explication.png", "The explanation shown on first encryption: without the key or the password, the data is permanently unreadable.", 62)}
{fig("44-chiffrer-fenetre.png", "The encryption window (fictional demo key): one of your keys, or a password only.", 62)}
<ul>
<li><b>With one of my keys</b>: the list shows the GnuPG keys (those created in Kleopatra). A key of which you only have the public part is flagged: you would not be able to read the file back. “Test this key…” checks that its password is the right one.</li>
<li><b>With a password only</b>: no key to create, the password is used to encrypt and to decrypt.</li>
<li><b>Manage my keys (Kleopatra)…</b>: opens Kleopatra to create a key; the list updates when you come back. The installation adds Kleopatra if it is missing.</li>
<li>The <b>original stays in place</b>. A box lets you move it to the trash, but only after the encrypted file has been checked. A folder becomes a “.tar.gpg” archive.</li>
<li>To <b>decrypt</b>: right-click the “.gpg” file, “Decrypt with GnuPG...”. The result appears next to it, never overwriting an existing file; if decrypting a folder fails along the way, nothing is left half restored.</li>
</ul>
{attention("Without the private key (or the chosen password), encrypted data is <b>permanently unreadable</b>. Save the password in your password manager <b>before</b> creating the key, and try on a copy first.")}

{attention("Formatting erases <b>everything</b> on the device. The tool asks for explicit confirmation before starting: read the displayed device name carefully.")}
<p class="retour"><a href="#sommaire-en">↑ Contents</a></p></section>''')

    # ───────────────────────── 4. Editor: getting started
    a(f'''<section class="chap" id="en-editeur"><h1>The PDF editor: getting started</h1>
<p>The advanced PDF editor is a small, complete piece of software, integrated into the right-click menu. It is used to <b>compose a document</b> from pages of various origins,
to <b>touch up</b> each page, then to <b>save</b> the final PDF. Your original file is never overwritten unless you ask for it.</p>

<h2 id="en-demarrer">Starting it</h2>
<ul>
<li><b>From Dolphin</b>: right-click a PDF, then “PDF: Advanced editor…”. The file opens under its real name, and the editor offers
to save over it or under another name.</li>
<li><b>With several files</b>: select two or more files (PDFs and/or images), then “PDF: Assemble in the advanced editor…”. They arrive in order, ready to be reordered.</li>
<li><b>From the Desktop</b> (optional shortcut): the editor first asks what you want to do.</li>
</ul>
{fig("18-demarrage.png", "The choice offered at start-up by the Desktop shortcut.", 55)}
<p>“<b>Open an existing file…</b>” opens the file browser; a single PDF opens as with the right-click menu, several files or images are assembled.
“<b>New document</b>” starts with an empty grid: then add pages with “Add pages” or “Scan”. If you close the file browser without choosing anything,
the question comes back.</p>
{astuce("Name of a new document.", "As long as the name remains “new-document”, the first file added gives it its name, and the PDF will be offered as “custom-name.pdf”. A name you have typed is always kept.")}

<h2 id="en-fenetre">The main window</h2>
{fig("01-fenetre-principale.png", "The main window: page grid on the left, “Final order” on the right.")}
<p>It is made of three areas:</p>
<ol>
<li><b>The toolbar</b> at the top: <i>Close document, Add pages, Scan</i>, the page tools (<i>Viewer, Clean and trim, Background and transparency, Restore, Front/back</i>), the selection (<i>Select all, Deselect all, Delete</i>),
the options (<i>Normalise to A4, Compress</i>, automatic scan orientation), <i>Finishing, Security, Form</i>, and finally <i>Print, Email, As ODT, Save</i> and the main button <b>Create the PDF</b>.</li>
<li><b>The page grid</b> (in the middle): all the pages as numbered thumbnails. The “Page size” slider (or Ctrl + wheel) sets their size.</li>
<li><b>“Final order”</b> (on the right, or on the left if you prefer: button at the top of the panel): the order in which the <i>ticked</i> pages will be assembled, as thumbnails or as a list. The ▲ ▼ arrows move the chosen page up or down, “Remove” takes it out of the final order.</li>
</ol>
<p>The status bar, at the bottom, summarises the number of pages, the number of ticked pages and the format.</p>

<h2 id="en-grille">Composing the document</h2>
<table class="liste">
<tr><th>To…</th><th>Do…</th></tr>
<tr><td>Keep or leave out a page</td><td>Tick or untick its box, or <b>Ctrl + click</b> anywhere on the page (a plain click selects it, without changing the box). Only the ticked pages will appear in the final PDF.</td></tr>
<tr><td>Tick a series</td><td>Click a page, then <b>Shift + click</b> another: everything in between is ticked. You can also draw a frame with the mouse on the grid background.</td></tr>
<tr><td>Change the order</td><td>Drag and drop a page to its new place; or right-click a page: “start”, “end” or “position…”. The same menu offers “Open in the viewer” and “Duplicate the page”.</td></tr>
<tr><td>Keep a page both before AND after touching it up</td><td>Right-click the page, then <b>“Duplicate the page”</b>: a copy (with its current changes) is placed right after it, ticked like it. Then touch up one of the two: the final PDF will contain both versions.</td></tr>
<tr><td>Delete pages</td><td><b>Delete</b> key (ticked pages).</td></tr>
<tr><td>Add pages</td><td>“Add pages”: another PDF, images, or a document (docx, odt, txt, converted automatically by LibreOffice). You can also <b>drag files from Dolphin</b> and drop them on the window, or <b>copy</b> them in Dolphin (right-click, “Copy”) then press <b>Ctrl + V</b> in the editor (a right-click on the grid background also offers “Add files…” and “Paste the copied files”); a <b>copied image</b> (a screenshot made with Spectacle, for example) is pasted the same way and becomes a page. While a large document is being imported, a window shows the current page and the editor remains usable. Pages are added as with “Add pages” (a folder or an unsupported file type is ignored, with a message).</td></tr>
<tr><td>Scan</td><td>“Scan”: direct scanning with a SANE scanner; the editor remembers the chosen scanner.</td></tr>
<tr><td>Merge a front/back</td><td>Tick two pages then “Front/back”: they are placed on <b>a single sheet</b>. One box trims the white around the documents; another centres them on an A4 sheet at their real size, without enlarging them.</td></tr>
<tr><td>Go back on a page</td><td>“Restore” or, in the viewer, “Original”: the page goes back to its starting state.</td></tr>
</table>
<p><b>Moved</b> pages and <b>modified</b> pages carry distinct visual marks, so you can see at a glance what you have touched.</p>

<h2 id="en-longs">Very long documents</h2>
<p>The editor also opens documents with several thousand pages. When opening, it prepares an image of each page; the bar moves forward page by page (“Page 1250 of 10000”). It adapts to the computer by itself, with nothing to set:</p>
<ul>
<li><b>Processor</b>: from 60 pages, the work is shared between several cores (half of those in the computer, 8 at most, so that everything else stays responsive).</li>
<li><b>Memory</b>: if little free memory is left, it uses fewer at a time. Beyond 200 pages, thumbnails are only loaded when they appear on screen.</li>
<li><b>Temporary space</b>: the images are kept in the temporary folder (about 2 GB for 10,000 pages) and deleted when the editor closes.</li>
</ul>
<p><b>Measured example</b>: a test PDF with 10,000 pages (79 MB, 1,100 bookmarks, 2,000 notes and highlights) opens in 72 seconds on the author's computer (Fedora 44, 8-core Ryzen 7 5700G processor, 23 GB of memory). The time depends on the computer and on what the pages contain. With a document this size, a slight delay is normal when scrolling and when saving.</p>
<h2 id="en-numeriser">Scanning from the scanner</h2>
{fig("24-scanner-personnalise.png", "“Custom…” scanning: a single name per scanner, glass or feeder source.", 60)}
<p>The one-click presets in the list (colour, text, photo…) use the last scanner used. The <b>Custom…</b> choice opens a window with (it is only asked once: the settings are kept, and the Scan button then scans straight away, until you change the choice; a tooltip reminds you of them):</p>
<ul>
<li><b>Scanner</b>: a single name per device (“HP Smart Tank 7300 series — network”) instead of several technical entries. If a name does not open, the editor automatically tries the other names of the same scanner. <b>Refresh</b> restarts the search.</li>
<li><b>Add a network scanner…</b>: for a scanner that was not found, type its address (for example 192.168.1.49); the editor tests it and remembers it.</li>
<li><b>Source</b>: <b>glass</b> (a sheet laid flat) or <b>feeder</b> (a stack of sheets; all are scanned one after the other, each becomes a page).</li>
<li><b>Test</b>: a quick low-resolution trial, to check that the scanner answers; nothing is added.</li>
<li><b>Save this setting…</b>: keeps the scanner and settings under a name; it appears in the list, with a star, and starts in one click.</li>
<li><b>Semi-automatic double-sided (2 passes)</b>: box offered with a feeder that only scans one side. The feeder first scans the fronts; you then turn <b>the whole stack over in one go</b> (without changing the order) and put it back; the backs are scanned, put in order and <b>interleaved</b> (front 1, back 1, front 2…). If only one back is missing, a warning tells you (normal if the last sheet has no back; otherwise check the pages in the grid) and the interleaving goes ahead. If the gap is larger, both numbers are shown and you choose to interleave anyway or to stop. Completely blank backs are flagged (“Keep all” by default); a back with only a page number is not considered blank.</li>
<li><b>Feeder seen as empty</b>: if the scanner answers “feeder empty” (stack badly pushed in, or placed while it was finishing the previous pass), the software asks you to settle the stack and then click “Try again”, without trying other connections. Each call to the scanner is noted in <code>~/.config/dolphin-scripts/scan.log</code> (duration, return code, messages), useful in case of a problem.</li>
<li><b>Before a feeder scan</b>: empty glass, lid closed, stack pushed against the back, no staple or paper clip. A sheet forgotten on the glass can make extra pages go through (blank or streaked); the scan window reminds you in one line.</li>
<li><b>End of the scan</b>: if the transparency check is ticked, a small waiting window stays displayed while the pages are being finished (edges, direction, straightening) and then while the check window is prepared.</li>
<li><b>Check the transparency after the scan</b>: a box you can untick, for a thin sheet whose back shows through. Once the scan is finished (and the two passes interleaved), a window shows the <b>original on the left and the result on the right</b>; you browse the pages with <b>Previous / Next</b>, set the slider, then <b>Apply to all pages</b> or <b>Leave as is</b>. Advice: do a first trial on <b>a single sheet</b>. The same window opens at any time with the <b>Background and transparency</b> button of the toolbar, on the ticked scans of a PDF that is already open. Its <b>Background colour</b> list offers <b>Keep</b> (nothing changes), <b>Make uniform</b> (the paper of all pages takes the colour of the page chosen in the “page colour” list, useful when a few sheets have another tint) and <b>White</b> (white background without touching the text). Make uniform and White also flatten the mottling and stains of the paper.</li>
</ul>
{fig("33-verifier-transparence.png", "Checking the transparency after the scan (fictional page): original, result, navigation between pages and slider.", 60)}
{fig("38-chargeur-vide.png", "The scanner sees the feeder as empty: settle the stack then “Try again” (the software does not try another connection).", 75)}
{fig("39-scan-attente-finition.png", "End of the scan: a small window stays displayed while the pages are being finished, before the transparency check.", 40)}
{fig("27-recto-verso-retourner.png", "Between the two passes: turn the stack over in one go, then “Scan the backs”.", 45)}
{fig("28-scan-progression.png", "The progress window reminds you of the source and the current pass (here pass 2 of 2: the backs).", 40)}
{fig("29-recto-verso-resultat.png", "Result (fictional pages): front 1, back 1, front 2, back 2… in the grid.", 70)}
<p>The options come from the scanner itself: <b>automatic double-sided scanning and the paper size are only shown if the scanner announces them</b>. A scanner without these options therefore does not show them, and nothing is offered that it cannot do. See also “Scanner: glass or feeder?” in the troubleshooting chapter.</p>

<h2 id="en-options">Toolbar options</h2>
<ul>
<li><b>Normalise to A4</b>: all the pages of the final PDF are set to exact A4 (portrait or landscape kept). Useful when an imported page has a physical size very different from the others.</li>
<li><b>Compress</b> (with a level to choose): reduces the weight of the final file, mostly useful for scans or high-resolution pages.</li>
<li><b>Automatic orientation of scans</b>: a page scanned or imported as an image that is upside down or lying on its side is straightened by itself. Untick the box to turn it off.</li>
<li><b>Automatic straightening of scans</b>: measures the tilt of the text on each scanned page and straightens it (a few degrees at most; a straight page or one without enough text is not touched). The box ticks itself on the first scan with the <b>feeder</b>; on the glass it stays unticked until you tick it. “Restore” undoes it. To understand why a page was not straightened (or was straightened crookedly), the editor keeps a <b>log</b>: <code>~/.config/dolphin-scripts/redressement.log</code> (measured angle, decision, remaining angle, per page; no document content; reset beyond 200 KB).</li>
<li><b>Theme</b> (at the bottom): the editor follows KDE’s light or dark theme by default; you can force it.</li>
</ul>

<h2 id="en-enregistrer">Saving, printing, creating</h2>
<ul>
<li><b>Create the PDF</b> / <b>Save</b> (Ctrl + S): produces the final PDF from the ticked pages, in the chosen order. Before the first save, the editor asks where to write; afterwards, Ctrl + S saves again in the same place. After each save, a small window offers <b>Keep working</b>, <b>Open with Okular</b> or <b>Close</b>; its “Don’t offer this again” box turns it off until the editor is closed.</li>
<li><b>Bookmarks and links</b>: the PDF's bookmarks (the outline shown next to the document) and the links from one page to another are kept. They follow pages that are moved; when several PDFs are combined, their bookmarks come one after the other. A bookmark disappears with its page. “Normalise to A4” keeps the bookmarks but removes the links placed in the pages, and a retouched page becomes an image, without its links. The editor keeps bookmarks but does not display them: open the PDF in Okular to see them.</li>
<li><b>Check before creating</b>: before writing the PDF, the editor shows “The PDF will contain N page(s) out of M” and, if there are any, the list of <b>unticked</b> pages that will not be in it. Click “Check first” to go back to the grid, or “Create the PDF” to continue. When all the pages are ticked, a “Don’t ask again” box lets you turn the question off; the warning is always shown as soon as a page is left out.</li>
<li><b>Print</b> (Ctrl + P): prints the assembled pages, after the <a href="#en-impression">print panel</a> described below.</li>
<li><b>Email</b>: opens your default mail program with the ticked pages as an attachment (a PDF named after the document). Beyond 5 MB, a question offers to <b>compress first</b> (level chosen in the options) and shows the saving. All that remains is to choose the recipient: nothing is sent by itself, and no file is created next to the original.</li>
<li><b>As ODT</b>: converts the ticked pages into an editable LibreOffice document (with OCR first for a scan).</li>
</ul>
<h2 id="en-impression">The print panel</h2>
{fig("23-impression.png", "The print panel: settings on the left (printer, double-sided, colours, quality, size on the sheet, copies, pages), page preview with scrolling on the right. Here “Whole page”: the white bands are visible in the preview (fictional pages).", 85)}
{fig("34-impression-apercu-sans-bordure.png", "Full-bleed borderless: double-sided is locked on “No” and the greyed part of the preview will be cropped.", 85)}
<p>Before the system’s print window, a panel offers, <b>at each print</b>:</p>
<ul>
<li><b>The printer</b>, with readable names (“Smart Tank 7300 — network” or “— USB”). Duplicates created automatically by network discovery are hidden (a box lets you show them); <b>Refresh</b> reads the list again.</li>
<li>A status line: is the printer reachable? (see “Network printer: nothing comes out any more?” in the troubleshooting chapter).</li>
<li><b>Double-sided</b> (no, long edge, short edge) — offered <b>only if the print queue announces it</b>.</li>
<li><b>Size on the sheet</b>: <i>Whole page (printer’s white margins)</i> (default) prints the whole page without distorting it, on plain paper and at normal speed; the printer keeps its thin white margin, and white bands are added if the shape of the page is not that of the sheet. <i>Full-bleed borderless (photo paper, one side, slow)</i> (when the printer offers it, for example <i>A4.FB</i> on HP Smart Tank) enlarges the page until it covers the whole sheet: no more white margin, at the cost of a few millimetres cropped; the driver then imposes a <b>glossy paper</b> and <b>a single side</b> (double-sided is set to “No” and locked, a tooltip explains why), printing is slower and uses more ink. When borderless is not possible, the choice is called <i>Fill the page</i> and keeps the printer’s physical margin. The choice is remembered.</li>
<li><b>Preview on the right of the panel</b>: the sheet as it will come out, for each page (<i>Page n of N</i> box and slider to scroll through them). In full-bleed, the part that will be cropped is greyed out; in whole page, you see the white bands. The preview only scrolls through the pages to be printed: with “Pages from 2 to 2”, it only shows page 2. It shows the cut-out, not the corrected colours.</li>
<li><b>Colours closer to the original</b>: <i>None</i>, <i>Light</i>, <i>Medium</i>, <i>Strong</i>. A scan often looks lighter and paler once printed; this correction slightly strengthens the colours <b>at print time only</b> (the PDF is never modified). The <b>Test page</b> button prints the four levels side by side so you can choose by eye; the chosen level is remembered <b>for each printer</b>.</li>
<li><b>Calibrate this printer…</b>: the precise method, per printer (see the “Printer calibration” paragraph just after). Once done, the <i>Calibrated</i> choice is added to the colour list; the manual levels remain available.</li>
<li><b>Print quality</b> (Normal, Draft, High), remembered per printer: the editor reads the driver’s settings and uses its “Photo” (or “Best”) mode for High when it exists, otherwise the system’s standard quality, which the driver may ignore. The job is sent to the queue with the <code>lp</code> command; in case of failure, the details are in <code>~/.config/dolphin-scripts/impression.log</code>.</li>
<li>The number of <b>copies</b> and, for “Final order”, the page range.</li>
<li>“More options…” opens the system’s print window.</li>
</ul>
<h3 id="en-etalonnage">Printer calibration</h3>
<p>Every printer, every paper renders colours in its own way. Calibration measures the deviation of <b>your</b> printer and derives a tailor-made correction from it, applied at print time only (the PDF is never modified).</p>
<ol>
<li>In the print panel, click <b>Calibrate this printer…</b> and read the explanations.</li>
<li>The editor prints a sheet of colour patches, on the paper you use most often (a single calibration per printer: keep the same paper).</li>
<li>Place this sheet <b>on the glass</b> of the scanner (not in the feeder), close the lid and click <b>Scan</b>. The editor imposes colour, 300 dpi and the glass; turn off any automatic “enhancements” of your scanner.</li>
<li>The editor finds the sheet, reads the colours and <b>checks</b> the scan. If the sheet is cut off, crooked, distorted, if the scan is too low in definition or if the patches are uneven, it explains it and offers to scan again, without saving anything.</li>
<li>You see the <b>before / after</b> effect on your own page, then you adopt or refuse. If you adopt, <i>Calibrated</i> becomes the colour choice of this printer.</li>
</ol>
<p><b>Chart already scanned:</b> the <i>I already have the scanned sheet…</i> button of the first window (and <i>Choose another file…</i> when a sheet is refused) reads an image or PDF file of a chart already printed by the editor and then scanned in colour, 300 dpi, without enhancement: nothing is reprinted. A refused sheet is kept in <code>~/.config/dolphin-scripts/etalonnage-derniere-mire.png</code>, and the print log notes the measurements. The ink dots of an inkjet printer are not mistaken for scratches; real bands or stains are.</p>
{fig("36-etalonnage-mire-deja-numerisee.png", "First calibration window: print the sheet, or use an already scanned sheet.", 55)}
{fig("37-etalonnage-feuille-refusee.png", "A refused sheet is explained and kept; “Choose another file…” lets you try another one.", 50)}
{fig("26-etalonnage-avant-apres.png", "The before / after of the calibration, on your own page, before adopting or refusing.", 70)}
{attention("For the measurement, use the scanner with which you scan your documents: calibration brings the printout closer to the result of that scanner, not to an “absolute” colour. A new calibration is needed if you change paper, cartridges or printer.")}
{attention("<b>Experimental function.</b> Tried on the author’s HP Smart Tank 7300, it currently gives an average result: the green tint remains stronger than with the “Strong” level, which comes closer to the original. Worth trying, but compare it with “Strong”.")}
{attention("Accuracy depends on your scanner and your printer. Always compare a calibrated printout with the original; if the result does not suit you, redo the calibration or go back to the manual levels.")}
{attention("The colour levels are starting settings, established from a single trial: the Test page is precisely there to find the one that suits your printer and your paper.")}
{attention("Damaged PDFs are repaired automatically (five fallback methods in cascade). If none succeeds, the editor prefers to refuse to open the file rather than risk a wrong page count.")}
<p class="retour"><a href="#sommaire-en">↑ Contents</a></p></section>''')
