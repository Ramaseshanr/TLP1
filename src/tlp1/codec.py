#!/usr/bin/env python3
"""
TLP1 -- Tamil Linear Phonemic encoding, one byte per phoneme.

The SLP1 analogue for Tamil. Tamil Unicode is an abugida: a consonant letter
carries an inherent அ, a pulli kills it, vowel signs replace it. That is fine for
display and hostile to a byte-level kernel. TLP1 flattens text to a phoneme
sequence in which the classical eluttu categories are BIT FIELDS, so the tests
the grammar actually performs are single mask operations.

    bit   7 6 | 5 4 | 3 2 1 0
          CAT |   VALUE

    CAT 00 UYIR   (vowel)      bit3 = nedil/length, bits2-0 = quality
    CAT 01 MEY    (consonant)  bits5-4 = inam, bits2-0 = index within inam
    CAT 10 EXTRA  bits5-4 = series: 00 aytam, 01 grantha stop, 10 grantha fricative;
                  bits2-0 = place, on the same scale as MEY (version 1.1)
    CAT 11 CTRL   non-sounds (version 1.3): bits5-4 = 00 structure and escape leads,
                  01 punctuation, 1s numerals (s = script, bits3-0 = value)

Vallinam and mellinam share their index axis as PLACE, in the traditional
order velar/palatal/retroflex/dental/labial/alveolar, so a plosive and its
homorganic nasal differ by exactly one bit.
"""

import unicodedata

# ---------------------------------------------------------------- categories
CAT_UYIR, CAT_MEY, CAT_EXTRA, CAT_CTRL = 0x00, 0x40, 0x80, 0xC0
CAT_MASK = 0xC0

INAM_VAL, INAM_MEL, INAM_IDAI = 0x00, 0x10, 0x20     # vallinam / mellinam / idaiyinam
INAM_MASK = 0x30
NEDIL = 0x08                                          # vowel length bit

MORPH_BOUNDARY = 0xC0     # '^' in the foma sources
WORD_BOUNDARY  = 0xC1
PADA_BOUNDARY  = 0xC2

# quality indices
A, I, U, E, O, AI, AU = 0, 1, 2, 3, 4, 5, 6

def uyir(q, long_):  return CAT_UYIR | (NEDIL if long_ else 0) | q
def mey(inam, idx):  return CAT_MEY | inam | idx

# ---------------------------------------------------------------- inventory
# 12 uyir
_V = {
    "அ": uyir(A, 0),  "ஆ": uyir(A, 1),
    "இ": uyir(I, 0),  "ஈ": uyir(I, 1),
    "உ": uyir(U, 0),  "ஊ": uyir(U, 1),
    "எ": uyir(E, 0),  "ஏ": uyir(E, 1),
    "ஒ": uyir(O, 0),  "ஓ": uyir(O, 1),
    "ஐ": uyir(AI, 1), "ஔ": uyir(AU, 1),          # inherently nedil
}
# dependent vowel signs -> same phonemes
_SIGN = {
    "ா": uyir(A, 1), "ி": uyir(I, 0), "ீ": uyir(I, 1),
    "ு": uyir(U, 0), "ூ": uyir(U, 1), "ெ": uyir(E, 0),
    "ே": uyir(E, 1), "ை": uyir(AI, 1), "ொ": uyir(O, 0),
    "ோ": uyir(O, 1), "ௌ": uyir(AU, 1),
}
# 18 mey, in the traditional order, place-aligned across vallinam/mellinam
_VALLINAM = ["க", "ச", "ட", "த", "ப", "ற"]
_MELLINAM = ["ங", "ஞ", "ண", "ந", "ம", "ன"]
# DRAFT 2. இடையினம் is placed on the SAME place scale as the other two series, not on an
# ordinal one, so that ல்/ள் sit at the place of the consonants they alternate with:
#   ல் -> ற் / ன்  (alveolar, 5)      ள் -> ட் / ண்  (retroflex, 2)
# ய் (palatal) and வ் (labial) are at their true places too.
# VERSION 1.2. ழ் and ர் are not made at any of the six stop places: Piṟappiyal 13 names
# them together, "நுனி நா அணரி அண்ணம் வருட / ரகார ழகாரம் ஆயிரண்டும் பிறக்கும்" (the tip of
# the tongue raised, stroking the palate). They take places 6 and 7, outside the stop
# scale; both stand for that one place, and the two values only keep the bytes apart.
# Version 1.1 put them in the empty velar (0x60) and dental (0x63) slots, so harden(ழ்)
# gave க், which means nothing. No stop or nasal exists at places 6 and 7, so harden,
# nasalize and assimilate now reject them. The place field is true for the 16 consonants
# in places 0-5.
_IDAIYINAM = ["ழ", "ய", "ள", "ர", "வ", "ல"]          # traditional order
_IDAI_PLACE = {"ழ": 6, "ய": 1, "ள": 2, "ர": 7, "வ": 4, "ல": 5}
PLACE_NAMES = ["velar", "palatal", "retroflex", "dental", "labial", "alveolar",
               "Piṟappiyal 13 (ḻ)", "Piṟappiyal 13 (r)"]
STOP_PLACES = 6                                     # places 0-5 have a stop and a nasal

_C = {}
for i, ch in enumerate(_VALLINAM):  _C[ch] = mey(INAM_VAL, i)
for i, ch in enumerate(_MELLINAM):  _C[ch] = mey(INAM_MEL, i)
for ch, p in _IDAI_PLACE.items():   _C[ch] = mey(INAM_IDAI, p)

AYTAM = CAT_EXTRA | 0x00
# VERSION 1.1. The grantha consonants carry a real place, on the MEY place scale, so that
# place(b) means the same thing for every consonant. The places are those the Sanskrit
# phonetic tradition gives (Siddhāntakaumudī, after Pāṇinian śikṣā):
#   a-ku-ha-visarjanīyānāṃ kaṇṭhaḥ    h is a throat sound with the k-row   -> place 0
#   i-cu-ya-śānāṃ tālu                j (cu) and ś are palatal             -> place 1
#   ṛ-ṭu-ra-ṣāṇāṃ mūrdhā              ṣ is retroflex                       -> place 2
#   ḷ-tu-la-sānāṃ dantāḥ              s is dental                          -> place 3
# Series 01 holds the stop ஜ; series 10 the fricatives (ūṣman) ஹ ஶ ஷ ஸ, in place order.
# Version 1.0 numbered them 0x90-0x94 in list order; those values are retired.
GRANTHA_STOP, GRANTHA_FRIC = 0x10, 0x20
SERIES_MASK = 0x30
_GRANTHA = {
    "ஜ": CAT_EXTRA | GRANTHA_STOP | 1,     # 0x91  ja, palatal
    "ஹ": CAT_EXTRA | GRANTHA_FRIC | 0,     # 0xA0  ha, throat (velar row)
    "ஶ": CAT_EXTRA | GRANTHA_FRIC | 1,     # 0xA1  śa, palatal
    "ஷ": CAT_EXTRA | GRANTHA_FRIC | 2,     # 0xA2  ṣa, retroflex
    "ஸ": CAT_EXTRA | GRANTHA_FRIC | 3,     # 0xA3  sa, dental
}

PULLI = "்"

# ------------------------------------------------- non-sound characters (version 1.3)
# Every byte with bits 7-6 = 11 is a non-sound: structure, punctuation, a numeral, or part
# of an escape. No sound byte changes. Bits 5-4 give the group:
#
#   11 00 0...  C0-C7  structure: boundaries, whitespace, ZWNJ
#   11 00 1...  C8-CF  escape leads
#   11 01 ....  D0-DF  punctuation: the 16 commonest marks
#   11 1s vvvv  E0-FF  numerals: s = script (0 Arabic, 1 Tamil), vvvv = value
#
# A rarer character is an escape: a lead C8-CF, then trail bytes C0-FF that carry six bits
# each. Every byte of an escape is a non-sound, so a test on bits 7-6 never takes any part
# of one for a sound.
ZWNJ, LINE_FEED, CARRIAGE_RETURN, TAB, NO_BREAK_SPACE = 0xC3, 0xC4, 0xC5, 0xC6, 0xC7
_STRUCT = {
    " ": WORD_BOUNDARY, "\n": LINE_FEED, "\r": CARRIAGE_RETURN, "\t": TAB,
    "\u00A0": NO_BREAK_SPACE, "\u200C": ZWNJ,
}

# D0-D3 end a sentence, D4-D7 mark inside one, D8-DF are quotes and brackets.
# In D8-DD bit 0 is 1 for the closing mark of a pair; DE and DF are the straight quotes.
_PUNCT = {
    ".": 0xD0, "?": 0xD1, "!": 0xD2, "…": 0xD3,          # . ? ! ...
    ",": 0xD4, ";": 0xD5, ":": 0xD6, "-": 0xD7,               # , ; : -
    "(": 0xD8, ")": 0xD9, "‘": 0xDA, "’": 0xDB,     # ( ) and single quotes
    "“": 0xDC, "”": 0xDD, "'": 0xDE, '"': 0xDF,     # double quotes, ' "
}

NUMERAL, TAMIL_SCRIPT = 0xE0, 0x10
_NUM = {}
for _v in range(10):
    _NUM[chr(0x30 + _v)] = NUMERAL | _v                   # 0-9 -> E0-E9
    _NUM[chr(0x0BE6 + _v)] = NUMERAL | TAMIL_SCRIPT | _v  # Tamil 0-9 -> F0-F9
_NUM["௰"], _NUM["௱"], _NUM["௲"] = 0xFA, 0xFB, 0xFC   # 10, 100, 1000
_NUM_VALUE = {0xFA: 10, 0xFB: 100, 0xFC: 1000}

# Escape leads. C8 and C9 are reserved. CA and CB carry any other character by its code
# point (the foreign escape); CC-CF index a page of 64 with one trail byte.
ESC_FOREIGN_SHORT, ESC_FOREIGN_LONG = 0xCA, 0xCB
ESC_SUPPLEMENT, ESC_TAMIL_SIGN, ESC_PUNCT, ESC_SPACE = 0xCC, 0xCD, 0xCE, 0xCF
ESC_MASK = 0xF8
TRAIL = 0xC0
_ESC_LENGTH = {0xCA: 3, 0xCB: 5, 0xCC: 2, 0xCD: 2, 0xCE: 2, 0xCF: 2}
# CC: the Tamil Supplement block, U+11FC0-U+11FFF, index = code point - 0x11FC0.
# Assigned in Unicode 16: U+11FC0-U+11FD4 (21 fractions), U+11FD5-U+11FF1 (signs), U+11FFF.
_PAGE_SUPPLEMENT = {chr(cp): cp - 0x11FC0 for cp in list(range(0x11FC0, 0x11FF2)) + [0x11FFF]}
# CD: signs of the Tamil block that are neither letters nor numerals, index = cp - 0x0BC0.
_PAGE_TAMIL_SIGN = {chr(cp): cp - 0x0BC0 for cp in [0x0BD0] + list(range(0x0BF3, 0x0BFB))}
# CE: other punctuation and symbols. C0-C9 are five pairs (bit 0 = 1 closes). The order is
# fixed: a new mark is appended at the end, never inserted.
_PUNCT_PAGE_LIST = [
    "[", "]", "{", "}", "<", ">", "«", "»", "‹", "›",  # C0-C9 pairs
    "‚", "„", "‛", "‟",                                # CA-CD quotes
    "–", "—", "‐", "‑", "‒", "―",            # CE-D3 dashes
    "/", "\\", "|", "¦", "*", "_", "~", "`", "@", "#",               # D4-DD
    "$", "%", "&", "+", "=", "×", "÷",                           # DE-E4
    "·", "•", "§", "¶", "†", "‡",            # E5-EA
    "°", "′", "″", "©", "®",                      # EB-EF
    "₹", "।", "॥",                                          # F0-F2 rupee, dandas
    "^",                                                                   # F3 (1.3)
]
_PAGE_PUNCT = {ch: i for i, ch in enumerate(_PUNCT_PAGE_LIST)}
# CF: whitespace and format characters other than those with a single byte.
_SPACE_PAGE_LIST = [
    "\u000B", "\u000C", "\u0085", "\u00AD",                             # C0-C3 VT FF NEL SHY
    "\u2002", "\u2003", "\u2004", "\u2005", "\u2006",                   # C4-C8 spaces
    "\u2007", "\u2008", "\u2009", "\u200A",                             # C9-CC
    "\u200B", "\u2060", "\uFEFF", "\u202F", "\u205F", "\u3000",         # CD-D2
    "\u2028", "\u2029", "\u200E", "\u200F",                             # D3-D6
    "\u200D",                                                           # D7 ZWJ
]
_PAGE_SPACE = {ch: i for i, ch in enumerate(_SPACE_PAGE_LIST)}
_PAGES = {ESC_SUPPLEMENT: _PAGE_SUPPLEMENT, ESC_TAMIL_SIGN: _PAGE_TAMIL_SIGN,
          ESC_PUNCT: _PAGE_PUNCT, ESC_SPACE: _PAGE_SPACE}
_ESCAPED = {ch: (lead, TRAIL | i) for lead, page in _PAGES.items() for ch, i in page.items()}
_R_ESCAPED = {v: k for k, v in _ESCAPED.items()}

_SINGLE_NONSOUND = {**_STRUCT, **_PUNCT, **_NUM}
_R_SINGLE_NONSOUND = {v: k for k, v in _SINGLE_NONSOUND.items()}


def _foreign_allowed(cp):
    """May code point cp travel in the foreign escape CA/CB?

    Not if it has a TLP1 byte or page entry of its own (one encoding per character), not a
    surrogate, and nothing from the Tamil block or the Tamil Supplement: a Tamil code point
    the encoder rejects (an orphan vowel sign, U+0B82, an unassigned U+0BA2 left by faulty
    font conversion) stays rejected, so damaged Tamil is still caught."""
    ch = chr(cp)
    return not (0xD800 <= cp <= 0xDFFF or 0x0B80 <= cp <= 0x0BFF or 0x11FC0 <= cp <= 0x11FFF
                or ch in _SINGLE_NONSOUND or ch in _ESCAPED or ch == PULLI)


def _foreign(cp):
    """CA + 2 trails for U+0000-U+0FFF, CB + 4 trails above: six bits per trail, high first."""
    if cp < 0x1000:
        return bytes([ESC_FOREIGN_SHORT, TRAIL | (cp >> 6), TRAIL | (cp & 0x3F)])
    return bytes([ESC_FOREIGN_LONG] + [TRAIL | ((cp >> s) & 0x3F) for s in (18, 12, 6, 0)])


# Folds applied after NFC (version 1.3, spec 6.1). They are not lossless by design.
SRI_FOLDED, SRI_KEPT = "ஶ்ரீ", "ஸ்ரீ"  # sha-sri -> sa-sri
MIDDLE_DOT = "·"
_TAMIL_CONSONANT_LETTERS = None   # filled in below, once _C and _GRANTHA exist


def normalize(text):
    """NFC, then the two TLP1 folds:
    - the sequence (sha, pulli, ra, ii) becomes (sa, pulli, ra, ii);
    - a middle dot after a Tamil letter or vowel sign and before a Tamil consonant letter
      becomes the aytam (older digital texts typed the dot for it: pa-dot-Ru for paqRu)."""
    s = unicodedata.normalize("NFC", text).replace(SRI_FOLDED, SRI_KEPT)
    if MIDDLE_DOT not in s:
        return s
    out = list(s)
    for i, ch in enumerate(out):
        if ch == MIDDLE_DOT and 0 < i < len(out) - 1:
            prev, nxt = ord(out[i - 1]), out[i + 1]
            prev_ok = 0x0B85 <= prev <= 0x0BB9 or 0x0BBE <= prev <= 0x0BCC
            if prev_ok and nxt in _TAMIL_CONSONANT_LETTERS:
                out[i] = "ஃ"
    return "".join(out)

# reverse tables
_R_V     = {v: k for k, v in _V.items()}
_R_SIGN  = {v: k for k, v in _SIGN.items()}
_R_C     = {v: k for k, v in _C.items()}
_R_GRAN  = {v: k for k, v in _GRANTHA.items()}
_TAMIL_CONSONANT_LETTERS = set(_C) | set(_GRANTHA)

# ---------------------------------------------------------------- predicates
def is_uyir(b):      return (b & CAT_MASK) == CAT_UYIR
def is_mey(b):       return (b & CAT_MASK) == CAT_MEY
def is_vallinam(b):  return (b & (CAT_MASK | INAM_MASK)) == (CAT_MEY | INAM_VAL)
def is_mellinam(b):  return (b & (CAT_MASK | INAM_MASK)) == (CAT_MEY | INAM_MEL)
def is_idaiyinam(b): return (b & (CAT_MASK | INAM_MASK)) == (CAT_MEY | INAM_IDAI)
def is_nedil(b):     return is_uyir(b) and bool(b & NEDIL)
def is_kuril(b):     return is_uyir(b) and not (b & NEDIL)
def is_grantha(b):   return (b & CAT_MASK) == CAT_EXTRA and (b & SERIES_MASK) in (GRANTHA_STOP, GRANTHA_FRIC)
def is_consonantal(b): return is_mey(b) or is_grantha(b)   # any consonant, native or grantha
def place(b):        return b & 0x07                      # meaningful for MEY and grantha bytes

# version 1.3: non-sound bytes. A byte that follows an escape lead is a trail, not a
# character of its own; these tests apply to the bytes that are not trails (see units()).
def is_sound(b):        return (b & CAT_MASK) != CAT_CTRL
def is_nonsound(b):     return (b & CAT_MASK) == CAT_CTRL
def is_structure(b):    return (b & 0xF0) == 0xC0 and not is_escape(b)
def is_whitespace(b):   return b == WORD_BOUNDARY or (b & 0xFC) == 0xC4    # C1, C4-C7
def is_line_break(b):   return (b & 0xFE) == LINE_FEED                     # C4, C5
def is_escape(b):       return (b & ESC_MASK) == 0xC8                      # C8-CF
def is_punct(b):        return (b & 0xF0) == 0xD0
def is_sentence_end(b): return (b & 0xFC) == 0xD0                          # . ? ! …
def is_clause_mark(b):  return (b & 0xFC) == 0xD4                          # , ; : -
def is_paired_mark(b):  return (b & 0xF8) == 0xD8 and (b & 0x06) != 0x06  # ( ) ‘ ’ “ ”
def is_closing(b):      return is_paired_mark(b) and bool(b & 0x01)
def is_numeral(b):      return (b & 0xE0) == NUMERAL and b in _R_SINGLE_NONSOUND
def is_digit(b):        return is_numeral(b) and (b & 0x0F) < 10
def is_tamil_numeral(b): return is_numeral(b) and bool(b & TAMIL_SCRIPT)
def numeral_value(b):
    if not is_numeral(b):
        raise TLP1Error(f"not a numeral: 0x{b:02X}")
    return _NUM_VALUE.get(b, b & 0x0F)
def to_tamil_digit(b):
    """Arabic digit -> Tamil digit of the same value: set bit 4."""
    if not is_digit(b):
        raise TLP1Error(f"not a digit: 0x{b:02X}")
    return b | TAMIL_SCRIPT
def to_arabic_digit(b):
    """Tamil digit -> Arabic digit of the same value: clear bit 4."""
    if not is_digit(b):
        raise TLP1Error(f"not a digit: 0x{b:02X}")
    return b & ~TAMIL_SCRIPT

def units(bs):
    """Split TLP1 bytes into units: one byte, or an escape lead with its trail bytes.

    An escape is 2 bytes (leads CC-CF), 3 (CA) or 5 (CB). Code that looks for spaces or
    punctuation must walk units, not bytes: the trail of an escape can have the value of a
    single-byte character (the trail C1 is not a space)."""
    i, n = 0, len(bs)
    while i < n:
        b = bs[i]
        if is_escape(b):
            k = _ESC_LENGTH.get(b)
            if k is None:
                raise TLP1Error(f"reserved escape lead 0x{b:02X}")
            if i + k > n or any((t & CAT_MASK) != TRAIL for t in bs[i + 1:i + k]):
                raise TLP1Error(f"escape 0x{b:02X} without its {k - 1} trail bytes")
            yield bytes(bs[i:i + k]); i += k
        else:
            yield bytes(bs[i:i + 1]); i += 1

# ------------------------------------------------- single-op rule primitives
def lengthen(b):     return b | NEDIL             # kuril -> nedil
def shorten(b):      return b & ~NEDIL            # nedil -> kuril
def to_inam(b, inam):
    """Move a மெய் to another இனம், keeping its place. One AND, one OR.

    Draft 2 makes this uniform across all three series. In draft 1 it held only for
    வல்லினம் -> மெல்லினம்; ல் and ள் were numbered on an ordinal scale, so the same
    expression produced 0x72, which is not a phoneme, and both `nasalize` and the
    மெய்யீற்றுப் புணரியல் hardening rule needed explicit pair maps."""
    if not is_consonantal(b):
        raise TLP1Error(f"not a consonant: 0x{b:02X}")
    if place(b) >= STOP_PLACES:
        raise TLP1Error(f"no consonant of that class at the place of 0x{b:02X}")
    return (b & 0x07) | CAT_MEY | inam

def nasalize(b):     return to_inam(b, INAM_MEL)  # -> homorganic மெல்லினம்
def harden(b):       return to_inam(b, INAM_VAL)  # [Naṉṉūl 227]
def assimilate(nasal, following):
    """Give `nasal` the place of `following`. maram+kal -> marangkal is
    0x54 -> 0x50 : one mask, one or."""
    if not (is_consonantal(nasal) and is_consonantal(following)):
        raise TLP1Error(f"not consonants: 0x{nasal:02X}, 0x{following:02X}")
    out = (nasal & ~0x07) | (following & 0x07)
    if out not in _R_C and out not in _R_GRAN:
        raise TLP1Error(f"no consonant at 0x{out:02X}")
    return out

# ---------------------------------------------------------------- transcode
class TLP1Error(ValueError):
    pass

def encode(text, strict=True, morph_marker=None):
    """Unicode text -> TLP1 bytes.

    The text is normalised first (normalize(): NFC and the two folds). A character TLP1
    has no byte for is carried by the foreign escape CA/CB; what is still rejected is
    damaged Tamil: a vowel sign or pulli with no consonant, U+0B82, U+0BD7 alone and the
    unassigned code points of the Tamil blocks. With strict=False those are dropped.

    morph_marker: a character the caller uses for the morpheme boundary C0 (the foma
    sources use "^"). By default no character stands for C0."""
    s = normalize(text)
    out = bytearray()
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        if ch in _C or ch in _GRANTHA:
            out.append(_C.get(ch) if ch in _C else _GRANTHA[ch])
            i += 1
            if i < n and s[i] == PULLI:
                i += 1                              # pure mey
            elif i < n and s[i] in _SIGN:
                out.append(_SIGN[s[i]]); i += 1
            else:
                out.append(_V["அ"])                 # inherent vowel
            continue
        if ch in _V:
            # An independent vowel directly after a mey is a compound seam: in
            # well-formed Tamil a vowel mid-word is written as a sign, so the
            # independent form marks a morpheme junction that puNarcci has not
            # been applied across. Record it, or the two spellings collapse
            # (aaN + aaTci -> aaNaaTci) and the encoding stops being lossless.
            if out and is_consonantal(out[-1]):
                out.append(PADA_BOUNDARY)
            out.append(_V[ch]); i += 1; continue
        if ch == "ஃ":
            out.append(AYTAM); i += 1; continue
        if morph_marker is not None and ch == morph_marker:
            out.append(MORPH_BOUNDARY); i += 1; continue
        # version 1.3: whitespace, punctuation, numerals, signs. Version 1.2 wrote every
        # whitespace character as C1; 1.3 gives each its own byte, so C1 is U+0020 only.
        if ch in _SINGLE_NONSOUND:
            out.append(_SINGLE_NONSOUND[ch]); i += 1; continue
        if ch in _ESCAPED:
            out.extend(_ESCAPED[ch]); i += 1; continue
        if _foreign_allowed(ord(ch)):
            out.extend(_foreign(ord(ch))); i += 1; continue
        if strict:
            raise TLP1Error(f"not Tamil: {ch!r} (U+{ord(ch):04X}) at {i}")
        i += 1
    return bytes(out)

def decode(bs, morph_marker=None):
    """TLP1 bytes -> Unicode text. C0 becomes morph_marker, or nothing if it is None."""
    out, pending = [], None       # pending = consonant letter awaiting its vowel
    def flush():
        nonlocal pending
        if pending is not None:
            out.append(pending + PULLI); pending = None
    i, n = 0, len(bs)
    while i < n:
        b = bs[i]; i += 1
        if b in _R_C or b in _R_GRAN:
            flush()
            pending = _R_C[b] if b in _R_C else _R_GRAN[b]
        elif b in _R_V:
            if pending is not None:
                out.append(pending if b == _V["அ"] else pending + _R_SIGN[b])
                pending = None
            else:
                out.append(_R_V[b])
        elif b == AYTAM:
            flush(); out.append("ஃ")
        elif b == MORPH_BOUNDARY:
            flush(); out.append(morph_marker or "")
        elif b == PADA_BOUNDARY:
            flush()
        elif b in _R_SINGLE_NONSOUND:
            flush(); out.append(_R_SINGLE_NONSOUND[b])
        elif b in (ESC_FOREIGN_SHORT, ESC_FOREIGN_LONG):
            k = _ESC_LENGTH[b] - 1
            tr = bs[i:i + k]
            if len(tr) < k or any((t & CAT_MASK) != TRAIL for t in tr):
                raise TLP1Error(f"foreign escape 0x{b:02X} without its {k} trail bytes")
            cp = 0
            for t in tr:
                cp = (cp << 6) | (t & 0x3F)
            if (b == ESC_FOREIGN_LONG and cp < 0x1000) or cp > 0x10FFFF or not _foreign_allowed(cp):
                raise TLP1Error(f"foreign escape 0x{b:02X} carries U+{cp:04X}, not allowed there")
            flush(); out.append(chr(cp)); i += k
        elif is_escape(b):
            if i >= n or (b, bs[i]) not in _R_ESCAPED:
                t = f"0x{bs[i]:02X}" if i < n else "nothing"
                raise TLP1Error(f"escape 0x{b:02X} followed by {t}")
            flush(); out.append(_R_ESCAPED[(b, bs[i])]); i += 1
        else:
            raise TLP1Error(f"unknown TLP1 byte 0x{b:02X}")
    flush()
    return "".join(out)

def is_tamil(text):
    """True if the encoder accepts the text (it may contain foreign characters)."""
    try:
        encode(text); return True
    except TLP1Error:
        return False

def has_foreign(bs):
    """True if the bytes contain a foreign escape (CA or CB)."""
    return any(u[0] in (ESC_FOREIGN_SHORT, ESC_FOREIGN_LONG) for u in units(bs))

def roundtrip(text, morph_marker=None):
    """decode(encode(text)) equals normalize(text)."""
    return decode(encode(text, morph_marker=morph_marker), morph_marker) == normalize(text)

# ---------------------------------------------------------------- debugging
def name(b):
    if is_uyir(b):
        q = "aiueo"[b & 7] if (b & 7) < 5 else ("ai" if (b & 7) == AI else "au")
        return f"{q}{'ː' if b & NEDIL else ''}"
    if is_mey(b):
        inam = {INAM_VAL: "val", INAM_MEL: "mel", INAM_IDAI: "idai"}[b & INAM_MASK]
        return f"{_R_C[b]}({inam},{PLACE_NAMES[place(b)]})"
    if b == AYTAM: return "aytam"
    if b in _R_GRAN:
        series = "stop" if (b & SERIES_MASK) == GRANTHA_STOP else "fric"
        return f"{_R_GRAN[b]}(grantha {series},{PLACE_NAMES[place(b)]})"
    special = {MORPH_BOUNDARY: "morph", WORD_BOUNDARY: "␣", PADA_BOUNDARY: "seam",
               LINE_FEED: "LF", CARRIAGE_RETURN: "CR", TAB: "TAB", NO_BREAK_SPACE: "NBSP",
               ZWNJ: "ZWNJ"}
    if b in special: return special[b]
    if b in _R_SINGLE_NONSOUND: return repr(_R_SINGLE_NONSOUND[b])
    return f"?{b:02X}"

def name_unit(u):
    """Name of one unit from units(): a single byte, or an escape."""
    if len(u) > 1:
        ch = decode(u)
        kind = "foreign " if u[0] in (ESC_FOREIGN_SHORT, ESC_FOREIGN_LONG) else ""
        return f"{kind}U+{ord(ch):04X}"
    return name(u[0])

def dump(text):
    return " ".join(f"{u.hex().upper()}:{name_unit(u)}" for u in units(encode(text)))

if __name__ == "__main__":
    import sys
    for w in (sys.argv[1:] or ["மரம்", "மரங்கள்", "தமிழ்"]):
        print(f"{w}\n  {dump(w)}\n  roundtrip: {roundtrip(w)}")
