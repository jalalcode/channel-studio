# Gemini

Two ways, depending on where you use Gemini.

## 1. Gemini CLI (full skill, builds the EPUB itself)

Gemini CLI reads Agent Skills (folders with a `SKILL.md`), the same format as Claude.

```bash
# for every project
mkdir -p ~/.gemini/skills && cp -r epub-book-creator ~/.gemini/skills/
# or only for one project
mkdir -p .gemini/skills && cp -r epub-book-creator .gemini/skills/
```

Start `gemini` in a folder where the books should be saved and type `اكتب كتاب: العنوان`. Use
`/skills` to check that `epub-book-creator` is listed (in some versions skills must first be
enabled in settings; see the Gemini CLI documentation on Agent Skills). Requirements on the
computer: Python 3; optional `pip install pillow` (JPG covers, PNG charts),
`pip install epubcheck` + Java (official validation) and `pip install weasyprint pypdf` (paperback PDFs).

## 2. Gemini app: a Gem (plans and writes; you build with one command)

The Gemini app does not run the build scripts and hand back files, so the Gem writes the book in
stages and delivers one `book.md`; you then build it on your computer or in Google Colab.

**Create the Gem**: Gemini → Gems → New Gem
- **Name**: صانع الكتب EPUB
- **Instructions**: paste the text of `platforms/universal-prompt.md` (between the two lines).
- **Knowledge**: upload `SKILL.md`, `references/settings.md`, `references/writing-guide.md`,
  `references/book-format.md`, `references/covers.md`.

Use: `اكتب كتاب: العنوان`, approve the outline, say `تابع` after each stage. Gemini can generate
illustrations; download them into an `images/` folder next to `book.md` with the names used in
the book. At the end ask: `اجمع الكتاب كاملًا في book.md`, open it in Canvas and export or copy
it into a file `book.md`.

**Build on your computer** (Windows, macOS or Linux with Python 3):

```bash
python epub-book-creator/scripts/build_epub.py book.md
```

**Or build in Google Colab** (nothing to install): new notebook, one cell:

```python
from google.colab import files
import zipfile, glob, subprocess
files.upload()   # choose epub-book-creator.zip, book.md and your images
zipfile.ZipFile('epub-book-creator.zip').extractall('.')
import os; os.makedirs('images', exist_ok=True)
for f in glob.glob('*.png') + glob.glob('*.jpg') + glob.glob('*.svg'):
    if f != 'cover.jpg': os.replace(f, 'images/' + f)
print(subprocess.run(['python', 'epub-book-creator/scripts/build_epub.py', 'book.md'], capture_output=True, text=True).stdout)
for f in glob.glob('*.epub') + ['cover.jpg']:
    files.download(f)
```

The build draws a cover for the niche in the front matter (`niche:`), unless you upload your own
`cover.jpg`.

**Paperback PDFs for KDP in Colab** (after the cell above, in a second cell; add `trim`, `paper`
and `back_cover` to the front matter of `book.md` first):

```python
import subprocess, glob
subprocess.run(['pip', 'install', '-q', 'weasyprint', 'pypdf'])
print(subprocess.run(['python', 'epub-book-creator/scripts/build_print_pdf.py', 'book.md'], capture_output=True, text=True).stdout)
for f in glob.glob('print/*.pdf') + glob.glob('print/*.png') + ['print/print-specs.md']:
    files.download(f)
```

The same command works on a computer with WeasyPrint installed (on Windows, `weasyprint.exe` from
the WeasyPrint releases on GitHub). Details: `references/print-kdp.md`.
