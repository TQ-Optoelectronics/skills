"""Read caption files and write both a plain transcript and an SRT track."""
from __future__ import annotations

import html
import re
from pathlib import Path

TIMING = re.compile(
    r"^\s*(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})\s*-->\s*"
    r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})"
)
TAG = re.compile(r"<[^>]+>")


def _seconds(hours, minutes, seconds, fraction):
    millis = int((fraction or "0").ljust(3, "0")[:3])
    return (int(hours or 0) * 3600) + (int(minutes) * 60) + int(seconds) + millis / 1000


def parse(path):
    """Return cues as (start_seconds, end_seconds, text) tuples."""
    content = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    cues = []
    for block in re.split(r"\n[ \t]*\n", content):
        lines = [line for line in block.splitlines() if line.strip()]
        if not lines or lines[0].startswith(("NOTE", "STYLE", "REGION", "WEBVTT")):
            continue
        timing_index = None
        for index, line in enumerate(lines[:3]):
            if TIMING.match(line):
                timing_index = index
                break
        if timing_index is None:
            continue
        match = TIMING.match(lines[timing_index])
        start = _seconds(*match.groups()[:4])
        end = _seconds(*match.groups()[4:])
        text = " ".join(
            html.unescape(TAG.sub("", line)).strip() for line in lines[timing_index + 1:]
        ).strip()
        text = re.sub(r"\s+", " ", text)
        if text:
            cues.append((start, end, text))
    return cues


def stamp(seconds):
    millis = int(round(seconds * 1000))
    hours, millis = divmod(millis, 3600000)
    minutes, millis = divmod(millis, 60000)
    whole, millis = divmod(millis, 1000)
    return f"{hours:02d}:{minutes:02d}:{whole:02d},{millis:03d}"


def to_text(cues):
    return "\n".join(text for _, _, text in cues).strip() + "\n"


def to_srt(cues):
    blocks = []
    for index, (start, end, text) in enumerate(cues, start=1):
        blocks.append(f"{index}\n{stamp(start)} --> {stamp(end)}\n{text}")
    return "\n\n".join(blocks) + "\n"


def write(cues, txt_path, srt_path):
    Path(txt_path).write_text(to_text(cues), encoding="utf-8")
    Path(srt_path).write_text(to_srt(cues), encoding="utf-8")
    return cues
