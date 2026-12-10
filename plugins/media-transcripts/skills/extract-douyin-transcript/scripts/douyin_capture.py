"""Capture a Douyin video and prepare its transcript.

Drives a local Chromium based browser over the DevTools protocol, reads the
``aweme/detail`` payload the page itself receives, downloads the muxed stream,
and writes a plain transcript plus an SRT track. Prints one JSON object.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import capture_core  # noqa: E402


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", nargs="+", help="Douyin URL or quoted share text")
    parser.add_argument("--out", type=Path, default=Path("video"),
                        help="folder for downloads and transcripts (default: video)")
    parser.add_argument("--media", choices=["video", "audio", "both", "none"], default="audio",
                        help="what to keep: audio only (default), video, both, or none")
    parser.add_argument("--transcript", dest="transcript", action="store_true", default=True,
                        help="write .txt and .srt transcripts (default)")
    parser.add_argument("--no-transcript", dest="transcript", action="store_false",
                        help="skip the transcript step")
    parser.add_argument("--asr", choices=["auto", "off"], default="auto",
                        help="auto falls back to local faster-whisper when no caption exists")
    parser.add_argument("--asr-model", default="small",
                        help="faster-whisper model: tiny, base, small, medium, large-v3")
    parser.add_argument("--language", default=None,
                        help="force a speech language such as zh; empty means detect")
    parser.add_argument("--browser", default=None, help="path to a Chromium based browser")
    parser.add_argument("--no-sandbox", action="store_true",
                        help="skip the sandbox probe in a trusted, isolated Linux container")
    parser.add_argument("--headed", action="store_true", help="show the browser window")
    parser.add_argument("--wait", type=int, default=40, help="seconds to wait for the payload")
    parser.add_argument("--warmup", type=int, default=9,
                        help="seconds spent on the home page to collect cookies")
    parser.add_argument("--retries", type=int, default=3, help="attempts before giving up")
    parser.add_argument("--info-only", action="store_true", help="metadata only, no download")
    parser.add_argument("--keep-raw", action="store_true",
                        help="include the raw aweme payload in the metadata file")
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    args.out = args.out.expanduser().resolve()
    results = []
    worst = 0
    for target in args.target:
        try:
            identifier = capture_core.video_id(target)
        except ValueError as error:
            results.append({"ok": False, "input": target, "status": "error",
                            "stage": "resolve", "error": str(error)})
            worst = max(worst, 1)
            continue
        capture_core.note(f"resolved {target} -> {identifier}")
        try:
            outcome, code = capture_core.run_once(args, identifier, args.out)
        except Exception as error:  # noqa: BLE001 - always emit a JSON verdict
            outcome, code = {"video_id": identifier, "status": "error", "stage": "runtime",
                             "error": f"{type(error).__name__}: {error}"}, 1
        outcome["ok"] = code == 0
        results.append(outcome)
        worst = max(worst, code)

    payload = results[0] if len(results) == 1 else {"results": results, "ok": worst == 0}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return worst


if __name__ == "__main__":
    sys.exit(main())
