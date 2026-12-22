# PDF Compressor

A small command-line tool that shrinks PDF files until they fit under a size limit (4 MB by default),
for example for an upload form that rejects larger files. Everything runs on your own computer; no file
is uploaded anywhere.

## How it works

1. **Lossless pass first.** It recompresses the PDF's internal streams and objects. No quality is lost.
2. **Images only if needed.** If the file is still too big, it re-encodes the embedded photos and scans
   as JPEG, trying lower quality and resolution step by step until the file fits, or it reports the
   smallest size it could reach.

Text and vector graphics are never touched, so text stays sharp.

## Requirements

- Python 3.10 or newer (tested with Python 3.12)
- Works on Windows, macOS and Linux

## Install

```
python -m venv venv
# Windows:      venv\Scripts\activate
# macOS/Linux:  source venv/bin/activate
pip install -r requirements.txt
```

On Windows you can skip this: double-click `start.bat`, which sets everything up on the first run.

## Run

Put the PDFs you want to shrink in a folder called `input` next to `compress.py`, then:

```
python compress.py
```

The compressed files appear in `output` with the same names. Other options:

```
python compress.py --target-mb 2              # a different size limit
python compress.py --watch                    # keep running and compress new files as they arrive (Ctrl+C stops)
python compress.py scan.pdf scan-small.pdf    # one file; the output name is optional
```

### Example

```
> python compress.py
Compressing scan.pdf (20.47MB) ...
  -> scan.pdf: 2.54MB (OK, target 4.0MB)
```

## Limits

- PDFs that are mostly text or vector drawings have little to squeeze; the tool tells you when it
  can't reach the target.
- Images are re-encoded as JPEG, so heavily compressed scans can look softer.
- Encrypted (password-protected) PDFs can't be processed.
- Always keep your original file. The tool never changes files in `input`, but check the result
  before you delete anything.

## Licence

MIT, see [LICENSE](LICENSE). The libraries it uses are listed with their licences in
[THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).

## No warranty

This is a hobby project, provided as is, without warranty of any kind. Use it at your own risk; the
author is not liable for any damage or data loss.
