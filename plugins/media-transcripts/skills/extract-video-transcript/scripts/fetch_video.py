"""Fetch a YouTube or Douyin transcript, falling back to local audio transcription."""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen

from sub2txt import convert


def run(command):
    try:
        return subprocess.run(command, stdout=subprocess.PIPE, text=True, check=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(exc, file=sys.stderr)
        return None


def tracks(info, languages):
    options = []
    for key in ("subtitles", "automatic_captions"):
        available = info.get(key) or {}
        for rank, language in enumerate(languages):
            variants = (language,) if language.endswith("-orig") else (language + "-orig", language)
            for code in variants:
                for track in available.get(code, []):
                    if track.get("ext") not in {"vtt", "srt"}:
                        continue
                    translated = "tlang" in parse_qs(urlsplit(track["url"]).query)
                    priority = 2 if translated else int(key == "automatic_captions")
                    options.append((priority, rank, track["ext"] != "vtt", key, code, track))
    sources = ("manual_caption", "automatic_caption", "translated_caption")
    for priority, _, _, key, code, track in sorted(options, key=lambda item: item[:3]):
        yield sources[priority], key, code, track


def fetch(args):
    command = [sys.executable, "-m", "yt_dlp", "--ignore-config", "--no-playlist",
               "--no-cache-dir", "--socket-timeout", "20", "--retries", "0",
               "--extractor-retries", "0", "--no-progress"]
    for key in ("js_runtimes", "cookies", "cookies_from_browser"):
        if value := getattr(args, key):
            command.extend(["--" + key.replace("_", "-"), value])
    metadata = run(command + ["--skip-download", "--dump-single-json", "--", args.url])
    if metadata is None:
        return {"status": "error", "stage": "metadata"}, 1
    info = json.loads(metadata.stdout)
    video_id = info["id"]
    pattern = r"[0-9]{10,25}" if args.platform == "douyin" else r"[A-Za-z0-9_-]{11}"
    if not re.fullmatch(pattern, video_id):
        return {"status": "error", "stage": "metadata", "error": "Unexpected video ID"}, 1
    args.out.mkdir(parents=True, exist_ok=True)
    result = {key: info.get(key) for key in (
        "id", "title", "channel", "upload_date", "duration", "duration_string",
        "view_count", "webpage_url")}
    languages = list(dict.fromkeys(lang.strip() for lang in args.langs.split(",") if lang.strip()))
    transcript = args.out / (video_id + ".txt")

    with TemporaryDirectory(dir=args.out) as directory:
        scratch = Path(directory)
        info_file = scratch / "track.json"
        for source, key, code, track in tracks(info, languages):
            subtitle = scratch / f"caption.{code}.{track['ext']}"
            subtitle.unlink(missing_ok=True)
            selection = dict(info, subtitles={}, automatic_captions={})
            selection[key] = {code: [track]}
            info_file.write_text(json.dumps(selection), encoding="utf-8")
            download = run(command + [
                "--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs",
                re.escape(code), "--sub-format", track["ext"], "-o",
                str(scratch / "caption.%(ext)s"), "--load-info-json", str(info_file),
            ])
            if download is None or not subtitle.is_file():
                continue
            try:
                text = convert(subtitle)
            except (UnicodeError, ValueError) as exc:
                print(exc, file=sys.stderr)
                continue
            if text.strip():
                raw = args.out / f"{video_id}.{code}.{track['ext']}"
                subtitle.replace(raw)
                transcript.write_text(text, encoding="utf-8")
                return dict(result, status="transcript", source=source, language=code,
                            subtitle=str(raw), transcript=str(transcript)), 0

        download = run(command + ["-f", "ba/b", "--no-simulate", "--print",
                                  "after_move:filepath", "-o", str(scratch / "%(id)s.%(ext)s"),
                                  "--", args.url])
        if download is None or not download.stdout.strip():
            return dict(result, status="error", stage="audio"), 1
        downloaded = Path(download.stdout.strip().splitlines()[-1])
        if not downloaded.is_file() or downloaded.resolve().parent != scratch.resolve():
            return dict(result, status="error", stage="audio", error="Audio file missing"), 1
        audio = args.out / downloaded.name
        if args.platform == "douyin" and info.get("acodec") == "none":
            return dict(result, status="error", stage="audio", error="No confirmed audio stream"), 1
        downloaded.replace(audio)
        result.update(status="audio_ready", audio=str(audio))
        if not shutil.which("whisper") or not shutil.which("ffmpeg"):
            return dict(result, asr="whisper CLI and ffmpeg required for local ASR"), 2
        asr = ["whisper", str(audio), "--model", args.asr_model, "--task", "transcribe",
               "--output_format", "txt", "--output_dir", str(scratch), "--verbose", "False"]
        if args.asr_language:
            asr.extend(["--language", args.asr_language])
        completed = run(asr)
        draft = scratch / transcript.name
        if completed is None or not draft.is_file() or not draft.read_text(encoding="utf-8").strip():
            return dict(result, asr="Transcription failed or returned empty text"), 2
        draft.replace(transcript)
        return dict(result, status="transcript", source="audio_asr", language=args.asr_language,
                    transcript=str(transcript)), 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--out", type=Path, default=Path("video"))
    parser.add_argument("--langs", default="zh-Hant,zh-TW,zh,zh-Hans,zh-CN,en")
    parser.add_argument("--js-runtimes")
    cookies = parser.add_mutually_exclusive_group()
    cookies.add_argument("--cookies")
    cookies.add_argument("--cookies-from-browser")
    parser.add_argument("--asr-model", default="small")
    parser.add_argument("--asr-language")
    args = parser.parse_args()
    platforms = {
        "youtube": {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be"},
        "douyin": {"douyin.com", "www.douyin.com", "v.douyin.com", "m.douyin.com", "www.iesdouyin.com", "iesdouyin.com"},
    }
    matches = {}
    for link in re.findall(r'https?://[^\s<>"，。！？、]+', args.url, flags=re.IGNORECASE):
        link = link.rstrip(".,!?;)]}）】」』")
        try:
            host = urlsplit(link).hostname
        except ValueError:
            continue
        for platform, hosts in platforms.items():
            if host in hosts:
                matches[link] = platform
    if len(matches) != 1:
        parser.error("Expected a single YouTube or Douyin video URL")
    args.url, args.platform = next(iter(matches.items()))
    args.out = args.out.resolve()
    extractor = Path(__file__).resolve().parents[2] / "extract-douyin-transcript/scripts/douyin_capture.py"
    if args.platform == "douyin" and not (args.cookies or args.cookies_from_browser) and extractor.is_file():
        command = [sys.executable, str(extractor), args.url, "--out", str(args.out),
                   "--asr-model", args.asr_model]
        if args.asr_language:
            command.extend(["--language", args.asr_language])
        return subprocess.run(command, check=False).returncode

    try:
        if args.platform == "douyin" and urlsplit(args.url).hostname == "v.douyin.com":
            with urlopen(args.url, timeout=20) as response:
                target = urlsplit(response.geturl())
            match = re.fullmatch(r"/video/([0-9]{10,25})/?", target.path)
            if target.hostname not in {"www.douyin.com", "douyin.com", "m.douyin.com"} or not match:
                raise ValueError("Douyin short link did not resolve to a video")
            args.url = "https://www.douyin.com/video/" + match[1]
        result, code = fetch(args)
    except (OSError, ValueError, KeyError) as exc:
        result, code = {"status": "error", "error": str(exc)}, 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
