#!/usr/bin/env python3
"""Convert .docx or .pdf manuscripts into manuscript.md with zero external Python packages.

- .docx conversion uses Python's standard library (works on macOS, Linux, and Windows).
- .pdf text extraction + per-page PNG rendering uses macOS PDFKit via JXA.

Usage: python3 convert.py <input_file> <output_dir>
"""
import json
import platform
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
V = "{urn:schemas-microsoft-com:vml}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"

# Extracts text and renders one PNG image per PDF page on macOS.
JXA = r"""
ObjC.import('PDFKit');
ObjC.import('AppKit');
function run(argv) {
  const doc = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(argv[0]));
  if (doc.isNil()) return JSON.stringify({error: 'could not open PDF'});
  if (doc.isLocked) return JSON.stringify({error: 'PDF is password-protected'});
  const n = Number(doc.pageCount), texts = [];
  for (let i = 0; i < n; i++) {
    const s = doc.pageAtIndex(i).string;
    texts.push(s.isNil() ? '' : s.js);
  }
  for (let i = 0; i < n; i++) {
    const img = doc.pageAtIndex(i).thumbnailOfSizeForBox($.NSMakeSize(1700, 1700), $.kPDFDisplayBoxCropBox);
    const rep = $.NSBitmapImageRep.imageRepWithData(img.TIFFRepresentation);
    const png = rep.representationUsingTypeProperties($.NSBitmapImageFileTypePNG, $.NSDictionary.dictionary);
    const name = 'p' + String(i + 1).padStart(3, '0') + '.png';
    if (!png.writeToFileAtomically(argv[1] + '/' + name, true)) return JSON.stringify({error: 'failed to write ' + name});
  }
  return JSON.stringify({texts: texts});
}
"""


class DocxConverter:
    def __init__(self, path: Path, output_dir: Path):
        self.zip = zipfile.ZipFile(path)
        self.output_dir = output_dir
        self.names = set(self.zip.namelist())
        self.warnings = []
        self.heading_levels = self._heading_levels()
        self.rels = {}
        if "word/_rels/document.xml.rels" in self.names:
            for r in self._xml("word/_rels/document.xml.rels"):
                self.rels[r.get("Id")] = r.get("Target", "")

    def _xml(self, name: str):
        return ET.fromstring(self.zip.read(name))

    def _heading_levels(self):
        levels = {}
        if "word/styles.xml" in self.names:
            for s in self._xml("word/styles.xml").iter(W + "style"):
                name = s.find(W + "name")
                text = name.get(W + "val", "").lower() if name is not None else ""
                m = re.match(r"heading (\d)", text)
                if m:
                    levels[s.get(W + "styleId")] = int(m.group(1))
                elif text == "title":
                    levels[s.get(W + "styleId")] = 1
        return levels

    def _extract_figure(self, rid: str) -> str:
        target = self.rels.get(rid, "")
        name = target.lstrip("/") if target.startswith("/") else "word/" + target
        if name not in self.names:
            return " [figure not extracted] "
        folder = self.output_dir / "figures"
        folder.mkdir(exist_ok=True)
        dest = folder / Path(name).name
        dest.write_bytes(self.zip.read(name))
        if dest.suffix.lower() not in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
            self.warnings.append(f"{dest.name}: image format may not open cleanly; consider supplying PNG or PDF")
        return f" ![figure](figures/{dest.name}) "

    def extract_text(self, el) -> str:
        tag = el.tag
        # Fallback duplicates Choice content; w:del and w:moveFrom are deleted tracked changes.
        if tag in (MC + "Fallback", W + "del", W + "moveFrom", W + "pPr", W + "rPr"):
            return ""
        if tag in (W + "t", M + "t"):
            return el.text or ""
        if tag == W + "tab":
            return " "
        if tag in (W + "br", W + "cr"):
            return "\n"
        if tag == W + "noBreakHyphen":
            return "-"
        if tag == W + "footnoteReference":
            return f"[^{el.get(W + 'id')}]"
        if tag == W + "endnoteReference":
            return f"[^end{el.get(W + 'id')}]"
        if tag == A + "blip":
            return self._extract_figure(el.get(R + "embed") or el.get(R + "link"))
        if tag == V + "imagedata":
            return self._extract_figure(el.get(R + "id"))
        if tag.endswith("}chart") and el.get(R + "id"):
            self.warnings.append("native Word chart found and not extracted; request PNG exports or PDF")
            return " [native Word chart, not extracted] "
        parts = "".join(self.extract_text(child) for child in el)
        return parts + "\n" if tag == W + "p" else parts

    def format_paragraph(self, p) -> str:
        t = self.extract_text(p).strip()
        if not t:
            return ""
        ppr = p.find(W + "pPr")
        if ppr is not None:
            style = ppr.find(W + "pStyle")
            level = self.heading_levels.get(style.get(W + "val")) if style is not None else None
            if level:
                return "#" * level + " " + t.replace("\n", " ")
            if ppr.find(W + "numPr") is not None:
                return "- " + t
        return t

    def format_table(self, tbl) -> str:
        rows = []
        for tr in tbl.iter(W + "tr"):
            cells = []
            for tc in tr.findall(W + "tc"):
                c = " ".join(self.extract_text(tc).split()).replace("|", "\\|")
                span = tc.find(f"{W}tcPr/{W}gridSpan")
                cells += [c] + [""] * (int(span.get(W + "val")) - 1 if span is not None else 0)
            rows.append(cells)
        if not rows:
            return ""
        ncols = max(map(len, rows))
        md = ["| " + " | ".join(r + [""] * (ncols - len(r))) + " |" for r in rows]
        md.insert(1, "|" + "---|" * ncols)
        return "\n".join(md)

    def iter_blocks(self, parent):
        for el in parent:
            if el.tag == W + "p":
                yield self.format_paragraph(el)
            elif el.tag == W + "tbl":
                yield self.format_table(el)
            elif el.tag in (W + "sdt", W + "sdtContent", W + "ins", W + "customXml"):
                yield from self.iter_blocks(el)

    def convert(self):
        doc = self._xml("word/document.xml")
        parts = [b for b in self.iter_blocks(doc.find(W + "body")) if b]
        for filename, tag, prefix in (("footnotes", "footnote", ""), ("endnotes", "endnote", "end")):
            if f"word/{filename}.xml" in self.names:
                for note in self._xml(f"word/{filename}.xml").iter(W + tag):
                    t = " ".join(self.extract_text(note).split())
                    if t:
                        parts.append(f"[^{prefix}{note.get(W + 'id')}]: {t}")
        if any(True for t in ("ins", "del", "moveFrom") for _ in doc.iter(W + t)):
            self.warnings.append("file contains tracked changes; converted as accepted")
        if "word/comments.xml" in self.names:
            n = len(list(self._xml("word/comments.xml").iter(W + "comment")))
            if n:
                self.warnings.append(f"file contains {n} Word comment(s), excluded from text")
        if "docProps/core.xml" in self.names:
            authors = {
                e.text
                for e in self._xml("docProps/core.xml")
                if e.tag.endswith(("}creator", "}lastModifiedBy")) and e.text
            }
            if authors:
                self.warnings.append("file metadata identifies: " + ", ".join(sorted(authors)))
        return "\n\n".join(parts), self.warnings


def convert_pdf(path: Path, output_dir: Path):
    if platform.system() != "Darwin":
        sys.exit("PDF conversion with convert.py requires macOS (PDFKit). Supply .docx or convert PDF with pdftotext/pypdf.")
    pages_dir = output_dir / "pages"
    pages_dir.mkdir(exist_ok=True)
    r = subprocess.run(
        ["osascript", "-l", "JavaScript", "-e", JXA, str(path), str(pages_dir)],
        capture_output=True,
        text=True,
    )
    if r.returncode:
        sys.exit("Error reading PDF: " + r.stderr.strip())
    data = json.loads(r.stdout)
    if "error" in data:
        sys.exit("Error: " + data["error"])
    texts = data["texts"]
    warnings = ["PDF tables lose structure in plain text; inspect pages/ for layout"]
    sparse = [str(i) for i, t in enumerate(texts, 1) if len(t.strip()) < 20]
    if sparse:
        warnings.append("pages with almost no text (scanned or figure-only): " + ", ".join(sparse))
    return "\n\n".join(f"<!-- page {i} -->\n\n{t.strip()}" for i, t in enumerate(texts, 1)), warnings


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, output_dir = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    if not src.is_file():
        sys.exit(f"File not found: {src}")
    output_dir.mkdir(parents=True, exist_ok=True)
    ext = src.suffix.lower()
    if ext == ".docx":
        text, warnings = DocxConverter(src, output_dir).convert()
    elif ext == ".pdf":
        text, warnings = convert_pdf(src, output_dir)
    else:
        sys.exit("Unsupported format. Use .docx or .pdf.")
    dest = output_dir / "manuscript.md"
    dest.write_text(text + "\n", encoding="utf-8")
    print(f"Wrote: {dest} ({len(text.split())} words)")
    for w in dict.fromkeys(warnings):
        print("Warning:", w)


if __name__ == "__main__":
    main()
