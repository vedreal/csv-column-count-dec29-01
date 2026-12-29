"""Verification for main.py: hand cases, exhaustive small alphabets and
random fuzzing against a literal transcription of the brief's scanner,
whole-file shapes, and worst-shape timings. Run: python3 test_main.py
"""

import itertools
import random
import time

from main import count_fields, solve


def reference(line):
    """The brief's scanner, character by character, on bytes."""
    inside = False
    commas = 0
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch == 0x22:  # double-quote
            if inside and i + 1 < n and line[i + 1] == 0x22:
                i += 2  # doubled quote inside: literal, flag stays on
                continue
            inside = not inside
        elif ch == 0x2C and not inside:  # comma outside quotes
            commas += 1
        i += 1
    return commas + 1


HAND = [
    (b"", 1),
    (b"   ", 1),
    (b"a", 1),
    (b"a,b,c", 3),
    (b",", 2),
    (b",,,", 4),
    (b"a,", 2),
    (b",a", 2),
    (b'"a,b",c', 2),
    (b'"a,b" ,c', 2),  # brief prints 3; scanner (and tests) give 2
    (b'say "hi, there", ok', 2),
    (b'"a""b",c', 2),
    (b'"a""b,c', 1),  # doubled quote, never closed
    (b'""', 1),
    (b'"""', 1),
    (b'""""', 1),
    (b'"""""', 1),
    (b'""a,b', 2),  # empty quoted section, then outside comma
    (b'a""b,c', 2),  # no doubled exception outside quotes
    (b'a"""b,c', 1),  # open, then doubled literal, unclosed
    (b'"unclosed,a,b', 1),
    (b'"a","b","c"', 3),
    (b'"a" , "b" ,c', 3),
    (b'5"10, x', 1),  # quote mid-field opens; comma inside
    (b'5"10", x', 2),
    (b"a\\,b", 2),  # backslash escapes nothing
    (b'"a\\",b', 2),  # backslash before quote does not escape it
    (b"'a,b',c", 3),  # single quotes quote nothing
    (b"a;b,c", 2),
    (b"a\tb,c", 2),
    (b"&quot;a,b&quot;,c", 3),
    (b'"",', 2),
    (b',""', 2),
    (b'"a"",b"', 1),  # doubled inside, then comma still inside, close at end
    ("a，b,c".encode(), 2),  # fullwidth comma is data
    ("“a,b”,c".encode(), 3),  # curly quotes are data
    ("«a,b»,c".encode(), 3),
    (b"\xef\xbb\xbfa,b", 2),  # BOM is data
    (b"a\x00b,c", 2),  # NUL is data
    (b"a\x0bb,c", 2),  # vertical tab is data
    (b"a\x0cb,c", 2),  # form feed is data
    ("a\u2028b,c".encode(), 2),  # line separator is data, not a line end
    ("a\u0085b,c".encode(), 2),
    ("emoji \U0001f600, x".encode(), 2),
    (b'"a,b\r",c', 2),  # CR (absent in tests) would just be data
]


def check_hand():
    for line, want in HAND:
        got = count_fields(line)
        assert got == want, (line, got, want)
        assert reference(line) == want, (line, "reference", want)
    print(f"hand cases: {len(HAND)} ok")


def check_exhaustive():
    total = 0
    for alphabet, max_len in [(b'a," ', 8), (b',"\';\\', 7), (b',"ab', 8)]:
        chars = [bytes([c]) for c in alphabet]
        for length in range(max_len + 1):
            for parts in itertools.product(chars, repeat=length):
                line = b"".join(parts)
                assert count_fields(line) == reference(line), line
                total += 1
    print(f"exhaustive: {total} lines ok")


def check_fuzz():
    rng = random.Random(20261229)
    alphabet = b'ab,,"\'\\; \t\x00\x0b'
    for trial in range(60000):
        n = rng.randrange(0, 60)
        # Bias towards quotes/commas and runs of them.
        line = bytes(rng.choice(alphabet) for _ in range(n))
        assert count_fields(line) == reference(line), line
    for trial in range(20000):
        pieces = []
        for _ in range(rng.randrange(0, 12)):
            pieces.append(rng.choice([b'"', b'""', b'"""', b",", b",,", b"a", b" ", b'"x,y"', b""]))
        line = b"".join(pieces)
        assert count_fields(line) == reference(line), line
    print("fuzz: 80000 lines ok")


def check_files():
    cases = [
        (b"\n", b"1\n"),  # one empty line
        (b"\n\n\n", b"1\n1\n1\n"),  # only empty lines
        (b"a,b\n\n", b"2\n1\n"),  # empty last line kept
        (b"\na,b\n", b"1\n2\n"),  # empty first line
        (b"a,b", b"2\n"),  # no trailing LF tolerated
        (b"", b""),  # empty file: no lines
        (b'"a,b" ,c\nsay "hi, there", ok\n,\n', b"2\n2\n2\n"),
        (b"a,b\r\nc,d\r\n", b"2\n2\n"),  # CRLF: CR is inert data
    ]
    for data, want in cases:
        got = solve(data)
        assert got == want, (data, got, want)
    # Flag resets every line: unclosed quote must not leak.
    assert solve(b'"open,a\nb,c\n') == b"1\n2\n"
    print(f"whole-file: {len(cases) + 1} cases ok")


def check_perf():
    shapes = {}
    shapes["500k short lines"] = b"a,b,c\n" * 499999 + b"x" * 0 + b"a,b\n"
    heavy = (b"a," * 69999) + b"a" + (b'a"' * 69999)  # 69,999 commas, 69,999 quotes
    shapes["one 70k-field line x20"] = (heavy + b"\n") * 20
    stretches = b'"a,b"' * 35000  # 35,000 quoted stretches
    shapes["35k stretches x20"] = (stretches + b"\n") * 20
    big_line = (b'x,"y,z",w ' * 100000)[:1000000]
    shapes["9 x 1MB lines"] = (big_line + b"\n") * 9
    shapes["12MB mixed"] = (b'"a,b",c,d\n' * 100000) + (big_line + b"\n") * 9
    for name, data in shapes.items():
        start = time.perf_counter()
        out = solve(data)
        elapsed = time.perf_counter() - start
        print(f"perf {name}: {len(data)} bytes -> {len(out)} bytes in {elapsed:.3f}s")
        assert elapsed < 3.0, (name, elapsed)
    # The heavy line's own answer: 69,999 outside commas before quotes start.
    assert count_fields(heavy) == 70000, count_fields(heavy)
    assert count_fields(stretches) == 1


if __name__ == "__main__":
    check_hand()
    check_exhaustive()
    check_fuzz()
    check_files()
    check_perf()
    print("ALL OK")
