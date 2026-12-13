# Changelog

## 1.3.0-draft (2026-12-13)
- TLP1 now encodes every character of a text, not only the letters: ZWNJ, whitespace and line breaks
  (C3–C7), the sixteen commonest punctuation marks (D0–DF), Arabic and Tamil digits and ௰ ௱ ௲
  (E0–FC), page escapes (CC–CF) for the Tamil Supplement block, ௐ and ௳–௺, other punctuation and
  symbols, and other whitespace and format characters, and a foreign escape (CA 3 bytes, CB 5 bytes)
  for any other character outside the Tamil blocks. Spec §4.5–§4.7.
- Damaged Tamil is still rejected: orphan vowel signs and pulli, U+0B82, U+0BD7 alone, and unassigned
  code points of the Tamil blocks never pass through the foreign escape. `has_foreign()` finds text
  with foreign characters.
- `normalize()`: NFC, then ஶ்ரீ is folded to ஸ்ரீ, and a middle dot between a Tamil letter and a Tamil
  consonant is folded to ஃ (older digital texts typed it for the āytam). Round trips compare with it.
- The morpheme boundary C0 keeps its byte but no longer stands for `^`; `encode`/`decode` take
  `morph_marker="^"` for the old reading. `^` is now an ordinary character, `CE F3`.
- All new bytes, escape trails included, have bits 7–6 = 11, so they are never taken for a sound.
  No sound byte changes.
- **Changes for existing text:** 1.2 wrote every whitespace character as C1; 1.3 writes C1 for U+0020
  only. 1.2 byte strings still decode, with C0 now giving nothing unless a marker is passed.
- New tests (`tests/test_tlp13.py`, 28) round-trip every added character alone and in context, check
  the Tamil and Tamil Supplement blocks code point by code point, check every single byte and escape
  is assigned or rejected, and cover the foreign escape, the folds and the morpheme boundary.
- The decoder raises `TLP1Error` (not `KeyError`) for the unassigned vowel bytes 05, 06, 07 and 0F.
- New `tools/validate_text.py` round-trips whole files of running text; `tools/reproduce_table2.py`
  and `tools/validate_corpus.py` compare against `normalize()`.
- The paper is unchanged and describes 1.2.

## 1.2.2-draft (2026-12-07)
- Paper: plainer wording in the abstract, introduction and body; "Draft" removed from the date line;
  a short statement on the use of AI tools, as arXiv asks. Rebuilt PDF.
- Specification: plainer wording in §2, §5 and §10. No change to the encoding or the code.

## 1.2.1-draft (2026-12-07)
- The built paper, `paper/arxiv/tlp1.pdf`, is now in the repository and the archive.
- Plainer wording in a few places in the paper and the specification. No change to the encoding or
  the code.
- README: the example bytes are now the 1.2 values (ர் is 67, not 63).

## 1.2.0-draft (2026-12-07)
- ழ் moves from 60 to 66 and ர் from 63 to 67, places outside the stop scale. Piṟappiyal 13 names the
  two together (tongue tip raised, stroking the palate); 1.1 had put them in the empty velar and dental
  slots. 60 and 63 are retired. **Incompatible with 1.1 for text with ழ or ர.**
- `harden`, `nasalize` and `assimilate` reject a result with no assigned byte (1.1 turned ழ் into க்).
- Spec and paper: verse texts in Tamil, the Siddhāntakaumudī statements in Devanagari; the spec is
  normative and `tests/test_paper.py` checks the paper's values against the codec.
- `tools/fetch_corpora.sh` and `tools/reproduce_table2.py` reproduce the round-trip table from public
  corpora at pinned commits; figures unchanged with 1.2.
- Paper: Noto Serif Devanagari (OFL) added for the Sanskrit lines.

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
