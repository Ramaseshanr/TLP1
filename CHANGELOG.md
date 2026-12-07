# Changelog

## Unreleased
- Paper states that `spec/TLP1.md` is normative and the paper follows it.
- New `tests/test_paper.py`: reads Table 1, the vowel, āytam and grantha bytes, the class masks, the
  three sound-change formulas and the assimilation example from `paper/arxiv/tlp1.tex`, and checks them
  against the codec.

## 1.1.0-draft (2026-12-07)
- Grantha consonants get real place values on the consonant place scale, from the Sanskrit phonetic
  tradition (Siddhāntakaumudī): ஜ = 91 (stop, palatal); ஹ ஶ ஷ ஸ = A0 A1 A2 A3 (fricatives, places 0–3).
  The 1.0 values 90–94 are retired. **Incompatible with 1.0 for text with grantha letters.**
- New predicates `is_grantha` and `is_consonantal`. `harden`, `nasalize` and `assimilate` now reject
  bytes that are not consonants (1.0 turned ஜ into க் under `harden`).
- Fix: the compound seam (C2) is recorded after a grantha consonant too; 1.0 decoded ஜ்அ as ஜ.
- Tests: 17 (was 11).

## 1.0.0-draft (2026-12-06)
- Standalone specification (`spec/TLP1.md`), rewritten from draft 2. Byte values unchanged.
- Conformance section; the unassigned byte 05 recorded as an open issue.
- Reference codec copied from tamil-grammar-silicon at a84ad27 (`src/tlp1/codec.py`).
- Tests (`tests/test_tlp1.py`) and a corpus validator that takes file paths (`tools/validate_corpus.py`).
- Draft paper (`paper/draft.md`), then converted to LaTeX for arXiv (`paper/arxiv/`).
