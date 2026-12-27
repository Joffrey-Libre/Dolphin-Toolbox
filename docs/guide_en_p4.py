# -*- coding: utf-8 -*-
"""English guide, part 4: hiding, signing, finishing, forms, the AI assistant."""


def partie(a, fig, astuce, attention, version):
    a(f'''<section class="chap" id="en-proteger"><h1>Hide, sign, protect</h1>

<h2 id="en-masquer">Hiding personal information</h2>
{fig("10-masquage-auto.png", "Automatic hiding proposes a list of items to confirm.", 70)}
<p>Before sharing a document, the viewer’s <b>Hiding (AI)</b> button spots the sensitive information on the page
(or on all pages) and offers to hide it.</p>
<ul>
<li><b>Without AI</b>, it recognises: IBANs, phone numbers, e-mails, licence plates, social security numbers, bank cards, postal codes.</li>
<li><b>With the local AI assistant</b>, it also finds <b>names</b> and <b>addresses</b> (even over several lines, like the sender’s address at the top of a letter).</li>
</ul>
<p><b>On a form</b> (health-care form, tax form…), the values written to the right of the labels “Name-First name”, “Address”, “Date of birth” and “Registration no.” are also proposed, even without AI. On a scan, the editor reads the text a second time so as not to miss what is written in boxes. When a label is read but not its value (name in an oval, handwritten signature), an <b>area to the right of the label</b> is proposed “to check”: the red preview shows where it falls, and you untick it if it is badly placed.</p>
<p>A list is displayed: untick what you want to leave visible, then click <b>Hide</b>. The ticked items are covered by a black block.
On a scan, detection depends on how the text is read by OCR: a badly read word may be missed.</p>
{attention("Always re-read the hidden page before sending it: no automatic tool is infallible.")}

<h2 id="en-signature">Signing</h2>
{fig("13-signature.png", "The “My signatures” window: draw or import an image.", 70)}
<ol>
<li>In the Text tab, click <b>Signature</b>, then <b>Manage…</b>: “Draw…” (with the mouse or a stylus) or “Import an image…” (photo or scan of your signature).</li>
<li>You can save <b>several</b>, name them (“Rename…”) or delete them. They are kept for next time, in <code>~/.config/dolphin-scripts/signatures/</code>.</li>
<li><b>Stroke too light or too thick?</b> In “My signatures”, the <b>Stroke thickness</b> slider thins the stroke to the left, thickens and darkens it to the right, with a live preview; the background stays transparent. The setting is kept with the signature, and the “original stroke” position gives back the starting stroke, which is never lost. Too high, the loops fill in: stay at a moderate level.</li>
<li>Choose your signature in the panel’s list, then click where you want it on the page.</li>
<li>Move it by dragging; the “Size” slider sets its width.</li>
<li><b>To rotate it</b>, select it then drag the <b>round handle</b> above it: the angle is free, and the signature snaps by itself to quarter turns (0°, 90°, 180°, 270°); with Shift it always snaps. This also works for a pasted image.</li>
</ol>
<p class="retour"><a href="#sommaire-en">↑ Contents</a></p></section>''')

    a(f'''<section class="chap" id="en-finir"><h1>Finishing touches and security of the final PDF</h1>
<h2 id="en-finitions">Finishing: page numbers and watermark</h2>
{fig("14-finitions.png", "The “Finishing” window, with a live preview on the right.", 75)}
<ul>
<li><b>Number the pages</b>: position (bottom or top, left, centre or right), look (“3”, “3 / 12”…), font, size, distance from the edge of the page (in millimetres: the preview shows the number moving up or down right away, and a “Zoom on the number” magnifier shows it large), first numbered page.
The “Count from the first page of the document” box decides whether the cover page counts in the numbering. The numbers also show in the viewer, on the ticked pages.
If the document has already been numbered with the editor, the “Remove the numbers already placed on this document” box avoids two numbers on top of each other.</li>
<li><b>Watermark</b>: a text (“CONFIDENTIAL”, “COPY”…) with colour, visibility, direction and size; on all pages or only some (“2-4, 7”).</li>
<li><b>Remove an existing watermark</b>: works when the watermark is a separate element of the PDF (frequent case of a “DRAFT” added by a program).
If it is embedded in the image of a scan, it cannot be removed cleanly; the editor tells you so, without changing anything.
For your own documents, or with the author’s consent.</li>
</ul>

<h2 id="en-securite">Security: password and cleaning</h2>
{fig("15-securite.png", "The “Security” window.", 55)}
<ul>
<li><b>Protect with a password</b>: 256-bit AES encryption. Type the password twice; “Show the password” lets you check what you typed.</li>
<li><b>Forbid printing, text copying, modification</b>: a light protection, which some programs ignore. Only the opening password really encrypts the file.</li>
<li><b>Clean the document information</b>: removes the title, the author, the name of the software used, the creation and modification dates, and the extended metadata (XMP).
The content of the pages is not modified.</li>
</ul>
<p><b>Always, nothing to tick</b>: the editor never runs the scripts contained in a PDF, and when saving it removes <b>dangerous automatic actions</b> (starting a program, opening an address or running a script by itself on opening). Form field calculations and clickable links are kept. The final message says how many actions were removed, if there were any.</p>
{attention("If you forget the password, the file can no longer be reopened, by anyone. The password is not saved anywhere: neither in the file nor in the editor.")}
<p>A password-protected PDF asks for it when reopened (three attempts).</p>
<p class="retour"><a href="#sommaire-en">↑ Contents</a></p></section>''')

    a(f'''<section class="chap" id="en-formulaires"><h1>Filling in a form</h1>
<p>The <b>Form</b> button (main bar, viewer, or right-click on a thumbnail then “Fill in as a form”) fills in a tax form or any other PDF form.
The window opens on the page you came from.</p>
{fig("17-formulaire.png", "Filling in a form: fields provided, profile, signature.")}
{fig("18-formulaire-cerfa.png", "A real French Cerfa form filled in (fictitious values): light-blue fields, one letter per box, counter and “Next empty field”.")}
<h2>Two kinds of forms</h2>
<ul>
<li><b>With fields provided</b> (text, check boxes, round boxes, lists, one letter per box): click in a field and write directly, or tick (the space bar ticks too). The Tab key goes to the next field.
Fields are <b>light blue</b>, the one being filled in is outlined, and “one letter per box” fields are drawn box by box. Text is placed as the form intends (an amount on the right, for example) and boxes are ticked with the intended mark (✓, ✕, ●…).
“Highlight the fields” makes them stand out.</li>
<li><b>Without fields</b> (a simple scan): use “Add text” and “Add a cross”, then click on the page. The text is placed where you want; Alt + arrows refines its position.</li>
</ul>
<p><b>Required fields</b> are outlined in red while they are empty. At the bottom of the window, a counter shows how many fields are filled in, and the <b>Next empty field</b> button takes you to the next field to fill in (required ones first).</p>
<p>Some forms contain <b>automatic calculations</b> (a total, for example) written by their author. The editor does not run them: a total does not update by itself, type it yourself. If you keep the form editable, these calculations stay in the file and work in the readers that support them.</p>
<h2>Profiles: stop retyping your address</h2>
<p>A <b>profile</b> (name, first name, birth name, date and place of birth, address, postal code, city, country, phone, e-mail) is saved on the computer.
A right-click in a field offers “Insert from the profile” (and today’s date).</p>
<ul>
<li><b>Several people</b>: you, your partner, your children… each with their own profile and a <b>free memo</b> (licence plate, document numbers…).</li>
<li><b>Pre-fill</b> fills in all the empty fields whose meaning is clear at once. Always check the result.</li>
<li><b>Contact import</b> (.vcf) creates a profile from an address book.</li>
<li><b>Profile protection</b>: you can encrypt them (AES-256) with a password, asked when opening. Beware, if you forget it, you will have to type them again.</li>
</ul>
<h2>Signing and saving</h2>
<p>The <b>Signature</b> button places one of your saved signatures (the same as in the viewer). The size of a cross, a text or a signature is set with the “Size” box or the slider next to it: the item you have just placed grows or shrinks in place, without leaving its box. Finally, “Save as…” writes a <b>new file</b>, frozen or, if you tick
“Keep the form editable”, still editable. “<b>Put in the grid</b>” closes the window: each filled page takes the place of the empty page in the grid, the others do not change, and you carry on composing your document. If the form is part of a longer document, the “Only the form pages” box shows and saves only those pages.</p>
<p class="retour"><a href="#sommaire-en">↑ Contents</a></p></section>''')

    a(f'''<section class="chap" id="en-ia"><h1>The AI assistant</h1>
<p>The AI assistant is <b>optional</b> and <b>entirely local</b>: it uses a language model (via Ollama) that runs on your computer.
No document leaves for the Internet. Its box must be ticked during installation (see “Installing and uninstalling”).
On first use, the model is loaded into memory: allow a little extra delay. It then stays there for a while after the last request,
and is released when the editor is closed.</p>
<p>The assistant <b>answers in the language of the software</b>: in French when the software is in French, in English when it is in English, even if the document is in another language. Quoted passages stay in the document's language.</p>

<h2 id="en-menu-ia">The “AI” button</h2>
{fig("19-menu-ia.png", "The “AI” button menu: one click, then the choice.", 45)}
<p>All the assistant’s functions are gathered under <b>a single “AI” button</b> in the viewer. A click opens a menu, and you choose
each time: <b>Hide personal data</b> (this page or all pages), <b>Proofread the text</b> (OCR), <b>Translate</b> and <b>Summarize the document</b>.
If the assistant is not installed, the button does not appear.</p>

<h2 id="en-resumer">Summarising the document (AI)</h2>
{fig("20-resume-options.png", "Before the summary: the document type guessed by the AI, to confirm or correct, and the length.", 60)}
<p>Useful for an insurance contract, terms and conditions or a long letter. The assistant reads <b>all the pages</b> of the file and first proposes
what <b>type of document</b> it is (“The AI thinks this document is…”): contract, letter, invoice, medical document, user manual, accounts report, custom or other. You confirm
or correct the type, then choose the length (<i>Short</i>, <i>Normal</i>, <i>Detailed</i>). The type is used to look for what matters: durations, termination, exclusions, amounts…</p>
{fig("21-resume-ia.png", "The summary window: colour-coded tables by theme, key figures, and at the bottom the discussion (a question, then the assistant’s opinion). The handle between the two can be moved with the mouse. Fictional example.", 75)}
<ul>
<li>The window contains the <b>essentials</b>, <b>key figures</b> (amounts, rates, dates, references, with their page), the <b>important points sorted by theme</b> (parties and references, amounts, dates, guarantees, revisions and conditions) and the <b>fine print to watch</b>, in <b>colour-coded tables</b> with pictograms; each point shows its <b>page, to which a click takes you</b>.</li>
<li><b>Ask a question</b>: under the summary, write a free question (“up to what age am I covered?”). The assistant rephrases it (“I understood: …”), re-reads the <b>document</b> (not only the summary) and answers, quoting the passages with their page. If it cannot find it, it says so. An excerpt flagged ⚠️ was not found as is on the page: check it. If the document says nothing about your question, the answer begins with “Not mentioned in the document” and recalls what it says that is closest. You can paste several questions at once: they are asked one by one. A red box flags a figure in the answer that cannot be found anywhere in the text. Each question is independent.</li>
<li>The <b>💬 Opinion</b> button asks the assistant what it thinks of the document: what is favourable, the points of caution, the questions to ask. It is an <b>opinion to be taken with perspective</b>, not advice: it does not know market prices and only sees this document.</li>
<li>A <b>“To check”</b> section flags what looks like a reading error, for example two almost identical policy numbers (⚠️ on the points concerned).</li>
<li>A repeated clause (the same for two people, or on several pages) appears only <b>once</b>, with all its pages. Two sentences that differ only by a figure (two rates, two amounts) stay <b>separate</b>.</li>
<li>A “words to watch” section (termination, excess, exclusion, tacit renewal…) is established <b>without AI</b>, by simple word search: it serves as a check. Passages badly read by OCR or already mentioned above are removed from it.</li>
<li><b>Long document</b> (a manual of several hundred pages, for example): the text of a digital PDF is read directly from the file, very quickly, without displaying the pages; only the “Reading the text: page N of M” window appears. A scan is read by OCR, page by page, which is longer. The summary itself is made by the assistant, part by part: on a very long document, this takes time (the graphics card runs flat out) and the duration depends on your computer; you can keep working in another window meanwhile. The important points and the fine print are <b>spread over the whole document</b>, from start to end, and “The essentials” is a synthesis of the whole. If you stop before the end, the window says the result is partial.</li>
<li><b>A summary adapted to each type</b>: for a <b>contract</b> or a <b>letter</b>, the headings are the parties, amounts, dates, guarantees, revisions and termination. For a <b>user manual or leaflet</b>, the essentials stay short and the points are sorted into <i>safety and warnings</i>, <i>use and settings</i>, <i>maintenance and parts</i>, <i>faults and emergencies</i> and <i>technical characteristics</i>, each with its clickable page; the warnings not to be missed have their own table, and the contract word search (termination, excess…) is not run.</li>
<li><b>Custom</b>: you write your own headings (one per line, for example “Deadlines”, “Amounts to pay”, “Documents to provide”). The AI sorts the points under these headings, displayed in the order you wrote them; what matches none goes under “Other points”.</li>
<li><b>Accounts report</b> (export from KMyMoney or a spreadsheet: net worth, income and expenses…): here <b>the AI does not calculate</b>. The program reads the lines of figures, <b>recounts</b> each “Total” line from the lines it summarises, and flags any gap with the page, the displayed amount, the recalculated sum and the difference, in the “Totals checks” table. The “Lines read by the program” table lists each line read with its page, to compare by eye with the document. The AI only writes a short comment; if it quotes a figure absent from the data, it is discarded. The program only checks the last column (the totals): a flagged gap is a reason to check in the original software, not proof of an error.</li>
<li><b>Export as PDF</b>, <b>Save next to the document</b> (file <i>name-summary.pdf</i>, never overwriting an existing file) or <b>Copy the text</b>. A button stops the work in progress.</li>
</ul>
{attention("The summary is <b>automatic and must be checked</b>: the AI can be wrong or omit a passage. It does not replace reading a contract, especially the fine print. It covers the whole document, not only the ticked pages.")}

<h2 id="en-relire">Proofread (AI): correcting how a scan was read</h2>
{fig("11-relecture-ia.png", "Proofreading: text read by OCR on the left, corrected text on the right, changes in colour.")}
<p>A scan read by OCR contains mistakes (confused letters, stuck-together words). <b>Proofread (AI)</b> opens a two-pane window:
on the left the raw text read by OCR, on the right the text corrected by the AI, with the changes in colour.</p>
<ul>
<li>The AI does not rewrite: it only proposes <b>spot corrections</b>.</li>
<li>A <b>right-click</b> on a passage lets you keep the original, take the proposal or correct by hand.</li>
<li><b>Figures are never changed without your agreement</b> (they appear in orange, “to check”).</li>
<li>“See the scan” shows the page at the right spot for comparison; “Accept all” confirms all the proposals.</li>
</ul>
{attention("An unknown proper noun may be wrongly “guessed”: re-read the proposals before accepting.")}

<h2 id="en-traduire">Translate (AI)</h2>
{fig("12-traduction-ia.png", "Translation: original text on the left, editable translation on the right.")}
<p><b>Translate (AI)</b> translates the page, or the whole document, into the language of your choice (for the whole document, the text of a digital PDF is read directly from the file, very quickly). The AI first recognises the document’s language: if it is not your language,
it offers to translate it into it.</p>
<ul>
<li><b>Quality</b>: <i>Fast</i> (default, the quickest) or <i>Careful</i> (slower, slightly more natural). In fast mode, a translation that looks failed (empty, copied as is, absurd length) is automatically redone in careful mode.</li>
<li>The translation can be <b>edited by hand</b> in the window. It is saved as ODT, PDF or text; the original PDF is <b>never modified</b>.</li>
<li>No layout is reproduced: it is text. For a scan, quality depends on how OCR read it: start with “Proofread”.</li>
<li>A really unrecoverable paragraph stays in its original language and is flagged at the end of the work.</li>
</ul>

<h2>Hiding names and addresses</h2>
<p>The assistant completes automatic hiding (see “Hiding personal information”) by finding names and addresses, which fixed rules cannot recognise.</p>
{astuce("No AI?", "Everything else in the editor works without it. If Ollama is not installed or does not answer, the buttons remain present and hiding is limited to the fixed patterns (IBAN, phone, e-mail…).")}
<p class="retour"><a href="#sommaire-en">↑ Contents</a></p></section>''')
