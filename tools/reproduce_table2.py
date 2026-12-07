#!/usr/bin/env python3
"""Reproduce Table 2 of the paper (§9 of the specification): the corpus round trip.

    sh tools/fetch_corpora.sh
    python3 tools/reproduce_table2.py

Token selection follows tools/validate_tlp1.py in tamil-grammar-silicon (commit a84ad27),
where the figures were first measured with the version 1.0 codec:

  noun stems   every stem declaration `stem  C<n>...Root ;` in ThamizhiMorph Nouns.lexc
  verb forms   every line of ThamizhiMorph Generated-Verbs/words-*
  treebank     the FORM column of every token line in UD Tamil-TTB and Tamil-MWTT

A token is OK if decode(encode(t)) equals its NFC form, a MISMATCH if it encodes but comes
back different, and REJECTED if the encoder refuses it.
"""
import pathlib
import re
import sys
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import tlp1  # noqa: E402

DATA = ROOT / "data"


def count(tokens):
    ok = bad = rej = 0
    for t in tokens:
        t = t.strip()
        if not t:
            continue
        try:
            if tlp1.decode(tlp1.encode(t)) == unicodedata.normalize("NFC", t):
                ok += 1
            else:
                bad += 1
        except tlp1.TLP1Error:
            rej += 1
    return ok + bad + rej, ok, bad, rej


def noun_stems():
    lexc = (DATA / "thamizhi-morph/foma/src/Nouns.lexc").read_text(encoding="utf-8")
    return [a for a, _ in re.findall(r"^(\S+)\s+(C\d+[A-Za-z]*Root)\s*;", lexc, re.M)]


def verb_forms():
    out = []
    for f in sorted((DATA / "thamizhi-morph/Generated-Verbs").glob("words-*")):
        out.extend(f.read_text(encoding="utf-8").splitlines())
    return out


def treebank_forms():
    out = []
    for tb in ("UD_Tamil-TTB", "UD_Tamil-MWTT"):
        for f in sorted((DATA / tb).glob("*.conllu")):
            for line in f.read_text(encoding="utf-8").splitlines():
                if line and not line.startswith("#"):
                    cols = line.split("\t")
                    if len(cols) > 1:
                        out.append(cols[1])
    return out


def main():
    if not DATA.exists():
        sys.exit("data/ is missing: run  sh tools/fetch_corpora.sh  first")
    print(f"TLP1 codec {tlp1.__version__}")
    print(f"{'corpus':<32}{'tokens':>11}{'OK':>11}{'mismatch':>10}{'rejected':>10}")
    total = [0, 0, 0, 0]
    for label, toks in (("noun stems (Nouns.lexc)", noun_stems()),
                        ("generated verb forms", verb_forms()),
                        ("UD Tamil-TTB + Tamil-MWTT", treebank_forms())):
        row = count(toks)
        total = [a + b for a, b in zip(total, row)]
        print(f"{label:<32}{row[0]:>11,}{row[1]:>11,}{row[2]:>10,}{row[3]:>10,}")
    print(f"{'total':<32}{total[0]:>11,}{total[1]:>11,}{total[2]:>10,}{total[3]:>10,}")
    return 1 if total[2] else 0


if __name__ == "__main__":
    sys.exit(main())
