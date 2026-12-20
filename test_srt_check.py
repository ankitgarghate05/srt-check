"""Run with python3 -m unittest -v."""

import io
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from srt_check import Issue, check, main


def cue(number, start, end, text="नमस्ते"):
    return f"{number}\n00:00:{start},000 --> 00:00:{end},000\n{text}"


class CheckTests(unittest.TestCase):
    def test_adjacent_cues_bom_crlf(self):
        data = cue(1, "00", "01") + "\n \n" + cue(2, "01", "02", "Hello\nworld")
        self.assertEqual(check("\ufeff" + data.replace("\n", "\r\n")), [])

    def test_nested_overlap(self):
        data = "\n\n".join([cue(1, "01", "10"), cue(2, "02", "03"), cue(3, "09", "11")])
        self.assertEqual(check(data), [Issue(6, "overlaps line 2 by 1000 ms"),
                                       Issue(10, "overlaps line 2 by 1000 ms")])

    def test_out_of_order_without_overlap(self):
        data = cue(1, "04", "05") + "\n\n" + cue(2, "01", "02")
        self.assertEqual(check(data), [Issue(6, "cue starts out of order")])

    def test_invalid_times(self):
        for start, end in [("01", "01"), ("05", "04"), ("00", "60"), ("00", "X")]:
            with self.subTest(start=start, end=end):
                self.assertEqual(check(cue(1, start, end))[0].line, 2)

    def test_missing_number_and_text(self):
        self.assertEqual(check("00:00:01,000 --> 00:00:02,000"),
                         [Issue(1, "missing or invalid cue number"), Issue(1, "missing subtitle text")])

    def test_missing_separator(self):
        data = cue(1, "00", "01") + "\n" + cue(2, "02", "03")
        self.assertEqual(check(data)[0].line, 5)

    def test_empty_and_incomplete(self):
        self.assertEqual(check("\n "), [Issue(1, "no cues found")])
        self.assertEqual(check("1"), [Issue(1, "missing timing line")])

    def test_file_status_and_read_only_behavior(self):
        with TemporaryDirectory() as folder, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            path = Path(folder) / "reel.srt"
            path.write_text(cue(1, "01", "02"), encoding="utf-8")
            original = path.read_bytes()
            self.assertEqual(main([str(path)]), 0)
            self.assertEqual(path.read_bytes(), original)
            path.write_bytes(b"")
            self.assertEqual(main([str(path)]), 1)
            self.assertEqual(main([str(path) + ".missing", str(path)]), 2)
            path.write_bytes(b"\xff")
            self.assertEqual(main([str(path)]), 2)
