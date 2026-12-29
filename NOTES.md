# NOTES — First to pass: CSV column count

Slug: u-hazel-marten-61-8892-first-to-pass-csv-column-count-3d3d3f78
Prize: $2, first entry to pass all 12 hidden tests wins; deadline 2026-12-31T09:00Z.
Contract source used: competition.yaml in the kit (RULES.txt not re-opened; it was
the file that raised the earlier security flag, and kang approved proceeding
2026-12-29 16:20 WIB). Kit fee: none ("There is no entry fee").

## Scoring map (what decides pass/fail, point by point)

First-to-pass, objective: every hidden test must match byte for byte, one wrong
line fails that test, and only the earliest all-pass entry wins. So correctness
on the exact scanner semantics is everything; speed only has to stay inside
the caps (3 s most tests, 10 s largest/many-of-one-thing, 12 s most-lines).

1. Output shape: one plain decimal integer per input line, in order, each
   followed by LF, nothing else (no spaces, sign, leading zero, BOM, CR, or
   missing final LF). Answer file at most 1,048,576 bytes.
2. Field count of a line = 1 + commas outside quoted sections. Empty line = 1
   (the empty field). A line of spaces = 1. A line of commas = commas + 1.
   A line of double-quotes alone = 1.
3. Scanner, to the letter (NOT Python's csv module, NOT RFC 4180):
   - A double-quote (U+0022) toggles the in-quotes flag wherever it stands,
     not only at a field start: `say "hi, there", ok` = 2.
   - Exception: a double-quote immediately followed by another double-quote
     WHILE INSIDE quotes consumes both as one literal quote, flag stays on.
     Outside quotes there is no such exception: `""` opens then closes.
   - A comma (U+002C) while the flag is off ends a field; inside, it is data.
   - An unclosed quote keeps the flag on to end of line; the next line starts
     with the flag off again.
   - Text between a closing quote and the next comma changes nothing:
     `"a,b" ,c` = 2 (the brief's printed 3 is wrong; tests follow the scanner).
4. Only U+002C and U+0022 mean anything. Backslash escapes nothing; single
   quote, backtick, semicolon, tab, brackets, `&quot;`, and look-alike
   commas/quotes from other scripts are ordinary characters. Input is valid
   UTF-8 and may hold BOM, NUL, emoji, many scripts — none affect the count,
   so scanning raw bytes is exact (comma/quote/LF bytes never occur inside a
   multi-byte UTF-8 sequence).
5. Lines end at LF and nowhere else. Every line ends with LF, the last too;
   no extra line follows. An empty last line means the file ends in two LFs.
   No CR occurs; VT, FF, U+001C–U+001F, U+0085, U+2028, U+2029 are part of
   their line, so splitlines() would be wrong. Splitting bytes on b"\n" and
   dropping exactly the one artifact piece after the final LF is exact.
6. I/O contract: program at repo root (main.py for Python 3.13, run as
   `python3 -P -s /bot/main.py`, or main.ts; hold only one). It reads the only
   file in /input, /input/<id>.in, writes /output/<id>.out with the same id,
   gets no argument, stdin is empty, stdout is not judged (keep it silent),
   exit code 0, deterministic across two runs, stdlib only, no network,
   1 CPU / 1024 MB.
7. Sizes to survive: up to 500,000 lines, file at most 12,000,000 bytes, line
   at most 1,000,000 bytes, fewer than 70,000 commas and 70,000 double-quotes
   per line, 35,000 quoted stretches in one line (last unclosed), a line with
   69,999 boundary commas (70,000 fields) plus 69,999 quotes. No recursion
   per character/field/stretch; no fixed-size buffers.
8. Known slow shapes to avoid (from the contract's timing notes): cutting
   quoted stretches out one at a time rebuilding the line; recounting quotes
   before every comma; a plain Python per-letter loop at top level (2–3.5x
   slower than inside a function); reopening output per line; copying the
   rest of the line per character; field-by-field `+=` gathering.

## Design chosen

Bytes in, bytes out, all logic inside functions.

- Read the whole input file as bytes (at most 12 MB).
- Split on b"\n"; if the data ends with LF (contract: it does), drop exactly
  the final empty artifact piece. An empty file yields no lines; a file of
  LFs yields that many empty lines, each answering 1.
- Per line:
  - No double-quote byte: answer = line.count(b",") + 1 (C-speed count).
  - With quotes: split the line on b'"' into pieces and walk the pieces with
    the flag. Pieces alternate outside/inside, except that the doubled-quote
    rule is handled explicitly: while inside, a quote separator whose next
    piece is empty and which is followed by another separator is the first of
    a doubled pair — consume both separators, stay inside, and continue with
    the piece after the empty one. Commas are counted (C-speed) only in
    outside pieces. This is the contract's own "split at the double-quotes"
    family, with the doubled-quote skip made explicit, and it never rescans:
    each byte is touched a constant number of times by C loops.
- Collect answers as strings and write one joined block ending with LF.

Why not the csv module: its quote rules differ (quotes special only at field
start, etc.) and the contract names it as a failing approach. Why not a
per-character Python loop: correct but the slowest correct shape on the
500,000-line / 12 MB tests under slow graders; the split+count design keeps
the Python-level work proportional to lines + quote pieces, not bytes.

## Verification plan

- Hand cases for every rule above, including `"a,b" ,c` = 2, `say "hi, there", ok` = 2,
  empty/spaces/commas/quotes-only lines, unclosed quotes, doubled quotes in
  every position (start, middle, end, runs of 2–6), quotes mid-field, text
  after a closing quote, backslash/single-quote/semicolon/tab non-escapes,
  look-alike Unicode commas/quotes, BOM/NUL/VT/FF/U+2028 inside a line,
  empty first/last line, file of only LFs, no trailing newline tolerated.
- Differential fuzzing against a literal per-character transcription of the
  brief's scanner (independent implementation) over small alphabets
  exhaustively and random longer lines.
- Whole-file checks: solve() on multi-line inputs vs per-line reference,
  including trailing empty line and 500,000-line shape.
- Performance: synthetic worst shapes (500k short lines; 12 MB with 1 MB
  lines; 69,999 commas + 69,999 quotes line; 35,000 stretches) timed locally.
- Kit public examples if extractable without opening RULES.txt, else the
  kit check + practice grade after submit reports them.

## Verification results (2026-12-29, local)

- Hand cases: 45 ok, including `"a,b" ,c` = 2 and `say "hi, there", ok` = 2.
- Exhaustive vs the literal reference scanner: 272,418 lines over the
  alphabets `a," ` (to length 8), `,"';\` (to length 7) and `,"ab` (to
  length 8), zero disagreements.
- Fuzz vs the reference: 80,000 random/run-biased lines, zero disagreements.
- Whole-file shapes: 9 cases ok (only-LFs file, empty first/last line kept,
  flag reset between lines, CRLF inert, missing trailing LF tolerated).
- Kit public examples, byte-exact: ex1-brief, ex2-brief, ex3-corners,
  p1-practice (12,000,000 bytes, 0.125 s), p2-lines (500,000 lines, 0.609 s).
- Synthetic worst shapes: 500k short lines 0.38 s; twenty 69,999-comma +
  69,999-quote lines 0.22 s; twenty 35,000-stretch lines 0.15 s; nine 1 MB
  lines 0.43 s; 10 MB mixed 0.77 s. All far inside the 3/10/12 s caps even
  at the slowest grader pace the contract describes (~4.4x).
- Revision round: solve() micro-optimised (single endswith, local binding),
  main() reads /input once; full suite and examples re-run byte-exact after
  the revision.

## Self-score against the map

Every scoring-map point is covered by a named test above: output shape and
line splitting by the whole-file cases and the byte-exact examples, scanner
semantics by hand/exhaustive/fuzz against an independent literal scanner,
inert characters by hand cases (BOM, NUL, VT, FF, U+0085, U+2028, fullwidth
comma, curly quotes), sizes and speed by the practice files and synthetic
worst shapes. No known gap; the only untestable part locally is the hidden
tests themselves, which the contract says follow the same scanner.
