# TLP1: Tamil Linear Phonemic encoding

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24912177.svg)](https://doi.org/10.5281/zenodo.24912177)

TLP1 stores Tamil text as one byte per phoneme. The bits of each byte are the sound classes of the Tamil
grammatical tradition: vowel or consonant, short or long, hard, nasal or medial, and place of
articulation. A class test is a mask and a compare; a sound change between classes is one or two bit
operations.

Since version 1.3 the other characters of Tamil text have bytes too: whitespace and line breaks,
punctuation, Arabic and Tamil numerals, and the signs and fractions of the Tamil Supplement block,
and any other character is carried by its code point in a foreign escape. They all have bits 7–6 = 11,
the category that holds no sound. Damaged Tamil, such as a vowel sign with no consonant, is rejected.

```
மரம்     54 00 67 00 54          m a r a m
மரங்கள்   54 00 67 00 50 40 00 62   ம் + க -> ங் is (0x54 & ~7) | (0x40 & 7) = 0x50
```

## Contents

| Path | What |
|---|---|
| `spec/TLP1.md` | The specification, version 1.3 (draft) |
| `src/tlp1/` | Reference codec: `encode`, `decode`, `roundtrip`, class tests and operations |
| `tests/test_tlp1.py` | Round trip, rejection, layout and Piṟappiyal checks |
| `tests/test_tlp13.py` | Whitespace, punctuation, numerals, Tamil signs and the Tamil Supplement (added in 1.3) |
| `tests/test_paper.py` | Checks the byte values, masks and operations printed in the paper against the codec |
| `tools/validate_corpus.py` | Round-trip any token list or CoNLL-U file |
| `tools/validate_text.py` | Round-trip whole files of running text and list the characters not encoded |
| `tools/fetch_corpora.sh`, `tools/reproduce_table2.py` | Fetch the three corpora at pinned commits and reproduce the round-trip table |
| `paper/arxiv/` | The paper: LaTeX source for arXiv (`make`, `make arxiv`) and the built PDF, `tlp1.pdf` |

## Use

```bash
python3 src/tlp1/codec.py மரம் தமிழ்
```

```python
import tlp1
b = tlp1.encode("மரங்கள்")
tlp1.decode(b)          # 'மரங்கள்'
```

Tests:

```bash
python3 tests/test_tlp1.py
python3 tests/test_tlp13.py
```

## Origin

TLP1 was developed in [tamil-grammar-silicon](https://github.com/Ramaseshanr/tamil-grammar-silicon)
(`spec/TLP1.md`, `tools/tlp1.py`). The codec here started as that file at the commit in
`spec/SOURCE_COMMIT` (version 1.0). Version 1.1 changed the grantha bytes and 1.2 the bytes of ழ் and ர், so it is no longer identical. The corpus figures in the specification were measured there.

## Licence

Code: Apache License 2.0 (`LICENSE`). Specification and paper: CC BY 4.0 (`LICENSE-docs`).

## Citing

Cite TLP1 as archived on Zenodo, [doi:10.5281/zenodo.24912177](https://doi.org/10.5281/zenodo.24912177) (all versions). `CITATION.cff` has the details.

The paper is a separate Zenodo preprint: Ramachandran, R. (2026). *TLP1: a phonemic byte encoding of
Tamil whose bit fields follow the grammar.* [doi:10.5281/zenodo.24918658](https://doi.org/10.5281/zenodo.24918658) (all versions).
