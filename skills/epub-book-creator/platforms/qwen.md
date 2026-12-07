# Qwen

## 1. Qwen Code (full skill, builds the EPUB itself)

Qwen Code reads Agent Skills (`SKILL.md` folders):

```bash
# for every project
mkdir -p ~/.qwen/skills && cp -r epub-book-creator ~/.qwen/skills/
# or only for one project
mkdir -p .qwen/skills && cp -r epub-book-creator .qwen/skills/
```

Restart Qwen Code (skills load at start; `qwen --debug` shows loading errors), then type
`اكتب كتاب: العنوان`. Requirements: Python 3; optional `pip install pillow`,
`pip install epubcheck` + Java, and `pip install weasyprint pypdf` for the paperback PDFs
(`scripts/build_print_pdf.py`, see `references/print-kdp.md`).

## 2. Qwen Chat (chat.qwen.ai) or any Qwen model through an API

- Paste the text of `platforms/universal-prompt.md` (between the two lines) as the first message,
  or as the system prompt when you call the model through an API.
- If your interface can run Python on uploaded files: upload `epub-book-creator.zip`, ask it to
  unzip it and follow `epub-book-creator/SKILL.md` (the same flow as `platforms/chatgpt.md`).
- Otherwise: follow the stages, ask at the end for the whole book in one `book.md`, and build it
  on your computer:

```bash
python epub-book-creator/scripts/build_epub.py book.md
```

or in Google Colab with the cell in `platforms/gemini.md` (a second cell there makes the paperback
PDFs for KDP).
