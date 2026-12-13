# TLP1: Tamil Linear Phonemic encoding

**Specification, version 1.3 (draft)** · 2026-12-13
Previous: 1.2 (draft, 2026-12-07); 1.1 (draft, 2026-12-07); 1.0 (draft, 2026-12-06); draft 2 (2026-10-16) and draft 1 (2026-09-29), in tamil-grammar-silicon (`spec/TLP1.md`).
Reference implementation: `src/tlp1/codec.py`. Tests: `tests/test_tlp1.py` (sounds) and
`tests/test_tlp13.py` (characters added in 1.3).

The key words MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119.

---

## 1. Scope

TLP1 encodes Tamil text as a sequence of bytes, one byte per phoneme. The bit fields of each byte
follow the sound classes of the Tamil grammatical tradition, so that a test for a class is a mask and a
compare, and a sound change between classes is one or two bit operations.

Up to version 1.2 TLP1 encoded letters only. Version 1.3 also encodes the other characters found in
Sangam texts as edited and in modern Tamil: whitespace and line breaks, punctuation, Arabic and Tamil
numerals, the Tamil calendar and accounting signs, and the fractions and signs of the Tamil Supplement
block. These are not sounds. All of them have bits 7–6 = `11`, so a test on those two bits separates
every sound from every other character, and no sound byte changes from 1.2 (§4.5, §11).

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

க்ஷ and ஸ்ரீ are sequences, not letters: க்ஷ is க் + ஷ (`40 A2`), ஸ்ரீ is ஸ் + ர + ீ (`A3 67 09`), and
ஶ்ரீ is `A1 67 09`. Each is kept as written.

Non-sound characters (version 1.3, §4.5):

| Group | Count | Bytes |
|---|---|---|
| Boundaries and structure | 3 | `C0` morpheme boundary, `C1` space, `C2` compound seam (all from 1.2) |
| Whitespace and joiners | 6 | `C4`–`C9`: line feed, carriage return, tab, no-break space, ZWNJ, ZWJ |
| Common punctuation | 16 | `D0`–`DF` |
| Numerals | 23 | `E0`–`E9` Arabic digits, `F0`–`F9` Tamil digits, `FA`–`FC` ௰ ௱ ௲ |
| Tamil Supplement (fractions, signs, end of text) | 51 | escape `CC` |
| Tamil signs: ௐ and ௳–௺ | 9 | escape `CD` |
| Other punctuation and symbols | 51 | escape `CE` |
| Other whitespace and format characters | 23 | escape `CF` |

The classical inventory, 12 + 18 + 1 = 31 sounds, would fit in five bits. TLP1 uses eight so that the
grammar's classes are fields.

## 4. Byte layout

```
bit        7 6 | 5 4 | 3 | 2 1 0
vowel      0 0 | 0 0 | L | q q q     L = length (0 short, 1 long), qqq = quality
consonant  0 1 | c c | 0 | p p p     cc = class, ppp = place
extra      1 0 | s s | 0 | p p p     ss = series (00 āytam, 01 grantha stop, 10 grantha fricative), ppp = place
non-sound  1 1 | g g | . . . .       gg = group (00 structure, 01 punctuation, 1s numeral)   (§4.5)
```

Bits 7–6 are the **category**: `00` vowel, `01` consonant, `10` extra, `11` non-sound. Categories
`00`, `01` and `10` hold sounds only; category `11` holds no sound. Version 1.2 called category `11`
"control" and used three of its bytes, `C0`–`C2`; they keep their meaning.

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
| C1 | word boundary: the space U+0020 |
| C2 | compound seam (§6.3) |

The other bytes of category `11` are in §4.5. Every byte not listed in §4 is unassigned. A decoder MUST reject it. In particular 90, 92, 93 and 94,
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

### 4.5 Non-sound characters (version 1.3)

Category `11` holds every character that is not a sound. Bits 5–4 give the group:

```
bit          7 6 | 5 4 | 3 2 1 0
structure    1 1 | 0 0 | x x x x     C0-CB single bytes; CC-CF escape leads (§4.6)
punctuation  1 1 | 0 1 | x x x x     D0-DF
numeral      1 1 | 1 s | v v v v     s = script (0 Arabic, 1 Tamil), vvvv = value
```

**Structure, `C0`–`CF`.**

| Byte | Character | Note |
|---|---|---|
| C0 | morpheme boundary, read and written as `^` | 1.2 |
| C1 | space U+0020 | 1.2; the word boundary |
| C2 | compound seam (§6.3) | 1.2; no character |
| C3 | — | unassigned |
| C4 | line feed U+000A | line break |
| C5 | carriage return U+000D | line break |
| C6 | tab U+0009 | |
| C7 | no-break space U+00A0 | |
| C8 | zero width non-joiner U+200C | |
| C9 | zero width joiner U+200D | |
| CA, CB | — | unassigned |
| CC–CF | escape leads | §4.6 |

The whitespace bytes are `C1` and `C4`–`C7`: `b == 0xC1 or (b & 0xFC) == 0xC4`. A line break is
`(b & 0xFE) == 0xC4`. A blank line between stanzas is two line breaks; TLP1 has no separate stanza byte.
A CR LF pair is kept as `C5 C4`.

**Punctuation, `D0`–`DF`.** The sixteen commonest marks. Bits 3–2 give the class:

| Byte | Mark | | Byte | Mark | | Byte | Mark | | Byte | Mark |
|---|---|---|---|---|---|---|---|---|---|---|
| D0 | `.` full stop | | D4 | `,` comma | | D8 | `(` | | DC | `“` |
| D1 | `?` | | D5 | `;` | | D9 | `)` | | DD | `”` |
| D2 | `!` | | D6 | `:` | | DA | `‘` | | DE | `'` apostrophe |
| D3 | `…` ellipsis | | D7 | `-` hyphen-minus | | DB | `’` | | DF | `"` quotation mark |

- `D0`–`D3` end a sentence: `(b & 0xFC) == 0xD0`.
- `D4`–`D7` mark a place inside a sentence: `(b & 0xFC) == 0xD4`.
- `D8`–`DD` are three pairs; bit 0 is 1 for the closing mark. `DE` and `DF` are the straight quotes,
  which do not show whether they open or close.

`’` U+2019 is both the closing single quote and the typographic apostrophe; TLP1 does not tell them
apart, as Unicode does not.

**Numerals, `E0`–`FF`.** `(b & 0xE0) == 0xE0`. The low four bits are the value of a digit; bit 4 is the
script.

| Bytes | Characters |
|---|---|
| E0–E9 | Arabic digits 0–9 |
| EA–EF | unassigned |
| F0–F9 | Tamil digits ௦ ௧ ௨ ௩ ௪ ௫ ௬ ௭ ௮ ௯ |
| FA, FB, FC | ௰ ten, ௱ hundred, ௲ thousand |
| FD–FF | unassigned |

An Arabic digit and the Tamil digit of the same value differ in bit 4 only: `b | 0x10` gives the Tamil
digit, `b & ~0x10` the Arabic one. TLP1 records which script was written; it does not convert. Tamil
numerals are not positional in older texts (௨௱௫௰ is 250, two-hundred-five-ten); TLP1 encodes the signs
in the order written and does not compute values (§10).

### 4.6 Escapes

Rarer characters take two bytes: an escape lead `CC`–`CF`, then a trail byte `C0`–`FF`. The low six
bits of the trail index the lead's page, so each page has 64 places. Both bytes are in category `11`, so
neither is ever taken for a sound. A sound is always one byte.

A program that looks for structure or punctuation bytes MUST step over escapes: after a byte with
`(b & 0xFC) == 0xCC` the next byte is a trail, not a character. The trail `C1`, for example, is not a
space. The reference codec gives `units(bytes)`, which yields one byte or one escape pair at a time.

A lead followed by a trail not listed below, or by no byte, MUST be rejected. A character with a single
byte MUST NOT be written as an escape: the Tamil digits and ௰ ௱ ௲ have no place in page `CD`.

- **`CC`, Tamil Supplement.** Trail = `0xC0 + (code point − 0x11FC0)`. The block U+11FC0–U+11FFF is 64
  code points, the size of a page. Unicode 16 assigns 51: the 21 fractions U+11FC0–U+11FD4 (trails
  `C0`–`D4`), the signs U+11FD5–U+11FF1 (`D5`–`F1`), and U+11FFF TAMIL PUNCTUATION END OF TEXT (`FF`).
  U+11FF2–U+11FFE are unassigned and MUST be rejected until Unicode assigns them; their trails are kept
  for them.
- **`CD`, Tamil signs.** Trail = `0xC0 + (code point − 0x0BC0)`. Assigned: ௐ U+0BD0 (`D0`) and
  ௳ ௴ ௵ ௶ ௷ ௸ ௹ ௺ U+0BF3–U+0BFA (`F3`–`FA`): day, month, year, debit, credit, as above, rupee and number.
- **`CE`, other punctuation and symbols**, and **`CF`, other whitespace and format characters**, by the
  tables below. In `CE` the trails `C0`–`C9` are five pairs, closing with bit 0 = 1. These two tables are
  in a fixed order: a new character is added at the end and no existing trail changes.

##### CC: Tamil Supplement, U+11FC0–U+11FFF

| Bytes | Code point | Char | Name |
|---|---|---|---|
| CC C0 | U+11FC0 | 𑿀 | tamil fraction one three-hundred-and-twentieth |
| CC C1 | U+11FC1 | 𑿁 | tamil fraction one one-hundred-and-sixtieth |
| CC C2 | U+11FC2 | 𑿂 | tamil fraction one eightieth |
| CC C3 | U+11FC3 | 𑿃 | tamil fraction one sixty-fourth |
| CC C4 | U+11FC4 | 𑿄 | tamil fraction one fortieth |
| CC C5 | U+11FC5 | 𑿅 | tamil fraction one thirty-second |
| CC C6 | U+11FC6 | 𑿆 | tamil fraction three eightieths |
| CC C7 | U+11FC7 | 𑿇 | tamil fraction three sixty-fourths |
| CC C8 | U+11FC8 | 𑿈 | tamil fraction one twentieth |
| CC C9 | U+11FC9 | 𑿉 | tamil fraction one sixteenth-1 |
| CC CA | U+11FCA | 𑿊 | tamil fraction one sixteenth-2 |
| CC CB | U+11FCB | 𑿋 | tamil fraction one tenth |
| CC CC | U+11FCC | 𑿌 | tamil fraction one eighth |
| CC CD | U+11FCD | 𑿍 | tamil fraction three twentieths |
| CC CE | U+11FCE | 𑿎 | tamil fraction three sixteenths |
| CC CF | U+11FCF | 𑿏 | tamil fraction one fifth |
| CC D0 | U+11FD0 | 𑿐 | tamil fraction one quarter |
| CC D1 | U+11FD1 | 𑿑 | tamil fraction one half-1 |
| CC D2 | U+11FD2 | 𑿒 | tamil fraction one half-2 |
| CC D3 | U+11FD3 | 𑿓 | tamil fraction three quarters |
| CC D4 | U+11FD4 | 𑿔 | tamil fraction downscaling factor kiizh |
| CC D5 | U+11FD5 | 𑿕 | tamil sign nel |
| CC D6 | U+11FD6 | 𑿖 | tamil sign cevitu |
| CC D7 | U+11FD7 | 𑿗 | tamil sign aazhaakku |
| CC D8 | U+11FD8 | 𑿘 | tamil sign uzhakku |
| CC D9 | U+11FD9 | 𑿙 | tamil sign muuvuzhakku |
| CC DA | U+11FDA | 𑿚 | tamil sign kuruni |
| CC DB | U+11FDB | 𑿛 | tamil sign pathakku |
| CC DC | U+11FDC | 𑿜 | tamil sign mukkuruni |
| CC DD | U+11FDD | 𑿝 | tamil sign kaacu |
| CC DE | U+11FDE | 𑿞 | tamil sign panam |
| CC DF | U+11FDF | 𑿟 | tamil sign pon |
| CC E0 | U+11FE0 | 𑿠 | tamil sign varaakan |
| CC E1 | U+11FE1 | 𑿡 | tamil sign paaram |
| CC E2 | U+11FE2 | 𑿢 | tamil sign kuzhi |
| CC E3 | U+11FE3 | 𑿣 | tamil sign veli |
| CC E4 | U+11FE4 | 𑿤 | tamil wet cultivation sign |
| CC E5 | U+11FE5 | 𑿥 | tamil dry cultivation sign |
| CC E6 | U+11FE6 | 𑿦 | tamil land sign |
| CC E7 | U+11FE7 | 𑿧 | tamil salt pan sign |
| CC E8 | U+11FE8 | 𑿨 | tamil traditional credit sign |
| CC E9 | U+11FE9 | 𑿩 | tamil traditional number sign |
| CC EA | U+11FEA | 𑿪 | tamil current sign |
| CC EB | U+11FEB | 𑿫 | tamil and odd sign |
| CC EC | U+11FEC | 𑿬 | tamil spent sign |
| CC ED | U+11FED | 𑿭 | tamil total sign |
| CC EE | U+11FEE | 𑿮 | tamil in possession sign |
| CC EF | U+11FEF | 𑿯 | tamil starting from sign |
| CC F0 | U+11FF0 | 𑿰 | tamil sign muthaliya |
| CC F1 | U+11FF1 | 𑿱 | tamil sign vakaiyaraa |
| CC FF | U+11FFF | 𑿿 | tamil punctuation end of text |

##### CD: Tamil signs

| Bytes | Code point | Char | Name |
|---|---|---|---|
| CD D0 | U+0BD0 | ௐ | tamil om |
| CD F3 | U+0BF3 | ௳ | tamil day sign |
| CD F4 | U+0BF4 | ௴ | tamil month sign |
| CD F5 | U+0BF5 | ௵ | tamil year sign |
| CD F6 | U+0BF6 | ௶ | tamil debit sign |
| CD F7 | U+0BF7 | ௷ | tamil credit sign |
| CD F8 | U+0BF8 | ௸ | tamil as above sign |
| CD F9 | U+0BF9 | ௹ | tamil rupee sign |
| CD FA | U+0BFA | ௺ | tamil number sign |

##### CE: punctuation and symbols

| Bytes | Code point | Char | Name |
|---|---|---|---|
| CE C0 | U+005B | \[ | left square bracket |
| CE C1 | U+005D | \] | right square bracket |
| CE C2 | U+007B | { | left curly bracket |
| CE C3 | U+007D | } | right curly bracket |
| CE C4 | U+003C | \< | less-than sign |
| CE C5 | U+003E | \> | greater-than sign |
| CE C6 | U+00AB | « | left-pointing double angle quotation mark |
| CE C7 | U+00BB | » | right-pointing double angle quotation mark |
| CE C8 | U+2039 | ‹ | single left-pointing angle quotation mark |
| CE C9 | U+203A | › | single right-pointing angle quotation mark |
| CE CA | U+201A | ‚ | single low-9 quotation mark |
| CE CB | U+201E | „ | double low-9 quotation mark |
| CE CC | U+201B | ‛ | single high-reversed-9 quotation mark |
| CE CD | U+201F | ‟ | double high-reversed-9 quotation mark |
| CE CE | U+2013 | – | en dash |
| CE CF | U+2014 | — | em dash |
| CE D0 | U+2010 | ‐ | hyphen |
| CE D1 | U+2011 | ‑ | non-breaking hyphen |
| CE D2 | U+2012 | ‒ | figure dash |
| CE D3 | U+2015 | ― | horizontal bar |
| CE D4 | U+002F | / | solidus |
| CE D5 | U+005C | \\ | reverse solidus |
| CE D6 | U+007C | \| | vertical line |
| CE D7 | U+00A6 | ¦ | broken bar |
| CE D8 | U+002A | \* | asterisk |
| CE D9 | U+005F | \_ | low line |
| CE DA | U+007E | ~ | tilde |
| CE DB | U+0060 | `` ` `` | grave accent |
| CE DC | U+0040 | @ | commercial at |
| CE DD | U+0023 | \# | number sign |
| CE DE | U+0024 | $ | dollar sign |
| CE DF | U+0025 | % | percent sign |
| CE E0 | U+0026 | & | ampersand |
| CE E1 | U+002B | + | plus sign |
| CE E2 | U+003D | = | equals sign |
| CE E3 | U+00D7 | × | multiplication sign |
| CE E4 | U+00F7 | ÷ | division sign |
| CE E5 | U+00B7 | · | middle dot |
| CE E6 | U+2022 | • | bullet |
| CE E7 | U+00A7 | § | section sign |
| CE E8 | U+00B6 | ¶ | pilcrow sign |
| CE E9 | U+2020 | † | dagger |
| CE EA | U+2021 | ‡ | double dagger |
| CE EB | U+00B0 | ° | degree sign |
| CE EC | U+2032 | ′ | prime |
| CE ED | U+2033 | ″ | double prime |
| CE EE | U+00A9 | © | copyright sign |
| CE EF | U+00AE | ® | registered sign |
| CE F0 | U+20B9 | ₹ | indian rupee sign |
| CE F1 | U+0964 | । | devanagari danda |
| CE F2 | U+0965 | ॥ | devanagari double danda |

##### CF: whitespace and format characters

| Bytes | Code point | Char | Name |
|---|---|---|---|
| CF C0 | U+000B |  | line tabulation (VT) |
| CF C1 | U+000C |  | form feed (FF) |
| CF C2 | U+0085 |  | next line (NEL) |
| CF C3 | U+00AD |  | soft hyphen |
| CF C4 | U+2002 |  | en space |
| CF C5 | U+2003 |  | em space |
| CF C6 | U+2004 |  | three-per-em space |
| CF C7 | U+2005 |  | four-per-em space |
| CF C8 | U+2006 |  | six-per-em space |
| CF C9 | U+2007 |  | figure space |
| CF CA | U+2008 |  | punctuation space |
| CF CB | U+2009 |  | thin space |
| CF CC | U+200A |  | hair space |
| CF CD | U+200B |  | zero width space |
| CF CE | U+2060 |  | word joiner |
| CF CF | U+FEFF |  | zero width no-break space |
| CF D0 | U+202F |  | narrow no-break space |
| CF D1 | U+205F |  | medium mathematical space |
| CF D2 | U+3000 |  | ideographic space |
| CF D3 | U+2028 |  | line separator |
| CF D4 | U+2029 |  | paragraph separator |
| CF D5 | U+200E |  | left-to-right mark |
| CF D6 | U+200F |  | right-to-left mark |

### 4.7 Byte map

`#` assigned, `E` escape lead, `·` unassigned. 84 single bytes and 4 escape leads are assigned; 168
bytes are free.

| | 0 1 2 3 4 5 6 7 8 9 A B C D E F |
|---|---|
| `0_` | `# # # # # · · · # # # # # # # ·` |
| `1_` | `· · · · · · · · · · · · · · · ·` |
| `2_` | `· · · · · · · · · · · · · · · ·` |
| `3_` | `· · · · · · · · · · · · · · · ·` |
| `4_` | `# # # # # # · · · · · · · · · ·` |
| `5_` | `# # # # # # · · · · · · · · · ·` |
| `6_` | `· # # · # # # # · · · · · · · ·` |
| `7_` | `· · · · · · · · · · · · · · · ·` |
| `8_` | `# · · · · · · · · · · · · · · ·` |
| `9_` | `· # · · · · · · · · · · · · · ·` |
| `A_` | `# # # # · · · · · · · · · · · ·` |
| `B_` | `· · · · · · · · · · · · · · · ·` |
| `C_` | `# # # · # # # # # # · · E E E E` |
| `D_` | `# # # # # # # # # # # # # # # #` |
| `E_` | `# # # # # # # # # # · · · · · ·` |
| `F_` | `# # # # # # # # # # # # # · · ·` |


Free ranges, and what they are kept for:

| Range | Kept for |
|---|---|
| 05 06 07 0F | vowels (05: see §10, item 3) |
| 10–3F | nothing yet; inside the vowel category, so only for vowel-like sounds |
| 46–4F, 56–5F, 60, 63, 68–7F | consonants; 48–4F, 58–5F and 68–6F have bit 3 set, the candidate doubling flag (§10, item 4) |
| 81–8F, 90 92–9F, A4–BF | extra sounds (āytam variants, further grantha) |
| C3 CA CB | structure |
| EA–EF, FD–FF | numerals |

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

### 6.2 Characters

Read left to right.

1. A consonant letter (or grantha letter) emits its consonant byte. Then:
   - if a pulli follows, consume it and emit nothing more;
   - if a vowel sign follows, consume it and emit that vowel's byte;
   - otherwise emit 00 (the implied *a*).
2. An independent vowel letter emits its vowel byte (see §6.3 first).
3. ஃ emits 80.
4. `^` emits C0 (§6.4).
5. A character listed in §4.5 emits its byte; a character listed in §4.6 emits its lead and trail.
6. Anything else MUST be rejected. In particular: a vowel sign or a pulli with no consonant before it,
   Latin and other scripts, U+0B82 TAMIL SIGN ANUSVARA, U+0BD7 TAMIL AU LENGTH MARK outside ௌ,
   unassigned code points (U+0BA1, U+0BA2 and the like are the residue of faulty conversion from older
   Tamil font encodings), and control characters other than tab, line feed, carriage return and those
   in page `CF`.

Up to 1.2 rule 4 read "a whitespace character emits C1", so a tab or a line break became a space. From
1.3 C1 is U+0020 only, and each other whitespace character has its own byte.

TLP1 has no pass-through category. A caller whose text contains other scripts MUST split them off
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
4. 80 becomes ஃ; C0 becomes `^`; C2 is dropped (it only forces rule 3 for the next vowel).
5. Every other single byte of §4.5 becomes its character. An escape lead and its trail become the
   character of §4.6. Any byte or pair not listed MUST be rejected.

A non-sound byte ends a pending consonant, so க் followed by a full stop is `40 D0` and decodes to
க்., and க followed by a full stop is `40 00 D0`.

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

Non-sound tests (version 1.3), on a byte that is not an escape trail:

```
is_sound(b)        (b & 0xC0) != 0xC0
is_whitespace(b)   b == 0xC1 or (b & 0xFC) == 0xC4
is_line_break(b)   (b & 0xFE) == 0xC4
is_escape(b)       (b & 0xFC) == 0xCC       the next byte is a trail
is_punct(b)        (b & 0xF0) == 0xD0
is_sentence_end(b) (b & 0xFC) == 0xD0       . ? ! …
is_clause_mark(b)  (b & 0xFC) == 0xD4       , ; : -
is_paired_mark(b)  (b & 0xF8) == 0xD8 and (b & 0x06) != 0x06    ( ) ‘ ’ “ ”; closing if b & 0x01
is_numeral(b)      (b & 0xE0) == 0xE0       and b assigned
is_digit(b)        is_numeral(b) and (b & 0x0F) < 10;  value b & 0x0F
is_tamil_numeral(b) is_numeral(b) and (b & 0x10)
to_tamil_digit(d)  d | 0x10                 to_arabic_digit(d)  d & ~0x10
```

`harden`, `nasalize` and `assimilate` reject every non-sound byte, as they reject vowels.

Example: ம் + க in மரம் + கள். `assimilate(0x54, 0x40) = 0x50` = ங், giving மரங்கள்.

**The operations do not decide which changes are allowed.** Loan adaptation shows this: ஷ becoming ட, as in
விஷம் and விடம், is the homorganic change; ஸ usually becomes ச, as in ஸபை and சபை, which is not. The mask computes six results for assimilation,
one per place. The grammar licenses fewer. In noun forms only ம் assimilates: கண் + கள் is கண்கள், not
*கங்கள். A rule system built on TLP1 MUST say which applications are licensed and where the licence
comes from.

## 9. Conformance

An encoder conforms if, for every Unicode string, it either rejects the string or produces the bytes
§6 defines. A decoder conforms if it produces the string §7 defines and rejects unassigned bytes.

Measured with the reference codec of version 1.2 (Table 2 of the paper): `sh tools/fetch_corpora.sh`, then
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

With the codec of version 1.3 the same command gives:

| Corpus | Tokens | Round trip OK | Mismatches | Rejected |
|---|---:|---:|---:|---:|
| Noun stems | 44,197 | 44,160 | 0 | 37 |
| Generated verb forms | 1,780,404 | 1,689,283 | 0 | 91,121 |
| UD treebank tokens | 13,043 | 13,029 | 0 | 14 |
| **Total** | **1,837,644** | **1,746,472** | **0** | **91,172** |

The tokens that 1.2 rejected and 1.3 accepts are the ones with digits and punctuation. What is still
rejected is conversion damage: in the stems, 34 with stray Latin letters (such as செந்தமிழௌpனி), one
with þ and two with an orphan sign; in the treebank, 14 tokens with Latin letters (such as Kஉறித்தும்).

Running text, with its whitespace and line breaks, is checked with `tools/validate_text.py`, which
removes and counts each character the encoder rejects and requires the rest to round-trip. On
2026-12-13 it was run on 17 files from Project Madurai (`pmuni<n>.html`, tags stripped): Sangam
works (Puṟanāṉūṟu 0057, Kuṟuntokai 0110, Naṟṟiṇai 0296, Patiṟṟuppattu 0038, Paripāṭal 0087,
Kalittokai 0221, Tirumurukāṟṟuppaṭai 0067), Cilappatikāram 0046, Tolkāppiyam 0100, editions with
commentary (0472, 0493, 0516_01, 0534) and later texts (0001, 0013, 0106, 0128). These files are not
in the repository.

| | Characters | Not encoded | Mismatches |
|---|---:|---:|---:|
| 17 Project Madurai files | 2,487,982 | 20,833 | 0 |
| UD treebank sentence text | 87,140 | 162 | 0 |

Of the 20,833 characters not encoded, 20,317 are Latin letters (the English headers and notes of the
files). The other 516 are conversion damage: unassigned code points U+0BA1, U+0BA2, U+0BA6 and U+0BA7
(328), ¡ ¢ £ ¨ (102), and vowel signs or pulli left without a consonant (86). In the treebank all 162
are Latin letters. No Tamil numeral occurs in these files; the Tamil numerals and signs are checked by
the tests only.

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

Open in version 1.3:

6. **Latin and other scripts in Tamil text** are rejected. Modern text has English words and
   abbreviations, and the treebank has a few. One option is a fifth escape lead for a foreign run
   (`CA` or `CB` are free); another is to leave it to the caller, as now.
7. **ஸ்ரீ and ஶ்ரீ** are kept as written (`A3 67 09` and `A1 67 09`). Should an analyser fold them to one
   form, and if so which? The same applies to க்ஷ (`40 A2`), which stays two consonants.
8. **Fractions.** The 21 fractions of the Tamil Supplement are encoded one for one, by code point. TLP1
   does not record their values, nor compose a fraction written as a sequence of signs. U+11FD4
   KIIZH is a factor that scales the fraction after it; TLP1 keeps it as a separate sign. Older texts
   also write fractions with signs that Unicode does not have; those cannot be encoded.
9. **Number values.** Tamil numerals in older texts are additive (௨௱௫௰ = 250). TLP1 keeps the signs in
   written order. Whether a value field or a parser belongs in TLP1 or outside it is open.
10. **`^`.** The ASCII circumflex is the morpheme boundary C0, as in 1.2, so a literal `^` in a text
    comes back as a morpheme boundary. Should the morpheme boundary move to a byte with no character,
    like C2, and `^` move to page `CE`?
11. **Middle dot for āytam.** Some older digital texts type `·` U+00B7 for ஃ (ப·றுளி for பஃறுளி).
    TLP1 encodes what is written, `CE E5`. A caller may map it to 80 before encoding.
12. **Pulli on எ and ஒ.** In old inscriptions and in Tolkāppiyam's description, short e and o carry a
    dot. None of the files checked in §9 writes it; எ followed by a pulli is rejected.
13. **U+0B82 TAMIL SIGN ANUSVARA** is rejected. It is not used in Tamil orthography.
14. **Word boundaries.** A program that found words by looking for C1 alone must also treat the other
    whitespace bytes (`is_whitespace`) as boundaries, since 1.3 no longer writes a line break as C1.
15. **Escape trails** collide in value with single bytes (trail `C1` is not a space). The trail range
    was kept inside category `11` so that no trail is taken for a sound; the cost is that structure
    and punctuation scans must use `units()`.

## 11. Version history

- **1.3 (draft), 2026-12-13.** Non-sound characters: whitespace and line breaks (C4–C9), the sixteen
  commonest punctuation marks (D0–DF), Arabic and Tamil numerals and ௰ ௱ ௲ (E0–FC), and two-byte
  escapes (CC–CF) for the Tamil Supplement, ௐ and the signs ௳–௺, other punctuation, and other
  whitespace. No sound byte changes, and C0–C2 keep their meaning.
  *Migration:* every byte string a 1.2 encoder produced is valid 1.3 and decodes to the same text.
  Encoding the same text with 1.3 gives different bytes only where it has whitespace other than U+0020
  (1.2 wrote C1 for every whitespace character; 1.3 writes C4 for a line feed, C6 for a tab, and so
  on) or where 1.2 rejected the text. A 1.2 decoder rejects the new bytes. Byte strings stored by a 1.2
  encoder that had line breaks decode with spaces in their place, as they did under 1.2.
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
