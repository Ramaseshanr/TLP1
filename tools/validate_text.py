#!/usr/bin/env python3
"""Round-trip whole files of running text through TLP1 and list what cannot be encoded.

    python3 tools/validate_text.py file.txt [more ...]
    python3 tools/validate_text.py --html pmuni0110.html ...      # strip HTML tags first
    python3 tools/validate_text.py --conllu-text ta_ttb-ud-train.conllu

Unlike tools/validate_corpus.py, which works token by token, this reads each file as one
text, with its spaces, line breaks and punctuation. Each character the encoder rejects
(damaged Tamil: a vowel sign or pulli with no consonant before it, an unassigned code point
of the Tamil blocks) is removed and counted by code point; the rest must then come back
unchanged from decode(encode()). Characters carried by the foreign escape (CA, CB: Latin
and other scripts) are counted separately.

    characters   all characters of the normalised text (NFC and the TLP1 folds)
    foreign      characters encoded with the foreign escape, by code point
    not encoded  characters rejected, by code point
    mismatch     1 if the round trip of the rest fails (should be 0)
"""
import argparse
import collections
import html
import pathlib
import re
import sys
import unicodedata

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
import tlp1  # noqa: E402


def read(path, mode):
    t = pathlib.Path(path).read_text(encoding="utf-8", errors="replace")
    if mode == "html":
        t = re.sub(r"(?is)<(script|style).*?</\1>", "", t)
        t = re.sub(r"<[^>]+>", "", t)
        t = html.unescape(t)
    elif mode == "conllu":
        t = "\n".join(ln.split("=", 1)[1].strip() for ln in t.splitlines()
                      if ln.startswith("# text"))
    return tlp1.codec.normalize(t)


def strip_unencodable(line, dropped):
    """Remove, one at a time, each character the encoder rejects; count it in `dropped`."""
    while True:
        try:
            tlp1.encode(line)
            return line
        except tlp1.TLP1Error as e:
            i = int(str(e).rsplit(" at ", 1)[1])
            dropped[line[i]] += 1
            line = line[:i] + line[i + 1:]


def check(path, mode):
    t = read(path, mode)
    dropped = collections.Counter()
    kept = "".join(strip_unencodable(ln, dropped) for ln in t.splitlines(keepends=True))
    bs = tlp1.encode(kept)
    mismatch = int(tlp1.decode(bs) != kept)
    foreign = collections.Counter(tlp1.decode(u) for u in tlp1.codec.units(bs)
                                  if u[0] in (0xCA, 0xCB))
    n_drop = sum(dropped.values())
    print(f"\n=== {path}")
    print(f"  characters   {len(t):,}")
    print(f"  foreign      {sum(foreign.values()):,}")
    print(f"  not encoded  {n_drop:,}")
    for ch, c in dropped.most_common(12):
        print(f"    {c:>7,}  U+{ord(ch):04X} {unicodedata.name(ch, '(unassigned)')}")
    print(f"  mismatch     {mismatch}")
    return len(t), n_drop, mismatch, dropped, foreign


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--html", action="store_const", dest="mode", const="html")
    g.add_argument("--conllu-text", action="store_const", dest="mode", const="conllu")
    a = ap.parse_args()
    tot_chars = tot_drop = tot_bad = 0
    tot, tot_foreign = collections.Counter(), collections.Counter()
    for f in a.files:
        n, d, bad, dropped, foreign = check(f, a.mode)
        tot_chars += n; tot_drop += d; tot_bad += bad
        tot.update(dropped); tot_foreign.update(foreign)
    print(f"\nTOTAL  files {len(a.files)}  characters {tot_chars:,}"
          f"  foreign {sum(tot_foreign.values()):,}  not encoded {tot_drop:,}"
          f"  files with a mismatch {tot_bad}")
    print("  foreign, commonest:")
    for ch, c in tot_foreign.most_common(8):
        print(f"    {c:>7,}  U+{ord(ch):04X} {unicodedata.name(ch, '(unassigned)')}")
    print("  not encoded:")
    for ch, c in tot.most_common(25):
        print(f"    {c:>7,}  U+{ord(ch):04X} {unicodedata.name(ch, '(unassigned)')}")
    return 1 if tot_bad else 0


if __name__ == "__main__":
    sys.exit(main())
