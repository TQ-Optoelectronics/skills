"""Offline regression cases for the media transcript Skills; network is substituted only at yt-dlp."""
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, Mock, patch


BASE = Path(__file__).resolve().parents[1] / "plugins/media-transcripts/skills"
YOUTUBE = BASE / "extract-youtube-transcript/scripts"
VIDEO = BASE / "extract-video-transcript/scripts"
DOUYIN = BASE / "extract-douyin-transcript/scripts"
VTT = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nHello &amp; world.\n"
SRT = "1\n00:00:01,000 --> 00:00:03,000\nHello &amp; world.\n"


def script(folder, target):
    sys.path.insert(0, str(folder))
    try:
        spec = importlib.util.spec_from_file_location(target, folder / (target + ".py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


class MediaTranscripts(unittest.TestCase):
    def test_caption_conversion_for_vtt_and_srt(self):
        with tempfile.TemporaryDirectory() as tmp:
            for scripts in (YOUTUBE, VIDEO):
                for ext, value in (("vtt", VTT), ("srt", SRT)):
                    source = Path(tmp) / f"fixture.{ext}"
                    source.write_text(value, encoding="utf-8")
                    result = Path(tmp) / "output.txt"
                    subprocess.run([sys.executable, str(scripts / "sub2txt.py"), str(source),
                                    "-o", str(result)], check=True, capture_output=True)
                    self.assertEqual(result.read_text(encoding="utf-8").strip(), "Hello & world.")

    def test_manual_caption_wins_over_automatic_and_translated(self):
        for scripts, target in ((YOUTUBE, "fetch_youtube"), (VIDEO, "fetch_video")):
            mod = script(scripts, target)
            tracks = {"subtitles": {"en": [{"ext": "vtt", "url": "https://example.invalid/manual"}]},
                      "automatic_captions": {
                          "en": [{"ext": "vtt", "url": "https://example.invalid/auto"}],
                          "zh-Hant": [{"ext": "vtt", "url": "https://example.invalid/auto?tlang=zh-Hant"}]}}
            ordered = [item[0] for item in mod.tracks(tracks, ["zh-Hant", "en"])]
            self.assertEqual(ordered, ["manual_caption", "automatic_caption", "translated_caption"])

    def test_transcript_written_from_fixture_in_place_of_ytdlp(self):
        for scripts, target in ((YOUTUBE, "fetch_youtube"), (VIDEO, "fetch_video")):
            mod = script(scripts, target)
            with tempfile.TemporaryDirectory() as temp:
                out = Path(temp)
                args = SimpleNamespace(url="https://youtu.be/abcdefghijk", platform="youtube", out=out,
                                       langs="en", js_runtimes=None, cookies=None, cookies_from_browser=None)

                def ytdlp(command):
                    if "--dump-single-json" in command:
                        return SimpleNamespace(stdout=json.dumps({"id": "abcdefghijk", "title": "Fixture",
                            "subtitles": {"en": [{"ext": "vtt", "url": "https://example.invalid/fixture"}]}}))
                    if "--load-info-json" in command:
                        template = Path(command[command.index("-o") + 1])
                        (template.parent / "caption.en.vtt").write_text(VTT)
                        return SimpleNamespace(stdout="")
                    self.fail(f"unexpected command: {command!r}")

                with patch.object(mod, "run", side_effect=ytdlp):
                    value, code = mod.fetch(args)
                self.assertEqual(code, 0)
                self.assertEqual(value["source"], "manual_caption")
                self.assertEqual(Path(value["transcript"]).read_text().strip(), "Hello & world.")
                self.assertEqual(Path(value["subtitle"]).read_text(), VTT)

    def test_douyin_share_text_routes_to_douyin_extractor(self):
        module = script(VIDEO, "fetch_video")
        link = "https://v.douyin.com/6Qexigeql3M/"
        share = f"5.89 06/16 kPk:/ 拆解5個經典Harness {link} 複製此連結觀看！"
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(sys, "argv", ["fetch_video.py", share, "--out", directory,
                                           "--js-runtimes", "node", "--asr-language", "zh"]), \
                patch.object(module.subprocess, "run", return_value=SimpleNamespace(returncode=2)) as run:
            self.assertEqual(module.main(), 2)
        command = run.call_args.args[0]
        self.assertEqual(Path(command[1]).name, "douyin_capture.py")
        self.assertEqual(command[2:5], [link, "--out", directory])
        self.assertEqual(command[5:], ["--asr-model", "small", "--language", "zh"])

    def test_douyin_short_link_accepts_only_expected_video_redirects(self):
        core = script(DOUYIN, "capture_core")
        link = "https://v.douyin.com/fixture/"
        for location, expected in [
            ("https://www.iesdouyin.com/share/video/7713151570090659072/", "7713151570090659072"),
            ("https://example.invalid/video/7713151570090659072/", None),
        ]:
            response = MagicMock()
            response.__enter__.return_value.headers = {"Location": location}
            opener = SimpleNamespace(open=Mock(return_value=response))
            with patch.object(core.urllib.request, "build_opener", return_value=opener):
                if expected:
                    self.assertEqual(core.video_id(link), expected)
                else:
                    with self.assertRaises(ValueError):
                        core.video_id(link)
            opener.open.assert_called_once()

    def test_douyin_fallback_requires_linux_sandbox_diagnostic(self):
        browser = script(DOUYIN, "browser")
        for platform, diagnostic, expected_modes in (
            ("Linux", "FATAL: Zygote process exited prematurely", [False, True, True]),
            ("Linux", "browser hit a timeout", [False]),
            ("Darwin", "FATAL: Zygote process exited prematurely", [False]),
            ("Windows", "FATAL: Zygote process exited prematurely", [False]),
        ):
            with self.subTest(platform=platform, diagnostic=diagnostic):
                browser.SANDBOX_FALLBACKS.clear()
                attempts = []

                def launch(*args, stderr, no_sandbox, **kwargs):
                    attempts.append(no_sandbox)
                    stderr.write(diagnostic.encode())
                    stderr.flush()
                    return SimpleNamespace(ready=no_sandbox)

                def ready(port, process, timeout):
                    if not process.ready:
                        raise browser.CDPError("unavailable")
                    return "ws://127.0.0.1:9999/devtools/browser/fixture"

                with (patch.object(browser.platform, "system", return_value=platform),
                      patch.object(browser, "launch", side_effect=launch),
                      patch.object(browser, "stop"),
                      patch.object(browser, "devtools_ws", side_effect=ready)):
                    if len(expected_modes) == 1:
                        with self.assertRaises(browser.CDPError), browser.ready("chromium"):
                            pass
                    else:
                        for _ in range(2):
                            with browser.ready("chromium") as endpoint:
                                self.assertTrue(endpoint.startswith("ws://127.0.0.1"))
                self.assertEqual(attempts, expected_modes)

    def test_douyin_devtools_preserves_network_events_during_navigation(self):
        devtools = script(DOUYIN, "cdp")
        event = {"method": "Network.requestWillBeSent", "sessionId": "fixture"}
        response = {"id": 1, "result": {"frameId": "fixture"}}
        ws = Mock()
        ws.recv.side_effect = [json.dumps(event), json.dumps(response), TimeoutError()]
        with patch.object(devtools, "_connect", return_value=ws):
            cdp = devtools.CDP("ws://127.0.0.1/devtools/browser/test")
            self.assertEqual(cdp.call("Page.navigate"), response["result"])
            self.assertEqual(cdp.next_event(1), event)

    def test_douyin_captions_still_work_with_asr_disabled(self):
        core = script(DOUYIN, "capture_core")
        identifier = "7713151570090659072"
        aweme = {"aweme_id": identifier, "video": {
            "subtitle_infos": [{"url": "https://www.douyin.com/example.vtt"}],
        }}
        args = SimpleNamespace(browser=None, headed=False, no_sandbox=False, retries=1, warmup=0, wait=1,
                               info_only=False, keep_raw=False, transcript=True, media="audio", asr="off")
        captions = VTT + "\n00:00:08.000 --> 00:00:10.000\nHello &amp; world.\n"
        with tempfile.TemporaryDirectory() as temp, \
                patch.object(core.browser, "find", return_value="fixture"), \
                patch.object(core, "fetch_aweme", return_value=(aweme, [])), \
                patch.object(core.urllib.request, "urlopen", return_value=io.BytesIO(captions.encode())), \
                patch.object(core, "download") as download:
            result, code = core.run_once(args, identifier, Path(temp))
            self.assertEqual(code, 0)
            self.assertEqual(result["source"], "douyin_caption")
            self.assertIn("00:00:08,000", Path(result["subtitle"]).read_text())
            self.assertEqual(Path(result["transcript"]).read_text().splitlines(),
                             ["Hello & world.", "Hello & world."])
            download.assert_not_called()

    def test_unknown_host_rejected_before_extraction(self):
        for scripts, name in ((YOUTUBE, "fetch_youtube.py"), (VIDEO, "fetch_video.py")):
            result = subprocess.run([sys.executable, str(scripts / name), "https://example.invalid/video"],
                                    capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"video URL", result.stderr)
