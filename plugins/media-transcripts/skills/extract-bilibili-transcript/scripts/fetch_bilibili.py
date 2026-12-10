"""Get captions or prepare local speech recognition for a Bilibili video part."""
import argparse
import html
import json
from pathlib import Path
import re
import shutil
import sys
from contextlib import ExitStack
from http.client import HTTPException
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen


BV = r"BV[0-9A-Za-z]{10}"
VIDEO = re.compile(rf"/video/({BV})/?")
HOSTS = {"b23.tv", "bilibili.com", "www.bilibili.com", "m.bilibili.com"}
VIDEO_URL = "https://www.bilibili.com/video/"
ASR_DIR = Path(__file__).resolve().parents[2] / "extract-douyin-transcript/scripts"
TIMING = re.compile(r"\d{2,}:\d{2}:\d{2}[,.]\d{3}\s+-->\s+\d{2,}:\d{2}:\d{2}[,.]\d{3}(?: .*|$)")


def check_url(link):
    url = urlsplit(link)
    if (url.scheme not in {"http", "https"} or url.hostname not in HOSTS
            or url.username is not None or url.port not in {None, 443, 80}):
        raise ValueError("Expected a Bilibili BV video link")
    return url


class BilibiliRedirect(HTTPRedirectHandler):
    max_redirections = 5

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def positive_page(value):
    if not re.fullmatch(r"[1-9][0-9]*", value) or len(value) > 6:
        raise ValueError("Choose a positive page number")
    return int(value)


def video_target(value, page):
    if re.fullmatch(BV, value.strip()):
        return value.strip(), page or 1
    links = re.findall(r'https?://[^\s<>"，。！？、]+', value, flags=re.IGNORECASE)
    links = set(link.rstrip(".,!?;)]}）】」』") for link in links)
    if len(links) != 1:
        raise ValueError("Expected one Bilibili BV video link or share message")
    link = links.pop()
    url = check_url(link)
    if url.hostname == "b23.tv":
        with build_opener(BilibiliRedirect).open(link, timeout=15) as response:
            url = check_url(response.geturl())
    match = VIDEO.fullmatch(url.path)
    if not match:
        raise ValueError("Expected a Bilibili /video/BV… page")
    return match[1], page or positive_page(parse_qs(url.query).get("p", ["1"])[-1])


def caption_lines(srt):
    for block in re.split(r"\n[ \t]*\n", srt.strip()):
        lines = block.splitlines()
        for index, line in enumerate(lines[:2]):
            if TIMING.fullmatch(line):
                text = html.unescape(re.sub(r"<[^>]*>", "", " ".join(lines[index + 1:]))).strip()
                if text:
                    yield text
                break


def write_caption(tracks, stem):
    for language in sorted(tracks, key=lambda lang: (lang.startswith("ai-"), not lang.removeprefix("ai-").startswith("zh"))):
        if language == "danmaku":
            continue
        for track in tracks[language]:
            srt = track.get("data")
            if track.get("ext") != "srt" or not isinstance(srt, str):
                continue
            lines = list(caption_lines(srt.replace("\r\n", "\n")))
            if not lines:
                continue
            txt, subtitle = stem.with_suffix(".txt"), stem.with_suffix(".srt")
            txt.write_text("\n".join(lines) + "\n", encoding="utf-8")
            subtitle.write_text(srt, encoding="utf-8")
            source = "bilibili_ai_subtitle" if language.startswith("ai-") else "bilibili_subtitle"
            return {"status": "transcript", "source": source, "language": language,
                    "transcript": str(txt), "subtitle": str(subtitle)}
    return None


def transcribe(audio, stem, args):
    if not (ASR_DIR / "asr_worker.py").is_file():
        return {"stage": "asr", "hint": "Install the Media Transcripts plugin or transcribe the saved media locally."}
    sys.path.insert(0, str(ASR_DIR))
    try:
        from capture_core import transcribe as local_asr

        txt, srt = stem.with_suffix(".txt"), stem.with_suffix(".srt")
        cues, language, reason = local_asr(audio, txt, srt, args.asr_model, args.language)
    finally:
        sys.path.pop(0)
    if not cues:
        return {"stage": "asr", "error": reason, "hint": "Use the saved file with a working local ASR environment."}
    return {"status": "transcript", "source": "audio_asr", "language": language,
            "transcript": str(txt), "subtitle": str(srt)}


def download_audio(info, stem):
    formats = [item for item in reversed(info.get("formats") or [info])
               if item.get("acodec") not in {None, "none"}
               and item.get("protocol") in {"https", "http"}
               and item.get("url", "").startswith("https://")
               and re.fullmatch(r"[a-zA-Z0-9]{1,8}", item.get("ext") or "")]
    formats.sort(key=lambda item: item.get("vcodec") != "none")
    with TemporaryDirectory(dir=stem.parent) as directory:
        pending = Path(directory) / "media"
        for item in formats[:5]:
            headers = {key: value for key, value in (item.get("http_headers") or {}).items()
                       if key.casefold() == "user-agent"}
            headers.update({"Referer": "https://www.bilibili.com/", "Origin": "https://www.bilibili.com",
                            "Range": "bytes=0-"})
            try:
                with urlopen(Request(item["url"], headers=headers), timeout=30) as response:
                    if response.headers.get_content_type() in {"text/html", "application/json"}:
                        continue
                    expected = response.headers.get("Content-Length")
                    if response.status == 206:
                        span = re.fullmatch(r"bytes 0-([0-9]+)/([0-9]+)", response.headers.get("Content-Range", ""))
                        if not span or int(span[1]) + 1 != int(span[2]):
                            continue
                        expected = span[2]
                    with pending.open("wb") as output:
                        shutil.copyfileobj(response, output)
                size = pending.stat().st_size
                if size and (expected is None or size == int(expected)):
                    target = stem.with_suffix("." + item["ext"])
                    pending.replace(target)
                    return target
            except (HTTPException, OSError, ValueError):
                continue
    return None


def fetch(ydl, bvid, page, args):
    url = f"{VIDEO_URL}{bvid}/?p={page}"
    stem = args.out / f"{bvid}-p{page}"
    info = ydl.extract_info(url, download=False)
    if not info or info.get("_type") in {"playlist", "multi_video"}:
        return {"status": "error", "stage": "metadata", "hint": "Choose a regular Bilibili video part."}, 1
    result = {"id": bvid, "page": page, "title": info.get("title"),
              "duration": info.get("duration"), "webpage_url": url}
    args.out.mkdir(parents=True, exist_ok=True)
    tracks = dict(info.get("subtitles") or {})
    for language, automatic in (info.get("automatic_captions") or {}).items():
        key = language if language.startswith("ai-") else "ai-" + language
        tracks.setdefault(key, []).extend(automatic)
    if caption := write_caption(tracks, stem):
        return dict(result, **caption), 0

    audio = download_audio(info, stem)
    if audio is None:
        return dict(result, status="error", stage="audio",
                    error="Could not download a complete audio stream",
                    hint="Confirm the part is playable, or provide a local audio file."), 1
    result.update(status="media_ready", audio=str(audio))
    if args.no_asr:
        return result, 0
    result.update(transcribe(audio, stem, args))
    return result, 0 if result["status"] == "transcript" else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target")
    parser.add_argument("--out", type=Path, default=Path("video"))
    parser.add_argument("--page", type=positive_page, help="select a part; by default use the URL's p value or 1")
    parser.add_argument("--cookies", type=Path, help="path to a local Bilibili Netscape cookie file")
    parser.add_argument("--no-asr", action="store_true")
    parser.add_argument("--asr-model", default="small")
    parser.add_argument("--language")
    args = parser.parse_args()
    args.out = args.out.expanduser().resolve()
    stage = "resolve"
    try:
        bvid, page = video_target(args.target, args.page)
        stage = "setup"
        from yt_dlp import YoutubeDL
        from yt_dlp.utils import DownloadError

        options = {"quiet": True, "noprogress": True, "noplaylist": True, "format": "ba/b",
                   "socket_timeout": 15, "retries": 1, "extractor_retries": 1,
                   "ignore_no_formats_error": True, "writesubtitles": True, "writeautomaticsub": True}
        try:
            with ExitStack() as stack:
                if args.cookies:
                    source = args.cookies.expanduser()
                    if not source.is_file():
                        raise ValueError("Cookie file does not exist")
                    private = Path(stack.enter_context(TemporaryDirectory())) / "cookies.txt"
                    shutil.copyfile(source, private)
                    options["cookiefile"] = str(private)
                stage = "extract"
                ydl = stack.enter_context(YoutubeDL(options))
                result, code = fetch(ydl, bvid, page, args)
        except DownloadError:
            result, code = {"status": "error", "stage": stage,
                            "hint": "Check that the part is playable. For sign-in-only captions, supply a local Bilibili cookie file."}, 1
    except (ImportError, OSError, ValueError) as error:
        result, code = {"status": "error", "stage": stage, "error": str(error),
                        "hint": "Check the BV link and install yt-dlp in the Python environment running this skill."}, 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
