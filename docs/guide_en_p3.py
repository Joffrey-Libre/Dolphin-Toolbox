# -*- coding: utf-8 -*-
"""English guide, part 3: the viewer and its tools, then "Taking care of a scan"."""


def partie(a, fig, astuce, attention, version):
    a(f'''<section class="chap" id="en-visionneuse"><h1>The viewer and its tools</h1>
<p>A <b>double-click</b> on a page opens it in the viewer (or the “Viewer” button). This is where you touch up a page: enlarge it,
straighten it, annotate it, write on it, sign it, hide information…</p>
{fig("02-visionneuse.png", "The viewer: page in the middle, action bar at the top, two tool tabs on the right.")}

<p>Under the top bar, a <b>row</b> shows all the pages of the document, ticked or not. Click a number to open that page; click its box to put it in the PDF or take it out. An orange dot marks a page you have touched up.</p>

<h2 id="en-barre">The top bar: modifying the page</h2>
<table class="liste">
<tr><th>Button</th><th>Role</th></tr>
<tr><td>Previous / Next</td><td>Go to the neighbouring page (← → arrows). Each page keeps its own undo history as long as the viewer stays open.</td></tr>
<tr><td>Zoom −, Zoom +, Fit</td><td>Enlarge or reduce (Ctrl + wheel, Ctrl + 0 to fit). Drag the image to move it.</td></tr>
<tr><td>Rotate, Straighten, Flip left/right</td><td>Quarter turn (R); fine angle for a crooked page; page flipped as in a mirror (click again to go back).</td></tr>
<tr><td>Filters and brightness</td><td>Image adjustment window (see below).</td></tr>
<tr><td>Background and transparency</td><td>Window: paper transparency and background colour (keep, make uniform, white).</td></tr>
<tr><td>Clean and trim</td><td>Improves a scanned page (see below).</td></tr>
<tr><td>Background and transparency</td><td>Reduces the back showing through the paper and harmonises the background colour of the ticked scans (see below).</td></tr>
<tr><td>Crop, Erase</td><td>Crop the page by hand (frame drawn then refined in millimetres); erase an area.</td></tr>
<tr><td>Copy text</td><td>Read and copy the text or number of an area (see below).</td></tr>
<tr><td>Copy area, Paste</td><td>Copy part of the page as an image and place it on another page (see below).</td></tr>
<tr><td>Undo, Redo</td><td>Ctrl + Z, Ctrl + Shift + Z.</td></tr>
</table>
<p>At the bottom: <b>Original</b> (back to the page’s starting state), <b>Print</b>, <b>As image</b> (saves the page as JPG or PNG, with a quality slider and the file size shown live),
<b>Form</b>, <b>Hiding (AI)</b>, <b>Proofread (AI)</b>, <b>Translate (AI)</b>, then <b>Quit without saving</b> and <b>Finish</b>.</p>
<ul>
<li><b>Finish</b> closes the viewer keeping all your changes (the window’s cross and Esc do the same).</li>
<li><b>Quit without saving</b> abandons the changes of the displayed page. Pages already left with “Previous / Next” stay saved: for them, use “Original”.</li>
<li>Nothing is written to a PDF before <b>Save</b> in the main window.</li>
</ul>

<h2 id="en-outils">The tools stay active</h2>
<p>A tool chosen in the right-hand tabs <b>stays active</b> until you choose another: the cursor becomes an “I” for text,
a cross for the other tools. Place as many as you like in a row. “Select” is used to move, resize or modify what you have placed.</p>

<h2 id="en-annoter">The Annotate tab</h2>
{fig("03-annoter.png", "Annotations placed: highlighting, oval, arrow, rectangle, pen stroke, black redaction.")}
<ul>
<li><b>Select</b>: click an annotation to move it, change its colour or size, or delete it (Delete key). Double-click a text to edit it.</li>
<li><b>Highlighter</b>: fluorescent highlighting that leaves the text readable. The “Shape” list offers <b>Rectangle</b> (drag, a perfectly straight rectangle covers the passage; one per line) or <b>Freehand line</b>. Seven fluorescent colours to choose from.</li>
<li><b>Pen</b>: freehand stroke. <b>Line</b>: straight line, with adjustable thickness (down to very thin) and opacity (“Thickness” and “Opacity” sliders, also right after drawing), to redo the line of a table; an almost horizontal or vertical line straightens itself, Shift adds 45° angles. <b>Arrow, Rectangle, Oval</b>: shapes. <b>Table</b>: redraws a table whose lines are too pale (see below). The “Opacity” slider also applies to <b>text</b>, <b>stamps</b>, <b>ticks</b>, <b>signatures</b> and the <b>highlighter</b>: a slightly softened text blends better with the grey ink of a letter (<b>redaction</b> always stays opaque).</li>
<li><b>Hide</b>: a black block that hides information (see “Hiding information”).</li>
<li><b>Colour</b> and <b>Size</b>: shared settings. <b>Magnifier</b> to see a detail, <b>Alignment grid</b> to check an alignment.</li>
</ul>
<p>The “Delete” button removes the selected annotation. To undo the last one, use Undo (Ctrl + Z).</p>

<h2 id="en-texte">The Text tab</h2>
{fig("04-texte.png", "The Text tab: free text, tick, RECEIVED stamp and signature placed on the page.")}
<ul>
<li><b>Text</b>: click where you want it (the middle of the first line of the text lands on the cursor), then type (for example to fill in a scanned form). To move it, drag it (a click on an already placed text selects it, without placing another one); a double-click edits it. The “Size” slider acts on the item you have just placed or clicked. This also applies to stamps, signatures and ticks, as long as their tool is active. In the input window, Enter starts a new line and Ctrl + Enter confirms.</li>
<li><b>Size after placing</b>: for all these tools, place the item first, then set the “Size” slider: it acts on the last item placed, until the next click.</li>
<li><b>Tick</b>: places a cross, a tick ✓ or a solid dot, centred on the clicked point. Ideal for ticking a box on a scanned form; the tool stays active to tick several boxes.</li>
<li><b>Stamp</b>: “RECEIVED”, “PAID”, “PAID on…” (the date is typed, pre-filled with today), “SCANNED”, “SCANNED on” and “SCANNED AND SENT on” (today’s date automatically), “CERTIFIED COPY”, today’s date, or text of your choice.</li>
<li><b>Signature</b>: see the dedicated chapter.</li>
<li><b>Fix the text</b>: see the dedicated chapter.</li>
</ul>

<h2 id="en-rogner-main">Cropping the page by hand</h2>
<p>When automatic cleaning is not enough (for example the white left by straightening a crooked page):</p>
<ol>
<li>Click <b>Crop</b>, then draw a rectangle around what must stay.</li>
<li>When you release the mouse, a window shows the page with the frame; the part that will be removed is darkened. Adjust the frame <b>with the mouse</b>: drag an edge or a corner (the red handles), or drag the inside to move the whole frame. The <b>Top, Bottom, Left, Right</b> boxes (in millimetres, in steps of 0.5 mm) follow the gesture and are used for precise touch-ups.</li>
<li>The <b>Apply the same frame to all pages</b> box takes this frame, at the same place, to all the other pages of the document (after confirmation): handy for a defect that comes back on every sheet of the feeder. To erase a mark that comes back in the same place (a staple mark, for example), “Erase” has the same idea with “On all pages (same area)”.</li>
<li><b>Crop</b> confirms; <b>Cancel</b> leaves the page as it is. The viewer’s “Undo” then goes back; “Restore” undoes the cropping page by page.</li>
</ol>

<h2 id="en-gommer">Erasing an area</h2>
{fig("05-gommer.png", "The Erase tool, with its two modes: rectangle and brush.")}
<p>The area you draw is shown as a dotted red outline on a light veil. “Erase” wipes an area by filling it with the <b>colour of the surrounding background</b>: white on a white page, pink on a pink background. When the background changes from one place to another within the area (tinted bands of a table, shadow of a fold), the rectangle is not filled with a flat colour: each column takes the gradient between the top and the bottom of the area, so that the erased part cannot be seen. The grain of the paper, however, is not reproduced: on a very grainy background, an erased area may remain slightly smoother than its surroundings. To soften this difference, the <b>Blend with the paper</b> slider of the Erase panel (rectangle mode) breaks the “rectangle” effect: at 0, the area is filled as before (it starts at 40); as it goes up, the edges of the area fade outwards over a width that grows with the slider, with a wavy limit and rounded corners rather than a straight edge (never covering a neighbouring letter) and the paper grain is recreated in the area from a nearby piece of paper without writing. The slider is greyed out with “Fold or lines only”, which does not use it. For a fold or a mark that blending does not erase enough, tick <b>Clone a piece of paper</b>: after drawing the area, click on a spot of clean paper; the area receives a copy of that paper (same size as the area, centred on your click, never copying any writing), adjusted to the tints bordering the area, with the edges faded according to the slider. Another click changes the source. Cloning and “Fold or lines only” are mutually exclusive; quality depends on the chosen paper: take it next to the area, in the same tints. <b>The drawn area stays adjustable</b>: it is erased immediately, then each movement of the slider redoes the rendering live on the page; “Confirm the area” freezes it, “Cancel the area” removes it (drawing another area, changing tool or leaving also confirms it). With “On all pages”, the same blending is applied to the other pages when you confirm. The right-hand panel of the viewer can be resized: drag the separator between the page and the panel to widen it; the chosen width is remembered.
This is handy for removing a number or an amount. In <b>Rectangle</b> mode, draw the area (the colour used is that of the area’s background: a white box on a coloured form becomes white again); in <b>Brush</b> mode, paint over what you want to erase,
with an adjustable size.</p>
<p>Two boxes complete the Rectangle mode. <b>“Fold or lines only: keep the text”</b> does not erase the whole area: only thin, long lines (paper fold, scanner line) and the grey grain of the background disappear, the text in the area stays intact (a real thin, long line in the area, like the edge of a table, is erased too). <b>“On all pages (same area)”</b> applies, after confirmation, the same area at the same place to all the other pages: handy for a fold that comes back in the same place on all the sheets run through the feeder. “Restore” undoes page by page.</p>
<p>In the viewer, the chosen tool (Erase, Crop, Text…) <b>stays active</b> when you go to the next or previous page; a text (or any other placed item: stamp, tick, signature, shape) stays <b>editable</b> when you go to another page then come back with ← / →: you can still move it, change its size, colour or <b>opacity</b>, or delete it. It is “merged” into the image, so no longer editable, when you leave the Annotate tab, change retouching or close the viewer (the “Undo” button then lets you go back).</p>
{attention("Erase does not hide: it replaces the pixels. On a PDF page that still contains text, use “Hide” instead (which removes the text under the block) or “Fix the text”.")}

<h2 id="en-copier-texte">Copying the text of an area</h2>
<p>To reuse a number or a sentence already present elsewhere in the document (a social security number on page 1 to carry over to page 2, for example):</p>
<ol>
<li>Click <b>Copy text</b> in the viewer’s toolbar, then draw a rectangle around the text.</li>
<li>A window shows the text read and lets you <b>correct</b> it. A box lets you <b>remove the spaces</b> to get a number in one block.</li>
<li>“Copy” places the text in the clipboard (Ctrl + V then works in any input box) <b>and</b> remembers it: on the other page, choose the <b>Text</b> tool and click where you want it, the “Text to write” box is already filled in. This only works once; to paste the same text again, use Ctrl + V.</li>
</ol>
{fig("25-copier-texte.png", "The verification window: text read, editable, with the “Remove spaces” box.", 60)}
<p>If the page contains real text (most PDFs), it is read as is, without errors. On a scan, OCR does the reading, and the window says so.</p>
{attention("On a scan, check every digit before copying: OCR sometimes confuses 1 and 7, 0 and O, 5 and S.")}

<h2 id="en-copier-zone">Copying an area and pasting it elsewhere</h2>
<p>To take a line, a frame, a stamp or a signature from one page and place it on another (for example putting the bottom line of a rescanned page back onto the old version):</p>
<ol>
<li>Click <b>Copy area</b>, then draw a rectangle around the part to take.</li>
<li>Go to the other page (or open another document), then click <b>Paste</b> (or Ctrl + V). The area is placed in the middle of the visible part, at the same size as on the original page.</li>
<li>Move it with the mouse and resize it by its handles (sides and corners), like an inserted image.</li>
</ol>
<p>The copied area is also placed in the system clipboard: it can be pasted into another program.</p>

<h2 id="en-filtres">Filters and brightness</h2>
{fig("06-filtres.png", "The “Filters and brightness” window: filter, brightness, contrast, grain.", 45)}
<p>The window stays open next to the page; changes are seen live.</p>
<ul>
<li><b>Original (colours)</b>: no transformation.</li>
<li><b>Auto “sharpness”</b>: cleans the background and makes the text sharper, even on grey paper or a shaded photo. The right default choice for a mediocre scan.</li>
<li><b>Auto “colours kept”</b>: the same cleaning (sharp black text, white paper) <b>without turning grey</b>: logos, stamps, coloured text <b>and coloured backgrounds (invoice banners)</b> keep their tint, cleaner and more uniform. For a letter, an invoice or a lab result with a colour logo. For a photo, keep “Original”.</li>
<li><b>Grey levels</b>, <b>Black and white</b>, <b>Document</b> (whitened background that keeps the shades).</li>
<li><b>Brightness</b> and <b>Contrast</b>: sliders, “Reset” to go back to zero.</li>
<li><b>Reduce the grain</b>: smooths the grain of the paper and of the scan (mottling, small dots, JPEG compression squares) where the page is flat, and <b>keeps letters and lines intact</b>. Increase until the paper is clean; too strong, it may soften very small characters. Colours do not change. 0 = no effect.</li>
<li><b>Apply these settings to all pages</b>: once the right setting is found (filter, brightness, contrast, grain), this button gives it to all the other pages, after confirmation. “Restore” (per page) lets you go back; straightening, specific to each page, is not touched.</li>
</ul>
<h2 id="en-fond">Background and transparency</h2>
<p>The viewer’s <b>Background and transparency</b> button opens a window next to the page (the same setting exists in the grid, for the ticked scans).</p>
<ul>
<li><b>Paper transparency</b>: on a thin sheet, the back shows through (the letters of the other side, mirrored and pale). The slider erases what is barely darker than the paper; increase it until the back disappears, without touching the front text. <b>Long straight lines (tables, frames) and colour blocks (background of a box, pale highlighting) are protected.</b> Go up only a little: the lowest setting that makes the back disappear is the best. 0 = no effect.</li>
<li><b>Background colour</b>: <b>Keep</b> (nothing changes), <b>Make uniform</b> (the paper takes the colour of the page chosen in the “Page colour” list, useful when a few sheets have another tint) or <b>White</b> (white background without touching the text). Make uniform and White also flatten the mottling and stains of the paper; the page stays in colour.</li>
<li><b>Apply to all pages</b> gives these two settings to the other pages, after confirmation; <b>Reset</b> puts them back to zero without touching the other settings. “Restore” (per page) lets you go back.</li>
</ul>
{fig("30-transparence-avant-apres.png", "Before / after (fictional page): the back that shows through disappears, the text and the table stay.", 75)}
<h2 id="en-tableau">Redrawing a table</h2>
{fig("32-outil-tableau.png", "The Table tool (Annotate tab): 4 columns, 7 rows, drawn over an almost erased table.", 70)}
<p>When a table’s lines are too pale or disappeared in the scan: <b>Annotate</b> tab, <b>Table</b> tool.</p>
<ol>
<li>Set the number of <b>columns</b> and <b>rows</b>, then <b>click and drag</b> to draw the frame.</li>
<li>With the <b>Select</b> tool, <b>drag each line</b> (a separator, or one side of the frame) to fit it exactly onto the original table. Dragging from inside a cell moves the whole table.</li>
<li>Set <b>Thickness</b> (down to very thin) and <b>Opacity</b> (light line); choose the colour.</li>
</ol>
<p>Changing the number of columns or rows of a selected table, or clicking <b>Distribute evenly</b>, puts the separators back at equal distances. The table stays editable until you leave the Annotate tab or the page, then it is merged into the image.</p>
<p>The <b>Auto</b> filters also bring out <b>thin table lines</b> better: a pale straight line, continuous over at least 3% of the page, is darkened; letters do not change.</p>
<p class="retour"><a href="#sommaire-en">↑ Contents</a></p></section>''')

    # ───────────────────────── 6. Scans
    a(f'''<section class="chap" id="en-scans"><h1>Taking care of a scan</h1>
<p>Scanned documents are often crooked, stained with grey, ringed with black bands. Three tools, all in the viewer, remedy this.
Processed pages <b>become images</b>: their text can no longer be selected (use OCR to get it back).</p>

<h2 id="en-redresser">Straightening a crooked page</h2>
{fig("07-redresser.png", "The “Straighten” window: fine angle, alignment grid and detection.", 85)}
<ol>
<li>Click <b>Straighten</b> (next to “Rotate”).</li>
<li>Click <b>Detect the tilt</b>: the editor measures the angle of the text lines and sets the slider (accuracy of about 0.1°).</li>
<li>Check with the <b>alignment grid</b>: the text lines must follow the grid. Adjust with “− 0.1°” and “+ 0.1°” if needed, or “Reset to 0”.</li>
<li>Click <b>Apply</b>.</li>
</ol>
<p>The angle goes from −10° to +10°. A positive angle turns the page clockwise. Detection requires a page that contains enough text
(not a photo or a drawing). For a quarter turn, use “Rotate”.</p>

<h2 id="en-nettoyer">Clean and trim</h2>
{fig("08-nettoyer-rogner.png", "“Clean and trim”: five combinable settings (including the “Colours: automatic choice” box), with before / after preview.", 90)}
<p>A window with five combinable boxes, with a <b>before / after</b> preview:</p>
<ul>
<li><b>Sharpness</b>: white paper, sharper black text; in colour mode, coloured boxes or banners on an invoice keep their tint, cleaned. The <b>“Colours: automatic choice”</b> box, just below, is ticked by default and decides <b>by itself</b>: a page containing a logo, a stamp or coloured text <b>keeps its colours</b>; a black-and-white letter goes to greyscale (lighter file). Untick it to turn all pages to greyscale. The <b>“Keep the paper colour”</b> box (unticked by default) gives the paper back its original tint, for example a green sheet, instead of whitening it: the text stays sharp. For a photo, “Sharpness” is unticked automatically: it is meant for documents. If a card (identity card, driving licence…) or a photo is placed on the page, it keeps its colours while the paper around it turns white. Paper that is yellowed or darker on one side is made uniform, and pale text is darkened.</li>
<li><b>Erase the scan bands</b> (ticked by default): repaints in the paper colour the black or grey bands left by the scanner. <b>The page keeps exactly the same size.</b> As a rule the text is not touched; check the preview. A printed frame less than 1 cm from the edge may be taken for a band and erased: the preview shows it, so untick this box in that case.</li>
<li><b>Crop the scan edges</b> (also done <b>automatically</b> on every scanned page, “Automatic cleaning of scan edges” box in the options; “Restore” undoes it): removes the same bands (including a thin line a little set back from the edge, and the small isolated black marks within 5 mm of the edge), then crops a bit further inside (adjustable in millimetres): the page becomes smaller. When this box is ticked, “Erase bands” is pointless and greys out. If the page shown has no band, the “Trim further” slider is the one greyed out; to cut anyway, tick “Cut a fixed margin”. In the “Before” preview, the part cut off is shown in red.</li>
<li><b>Trim the white around the content</b>: removes empty margins (a 6 mm margin is kept).</li>
<li><b>Cut a fixed margin</b>: a number of millimetres of your choice on each edge.</li>
</ul>
<p>From the main window, the same button processes all the <b>ticked scanned</b> pages at once. “Undo” in the viewer goes back.</p>

<h2 id="en-corriger">Correcting text</h2>
{fig("09-corriger-le-texte.png", "The “Fix the text” tool on a scan: click a word, type the correct text.")}
<p>This tool corrects a word, a number, a date or a whole line <b>directly in the page</b>, with the original font, size and colour, including on a scan.</p>
<ol>
<li>Choose “Fix the text” in the Text tab. A yellow banner above the page reminds you that the tool is active; “Stop” turns it off. It also turns off when you change page or function.</li>
<li>Click a word (recognised words are outlined), or outline several by dragging.</li>
<li>Type the correct text. The <b>preview is live</b>. Tick “Fix the whole line” to edit the entire sentence.</li>
<li>Confirm: the old text is <b>erased for good</b> and replaced.</li>
</ol>
<p>Settings: font, bold, italic, stroke thickness. On a scan, the most similar font is found automatically. If it is missing on your computer,
the editor offers to install it (password requested); the “Search further” button offers, after a detailed confirmation window (packages, sizes, available space),
to install other fonts to compare. They can then be removed with the “Fonts added by the PDF editor” line of the uninstallation.</p>
{attention("On a scan, text correction requires OCR (the <code>tesseract</code> package and its French language). The installer takes care of it; otherwise run it again.")}
<p class="retour"><a href="#sommaire-en">↑ Contents</a></p></section>''')
