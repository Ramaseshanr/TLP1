"""Tests for the TLP1 reference codec.

Run from the repository root:

    python3 -m pytest tests            # or
    python3 tests/test_tlp1.py

The corpus-scale round trip (1,837,644 tokens) needs the source corpora and is
run with tools/validate_corpus.py; these tests need nothing but the codec.
"""
import pathlib
import sys
import unicodedata

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
import tlp1  # noqa: E402
from tlp1 import codec as T  # noqa: E402


# ------------------------------------------------------------------ round trip
WORDS = [
    "மரம்", "மரங்கள்", "தமிழ்", "அகர முதல எழுத்தெல்லாம்",
    "கண்கள்", "வாழ்க்கை", "எஃகு", "ஜன்னல்", "ஹரி", "ஔவை",
    "கொடு", "கோடு", "கௌவை", "ஆண் ஆட்சி", "ஆண்ஆட்சி", "ஆணாட்சி",
    "ஜ்அ", "ஸ்ஆ", "க்ஷ", "ஸ்ரீ", "ஷண்முகம்", "ஶ்ரீ",
]


def test_round_trip_samples():
    for w in WORDS:
        assert tlp1.roundtrip(w), w


def test_round_trip_decomposed_input():
    # ொ written as ெ + ா must normalise and come back composed.
    decomposed = "க" + "ெ" + "ா" + "டு"
    assert tlp1.decode(tlp1.encode(decomposed)) == unicodedata.normalize("NFC", decomposed)


def test_compound_seam_after_grantha():
    # Version 1.0 recorded the seam only after a native consonant, so ஜ்அ came back as ஜ.
    assert tlp1.encode("ஜ்அ") != tlp1.encode("ஜ")
    assert tlp1.decode(tlp1.encode("ஜ்அ")) == "ஜ்அ"


def test_compound_seam_keeps_spellings_apart():
    a, b = tlp1.encode("ஆண்ஆட்சி"), tlp1.encode("ஆணாட்சி")
    assert a != b
    assert T.PADA_BOUNDARY in a and T.PADA_BOUNDARY not in b


# ------------------------------------------------------------------ rejection
def test_rejects_non_tamil_and_malformed():
    # Up to 1.2 digits and Latin were rejected too; 1.3 encodes them (tests/test_tlp13.py).
    # What is still rejected is damaged Tamil: orphan signs and the unassigned U+0BA2.
    for bad in ["ு", "்", "க்ு", "அ" + chr(0x0BA2)]:
        try:
            tlp1.encode(bad)
        except tlp1.TLP1Error:
            continue
        raise AssertionError(f"accepted {bad!r}")


def test_unassigned_bytes_do_not_decode():
    # 0x72 is the byte draft 1 produced for nasalised ல்; it is not a phoneme.
    # 0x90 and 0x92-0x94 are the grantha values of version 1.0, retired in 1.1.
    for b in (0x05, 0x06, 0x07, 0x46, 0x72, 0x81, 0x90, 0x92, 0x93, 0x94, 0x95, 0xA4, 0xEA, 0xFF):
        try:
            tlp1.decode(bytes([b]))
        except tlp1.TLP1Error:
            continue
        raise AssertionError(f"decoded 0x{b:02X}")


# ------------------------------------------------------------------ layout
def b(ch):
    return tlp1.encode(ch + T.PULLI)[0] if ch not in T._V else tlp1.encode(ch)[0]


def test_vowel_length_is_bit_3():
    for short, long_ in [("அ", "ஆ"), ("இ", "ஈ"), ("உ", "ஊ"), ("எ", "ஏ"), ("ஒ", "ஓ")]:
        assert b(long_) == b(short) | 0x08


def test_classes_are_single_masks():
    for ch in T._VALLINAM:
        assert (b(ch) & 0xF0) == 0x40
    for ch in T._MELLINAM:
        assert (b(ch) & 0xF0) == 0x50
    for ch in T._IDAIYINAM:
        assert (b(ch) & 0xF0) == 0x60


def test_classes_are_not_unicode_ranges():
    # None of the three classes is a contiguous run of code points.
    for series in (T._VALLINAM, T._MELLINAM, T._IDAIYINAM):
        cps = sorted(ord(c) for c in series)
        span = set(range(cps[0], cps[-1] + 1))
        others = {chr(c) for c in span} - set(series)
        assert any(o in T._C for o in others), series


# Tolkāppiyam, Eḻuttatikāram, Piṟappiyal: nūṟpā -> (stop, nasal)
PIRAPPIYAL = [(7, "க", "ங"), (8, "ச", "ஞ"), (9, "ட", "ண"),
              (11, "த", "ந"), (15, "ப", "ம"), (12, "ற", "ன")]


def test_place_field_follows_pirappiyal():
    places = []
    for _, stop, nasal in PIRAPPIYAL:
        assert T.place(b(stop)) == T.place(b(nasal))
        places.append(T.place(b(stop)))
    assert sorted(places) == list(range(6))


# ------------------------------------------------------------------ operations
def test_assimilation_m_before_k():
    assert T.assimilate(b("ம"), b("க")) == b("ங")   # maram + kaḷ -> maraṅkaḷ


def test_harden_and_nasalize_cover_every_consonant_at_a_stop_place():
    for ch in T._VALLINAM + T._MELLINAM + [c for c in T._IDAIYINAM if c not in "ழர"]:
        assert T.decode(bytes([T.harden(b(ch))]))      # a real hard consonant
        assert T.decode(bytes([T.nasalize(b(ch))]))    # a real nasal
    assert T.harden(b("ல")) == b("ற")                   # Naṉṉūl 227
    assert T.harden(b("ள")) == b("ட")


# ------------------------------------------------------------------ grantha (version 1.1)
# Places as the Sanskrit phonetic tradition gives them (Siddhāntakaumudī, after Pāṇinian
# śikṣā): h with the throat (k-row), j and ś palatal, ṣ retroflex, s dental.
GRANTHA_PLACES = {"ஹ": 0, "ஜ": 1, "ஶ": 1, "ஷ": 2, "ஸ": 3}


def test_grantha_bytes():
    assert {g: T._GRANTHA[g] for g in "ஜஹஶஷஸ"} == {
        "ஜ": 0x91, "ஹ": 0xA0, "ஶ": 0xA1, "ஷ": 0xA2, "ஸ": 0xA3}


def test_grantha_place_is_real():
    for g, p in GRANTHA_PLACES.items():
        bt = T._GRANTHA[g]
        assert T.place(bt) == p, g
        assert T.is_grantha(bt) and T.is_consonantal(bt) and not T.is_mey(bt), g
    # each grantha shares its place with the native hard consonant of that row
    assert T.place(T._GRANTHA["ஜ"]) == T.place(b("ச"))
    assert T.place(T._GRANTHA["ஷ"]) == T.place(b("ட"))
    assert T.place(T._GRANTHA["ஸ"]) == T.place(b("த"))
    assert T.place(T._GRANTHA["ஹ"]) == T.place(b("க"))


def test_grantha_classes_are_masks():
    for g in "ஹஶஷஸ":
        assert (T._GRANTHA[g] & 0xF0) == 0xA0          # fricative series
    assert (T._GRANTHA["ஜ"] & 0xF0) == 0x90            # stop series
    assert not T.is_grantha(T.AYTAM)


def test_operations_reject_non_consonants():
    for bad in (0x00, 0x08, T.AYTAM, T.WORD_BOUNDARY):
        for op in (T.harden, T.nasalize):
            try:
                op(bad)
            except tlp1.TLP1Error:
                continue
            raise AssertionError(f"{op.__name__} accepted 0x{bad:02X}")


def test_harden_grantha_gives_homorganic_native():
    # Computing, not licensing: the mask gives the native consonant at the same place.
    assert T.harden(T._GRANTHA["ஜ"]) == b("ச")
    assert T.harden(T._GRANTHA["ஷ"]) == b("ட")
    assert T.harden(T._GRANTHA["ஸ"]) == b("த")
    assert T.harden(T._GRANTHA["ஹ"]) == b("க")


# ------------------------------------------------------------------ ழ் and ர் (version 1.2)
def test_zha_and_ra_are_off_the_stop_scale():
    # Piṟappiyal 13 names ர and ழ together: neither is made at a stop place.
    assert b("ழ") == 0x66 and b("ர") == 0x67
    for ch in "ழர":
        for op in (T.harden, T.nasalize):
            try:
                op(b(ch))
            except tlp1.TLP1Error:
                continue
            raise AssertionError(f"{op.__name__} accepted {ch}")
        try:
            T.assimilate(b("ம"), b(ch))
        except tlp1.TLP1Error:
            continue
        raise AssertionError(f"assimilate accepted {ch}")
    assert 0x60 not in T._R_C and 0x63 not in T._R_C     # the 1.1 values are retired


if __name__ == "__main__":
    n = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn(); n += 1
    print(f"ok: {n} tests")
