# srt-check

Check subtitles before importing them into a video editor. This small Python
command reports issues by file and line number. It runs locally, reads UTF-8
SubRip files, and leaves the originals untouched.

## Quick start

Use Python 3.9 or later. No packages are required. From the project folder, run

```sh
python3 srt_check.py example.srt
# example.srt: OK
```

On Windows, use `py` in place of `python3`. Pass multiple paths to check a batch.

```sh
python3 srt_check.py "rough cut.srt" final.srt
```

For example, if you change the second cue's start in a copy of
`example.srt` to `00:00:02,050`, the report for that copy will read

```text
copy.srt:6: overlaps line 2 by 250 ms
```

The numbers refer to timing lines in the file. To remove this overlap,
move the second start back to `00:00:02,300` or shorten the first cue.
Review the result against your audio.

## Checks and limits

- Cue numbers should start at 1 and increase by one.
- Use `HH:MM:SS,mmm --> HH:MM:SS,mmm` with an end later than the start.
- Include subtitle text and separate cues with blank lines.
- Start times should be in order. Adjacent cues can share a boundary.
- For each overlap, the report identifies one conflicting cue in time order.
  Intentional overlaps such as simultaneous dialogue are also flagged.

UTF-8 files with a byte order mark, Hindi text, and multiline captions are
supported. This is a timing and structure check. It cannot determine whether
the words match the audio or whether your player renders styling correctly.

| Exit code | Meaning |
| --- | --- |
| 0 | All files passed |
| 1 | At least one subtitle issue |
| 2 | Invalid command or a file could not be read as UTF-8 |

## Development

Run `python3 -m unittest -v` from this directory. When reporting a parsing
problem, include a short fictional sample and the expected result. Keep
private transcripts out of public issues.
