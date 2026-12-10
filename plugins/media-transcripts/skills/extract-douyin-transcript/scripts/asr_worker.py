"""Transcribe one media file in an isolated process.

faster-whisper pulls in native libraries that can abort the interpreter (for
example CTranslate2 on some ARM builds). Running the work here keeps a crash
inside this process so the caller can still report a clean failure.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import subtitles  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("media")
    parser.add_argument("txt")
    parser.add_argument("srt")
    parser.add_argument("--model", default="small")
    parser.add_argument("--language", default=None)
    args = parser.parse_args()

    from faster_whisper import WhisperModel  # imported late on purpose

    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    segments, info = model.transcribe(args.media, language=args.language or None,
                                      vad_filter=True)
    cues = []
    for segment in segments:
        text = (segment.text or "").strip()
        if text:
            cues.append((float(segment.start), float(segment.end), text))
    if not cues:
        print(json.dumps({"ok": False, "error": "no speech detected"}, ensure_ascii=False))
        return 1
    subtitles.write(cues, args.txt, args.srt)
    print(json.dumps({"ok": True, "language": getattr(info, "language", args.language),
                      "cues": len(cues)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
