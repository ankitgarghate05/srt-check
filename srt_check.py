"""Check UTF-8 SubRip files without modifying them."""

import argparse
from dataclasses import dataclass
from pathlib import Path
import re
import sys

STAMP = r"[0-9]{2,}:[0-5][0-9]:[0-5][0-9],[0-9]{3}"
TIMING = re.compile(rf"({STAMP})\s*-->\s*({STAMP})(?:\s+.*)?")


@dataclass(frozen=True)
class Issue:
    line: int
    message: str


def milliseconds(stamp: str) -> int:
    h, m, s, ms = map(int, re.split("[:,]", stamp))
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def blocks(text: str):
    block = []
    first = 1
    for line, value in enumerate(text.lstrip("\ufeff").splitlines(), 1):
        if value.strip():
            if not block:
                first = line
            block.append(value.strip())
        elif block:
            yield first, block
            block = []
    if block:
        yield first, block


def check(text: str) -> list[Issue]:
    """Report structural issues and one prior conflict per overlapping cue."""
    issues = []
    intervals = []
    previous_start = None
    count = 0
    for count, (line, block) in enumerate(blocks(text), 1):
        numbered = block[0].isascii() and block[0].isdigit()
        if not numbered:
            issues.append(Issue(line, "missing or invalid cue number"))
        elif (block[0].lstrip("0") or "0") != str(count):
            issues.append(Issue(line, f"expected cue number {count}"))

        offset = 0 if "-->" in block[0] else 1
        if len(block) <= offset:
            issues.append(Issue(line, "missing timing line"))
            continue
        row = line + offset
        match = TIMING.fullmatch(block[offset])
        if not match:
            issues.append(Issue(row, "invalid timing, expected HH:MM:SS,mmm --> HH:MM:SS,mmm"))
            continue
        if len(block) == offset + 1:
            issues.append(Issue(row, "missing subtitle text"))
        for i, value in enumerate(block[offset + 1:], row + 1):
            if TIMING.fullmatch(value):
                issues.append(Issue(i, "unexpected timing, check for a missing blank line"))

        start, end = map(milliseconds, match.groups())
        if end <= start:
            issues.append(Issue(row, "end must be later than start"))
            continue
        if previous_start is not None and start < previous_start:
            issues.append(Issue(row, "cue starts out of order"))
        previous_start = start
        intervals.append((start, row, end))

    if count == 0:
        issues.append(Issue(1, "no cues found"))
    # Keep the longest active interval so nested cues do not hide conflicts.
    furthest, source = -1, None
    for start, row, end in sorted(intervals):
        if start < furthest:
            duration = min(end, furthest) - start
            issues.append(Issue(row, f"overlaps line {source} by {duration} ms"))
        if end > furthest:
            furthest, source = end, row
    return sorted(issues, key=lambda issue: issue.line)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path, help="one or more .srt files")
    status = 0
    for path in parser.parse_args(argv).files:
        try:
            issues = check(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError) as error:
            print(f"{path}: {error}", file=sys.stderr)
            status = 2
            continue
        if issues:
            status = max(status, 1)
            for issue in issues:
                print(f"{path}:{issue.line}: {issue.message}")
        else:
            print(f"{path}: OK")
    return status


if __name__ == "__main__":
    sys.exit(main())
