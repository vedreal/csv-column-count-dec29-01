"""CSV column count: report, per line, how many CSV fields it holds.

The scanner is the brief's, taken to the letter (it is not RFC 4180 and not
the csv module):

- A double-quote toggles the in-quotes flag wherever it stands, except that
  a double-quote immediately followed by another double-quote while inside
  quotes consumes both as one literal quote and leaves the flag on.
- A comma while the flag is off ends the current field. The field count of
  a line is one more than its outside-quote commas; an empty line has one
  field. The flag starts off again on every line.
- Only the comma (U+002C) and the double-quote (U+0022) mean anything, and
  lines end at LF and nowhere else.

Input is valid UTF-8, and the bytes for comma, double-quote and LF never
occur inside a multi-byte UTF-8 sequence, so the scan runs on raw bytes and
every other character (BOM, NUL, look-alike commas and quotes, separators
such as U+2028) is inert data that cannot change a count.

Reads the only file in /input (<id>.in) and writes /output/<id>.out: one
plain decimal count per input line, in order, each followed by LF.
Standard library only.
"""

import os

_COMMA = b","
_QUOTE = b'"'
_LF = b"\n"


def count_fields(line):
    """Field count of one line (bytes without its LF) by the brief's scanner."""
    if _QUOTE not in line:
        return line.count(_COMMA) + 1
    # Split at the double-quotes. The pieces between separators alternate
    # outside/inside, with one correction: while inside, a separator whose
    # next piece is empty and which is followed by another separator is the
    # first half of a doubled quote (two quote bytes side by side), so both
    # separators are consumed as a literal quote and the flag stays on.
    pieces = line.split(_QUOTE)
    last = len(pieces) - 1
    commas = 0
    inside = False
    i = 0
    while i <= last:
        if not inside:
            commas += pieces[i].count(_COMMA)
        if i == last:
            break
        if inside and i + 2 <= last and not pieces[i + 1]:
            # Doubled quote inside quotes: skip the empty piece between the
            # two quote bytes and the second separator; still inside.
            i += 2
            continue
        inside = not inside
        i += 1
    return commas + 1


def solve(data):
    """Whole input file (bytes) -> whole answer file (bytes)."""
    if not data:
        return b""
    lines = data.split(_LF)
    if data.endswith(_LF):
        # The file ends with an LF; the piece after it is not a line. An
        # empty last line is a real empty piece before that final LF and
        # is kept.
        lines.pop()
    count = count_fields
    answers = [str(count(line)) for line in lines]
    return ("\n".join(answers) + "\n").encode("ascii")


def main():
    # The contract puts exactly one file in /input; prefer a .in name if
    # anything else ever sits beside it, and take it deterministically.
    entries = os.listdir("/input")
    names = [name for name in entries if name.endswith(".in")] or entries
    name = sorted(names)[0]
    with open(os.path.join("/input", name), "rb") as handle:
        data = handle.read()
    stem = name[:-3] if name.endswith(".in") else name
    os.makedirs("/output", exist_ok=True)
    with open(os.path.join("/output", stem + ".out"), "wb") as handle:
        handle.write(solve(data))


if __name__ == "__main__":
    main()
