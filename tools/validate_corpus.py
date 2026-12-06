#!/usr/bin/env python3
"""Round-trip a corpus through TLP1 and report mismatches and rejections.

    python3 tools/validate_corpus.py words.txt [more.txt ...]
    python3 tools/validate_corpus.py --conllu ta_ttb-ud-train.conllu ...

A plain file has one token per line (a tab-separated file is read from its
first column). With --conllu the FORM column of a CoNLL-U file is read.

A token counts as:
  OK          decode(encode(t)) equals the NFC form of t
  MISMATCH    it encodes but does not come back the same (should be zero)
  REJECTED    it contains something TLP1 cannot represent: punctuation,
              digits, Latin, or malformed Tamil such as an orphan vowel sign

The figures in the specification (1,837,644 tokens, 0 mismatches) came from
tools/validate_tlp1.py in tamil-grammar-silicon at the commit recorded in
spec/SOURCE_COMMIT, over noun stems, ThamizhiMorph generated verb forms and the
UD Tamil treebanks. Those corpora are not redistributed here.
"""
import argparse
import collections
import pathlib
import sys
import unicodedata

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
import tlp1  # noqa: E402


def tokens(path, conllu):
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        cols = line.split("\t")
        if conllu:
            if len(cols) > 1 and cols[0].isdigit():
                yield cols[1]
        else:
            yield cols[0].strip()


def check(label, toks):
    ok = bad = rej = 0
    reasons, samples = collections.Counter(), collections.defaultdict(list)
    for t in toks:
        if not t:
            continue
        try:
            back = tlp1.decode(tlp1.encode(t))
        except tlp1.TLP1Error as e:
            rej += 1
            r = str(e).split(" at ")[0]
            reasons[r] += 1
            if len(samples[r]) < 3:
                samples[r].append(t)
            continue
        if back == unicodedata.normalize("NFC", t):
            ok += 1
        else:
            bad += 1
            if len(samples["MISMATCH"]) < 5:
                samples["MISMATCH"].append(f"{t} -> {back}")
    total = ok + bad + rej
    print(f"\n=== {label}")
    print(f"  tokens    {total:,}")
    print(f"  OK        {ok:,} ({100 * ok / max(total, 1):.2f}%)")
    print(f"  MISMATCH  {bad:,}")
    print(f"  REJECTED  {rej:,}")
    for r, c in reasons.most_common(6):
        print(f"    {c:>8,}  {r}   e.g. {', '.join(samples[r])}")
    for s in samples["MISMATCH"]:
        print(f"    mismatch: {s}")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--conllu", action="store_true")
    a = ap.parse_args()
    fails = sum(check(f, tokens(f, a.conllu)) for f in a.files)
    print(f"\nTOTAL MISMATCHES: {fails:,}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
