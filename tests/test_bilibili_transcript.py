from email.message import Message
import importlib.util
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

SCRIPT = (Path(__file__).resolve().parents[1] /
          "plugins/media-transcripts/skills/extract-bilibili-transcript/scripts/fetch_bilibili.py")
BV = "BV1bB826ZEeL"
URL = f"https://www.bilibili.com/video/{BV}/"
SRT = "1\n00:00:01,250 --> 00:00:03,500\n原始字幕\n\n"


def load():
    spec = importlib.util.spec_from_file_location("fetch_bilibili", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BilibiliTranscriptTest(unittest.TestCase):
    def test_full_url_share_and_part_override(self):
        mod = load()
        self.assertEqual(mod.video_target(BV, None), (BV, 1))
        self.assertEqual(mod.video_target(f"分享 {URL}?p=2 一起看", None), (BV, 2))
        self.assertEqual(mod.video_target(f"{URL}?p=2", 3), (BV, 3))
        with self.assertRaises(ValueError):
            mod.video_target(f"https://example.invalid/video/{BV}/", None)

    def test_short_link_uses_resolved_video_and_page(self):
        mod = load()
        response = io.BytesIO()
        response.geturl = lambda: URL + "?p=4"
        opener = SimpleNamespace(open=Mock(return_value=response))
        with patch.object(mod, "build_opener", return_value=opener):
            self.assertEqual(mod.video_target("分享 https://b23.tv/example 看影片", None), (BV, 4))
        opener.open.assert_called_once()
        with self.assertRaises(ValueError):
            mod.BilibiliRedirect().redirect_request(None, None, 302, "", {}, "https://example.invalid")

    def test_caption_priority_and_timestamps(self):
        mod = load()
        with TemporaryDirectory() as directory:
            out = Path(directory)
            tracks = {"ai-zh": [{"ext": "srt", "data": SRT}],
                      "zh-CN": [{"ext": "srt", "data": SRT}],
                      "danmaku": [{"ext": "xml", "data": "<i/>"}]}
            for remove, source in ((None, "bilibili_subtitle"), ("zh-CN", "bilibili_ai_subtitle")):
                if remove:
                    del tracks[remove]
                result = mod.write_caption(tracks, out / f"{BV}-p3")
                self.assertEqual(result["source"], source)
                self.assertEqual(Path(result["transcript"]).read_text(), "原始字幕\n")
                self.assertEqual(Path(result["subtitle"]).read_text(), SRT)

    def test_audio_requires_complete_range_and_tries_next_format(self):
        mod = load()
        def fixture(range_value, data):
            response = io.BytesIO(data)
            response.status = 206
            response.headers = Message()
            response.headers["Content-Range"] = range_value
            response.headers["Content-Type"] = "audio/mp4"
            return response

        primary = {"acodec": "aac", "vcodec": "none", "protocol": "https", "ext": "m4a",
                   "url": "https://audio.example.invalid/primary"}
        backup = dict(primary, url="https://audio.example.invalid/backup")
        with TemporaryDirectory() as directory, patch.object(
            mod, "urlopen", side_effect=[fixture("bytes 0-4/10", b"short"),
                                         fixture("bytes 0-9/10", b"full audio")],
        ) as open_url:
            audio = mod.download_audio({"formats": [backup, primary]}, Path(directory) / "video")
            self.assertEqual(audio.read_bytes(), b"full audio")
            for call in open_url.call_args_list:
                self.assertEqual(call.args[0].headers["Range"], "bytes=0-")
                self.assertEqual(call.args[0].headers["Referer"], "https://www.bilibili.com/")

    def test_no_caption_preserves_audio(self):
        mod = load()
        with TemporaryDirectory() as directory:
            out = Path(directory)
            audio = out / f"{BV}-p2.m4a"
            audio.write_bytes(b"test audio")
            ydl = SimpleNamespace(extract_info=Mock(return_value={"id": BV}))
            args = SimpleNamespace(out=out, no_asr=True)
            with patch.object(mod, "download_audio", return_value=audio):
                result, code = mod.fetch(ydl, BV, 2, args)
            self.assertEqual(code, 0)
            self.assertEqual(result["status"], "media_ready")
            self.assertEqual(Path(result["audio"]).read_bytes(), b"test audio")
            self.assertTrue(all(call.args[0] == URL + "?p=2" for call in ydl.extract_info.call_args_list))
