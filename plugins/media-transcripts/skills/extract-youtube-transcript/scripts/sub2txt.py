"""Convert VTT or SRT captions to plain text."""
import argparse
import html
import re
from pathlib import Path

TIMING = re.compile(r"^\s*(?:(\d+):)?(\d\d):(\d\d)[.,](\d{3})\s+-->")
TAG = re.compile(r"<[^>]+>")


def convert(path):
    if path.suffix.lower() not in {".srt", ".vtt"}:
        raise ValueError("Expected a VTT or SRT file")
    paragraphs = []
    previous_lines = []
    previous_start = None
    for cue in re.split(r"\n[ \t]*\n", path.read_text(encoding="utf-8-sig")):
        lines = cue.splitlines()
        if not lines or lines[0].startswith(("NOTE", "STYLE", "REGION")):
            continue
        for index, line in enumerate(lines[:2]):
            match = TIMING.match(line)
            if match:
                break
        else:
            continue
        hours, minutes, seconds, millis = (int(part or 0) for part in match.groups())
        start = hours * 3600 + minutes * 60 + seconds + millis / 1000
        current = [html.unescape(TAG.sub("", line)).strip() for line in lines[index + 1:]]
        current = [line for line in current if line]
        if not current:
            continue
        overlap = 0
        if previous_start is not None and 0 <= start - previous_start <= 3:
            for count in range(min(len(previous_lines), len(current)), 0, -1):
                if previous_lines[-count:] == current[:count]:
                    overlap = count
                    break
        if current[overlap:]:
            paragraphs.append(" ".join(current[overlap:]))
        previous_lines, previous_start = current, start
    return "\n".join(paragraphs) + ("\n" if paragraphs else "")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("subtitle", type=Path)
    parser.add_argument("-o", "--out", type=Path, required=True)
    args = parser.parse_args()
    text = convert(args.subtitle)
    if not text.strip():
        parser.exit(1, "No subtitle text found.\n")
    args.out.write_text(text, encoding="utf-8")
