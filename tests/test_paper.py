"""Check the values printed in the paper against the reference codec.

The paper (paper/arxiv/tlp1.tex) restates parts of the specification by hand. This test
reads those statements from the LaTeX source and fails if any of them disagrees with
src/tlp1/codec.py, so the two cannot drift apart unnoticed.

Checked: the consonant table, the vowel examples, the āytam and grantha bytes, the
class masks, the three sound-change formulas, and the assimilation example.

    python3 -m pytest tests            # or
    python3 tests/test_paper.py
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import tlp1  # noqa: E402
from tlp1 import codec as T  # noqa: E402

TEX = (ROOT / "paper" / "arxiv" / "tlp1.tex").read_text(encoding="utf-8")
PULLI = "\u0BCD"


def _byte(letter):
    """The single TLP1 byte of a bare letter as printed in the paper (with or without pulli)."""
    bs = tlp1.encode(letter if letter.endswith(PULLI) else letter + PULLI)
    assert len(bs) == 1, (letter, bs)
    return bs[0]


def _verbatim_after(marker):
    """Lines of the first Verbatim block that follows `marker` in the source."""
    start = TEX.index(marker)
    m = re.search(r"\\begin\{Verbatim\}[^\n]*\n(.*?)\\end\{Verbatim\}", TEX[start:], re.S)
    assert m, marker
    return [ln for ln in m.group(1).splitlines() if ln.strip()]


def _c_expr(expr):
    """A C-style expression from the paper as Python."""
    return expr.replace("&&", " and ").replace("||", " or ")


# ------------------------------------------------------------------ Table 1
ROW = re.compile(r"^(hard|nasal|medial) \\hx\{([0-9A-F]{2})\}--\\hx\{([0-9A-F]{2})\}(.*?)\\\\", re.M)


def test_consonant_table():
    rows = ROW.findall(TEX)
    assert [r[0] for r in rows] == ["hard", "nasal", "medial"], "Table 1 rows not found"
    for cls, lo, hi, cells in rows:
        letters = re.findall(r"\\ta\{([^}]*)\}", cells)
        assert len(letters) == 6, (cls, letters)
        lo, hi = int(lo, 16), int(hi, 16)
        assert hi == lo + 5, cls
        for i, letter in enumerate(letters):
            assert _byte(letter) == lo + i, (cls, letter, hex(_byte(letter)), hex(lo + i))


# ------------------------------------------------------------------ vowels
def test_vowel_examples():
    m = re.search(r"\\ta\{(.)\} \\tr\{u\} is \\hx\{([0-9A-F]{2})\} and \\ta\{(.)\} \\tr\{ū\} is "
                  r"\\hx\{([0-9A-F]{2})\}", TEX)
    assert m, "vowel example not found"
    for letter, hx in ((m.group(1), m.group(2)), (m.group(3), m.group(4))):
        assert tlp1.encode(letter) == bytes([int(hx, 16)]), letter


# ------------------------------------------------------------------ āytam and grantha
def test_aytam_and_grantha_bytes():
    para = TEX[TEX.index(r"\paragraph{Extra and control.}"):]
    para = para[:para.index(r"\section")]

    m = re.search(r"āytam is \\hx\{([0-9A-F]{2})\}", para)
    assert m and tlp1.encode("ஃ") == bytes([int(m.group(1), 16)])

    m = re.search(r"\\ta\{(.)\} \\tr\{j\} is a stop .*?\(\\hx\{([0-9A-F]{2})\}\)", para, re.S)
    assert m, "ஜ byte not found"
    assert _byte(m.group(1)) == int(m.group(2), 16)

    m = re.search(r"the fricatives (.*?) are \\hx\{([0-9A-F]{2})\}--\\hx\{([0-9A-F]{2})\}", para, re.S)
    assert m, "fricative range not found"
    letters = re.findall(r"\\ta\{(.)\}", m.group(1))
    lo, hi = int(m.group(2), 16), int(m.group(3), 16)
    assert len(letters) == hi - lo + 1 == 4, letters
    for i, letter in enumerate(letters):
        assert _byte(letter) == lo + i, (letter, hex(_byte(letter)))


def test_harden_example_for_grantha():
    m = re.search(r"\\texttt\{harden\} maps \\ta\{(.)\} to \\ta\{(.{2})\}", TEX)
    assert m, "harden example not found"
    assert T.harden(_byte(m.group(1))) == _byte(m.group(2))


# ------------------------------------------------------------------ class masks
MASK = re.compile(r"(is_\w+|place)\(b\)\s+(.+?)(?=\s{2,}(?:is_\w+|place)\(b\)|\s*$)")
CODEC = {
    "is_vowel": T.is_uyir, "is_long": T.is_nedil, "is_hard": T.is_vallinam,
    "is_nasal": T.is_mellinam, "is_medial": T.is_idaiyinam, "place": T.place,
}


def test_class_masks():
    found = {}
    for line in _verbatim_after("The class tests are single masks"):
        found.update(MASK.findall(line))
    assert set(found) == set(CODEC), sorted(found)
    for b in range(256):
        env = {"b": b}
        env["is_vowel"] = lambda x: eval(_c_expr(found["is_vowel"]), {"b": x})  # noqa: S307
        for name, expr in found.items():
            got = eval(_c_expr(expr), env)  # noqa: S307
            want = CODEC[name](b)
            if name == "place":
                if not T.is_consonantal(b):
                    continue          # the codec defines place only for consonants
                assert got == want, (name, hex(b))
            else:
                assert bool(got) == bool(want), (name, hex(b))


# ------------------------------------------------------------------ operations
OP = re.compile(r"^(\w+)\(([^)]*)\)\s+(.+)$")


def test_operations():
    ops = {}
    for line in _verbatim_after("Sound changes between classes keep the place"):
        m = OP.match(line.strip())
        assert m, line
        ops[m.group(1)] = ([a.strip() for a in m.group(2).split(",")], m.group(3))
    assert set(ops) == {"harden", "nasalize", "assimilate"}, sorted(ops)
    consonants = sorted(set(T._C.values()) | set(T._GRANTHA.values()))   # assigned bytes only
    assert len(consonants) == 18 + 5
    for name, (args, expr) in ops.items():
        fn = getattr(T, name)
        if len(args) == 1:
            for c in consonants:
                assert eval(_c_expr(expr), {args[0]: c}) & 0xFF == fn(c), (name, hex(c))  # noqa: S307
        else:
            for x in consonants:
                for y in consonants:
                    got = eval(_c_expr(expr), dict(zip(args, (x, y)))) & 0xFF  # noqa: S307
                    assert got == fn(x, y), (name, hex(x), hex(y))


def test_assimilation_example():
    m = re.search(r"\\texttt\{assimilate\(0x([0-9A-F]{2}),0x([0-9A-F]{2})\)\} gives \\hx\{([0-9A-F]{2})\}"
                  r", which is \\ta\{(.{2})\}", TEX)
    assert m, "assimilation example not found"
    n, f, out = (int(m.group(i), 16) for i in (1, 2, 3))
    assert n == _byte("ம்") and f == _byte("க்")
    assert T.assimilate(n, f) == out == _byte(m.group(4))


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_") and callable(v):
            v()
            print("ok", k)
