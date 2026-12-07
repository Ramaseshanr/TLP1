#!/usr/bin/env python3
"""Set every \\ta{...} (Tamil) and \\dev{...} (Devanagari) string in tlp1.tex as a small PDF with XeLaTeX.

arXiv compiles with pdfLaTeX, which cannot shape Tamil. Each Tamil string is
therefore set once here and saved as tamil/<MD5>.pdf, where MD5 is the
uppercase hex digest of the string's UTF-8 bytes; tlp1.tex computes the same
digest with \\pdfmdfivesum and includes the file. Commit the PDFs: arXiv
does not run this script.

    python3 build_tamil.py            # set new strings only
    python3 build_tamil.py --all      # set all again (after a font change)
"""
import hashlib, pathlib, re, shutil, subprocess, sys, tempfile

FONTS = {   # fonts/, SIL Open Font License 1.1 (fonts/OFL.txt)
    "ta": ("NotoSerifTamil-Regular.ttf", "Tamil"),
    "dev": ("NotoSerifDevanagari-Regular.ttf", "Devanagari"),
}
SCALE = 0.95
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "tamil"

TEMPLATE = r"""\documentclass[border=0pt]{standalone}
\usepackage{fontspec}
\newfontfamily\tamilfont[Path=./,Script=%(script)s,Scale=%(scale)s]{%(font)s}
\begin{document}
\fontsize{10}{12}\selectfont\vrule height 1.05em depth 0.42em width 0pt{\tamilfont %(text)s}%%
\end{document}
"""


def strings(tex):
    """(macro, text) pairs: ta for Tamil, dev for Devanagari."""
    return sorted(set(re.findall(r"\\(ta|dev)\{([^{}]*)\}", tex)))


def main():
    redo = "--all" in sys.argv
    OUT.mkdir(exist_ok=True)
    wanted = {}
    for kind, s in strings((HERE / "tlp1.tex").read_text(encoding="utf-8")):
        wanted[hashlib.md5(s.encode("utf-8")).hexdigest().upper()] = (kind, s)
    made = 0
    with tempfile.TemporaryDirectory() as tmp:
        for key, (kind, s) in wanted.items():
            dst = OUT / f"{key}.pdf"
            if dst.exists() and not redo:
                continue
            src = pathlib.Path(tmp) / "s.tex"
            font, script = FONTS[kind]
            shutil.copy(HERE / "fonts" / font, tmp)
            src.write_text(TEMPLATE % {"font": font, "script": script, "scale": SCALE, "text": s},
                           encoding="utf-8")
            r = subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error", "s.tex"],
                               cwd=tmp, capture_output=True, text=True)
            if r.returncode:
                sys.exit(f"xelatex failed on {s!r}:\n{r.stdout[-1500:]}")
            shutil.copy(pathlib.Path(tmp) / "s.pdf", dst)
            made += 1
    stale = [p for p in OUT.glob("*.pdf") if p.stem not in wanted]
    for p in stale:
        p.unlink()
    (OUT / "index.tsv").write_text(
        "".join(f"{k}\t{v[1]}\n" for k, v in sorted(wanted.items(), key=lambda kv: kv[1][1])),
        encoding="utf-8")
    print(f"{len(wanted)} strings, {made} set, {len(stale)} removed")


if __name__ == "__main__":
    main()
