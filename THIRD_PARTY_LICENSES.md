# Third-party licences

This repository contains only its own code. The libraries below are not included; `pip` downloads them
from PyPI when you install `requirements.txt`. Each keeps its own licence.

| Package | Used for | Licence |
|---|---|---|
| [pikepdf](https://github.com/pikepdf/pikepdf) | Reading and writing PDF files | MPL-2.0 |
| [Pillow](https://github.com/python-pillow/Pillow) | Re-encoding images as JPEG | MIT-CMU (HPND) |
| [lxml](https://lxml.de/) (installed with pikepdf) | XML metadata | BSD-3-Clause |
| [packaging](https://github.com/pypa/packaging) (installed with pikepdf) | Version checks | Apache-2.0 or BSD-2-Clause |

pikepdf's binary wheels bundle compiled libraries, each under its own licence: qpdf (Apache-2.0), zlib
(zlib), libjpeg-turbo (IJG and BSD-style), OpenSSL (Apache-2.0), the Microsoft Visual C++ runtime on Windows
and the GCC runtime libraries on Linux (GPL-3.0 with the GCC Runtime Library Exception, which does not apply
GPL terms to programs that use them). See the `third-party-licenses` folder inside the installed pikepdf
package for the full texts.

No GPL or AGPL tool (such as Ghostscript) is used.
