"""Tests for the characters added in TLP1 1.3: whitespace and line structure, punctuation,
Arabic and Tamil numerals, Tamil signs, the Tamil Supplement block, the foreign escape,
the folds of normalize() and the morpheme boundary.

    python3 -m pytest tests            # or
    python3 tests/test_tlp13.py
"""
import pathlib
import sys
import unicodedata

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
import tlp1  # noqa: E402
from tlp1 import codec as T  # noqa: E402

NEW_SINGLE = dict(T._SINGLE_NONSOUND)
NEW_SINGLE.pop(" ")                                   # U+0020 was already C1 in 1.2
NEW_ESCAPED = dict(T._ESCAPED)
ALL_NEW = list(NEW_SINGLE) + list(NEW_ESCAPED)


def rejects(fn, *args):
    try:
        fn(*args)
    except tlp1.TLP1Error:
        return True
    return False


# ------------------------------------------------------------------ every new character
def test_every_new_character_round_trips_alone_and_in_context():
    assert len(ALL_NEW) == len(set(ALL_NEW))
    for ch in ALL_NEW:
        for text in (ch, "க" + ch, "க்" + ch, ch + "அ", "மரம்" + ch + "கள்", ch + ch):
            assert tlp1.roundtrip(text), (hex(ord(ch)), text)


def test_every_new_character_has_its_stated_bytes():
    for ch, b in NEW_SINGLE.items():
        assert tlp1.encode(ch) == bytes([b]), hex(ord(ch))
    for ch, (lead, trail) in NEW_ESCAPED.items():
        assert tlp1.encode(ch) == bytes([lead, trail]), hex(ord(ch))


def test_every_new_byte_is_a_nonsound():
    # Bits 7-6 = 11 for every byte of every new character, trail bytes included, so an
    # automaton that tests only bits 7-6 never reads any of them as a sound.
    for ch in ALL_NEW:
        for b in tlp1.encode(ch):
            assert (b & 0xC0) == 0xC0 and not T.is_sound(b), (hex(ord(ch)), hex(b))


def test_table_characters_are_nfc_stable():
    # Encoding normalises to NFC first; a character that NFC changes could never be read.
    for ch in ALL_NEW:
        assert unicodedata.normalize("NFC", ch) == ch, hex(ord(ch))


def test_no_character_or_byte_has_two_meanings():
    singles = list(T._SINGLE_NONSOUND.values())
    assert len(singles) == len(set(singles))
    pairs = list(T._ESCAPED.values())
    assert len(pairs) == len(set(pairs))
    sounds = set(T._C.values()) | set(T._GRANTHA.values()) | set(T._V.values()) | {T.AYTAM}
    assert not sounds & set(singles)
    assert not set(singles) & {T.MORPH_BOUNDARY, T.PADA_BOUNDARY}
    for lead, _ in pairs:
        assert lead not in singles


# ------------------------------------------------------------------ Unicode coverage
def assigned(lo, hi):
    return [cp for cp in range(lo, hi + 1) if unicodedata.category(chr(cp)) != "Cn"]


def test_tamil_block_coverage():
    # Every assigned code point of the Tamil block U+0B80-U+0BFF is encoded, alone or after
    # a consonant, except two: U+0B82 TAMIL SIGN ANUSVARA and U+0BD7 TAMIL AU LENGTH MARK
    # on its own (inside ௌ it is composed by NFC). See the open questions in the spec.
    not_encoded = []
    for cp in assigned(0x0B80, 0x0BFF):
        ch = chr(cp)
        if not (tlp1.roundtrip(ch) if tlp1.is_tamil(ch) else
                tlp1.is_tamil("க" + ch) and tlp1.roundtrip("க" + ch)):
            not_encoded.append(cp)
    assert not_encoded == [0x0B82, 0x0BD7], [hex(c) for c in not_encoded]


def test_tamil_supplement_coverage():
    cps = assigned(0x11FC0, 0x11FFF)
    assert len(cps) == 51 and cps[-1] == 0x11FFF
    for cp in cps:
        bs = tlp1.encode(chr(cp))
        assert bs == bytes([0xCC, 0xC0 | (cp - 0x11FC0)])
        assert tlp1.decode(bs) == chr(cp)
    for cp in range(0x11FF2, 0x11FFF):                # unassigned in Unicode 16
        assert not tlp1.is_tamil(chr(cp))
        assert rejects(tlp1.decode, bytes([0xCC, 0xC0 | (cp - 0x11FC0)]))


def test_ascii_punctuation_is_covered():
    # All 32 ASCII punctuation marks are characters with a byte or a page entry. Up to the
    # first 1.3 draft '^' was the morpheme boundary; it is now CE F3.
    for cp in range(0x21, 0x7F):
        ch = chr(cp)
        if unicodedata.category(ch).startswith(("P", "S")):
            assert tlp1.roundtrip(ch), ch
            assert not T.has_foreign(tlp1.encode(ch)), ch
    assert tlp1.encode("^") == bytes([0xCE, 0xF3])


# ------------------------------------------------------------------ layout and masks
def test_whitespace_and_line_structure():
    assert tlp1.encode(" \n\r\t\u00A0") == bytes([0xC1, 0xC4, 0xC5, 0xC6, 0xC7])
    for b in (0xC1, 0xC4, 0xC5, 0xC6, 0xC7):
        assert T.is_whitespace(b) and T.is_structure(b)
    for b in (0xC0, 0xC2, 0xC3):
        assert not T.is_whitespace(b) and T.is_structure(b)
    assert tlp1.encode(chr(0x200C)) == bytes([0xC3])
    assert [b for b in range(256) if T.is_line_break(b)] == [0xC4, 0xC5]
    assert tlp1.encode("அ\r\nஆ") == bytes([0x00, 0xC5, 0xC4, 0x08])


def test_punctuation_classes_are_masks():
    def bs(s):
        return [tlp1.encode(c)[0] for c in s]
    assert all(T.is_sentence_end(b) for b in bs(".?!…"))
    assert all(T.is_clause_mark(b) for b in bs(",;:-"))
    assert all(T.is_paired_mark(b) for b in bs("()‘’“”"))
    assert [T.is_closing(b) for b in bs("()‘’“”")] == [False, True] * 3
    assert not any(T.is_paired_mark(b) for b in bs("'\""))
    assert all(T.is_punct(b) for b in bs(".?!…,;:-()‘’“”'\""))
    # In the CE page the first five pairs also close with bit 0.
    for o, c in ("[]", "{}", "<>", "«»", "‹›"):
        (lo, to), (lc, tc) = T._ESCAPED[o], T._ESCAPED[c]
        assert lo == lc == T.ESC_PUNCT and tc == to | 1 and not (to & 1)


def test_numerals():
    for v in range(10):
        a, t = tlp1.encode(str(v))[0], tlp1.encode(chr(0x0BE6 + v))[0]
        assert a == 0xE0 | v and t == 0xF0 | v
        assert T.is_digit(a) and T.is_digit(t)
        assert T.numeral_value(a) == T.numeral_value(t) == v
        assert T.to_tamil_digit(a) == t and T.to_arabic_digit(t) == a
        assert T.is_tamil_numeral(t) and not T.is_tamil_numeral(a)
    for ch, v in (("௰", 10), ("௱", 100), ("௲", 1000)):
        b = tlp1.encode(ch)[0]
        assert T.is_numeral(b) and not T.is_digit(b) and T.is_tamil_numeral(b)
        assert T.numeral_value(b) == v == int(unicodedata.numeric(ch))
    for b in (0xEA, 0xEF, 0xFD, 0xFE, 0xFF):           # reserved
        assert not T.is_numeral(b)
        assert rejects(tlp1.decode, bytes([b]))
    assert rejects(T.to_tamil_digit, 0xFA) and rejects(T.numeral_value, 0x00)


def test_sound_tests_unchanged_on_new_bytes():
    for ch in ALL_NEW:
        for b in tlp1.encode(ch):
            assert not (T.is_uyir(b) or T.is_mey(b) or T.is_grantha(b) or b == T.AYTAM)


def test_operations_reject_nonsounds():
    for ch in ALL_NEW:
        b = tlp1.encode(ch)[0]
        assert rejects(T.harden, b) and rejects(T.nasalize, b)


def test_units_keep_escape_pairs_together():
    text = "ஆ𑿀 ௵." + "—"
    us = list(T.units(tlp1.encode(text)))
    assert [len(u) for u in us] == [1, 2, 1, 2, 1, 2]
    assert rejects(lambda: list(T.units(bytes([0xCE]))))


# ------------------------------------------------------------------ decoding rules
def test_every_single_byte_is_assigned_or_rejected():
    single = set(T._R_C) | set(T._R_GRAN) | set(T._R_V) | set(T._R_SINGLE_NONSOUND) | {
        T.AYTAM, T.MORPH_BOUNDARY, T.PADA_BOUNDARY}
    for b in range(256):
        if T.is_escape(b):
            continue
        if b in single:
            tlp1.decode(bytes([b]))
        else:
            assert rejects(tlp1.decode, bytes([b])), hex(b)
    reserved = sorted(b for b in range(0xC0, 0x100) if b not in single and not T.is_escape(b))
    assert reserved == [0xEA, 0xEB, 0xEC, 0xED, 0xEE, 0xEF, 0xFD, 0xFE, 0xFF]
    assert [b for b in range(256) if T.is_escape(b)] == list(range(0xC8, 0xD0))
    for lead in (0xC8, 0xC9):                         # reserved escape leads
        for trail in range(256):
            assert rejects(tlp1.decode, bytes([lead, trail]))


def test_every_escape_pair_is_assigned_or_rejected():
    for lead in (0xCC, 0xCD, 0xCE, 0xCF):
        for trail in range(256):
            if (lead, trail) in T._R_ESCAPED:
                assert len(tlp1.decode(bytes([lead, trail]))) == 1
            else:
                assert rejects(tlp1.decode, bytes([lead, trail])), (hex(lead), hex(trail))
        assert rejects(tlp1.decode, bytes([lead]))     # lead with no trail


def test_one_encoding_per_character():
    # Tamil digits and ௰ ௱ ௲ have single bytes; their CD-page positions are not assigned.
    for cp in range(0x0BE6, 0x0BF3):
        assert rejects(tlp1.decode, bytes([0xCD, 0xC0 | (cp - 0x0BC0)]))


def test_compound_seam_only_after_a_consonant():
    # A vowel letter after a digit or punctuation mark is not a seam.
    assert tlp1.encode("1அ") == bytes([0xE1, 0x00])
    assert tlp1.encode("க்.அ") == bytes([0x40, 0xD0, 0x00])
    assert tlp1.encode("க்அ") == bytes([0x40, 0xC2, 0x00])


# ------------------------------------------------------------------ compatibility with 1.2
# Byte strings produced by the 1.2 encoder (letters, '^', spaces). They must decode the same.
V12 = {
    "மரம்கள்": "54 00 67 00 54 C0 40 00 62",      # 1.2 text "மரம்^கள்"; C0 now decodes to nothing
    "மரம்": "54 00 67 00 54",
    "மரங்கள்": "54 00 67 00 50 40 00 62",
    "ஆண்ஆட்சி": "08 52 C2 08 42 41 01",
    "ஜன்னல் ஹரி": "91 00 55 55 00 65 C1 A0 00 67 01",
    "எஃகு": "03 80 40 02",
    "க்ஷ ஸ்ரீ": "40 A2 00 C1 A3 67 09",
}


def test_12_byte_strings_decode_unchanged():
    for text, hx in V12.items():
        bs = bytes.fromhex(hx)
        assert tlp1.decode(bs) == text
        if T.MORPH_BOUNDARY not in bs:
            assert tlp1.encode(text) == bs
    # With the marker the 1.2 reading comes back.
    bs = bytes.fromhex(V12["மரம்கள்"])
    assert tlp1.decode(bs, morph_marker="^") == "மரம்^கள்"
    assert tlp1.encode("மரம்^கள்", morph_marker="^") == bs


def test_12_whitespace_bytes_still_decode_as_space():
    # 1.2 wrote a newline as C1. Such bytes still decode (to a space) in 1.3;
    # only re-encoding the original text gives the new line byte.
    assert tlp1.decode(bytes([0x00, 0xC1, 0x08])) == "அ ஆ"
    assert tlp1.encode("அ\nஆ") == bytes([0x00, 0xC4, 0x08])


# ------------------------------------------------------------------ running text
SAMPLES = [
    # Kuṟaḷ 1 as printed with its number, two lines
    "௧. அகர முதல எழுத்தெல்லாம் ஆதி\nபகவன் முதற்றே உலகு.",
    # Puṟanāṉūṟu 192, line 1, with an edition's punctuation
    "யாதும் ஊரே; யாவரும் கேளிர்;\r\n",
    # commentary style: brackets, section mark, quotes
    "[பரிசில் விரும்பிப் பாடுதல்] §\"விரவியும் வரூஉ மரபின\" (தொல். உவம. 2)",
    # modern prose
    "“இது ₹ 1,250-க்கு விற்கப்பட்டது!” என்றார் — ஸ்ரீ ஷண்முகம்.",
    # an account entry with Tamil numerals and signs
    "௳ ௧௨ ௴ ௩ ௵ ௲௯௱௫௰ ௹ ௨௰ ௶",
    # fractions from the Tamil Supplement
    "௧ 𑿀 𑿁 𑿂 𑿐 𑿓 𑿔 𑿿",
    # English inside Tamil
    "UNESCO அறிக்கை (2024): Tamil 'classical language' ஆனது.",
    # ZWNJ and a soft hyphen
    "க\u200Cஷ பாடு\u00ADதல்",
]


def test_running_text_round_trips():
    for text in SAMPLES:
        assert tlp1.roundtrip(text), text


# ------------------------------------------------------------------ foreign escape (CA, CB)
def test_foreign_characters_round_trip():
    for text in ["abc", "UNESCO அறிக்கை", "café", "Kஉறித்தும்", "naṟṟiṇai", "ω", "日本",
                 chr(0x1D54F), chr(0x1F600), "ஜ" + chr(0x0301), chr(0x10FFFF - 2)]:
        bs = tlp1.encode(text)
        assert tlp1.roundtrip(text), text
        assert T.has_foreign(bs)
        assert all((b & 0xC0) == 0xC0 for u in T.units(bs) if T.has_foreign(u) for b in u)


def test_foreign_bytes():
    assert tlp1.encode("a") == bytes([0xCA, 0xC1, 0xE1])                 # 0x061 = 1, 33
    assert tlp1.encode(chr(0x0FFF)) == bytes([0xCA, 0xFF, 0xFF])
    assert tlp1.encode(chr(0x1000)) == bytes([0xCB, 0xC0, 0xC1, 0xC0, 0xC0])
    assert [len(u) for u in T.units(tlp1.encode("a" + chr(0x1F600) + "."))] == [3, 5, 1]


def test_foreign_escape_is_canonical():
    def ca(cp):
        return bytes([0xCA, 0xC0 | (cp >> 6), 0xC0 | (cp & 63)])
    for cp in (0x2E, 0x20, 0x5E, 0x0B95, 0x0BA2, 0x0BCD, 0x00B7):
        # has its own byte or page entry, or is in the Tamil block
        assert rejects(tlp1.decode, ca(cp)), hex(cp)
    assert rejects(tlp1.decode, bytes([0xCB, 0xC0, 0xC0, 0xC1, 0xE1]))    # 'a' in the long form
    assert rejects(tlp1.decode, bytes([0xCB, 0xC0, 0xCD, 0xE0, 0xC0]))    # a surrogate
    assert rejects(tlp1.decode, bytes([0xCB, 0xC4, 0xD0, 0xC0, 0xC0]))    # above U+10FFFF
    assert rejects(tlp1.decode, bytes([0xCB, 0xC0, 0xC0, 0xC1, 0x05]))    # trail not in C0-FF
    assert rejects(tlp1.decode, bytes([0xCA, 0xC1]))                       # short
    assert rejects(tlp1.decode, bytes([0xCA, 0xC1, 0x01]))


def test_damaged_tamil_is_still_rejected():
    for bad in ["ு", "்", "a" + "ு", "க்ு", "அ" + chr(0x0BA2), chr(0x0B82), chr(0x11FF5)]:
        assert not tlp1.is_tamil(bad), bad


# ------------------------------------------------------------------ folds (normalize)
def test_sri_is_folded_to_sa_sri():
    sha_sri, sa_sri = "ஶ்ரீ", "ஸ்ரீ"
    assert tlp1.encode(sha_sri) == tlp1.encode(sa_sri) == bytes([0xA3, 0x67, 0x09])
    assert tlp1.decode(tlp1.encode(sha_sri)) == sa_sri
    assert T.normalize("ஶ்ரீரங்கம்") == "ஸ்ரீரங்கம்"
    assert tlp1.encode("ஶ")[0] == 0xA1                  # ஶ elsewhere is kept


def test_middle_dot_between_letters_is_aytam():
    dot = chr(0xB7)
    assert tlp1.encode("ப" + dot + "றுளி") == tlp1.encode("பஃறுளி")
    assert T.normalize("எ" + dot + "கு") == "எஃகு"
    for kept in (dot, "1" + dot + "2", "க்" + dot + "க", "ப" + dot + " ", "ப" + dot + "அ"):
        assert T.normalize(kept) == kept and tlp1.roundtrip(kept), kept


# ------------------------------------------------------------------ morpheme boundary
def test_morpheme_boundary_has_no_character():
    bs = tlp1.encode("மரம்^கள்", morph_marker="^")
    assert bs == bytes([0x54, 0x00, 0x67, 0x00, 0x54, 0xC0, 0x40, 0x00, 0x62])
    assert tlp1.decode(bs) == "மரம்கள்"
    assert tlp1.decode(bs, morph_marker="+") == "மரம்+கள்"
    assert tlp1.roundtrip("மரம்^கள்", morph_marker="^")
    assert T.MORPH_BOUNDARY not in tlp1.encode("மரம்^கள்")


if __name__ == "__main__":
    n = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn(); n += 1
    print(f"ok: {n} tests")
