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
    CAT 11 CTRL   (boundaries)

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

# reverse tables
_R_V     = {v: k for k, v in _V.items()}
_R_SIGN  = {v: k for k, v in _SIGN.items()}
_R_C     = {v: k for k, v in _C.items()}
_R_GRAN  = {v: k for k, v in _GRANTHA.items()}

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

def encode(text, strict=True):
    """Tamil Unicode -> TLP1 bytes."""
    s = unicodedata.normalize("NFC", text)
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
        if ch.isspace():
            out.append(WORD_BOUNDARY); i += 1; continue
        if ch == "^":
            out.append(MORPH_BOUNDARY); i += 1; continue
        if strict:
            raise TLP1Error(f"not Tamil: {ch!r} (U+{ord(ch):04X}) at {i}")
        i += 1
    return bytes(out)

def decode(bs):
    """TLP1 bytes -> Tamil Unicode."""
    out, pending = [], None       # pending = consonant letter awaiting its vowel
    def flush():
        nonlocal pending
        if pending is not None:
            out.append(pending + PULLI); pending = None
    for b in bs:
        if is_mey(b) or b in _R_GRAN:
            flush()
            pending = _R_C[b] if b in _R_C else _R_GRAN[b]
        elif is_uyir(b):
            if pending is not None:
                out.append(pending if b == _V["அ"] else pending + _R_SIGN[b])
                pending = None
            else:
                out.append(_R_V[b])
        elif b == AYTAM:
            flush(); out.append("ஃ")
        elif b == WORD_BOUNDARY:
            flush(); out.append(" ")
        elif b == MORPH_BOUNDARY:
            flush(); out.append("^")
        elif b == PADA_BOUNDARY:
            flush()
        else:
            raise TLP1Error(f"unknown TLP1 byte 0x{b:02X}")
    flush()
    return "".join(out)

def is_tamil(text):
    """True if every character is representable in TLP1."""
    try:
        encode(text); return True
    except TLP1Error:
        return False

def roundtrip(text):
    return decode(encode(text)) == unicodedata.normalize("NFC", text)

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
    return {MORPH_BOUNDARY: "^", WORD_BOUNDARY: "␣", PADA_BOUNDARY: "‖"}.get(b, f"?{b:02X}")

def dump(text):
    bs = encode(text)
    return " ".join(f"{b:02X}:{name(b)}" for b in bs)

if __name__ == "__main__":
    import sys
    for w in (sys.argv[1:] or ["மரம்", "மரங்கள்", "தமிழ்"]):
        print(f"{w}\n  {dump(w)}\n  roundtrip: {roundtrip(w)}")
