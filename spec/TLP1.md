# TLP1: Tamil Linear Phonemic encoding

**Specification, version 1.2 (draft)** · 2026-12-07
Previous: 1.1 (draft, 2026-12-07); 1.0 (draft, 2026-12-06); draft 2 (2026-10-16) and draft 1 (2026-09-29), in tamil-grammar-silicon (`spec/TLP1.md`).
Reference implementation: `src/tlp1/codec.py`. Tests: `tests/test_tlp1.py`.

The key words MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119.

---

## 1. Scope

TLP1 encodes Tamil text as a sequence of bytes, one byte per phoneme. The bit fields of each byte
follow the sound classes of the Tamil grammatical tradition, so that a test for a class is a mask and a
compare, and a sound change between classes is one or two bit operations.

TLP1 is an internal representation for programs that analyse, check or generate Tamil. It is not a
replacement for Unicode in storage or display. Text enters TLP1 from Unicode and leaves it as Unicode.

TLP1 is **phonemic, not phonetic**. Tamil script does not mark voicing: க is [k], [g], [x] or [h]
depending on position. That variation is predictable from context, so it belongs to a later
realisation step and is not encoded.

## 2. Why not Unicode

Tamil script is an abugida. In Unicode:

- A consonant letter carries an implied vowel *a* that is not stored. மரம் *maram* is four code points,
  ம ர ம ், for five sounds, *m a r a m*.
- The pulli ் (U+0BCD) removes the implied vowel. A vowel sign (U+0BBE–U+0BCC) replaces it.
- So whether a code point stands for one sound or two depends on the code point after it, and no code
  point alone shows whether a vowel is present.
- The grammar's consonant classes are not ranges of code points. The six hard consonants are
  U+0B95, U+0B9A, U+0B9F, U+0BA4, U+0BAA and U+0BB1, interleaved with the nasals; ற sits among the
  medials.

TLP1 stores each sound in one byte, and each class is a bit field.

## 3. Inventory

| Group | Count | Letters |
|---|---|---|
| Vowels (uyir) | 12 | அ ஆ இ ஈ உ ஊ எ ஏ ஐ ஒ ஓ ஔ |
| Consonants (mey) | 18 | 6 hard (vallinam), 6 nasal (mellinam), 6 medial (iṭaiyinam) |
| Āytam | 1 | ஃ |
| Grantha (loan consonants) | 5 | ஜ ஷ ஸ ஹ ஶ |

The classical inventory, 12 + 18 + 1 = 31 sounds, would fit in five bits. TLP1 uses eight so that the
grammar's classes are fields.

## 4. Byte layout

```
bit        7 6 | 5 4 | 3 | 2 1 0
vowel      0 0 | 0 0 | L | q q q     L = length (0 short, 1 long), qqq = quality
consonant  0 1 | c c | 0 | p p p     cc = class, ppp = place
extra      1 0 | s s | 0 | p p p     ss = series (00 āytam, 01 grantha stop, 10 grantha fricative), ppp = place
control    1 1 | ...                 boundaries
```

Bits 7–6 are the **category**: `00` vowel, `01` consonant, `10` extra, `11` control.

### 4.1 Vowels

Quality `qqq`: *a* 0, *i* 1, *u* 2, *e* 3, *o* 4, *ai* 5, *au* 6. Bit 3 is length.

| | அ a | ஆ ā | இ i | ஈ ī | உ u | ஊ ū | எ e | ஏ ē | ஒ o | ஓ ō | ஐ ai | ஔ au |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| byte | 00 | 08 | 01 | 09 | 02 | 0A | 03 | 0B | 04 | 0C | 0D | 0E |

A long vowel is its short partner with bit 3 set. ஐ and ஔ are long only. Bytes 05, 06, 07 and 0F are
unassigned (see §10, item 3).

### 4.2 Consonants

Class `cc`: `00` hard, `01` nasal, `10` medial. Bit 3 is 0. Place `ppp`: 0–5 are the six stop
places; 6 and 7 are outside the stop scale.

| Class | 0 velar | 1 palatal | 2 retroflex | 3 dental | 4 labial | 5 alveolar | 6, 7 (Piṟappiyal 13) |
|---|---|---|---|---|---|---|---|
| hard `40–45` | க் k | ச் c | ட் ṭ | த் t | ப் p | ற் ṟ | — |
| nasal `50–55` | ங் ṅ | ஞ் ñ | ண் ṇ | ந் n | ம் m | ன் ṉ | — |
| medial | — | ய் y `61` | ள் ḷ `62` * | — | வ் v `64` | ல் l `65` * | ழ் ḻ `66`, ர் r `67` |

A hard consonant and its nasal share their place bits. `60` and `63` are unassigned.

\* ள் and ல் sit at the places of the consonants they alternate with (ள் with ட்/ண், ல் with ற்/ன்).
ய் and வ் are at their own places.

ழ் and ர் are not made at any of the six stop places. Piṟappiyal 13 names them together:

> நுனி நா அணரி அண்ணம் வருட / ரகார ழகாரம் ஆயிரண்டும் பிறக்கும்.
> *nuṉi nā aṇari aṇṇam varuṭa / rakāra ḻakāram āyiraṇṭum piṟakkum.*
> "With the tip of the tongue raised and stroking the palate, the two, r and ḻ, are made."

They take places 6 and 7. Both values stand for that one place; the two values only keep the bytes
apart. No hard consonant or nasal exists at places 6 and 7 (§8). Version 1.1 put ழ் at `60` (velar) and
ர் at `63` (dental), only because those slots were free; those values are retired.

### 4.3 Extra and control

| Byte | Meaning |
|---|---|
| 80 | ஆய்தம் ஃ |
| 91 | ஜ *j*, grantha stop, palatal |
| A0 A1 A2 A3 | ஹ *h*, ஶ *ś*, ஷ *ṣ*, ஸ *s*: grantha fricatives, at places 0–3 |
| C0 | morpheme boundary |
| C1 | word boundary |
| C2 | compound seam (§6.3) |

Every byte not listed in §4 is unassigned. A decoder MUST reject it. In particular 90, 92, 93 and 94,
the grantha values of version 1.0, are retired. க்ஷ is encoded as க் followed by ஷ: `40 A2`.

### 4.4 Grantha places

The grantha consonants have the same place field as the native ones, so `place(b)` means the same thing
for every consonant byte. Their places are the ones the Sanskrit phonetic tradition gives, as
the Siddhāntakaumudī states them:

| Statement | Says | Letters | ppp |
|---|---|---|---|
| अकुहविसर्जनीयानां कण्ठः *a-ku-ha-visarjanīyānāṃ kaṇṭhaḥ* | *a*, the k-row, *h* and visarga are throat sounds | ஹ | 0 (with க) |
| इचुयशानां तालु *i-cu-ya-śānāṃ tālu* | *i*, the c-row, *y* and *ś* are palatal | ஜ, ஶ | 1 (with ச) |
| ऋटुरषाणां मूर्धा *ṛ-ṭu-ra-ṣāṇāṃ mūrdhā* | *ṛ*, the ṭ-row, *r* and *ṣ* are retroflex | ஷ | 2 (with ட) |
| ऌतुलसानां दन्ताः *ḷ-tu-la-sānāṃ dantāḥ* | *ḷ*, the t-row, *l* and *s* are dental | ஸ | 3 (with த) |

The stop ஜ is in series 01 and the four fricatives (*ūṣman*) in series 10, so "is a grantha fricative"
is the mask `(b & 0xF0) == 0xA0`. Within series 10 the bytes run in place order, A0 to A3. Place 0 for
ஹ is the throat, which the tradition groups with the velar row; it is not a velar articulation.

## 5. Where the place order comes from

TLP1 takes the order of the place field from the tradition. Tolkāppiyam, Eḻuttatikāram,
Piṟappiyal, names one pair of consonants per nūṟpā and the articulator the pair shares:

| Nūṟpā | Text (Project Madurai) | Pair | Articulator named | ppp |
|---|---|---|---|---|
| 7 | ககார ஙகாரம் முதல் நா அண்ணம். | க ங | root of the tongue, palate | 0 |
| 8 | சகார ஞகாரம் இடை நா அண்ணம். | ச ஞ | middle of the tongue, palate | 1 |
| 9 | டகார ணகாரம் நுனி நா அண்ணம். | ட ண | tip of the tongue, palate | 2 |
| 11 | அண்ணம் நண்ணிய பல் முதல் மருங்கில் / நா நுனி பரந்து மெய் உற ஒற்ற / தாம் இனிது பிறக்கும் தகார நகாரம். | த ந | tongue tip spread, at the root of the teeth | 3 |
| 15 | இதழ் இயைந்து பிறக்கும் பகார மகாரம். | ப ம | the lips meeting | 4 |
| 12 | அணரி நுனி நா அண்ணம் ஒற்ற / றஃகான் னஃகான் ஆயிரண்டும் பிறக்கும். | ற ன | raised tongue tip pressing the palate | 5 |
| 13 | நுனி நா அணரி அண்ணம் வருட / ரகார ழகாரம் ஆயிரண்டும் பிறக்கும். | ர ழ | tongue tip raised, stroking the palate | 6, 7 (§4.2) |

Naṉṉūl 79 states the first three in one verse. Each pair shares one place value, and the six pairs use
the six values once each. `tests/test_tlp1.py` checks this.

## 6. Conversion from Unicode

### 6.1 Normalisation

The input MUST be converted to Unicode NFC first. So ொ entered as ெ + ா is read as one sign.

### 6.2 Letters

Read left to right.

1. A consonant letter (or grantha letter) emits its consonant byte. Then:
   - if a pulli follows, consume it and emit nothing more;
   - if a vowel sign follows, consume it and emit that vowel's byte;
   - otherwise emit 00 (the implied *a*).
2. An independent vowel letter emits its vowel byte (see §6.3 first).
3. ஃ emits 80.
4. A whitespace character emits C1.
5. Anything else MUST be rejected. In particular: a vowel sign or a pulli with no consonant before it,
   digits, punctuation and Latin letters.

TLP1 has no pass-through category. A caller that has running text MUST split off non-Tamil tokens
before encoding. A pass-through would let damaged text in without notice.

### 6.3 The compound seam

Well-formed Tamil writes a vowel inside a word as a sign. An independent vowel letter directly after a
consonant, native or grantha, therefore marks a joint across which the sandhi has not been applied, as in ஆண்ஆட்சி against
ஆணாட்சி. The encoder MUST emit C2 before such a vowel. Without it the two spellings get the same bytes
and the encoding is not lossless.

### 6.4 Morpheme boundaries

C0 is not produced from ordinary text. Analysers MAY insert it. The reference codec reads and writes it
as `^`, the morpheme boundary of the foma sources it was first used with.

## 7. Conversion to Unicode

1. A consonant byte followed by a vowel byte becomes the consonant letter with that vowel's sign, or the
   bare letter if the vowel is 00.
2. A consonant byte not followed by a vowel byte becomes the letter with a pulli.
3. A vowel byte not preceded by a consonant byte becomes the independent vowel letter.
4. 80 becomes ஃ; C1 becomes a space; C2 is dropped (it only forces rule 3 for the next vowel).

For every input accepted by §6, decoding the bytes gives back the NFC form of the input.

## 8. Operations

With `b` a byte:

```
is_vowel(b)      (b & 0xC0) == 0x00
is_consonant(b)  (b & 0xC0) == 0x40
is_long(b)       is_vowel(b) and (b & 0x08)
is_hard(b)       (b & 0xF0) == 0x40
is_nasal(b)      (b & 0xF0) == 0x50
is_medial(b)     (b & 0xF0) == 0x60
is_grantha(b)    (b & 0xC0) == 0x80 and (b & 0x30) in {0x10, 0x20}
is_consonantal(b) is_consonant(b) or is_grantha(b)
place(b)         b & 0x07                  for any consonantal byte

lengthen(v)      v | 0x08
shorten(v)       v & ~0x08
harden(c)        (c & 0x07) | 0x40       keep the place, make it hard
nasalize(c)      (c & 0x07) | 0x50       keep the place, make it nasal
assimilate(n,f)  (n & ~0x07) | (f & 0x07) give n the place of f
```

`harden`, `nasalize` and `assimilate` are defined on consonantal bytes only, native or grantha, and an
implementation MUST reject any other byte. It MUST also reject a result that is not an assigned byte:
there is no hard consonant or nasal at places 6 and 7, so `harden(ழ்)`, `nasalize(ர்)` and
`assimilate(ம், ழ்)` are errors. (Earlier versions did not say this: the 1.0 codec turned ஜ into க்
under `harden`, and the 1.1 codec turned ழ் into க்.) On a grantha byte they give the native consonant at the same place:
`harden(ஜ) = ச்`, `harden(ஷ) = ட்`, `harden(ஸ) = த்`, `harden(ஹ) = க்`.

Example: ம் + க in மரம் + கள். `assimilate(0x54, 0x40) = 0x50` = ங், giving மரங்கள்.

**The operations do not decide which changes are allowed.** Loan adaptation shows this: ஷ becoming ட, as in
விஷம் and விடம், is the homorganic change; ஸ usually becomes ச, as in ஸபை and சபை, which is not. The mask computes six results for assimilation,
one per place. The grammar licenses fewer. In noun forms only ம் assimilates: கண் + கள் is கண்கள், not
*கங்கள். A rule system built on TLP1 MUST say which applications are licensed and where the licence
comes from.

## 9. Conformance

An encoder conforms if, for every Unicode string, it either rejects the string or produces the bytes
§6 defines. A decoder conforms if it produces the string §7 defines and rejects unassigned bytes.

Measured with the reference codec of version 1.2: `sh tools/fetch_corpora.sh`, then
`python3 tools/reproduce_table2.py`. The corpora are fetched at pinned commits and are not
redistributed. Version 1.0 gave the same figures (tamil-grammar-silicon, `tools/validate_tlp1.py`,
commit in `SOURCE_COMMIT`):

| Corpus | Tokens | Round trip OK | Mismatches | Rejected |
|---|---:|---:|---:|---:|
| Noun stems (ThamizhiMorph `Nouns.lexc`) | 44,197 | 44,076 | 0 | 121 |
| Generated verb forms (ThamizhiMorph) | 1,780,404 | 1,689,283 | 0 | 91,121 |
| UD Tamil-TTB and Tamil-MWTT tokens | 13,043 | 11,220 | 0 | 1,823 |
| **Total** | **1,837,644** | | **0** | |

The rejections are damaged or non-Tamil tokens: encoding damage in stems, orphan vowel signs and
orphan pulli in generated verbs, punctuation and digits in the treebank.

## 10. Open issues

1. **Grantha.** Since 1.1 the five loan consonants have real places (§4.4), but they stay outside the
   native class fields: no vallinam, mellinam or iṭaiyinam test matches them, which is right for
   classical Tamil. Whether modern text should treat ஜ as a palatal stop for some rules is open.
   Voicing, which distinguishes ஜ from ச, is not encoded (§1).
2. **ஐ and ஔ** are single long vowels, following Tolkāppiyam. A sandhi rule that needs their second part
   (the *i* or *u*) cannot read it from the byte.
3. **The shortened ஐ** (aikāra kuṟukkam), which prosody counts as short, has no byte. One downstream
   prosody engine uses the unassigned 05 for it. A future version should either assign 05 to it or
   keep such readings out of the encoding.
4. **Bit 3 of a consonant byte** is unused. A candidate use is a doubling flag, so that க்க is one byte.
5. **Other scripts.** The place field follows the five stop rows of Sanskrit phonetics plus the Tamil
   alveolar. Whether one layout can serve Malayalam, Telugu, Kannada and Devanagari is open.

## 11. Version history

- **1.2 (draft), 2026-12-07.** ழ் moves from 60 to 66 and ர் from 63 to 67, places outside the stop
  scale, because Piṟappiyal 13 makes them at neither the velar nor the dental place. 60 and 63 are
  retired. Operations reject a result with no assigned byte. Not compatible with 1.1 for any text
  containing ழ or ர.
- **1.1 (draft), 2026-12-07.** Grantha consonants get real place values, from the Sanskrit phonetic
  tradition, in two series: ஜ 91; ஹ ஶ ஷ ஸ A0–A3. The 1.0 values 90–94 are retired. Operations reject
  non-consonants. The compound seam is also recorded after a grantha consonant (1.0 decoded ஜ்அ as ஜ).
  Not compatible with 1.0 for text containing grantha letters.
- **1.0 (draft), 2026-12-06.** This document. Same byte values as draft 2. Rewritten as a standalone
  specification; conformance (§9) and the unassigned 05 (§10.3) added.
- **Draft 2, 2026-10-16.** Medials placed on the same place scale as the other classes, so that
  `harden` and `nasalize` work for every consonant. Draft 1 numbered the medials in list order;
  nasalising ல் then gave 0x72, which is not a sound. Deriving forms licensed by Naṉṉūl 327 exposed
  the error; 1.8 million corpus tokens had not.
- **Draft 1, 2026-09-29.** First layout.
