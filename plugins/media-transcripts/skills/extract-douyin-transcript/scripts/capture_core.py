"""Fetch a Douyin video through Chrome DevTools and prepare a transcript.

The web player only exposes its media through a signed XHR, so instead of
guessing at signatures this module drives a real browser, waits for the
``aweme/detail`` response and reads the JSON the page itself received.
"""
from __future__ import annotations

import base64
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))

import browser  # noqa: E402
import subtitles  # noqa: E402
from cdp import CDP, CDPError, devtools_ws  # noqa: E402

DETAIL_PATH = "/aweme/v1/web/aweme/detail/"
DOUYIN_HOSTS = {"douyin.com", "www.douyin.com", "v.douyin.com", "m.douyin.com", "www.iesdouyin.com", "iesdouyin.com"}
HOME = "https://www.douyin.com/"
VIDEO_PAGE = "https://www.douyin.com/video/"
ID_PATTERN = re.compile(r"/video/([0-9]{10,25})/?")
MANIFEST_MARK = "/play/dash/"
VIDEO_ONLY_MARK = "media-video"
CDN_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
)


def note(message):
    print(message, file=sys.stderr)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def video_id(target):
    """Accept one Douyin URL or share message, and constrain short-link redirects."""
    links = re.findall(r'https?://[^\s<>"，。！？、]+', target, flags=re.IGNORECASE)
    links = list(dict.fromkeys(link.rstrip(".,!?;)]}）】」』") for link in links))
    if len(links) != 1:
        raise ValueError("Expected a single Douyin video URL")
    current = links[0]
    opener = urllib.request.build_opener(_NoRedirect)
    for _ in range(6):
        url = urllib.parse.urlsplit(current)
        if (url.scheme not in {"https", "http"} or url.hostname not in DOUYIN_HOSTS
                or url.username or url.password or url.port not in {None, 443, 80}):
            raise ValueError("Expected a Douyin video URL or redirect")
        path = url.path.removeprefix("/share") if url.hostname.endswith("iesdouyin.com") else url.path
        match = ID_PATTERN.fullmatch(path)
        if match:
            return match[1]
        if url.hostname != "v.douyin.com":
            break
        request = urllib.request.Request(url._replace(scheme="https", netloc=url.hostname).geturl(),
                                         headers={"User-Agent": CDN_USER_AGENT})
        try:
            with opener.open(request, timeout=20) as response:
                location = response.headers.get("Location")
        except urllib.error.HTTPError as error:
            with error:
                location = error.headers.get("Location") if 300 <= error.code < 400 else None
        except OSError as error:
            raise ValueError(f"Cannot open Douyin short link: {error}") from error
        if not location:
            break
        current = urllib.parse.urljoin(current, location)
    raise ValueError("Douyin short link did not resolve to a video")


def parse_aweme(aweme):
    video = aweme.get("video") or {}
    author = aweme.get("author") or {}
    stats = aweme.get("statistics") or {}
    return {
        "video_id": str(aweme.get("aweme_id") or ""),
        "title": (aweme.get("desc") or "").strip(),
        "author": (author.get("nickname") or "").strip(),
        "author_id": str(author.get("uid") or ""),
        "duration": int((video.get("duration") or 0) / 1000),
        "published_epoch": aweme.get("create_time") or 0,
        "stats": {
            "like": stats.get("digg_count") or 0,
            "comment": stats.get("comment_count") or 0,
            "collect": stats.get("collect_count") or 0,
            "share": stats.get("share_count") or 0,
        },
        "has_caption_track": bool(aweme.get("is_subtitled")),
    }


def streams(video):
    """Muxed stream URLs, best first. DASH video-only streams are excluded."""
    muxed, spare = [], []

    def push(bucket, url):
        if url and url not in bucket:
            bucket.append(url)

    def extend(address, bucket):
        if isinstance(address, dict):
            for url in address.get("url_list") or []:
                push(bucket, url)

    for key in ("play_addr_h264", "play_addr", "download_addr", "play_addr_265"):
        extend(video.get(key), muxed)
    for rate in video.get("bit_rate") or []:
        if isinstance(rate, dict):
            extend(rate.get("play_addr"), muxed if rate.get("format") == "mp4" else spare)

    def clean(items):
        kept = []
        for url in items:
            if not isinstance(url, str) or not url.startswith("https://") or MANIFEST_MARK in url:
                continue
            if VIDEO_ONLY_MARK in url:
                continue
            kept.append(url)
        return kept

    return clean(muxed) or clean(spare)


def subtitle_tracks(aweme):
    """Caption track URLs published with the video, if any."""
    video = aweme.get("video") or {}
    found = []
    for container in (video, aweme):
        for key in ("subtitle_infos", "caption_infos", "subtitle", "captions"):
            for item in container.get(key) or []:
                if not isinstance(item, dict):
                    continue
                candidates = item.get("url_list") or item.get("url") or []
                if isinstance(candidates, str):
                    candidates = [candidates]
                for url in candidates:
                    if isinstance(url, str) and url.startswith("https://") and url not in found:
                        found.append(url)
    return found


# ------------------------------------------------------------------ browser


def fetch_aweme(video_id, executable, headless=True, warmup=9, wait=40):
    """Use a fresh profile and read the public video detail the page receives."""
    with TemporaryDirectory(prefix="douyin-transcript-") as directory:
        port = browser.free_port()
        process = browser.launch(executable, port, directory, headless=headless)
        try:
            return capture_detail(port, process, video_id, warmup, wait)
        finally:
            browser.stop(process)


def capture_detail(port, process, video_id, warmup, wait):
    cdp = None
    target = None
    trail = []
    try:
        cdp = CDP(devtools_ws(port, process))
        target = cdp.call("Target.createTarget", {"url": "about:blank"})["targetId"]
        session = cdp.call("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
        cdp.call("Page.enable", None, session)
        cdp.call("Network.enable", {"maxTotalBufferSize": 262144000}, session)

        cdp.call("Page.navigate", {"url": HOME}, session, timeout=60)
        time.sleep(warmup)
        cdp.call("Page.navigate", {"url": VIDEO_PAGE + video_id}, session, timeout=60)

        wanted = set()
        deadline = time.time() + wait
        while time.time() < deadline:
            event = cdp.next_event(min(3, max(1, deadline - time.time())))
            if not event or event.get("sessionId") != session:
                continue
            method = event.get("method")
            params = event.get("params") or {}
            if method == "Network.requestWillBeSent":
                url = (params.get("request") or {}).get("url") or ""
                route = urllib.parse.urlsplit(url)
                if route.hostname in DOUYIN_HOSTS and route.path == DETAIL_PATH:
                    wanted.add(params["requestId"])
            elif method == "Network.loadingFinished" and params.get("requestId") in wanted:
                request_id = params["requestId"]
                wanted.discard(request_id)
                try:
                    body = cdp.call("Network.getResponseBody", {"requestId": request_id},
                                    session, timeout=15)
                except CDPError as error:
                    trail.append(f"response body unavailable: {error}")
                    continue
                text = body.get("body") or ""
                if body.get("base64Encoded"):
                    text = base64.b64decode(text).decode("utf-8", "ignore")
                try:
                    payload = json.loads(text)
                except ValueError:
                    trail.append("response was not JSON")
                    continue
                if not isinstance(payload, dict):
                    continue
                aweme = payload.get("aweme_detail")
                if isinstance(aweme, dict) and str(aweme.get("aweme_id")) == video_id:
                    return aweme, trail
                trail.append(f"no aweme_detail (status_code={payload.get('status_code')})")
        return None, trail
    finally:
        if cdp:
            try:
                if target:
                    cdp.call("Target.closeTarget", {"targetId": target}, timeout=5)
            except CDPError:
                pass
            cdp.close()


# ---------------------------------------------------------------- artefacts


def download(urls, destination, timeout=180):
    """Stream the first working URL to destination."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    errors = []
    for url in urls[:6]:
        part = destination.with_suffix(destination.suffix + ".part")
        try:
            request = urllib.request.Request(url, headers={"User-Agent": CDN_USER_AGENT,
                                                           "Referer": HOME})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                kind = response.headers.get("Content-Type", "")
                if kind and not any(token in kind for token in ("video", "octet-stream", "mp4")):
                    errors.append(f"{url[:50]}: unexpected content type {kind}")
                    continue
                total = int(response.headers.get("Content-Length") or 0)
                written = 0
                with part.open("wb") as handle:
                    while True:
                        chunk = response.read(262144)
                        if not chunk:
                            break
                        handle.write(chunk)
                        written += len(chunk)
                        if total:
                            print(f"\r  {written * 100 // total:3d}%  "
                                  f"{written / 1048576:6.1f} MB", end="", file=sys.stderr)
                print("", file=sys.stderr)
            if written < 40960 or (total and written != total):
                part.unlink(missing_ok=True)
                errors.append(f"Incomplete media download ({written} bytes, expected {total or 'unknown'})")
                continue
            part.replace(destination)
            return destination, errors
        except (urllib.error.URLError, OSError, ValueError) as error:
            part.unlink(missing_ok=True)
            errors.append(f"{url[:50]}: {error}")
    return None, errors


def inspect(path):
    """Cheap container check: MP4 container, video track, audio track."""
    with Path(path).open("rb") as media:
        head = media.read(262144)
    return {
        "mp4": head[4:8] == b"ftyp",
        "audio": b"mp4a" in head,
        "video": b"avc1" in head or b"hev1" in head or b"hvc1" in head,
    }


def ffmpeg_path():
    try:
        import imageio_ffmpeg  # type: ignore
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg")


def extract_audio(source, destination):
    """Copy the audio track out of the MP4 into an m4a file."""
    tool = ffmpeg_path()
    if not tool:
        return None, "ffmpeg not available (pip install imageio-ffmpeg)"
    destination = Path(destination)
    command = [tool, "-hide_banner", "-loglevel", "error", "-y", "-i", str(source),
               "-vn", "-c:a", "copy", str(destination)]
    try:
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except (OSError, subprocess.CalledProcessError) as error:
        return None, f"ffmpeg failed: {error}"
    if not destination.exists() or destination.stat().st_size < 1024:
        return None, "ffmpeg produced no audio"
    return destination, ""


def transcribe(source, txt_path, srt_path, model_size="small", language=None, timeout=7200):
    """Run faster-whisper in an isolated process and report a clean failure.

    The worker is a separate process because the native speech stack can abort
    the interpreter outright on some platforms; a crash must not take the whole
    capture down with it.
    """
    worker = Path(__file__).with_name("asr_worker.py")
    command = [sys.executable, str(worker), str(source), str(txt_path), str(srt_path),
               "--model", model_size]
    if language:
        command += ["--language", language]
    note(f"  transcribing with faster-whisper '{model_size}' "
         f"(the first run downloads the model)")
    try:
        completed = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as error:
        return None, None, f"transcription process failed: {error}"
    payload = None
    for line in reversed((completed.stdout or "").strip().splitlines()):
        try:
            payload = json.loads(line)
            break
        except ValueError:
            continue
    if completed.returncode == 0 and payload and payload.get("ok"):
        return payload.get("cues", 0), payload.get("language"), ""
    tail = (completed.stderr or "").strip().splitlines()[-3:]
    if payload and payload.get("error"):
        return None, None, payload["error"]
    if completed.returncode < 0:
        return None, None, ("the speech library aborted the isolated worker "
                            f"(signal {-completed.returncode}); install a working "
                            "faster-whisper build or provide captions")
    return None, None, "; ".join(tail) or "transcription failed"


# --------------------------------------------------------------- the flow


def run_once(args, target_id, out_dir):
    result = {"id": target_id, "webpage_url": VIDEO_PAGE + target_id, "status": "error"}
    executable = browser.find(args.browser)
    if not executable:
        return dict(result, stage="browser", error="No Chromium based browser found",
                    hint="Install Chrome, Edge, Brave or Chromium, or pass --browser PATH"), 1
    note(f"  browser: {executable}")

    aweme = None
    for attempt in range(1, args.retries + 1):
        note(f"  attempt {attempt}/{args.retries}")
        aweme, trail = fetch_aweme(target_id, executable, headless=not args.headed,
                                   warmup=args.warmup, wait=args.wait)
        if aweme:
            break
        for line in trail[-3:]:
            note(f"    {line}")
        if attempt < args.retries:
            time.sleep(2 + attempt)

    if not aweme:
        return dict(result, stage="fetch",
                    error="Could not obtain the video detail payload",
                    hint="Open the link to confirm it is public, or provide the media file"), 1

    info = parse_aweme(aweme)
    for key in ("title", "author", "duration", "stats"):
        result[key] = info[key]
    if info["published_epoch"]:
        result["published"] = time.strftime("%Y-%m-%dT%H:%M:%S%z",
                                            time.localtime(info["published_epoch"]))
    note(f"  {info['author']} · {info['duration']}s · {info['title'][:40]}")

    out_dir.mkdir(parents=True, exist_ok=True)
    metadata = dict(info, fetched=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    if args.keep_raw:
        metadata["aweme_detail"] = aweme
    metadata_path = out_dir / f"{target_id}.json"
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    result["metadata"] = str(metadata_path)

    if args.info_only:
        return dict(result, status="info"), 0

    txt_path = out_dir / f"{target_id}.txt"
    srt_path = out_dir / f"{target_id}.srt"
    caption = None
    if args.transcript:
        for url in subtitle_tracks(aweme):
            raw = out_dir / f"{target_id}.caption"
            try:
                request = urllib.request.Request(url, headers={"User-Agent": CDN_USER_AGENT})
                with urllib.request.urlopen(request, timeout=40) as response:
                    raw.write_bytes(response.read(8 * 1024 * 1024))
                cues = subtitles.parse(raw)
            except (OSError, ValueError) as error:
                note(f"  caption track unusable: {error}")
                cues = []
            if cues:
                subtitles.write(cues, txt_path, srt_path)
                caption = {"status": "transcript", "source": "douyin_caption",
                           "transcript": str(txt_path), "subtitle": str(srt_path)}
                break
            raw.unlink(missing_ok=True)

    if caption and args.media in {"audio", "none"}:
        return dict(result, **caption), 0
    if not args.transcript and args.media == "none":
        return dict(result, status="info"), 0
    if args.media == "none":
        return dict(result, stage="caption", error="No usable Douyin captions"), 1

    candidates = streams(aweme.get("video") or {})
    if not candidates:
        return dict(result, stage="select", error="No muxed stream in the payload"), 1
    media_path, failures = download(candidates, out_dir / f"{target_id}.mp4")
    if not media_path:
        return dict(result, stage="download", error="All stream URLs failed",
                    detail=failures[:3]), 1
    probe = inspect(media_path)
    if not probe["mp4"]:
        return dict(result, stage="download", error="Downloaded file is not an MP4"), 1
    result["video"] = str(media_path)
    note(f"  saved {media_path.name} ({media_path.stat().st_size / 1048576:.1f} MB)")
    if not probe["audio"]:
        return dict(result, stage="audio", error="No audio track detected"), 1

    if args.media in {"audio", "both"}:
        audio, reason = extract_audio(media_path, out_dir / f"{target_id}.m4a")
        if audio:
            result["audio"] = str(audio)
            if args.media == "audio":
                media_path.unlink(missing_ok=True)
                result.pop("video")
        else:
            result["audio_note"] = reason

    if caption:
        return dict(result, **caption), 0
    if not args.transcript or args.asr == "off":
        return dict(result, status="audio_ready"), 0

    source_path = result.get("audio") or result["video"]
    cues, language, reason = transcribe(source_path, txt_path, srt_path,
                                        args.asr_model, args.language)
    if not cues:
        return dict(result, status="audio_ready", stage="asr", asr=reason), 2
    note(f"  transcript from local ASR ({cues} cues)")
    return dict(result, status="transcript", source="audio_asr", language=language,
                transcript=str(txt_path), subtitle=str(srt_path)), 0
