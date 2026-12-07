> **Superseded.** The current text is `paper/arxiv/tlp1.tex`, which resolves the TODOs below. This file is kept as the first draft.

# TLP1: a phonemic byte encoding of Tamil whose bit fields follow the grammar

**Superseded by `paper/arxiv/tlp1.tex`; kept for reference.**

**Rough draft for arXiv** · 2026-12-06 · Ramaseshan Ramachandran

Status: first draft. Figures are from the reference codec and the tamil-grammar-silicon claims
ledger (rows `tlp1.roundtrip`, `tlp1.mismatches`, `tlp1.malformed_pct`, `inam.unicode`, `inam.tlp1`,
`tolk.pirappiyal`). Items marked **[TODO]** need work before submission.

---

## Abstract

Tamil script is an abugida, and in Unicode a consonant letter carries an implied vowel that is not
stored. As a result no single code point says whether it stands for a vowel, and the consonant classes
named by the Tamil grammatical tradition are scattered across the code chart. This paper describes TLP1,
an encoding that stores each Tamil phoneme in one byte. The byte's fields are the classes of the
tradition: category, consonant class, vowel length, and place of articulation. The order of the place
field is taken from the Piṟappiyal chapter of Tolkāppiyam, which names one place for each hard consonant
and its nasal. Class tests become a mask and a compare, and sound changes between classes become one or
two bit operations. A reference codec converts Unicode to TLP1 and back. On 1,837,644 tokens from noun
stems, generated verb forms and treebank text it gives no mismatches, and it rejects malformed input
that a morphological transducer's own round trip had accepted. The focus is practical: the
specification, the codec, and its evaluation.

*(≈190 words. [TODO] check against the arXiv and later journal limits.)*

---

## 1. Introduction

Programs that check Tamil verse, apply sandhi or split words need to ask simple questions of each
sound: is it a vowel, is the vowel long, is this consonant hard or nasal, where is it made. Unicode
Tamil does not answer these questions one code point at a time. The word மரம் *maram* is stored as
four code points, ம ர ம ், for five sounds. The *a* after each of the first two consonants is implied
by the letter and never stored, and the last code point, the pulli, exists only to remove an implied
vowel. Whether a consonant code point stands for one sound or two depends on what follows it.

Sanskrit computing met the same problem and solved it with SLP1, a transliteration that gives each
phoneme one ASCII character [Scharf and Hyman 2011]. TLP1 does the same for Tamil and adds one thing:
the bits of each byte are the grammar's own classes. A hard consonant is any byte whose top four bits
are 0100. A long vowel is any vowel byte with bit 3 set. A hard consonant and its nasal differ in one
bit.

This paper makes four contributions.

1. **A layout** (§3) in which the classes of the Tamil tradition are bit fields, with the order of the
   place field quoted from Tolkāppiyam rather than chosen.
2. **Sound changes as bit operations** (§4): hardening, nasalisation and assimilation, each one or two
   instructions, uniform over all eighteen consonants.
3. **A lossless reference codec** (§5) with one non-obvious rule: a compound seam must be recorded, or
   two different spellings collapse.
4. **An evaluation** (§6) on 1.8 million tokens with zero mismatches, and a finding: round-trip
   consistency of a morphological transducer is not the same as well-formedness.

TLP1 is a representation for analysis. It does not replace Unicode for storage or display.

## 2. Background

### 2.1 Tamil script in Unicode

The Tamil block is U+0B80–U+0BFF. Text uses independent vowel letters (அ … ஔ), consonant letters
(க … ன, and the grantha letters ஜ ஷ ஸ ஹ ஶ), dependent vowel signs (U+0BBE–U+0BCC), the pulli U+0BCD,
and the āytam ஃ. ொ, ோ and ௌ have canonical decompositions, so text must be normalised before it is
compared [Unicode Standard, ch. 12] **[TODO: cite exact version]**.

### 2.2 The classes of the tradition

Tolkāppiyam and Naṉṉūl divide the sounds (eḻuttu) into twelve vowels (uyir), five short and seven
long, and eighteen consonants (mey). The consonants form three classes (iṉam) of six: hard
(vallinam), nasal (mellinam) and medial (iṭaiyinam). The rules of sandhi are stated over these classes
and over vowel length. Naṉṉūl 227, for example, says that ல் and ள் become ற் and ட் before a hard
consonant in one construction, and ன் and ண் before a nasal.

The Piṟappiyal chapter of Tolkāppiyam describes how each sound is made. It names the consonants in
pairs, a hard consonant with its nasal, and gives the articulator the two share.

### 2.3 Related encodings

- **SLP1** gives each Sanskrit phoneme one ASCII letter, and is used in Sanskrit computational tools
  [Scharf and Hyman 2011]. Its letters are not organised as bit fields.
- **WX** notation does the same for several Indian languages [Bharati et al. 1995] **[TODO: confirm
  Tamil coverage]**.
- **ISO 15919** is a standard romanisation of Indic scripts. It is one-to-one but not one character per
  phoneme for Tamil, and it is meant for readers.
- **TSCII** and other older Tamil encodings are glyph-based. **[TODO: one sentence with a citation.]**

Work on tokenizers for Indian languages bears on why a phonemic layer matters. BHARATI finds the
Dravidian languages the hardest of seven to compress with SentencePiece [Kumaresan et al. 2026].
MorphTok segments before BPE [Brahma et al. 2025]. For Sanskrit verse, Pingala reports that writing
the text in SLP1 rather than Devanagari raised metrical alignment by 46% [Jagadeeshan et al. 2026],
which is evidence in a neighbouring language that a phonemic encoding helps a model with metre.

**[TODO] Search for Tamil phonemic encodings in INFITT proceedings and in the Tamil speech literature
(phone sets for ASR/TTS), and compare.**

## 3. The layout

Each byte has a two-bit category in bits 7–6: 00 vowel, 01 consonant, 10 extra (āytam and grantha),
11 control (boundaries).

```
bit        7 6 | 5 4 | 3 | 2 1 0
vowel      0 0 | 0 0 | L | q q q
consonant  0 1 | c c | 0 | p p p
```

**Vowels.** The quality field numbers *a i u e o ai au* from 0 to 6, and bit 3 is length. So உ *u*
is 0x02 and ஊ *ū* is 0x0A: they differ only in bit 3. *ai* and *au* are long only.

**Consonants.** The class field is 00 hard, 01 nasal, 10 medial. The place field runs velar, palatal,
retroflex, dental, labial, alveolar:

| | velar | palatal | retroflex | dental | labial | alveolar |
|---|---|---|---|---|---|---|
| hard 0x40–45 | க் | ச் | ட் | த் | ப் | ற் |
| nasal 0x50–55 | ங் | ஞ் | ண் | ந் | ம் | ன் |
| medial 0x60–65 | ழ் | ய் | ள் | ர் | வ் | ல் |

**The place field is quoted.** Piṟappiyal 7, 8, 9, 11, 15 and 12 name the pairs க ங, ச ஞ, ட ண, த ந,
ப ம and ற ன, each with one articulator. Verse 7 reads *kakāra ṅakāra mutaṉā vaṇṇam*: "k and ṅ: the
root of the tongue against the palate". In TLP1 each pair shares one place value, and the six pairs use
the six values once each. A test checks this mechanically.

**Medials.** The tradition lists the medials in an order that is not a place order. TLP1 puts ள் and ல்
at the places of the consonants they alternate with (retroflex and alveolar), and ய் and வ் at their own
places. ழ் and ர் fill the two remaining slots. Those two values are arbitrary, and no operation reads
them. With this choice the place field is phonetically right for 16 of the 18 consonants.

**Extra and control.** The āytam is 0x80, the grantha letters 0x90–0x94. Control bytes mark a morpheme
boundary (0xC0), a word boundary (0xC1) and a compound seam (0xC2).

## 4. Classes as masks, sound changes as bit operations

The class tests are single masks:

```
is_vowel(b)   (b & 0xC0) == 0x00        is_hard(b)    (b & 0xF0) == 0x40
is_long(b)    is_vowel(b) && (b & 0x08)  is_nasal(b)   (b & 0xF0) == 0x50
place(b)      b & 0x07                   is_medial(b)  (b & 0xF0) == 0x60
```

None of the three consonant classes is a contiguous range of Unicode code points (0 of 3); each is one
TLP1 mask (3 of 3).

Sound changes between classes keep the place and replace the class:

```
harden(c)        (c & 0x07) | 0x40
nasalize(c)      (c & 0x07) | 0x50
assimilate(n, f) (n & ~0x07) | (f & 0x07)
```

*Example.* மரம் + கள் gives மரங்கள் "trees": the ம் takes the place of the following க். In TLP1,
`assimilate(0x54, 0x40) = 0x50`, which is ங். A finite-state analyser written over Unicode cannot say
"change this nasal's place", so ThamizhiMorph's source deletes the ம் and stores the plural suffix
spelled ங்கள் for this case [Sarveswaran et al. 2021]. **[TODO: quote rule R12 exactly, with file and
line.]**

**Computing is not licensing.** The mask computes an assimilated nasal for all six places. The grammar
licenses fewer: in noun forms only ம் assimilates, and கண் + கள் is கண்கள், not *கங்கள். A rule system
on TLP1 must still state which applications are licensed. TLP1 makes the rules short; it does not make
them true.

## 5. Conversion

The encoder normalises to NFC and reads left to right. A consonant letter emits its byte, then the
byte of a following vowel sign, nothing if a pulli follows, or 0x00 for the implied *a*. An independent
vowel emits its byte. Whitespace emits 0xC1. Anything else is rejected: punctuation, digits, Latin, and
malformed Tamil such as a vowel sign with no consonant. There is no pass-through category, so damaged
text cannot enter unnoticed.

**The compound seam.** Well-formed Tamil writes a vowel inside a word as a sign. An independent vowel
letter right after a consonant therefore marks a joint where sandhi has not been applied: ஆண்ஆட்சி, as
against the sandhi form ஆணாட்சி. A first encoder that ignored this mapped both to the same bytes. The
round trip found 92 such unsegmented compounds in one lexicon. The encoder now emits 0xC2 before such a
vowel, and the decoder uses it to restore the independent letter.

The decoder inverts the encoder. A consonant byte followed by a vowel byte becomes a letter with a
sign; a consonant byte not followed by a vowel gets a pulli; a vowel byte with no consonant before it
becomes an independent letter.

## 6. Evaluation

### 6.1 Lossless on well-formed text

| Corpus | Tokens | Round trip OK | Mismatches | Rejected |
|---|---:|---:|---:|---:|
| Noun stems, ThamizhiMorph lexicon | 44,197 | 44,076 | 0 | 121 |
| Generated verb forms, ThamizhiMorph | 1,780,404 | 1,689,283 | 0 | 91,121 |
| UD Tamil treebank tokens [Ramasamy and Žabokrtský 2012] **[TODO: MWTT citation]** | 13,043 | 11,220 | 0 | 1,823 |
| **Total** | **1,837,644** | | **0** | |

Every token that encodes comes back identical to its NFC form.

### 6.2 What was rejected

The rejections are informative. In the noun stems they are encoding damage from an older conversion
(digits and brackets inside words). In the treebank they are punctuation and digits, as expected for
running text. In the generated verb forms they are orphan vowel signs and orphan pulli, such as a
doubled ு or a pulli with no letter under it.

### 6.3 Round-trip consistency is not well-formedness

The generated verb forms had passed the transducer's own round trip: analyse a surface, generate from
the analysis, and get the same surface back. Of the 1,339,024 surfaces that passed that check,
40,143 (3.00%) are not well-formed Tamil, and TLP1 rejects them. The transducer is self-consistent, so
its round trip cannot catch them. The two checks are independent, and a gold set should be filtered by
both.

### 6.4 The place field

All six Piṟappiyal pairs share one place value in TLP1, and the six values are each used once (6 of 6).

## 7. A lesson from the first layout

The first layout numbered the medials in the tradition's list order. Nasalisation as `b | 0x10` then
worked for hard consonants and failed for ல், giving the byte 0x72, which is not a sound. The error was
found by deriving two forms that Naṉṉūl 327 licenses; the 1.8 million corpus tokens had not exercised
the case. Hardening under Naṉṉūl 227 hit the same problem independently. The second layout moved ல் and
ள் to the places of the sounds they alternate with, and both operations became uniform. A rule from the
grammar was a better test of the encoding than a large corpus.

## 8. Uses

TLP1 underlies two systems described elsewhere. **[TODO: cite the report or preprint.]**

- **Verse.** A finite automaton for the veṇpā metre reads TLP1: a short vowel is a vowel byte with bit 3
  clear, a long vowel one with bit 3 set, a bare consonant any consonant byte. It accepts 1,328 of the
  1,330 couplets of the Tirukkuṟaḷ.
- **Nouns.** The sandhi rules of a noun grammar are written over TLP1 classes. The juncture function
  compiles to a small logic circuit, which is possible because each test is a few bits.

A proposed use is tokenization for language models: units that respect phoneme and class boundaries,
in place of subwords cut by frequency over Unicode. That has not been tested. **[TODO: run the
tokenizer comparison before submission, or state it as future work.]**

## 9. Limitations and open questions

- **Grantha** letters are outside the class fields, so class rules cannot match them.
- **ஐ and ஔ** are single long vowels; rules that need their second part would need another choice.
- **The shortened ஐ** of prosody has no byte. One verse engine uses the unassigned 0x05 for it, which
  the specification should either adopt or forbid.
- **Phonemic, not phonetic.** Voicing and other predictable variation are not encoded.
- **One language.** The place field follows the five Sanskrit stop rows plus the Tamil alveolar, so the
  layout may extend to other Indian scripts. That is not shown here.

## 10. Availability

Specification, reference codec and tests: https://github.com/Ramaseshanr/TLP1, archived as **[TODO: Zenodo DOI]**.
Code under the Apache License 2.0; specification and paper under CC BY 4.0. The corpus figures were
produced by `tools/validate_tlp1.py` in tamil-grammar-silicon at commit
a84ad27ece60147b674462880068e2d40c003896; the corpora themselves are not redistributed.

## References

- Bharati, A., Chaitanya, V., and Sangal, R. (1995). *Natural Language Processing: A Paninian
  Perspective*. Prentice Hall of India. **[TODO: confirm WX description]**
- Brahma, M., Karthika, N. J., Singh, A., Adiga, D., Bhate, S., Ramakrishnan, G., Saluja, R., and
  Desarkar, M. S. (2025). MorphTok: morphologically grounded tokenization for Indian languages.
  Tokenization Workshop (TokShop), ICML 2025. arXiv:2504.10335.
- ISO 15919:2001. Transliteration of Devanagari and related Indic scripts into Latin characters.
- Jagadeeshan, M. B., Singh, A., Sahith, N. C., Krishna, A., and Goyal, P. (2026). Pingala:
  prosody-aware decoding for Sanskrit poetry generation. arXiv:2603.24413.
- Kumaresan, P., Muruganantham, P., Rajendran, L., and Sivasubramani, S. (2026). BHARATI:
  morphology-aware tokenizers for classical Indian languages with subword fertility analysis.
  arXiv:2607.23319.
- Ramasamy, L., and Žabokrtský, Z. (2012). Prague dependency style treebank for Tamil. LREC 2012.
- Sarveswaran, K., Dias, G., and Butt, M. (2021). ThamizhiMorph: a morphological parser for the Tamil
  language. *Machine Translation* 35, 37–70.
- Scharf, P. M., and Hyman, M. D. (2011). *Linguistic Issues in Encoding Sanskrit*. Motilal
  Banarsidass.
- The Unicode Consortium. *The Unicode Standard*, chapter 12, South and Central Asia-I. **[TODO:
  version]**
- Primary texts: Tolkāppiyam, Eḻuttatikāram (Iḷampūraṇar edition); Naṉṉūl. **[TODO: editions as in the
  report.]**
