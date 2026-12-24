import io
import json
import tempfile
import unittest
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from scripts import aitoken_video as video


class VideoTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.path = Path(root.name) / "sample.mp4"
        self.p = dict(model="a/b", prompt="晨光", mode="text-to-video", duration="8", size="720x1280")
        self.url = "https://example.org/sample.png"
        self.params = {"video_parameters": {"video_duration_options": ["8"]}}

    def test_retry(self):
        self.path.write_text(json.dumps(self.p))
        args = SimpleNamespace(action="create", request=self.path, ticket=uuid.uuid4(), confirm_charge=True)
        mock = Mock(side_effect=[self.params, {"id": "3"}] * 2)
        for _ in range(2):
            self.assertEqual(video.perform(args, mock)["id"], "3")
        self.assertEqual(mock.call_args_list[1], mock.call_args_list[3])
        self.assertEqual(mock.call_args.kwargs["ticket"], str(args.ticket))

    def test_modes(self):
        for mode, refs in [
            ("image-to-video", dict(reference_image_urls=[self.url])),
            ("multi-image-to-video", dict(reference_video_urls=[self.url], reference_audio_urls=[self.url])),
            ("first-last-frame-to-video", dict(first_frame_image_url=self.url, last_frame_image_url=self.url)),
        ]:
            video.validate(dict(self.p, mode=mode, **refs))

    def test_invalid(self):
        for patch in [dict(prompt=""), dict(mode="image-to-video"), dict(reference_image_urls=[self.url]),
                      dict(frame_rate=True), dict(extra=True)]:
            with self.assertRaises(ValueError):
                video.validate(dict(self.p, **patch))

    def test_constraints(self):
        with self.assertRaises(ValueError):
            video.prepare(Mock(return_value=self.params), dict(self.p, duration="9"))

    def test_offline(self):
        call = Mock(side_effect=TimeoutError)
        with self.assertRaises(TimeoutError):
            video.prepare(call, self.p)
        call.assert_called_once_with("/videos/models/a%2Fb/parameters")

    def test_resume(self):
        args = SimpleNamespace(action="resume", task=12)
        call = Mock(return_value={"can_resume": False})
        with self.assertRaises(ValueError):
            video.perform(args, call)
        call.assert_called_once_with("/videos/12")
        call.return_value = {"can_resume": True}
        video.perform(args, call)
        call.assert_called_with("/videos/12/resume", b"{}")

    def test_save(self):
        for length, error in [(100, ValueError), (48, None), (48, FileExistsError)]:
            response = io.BytesIO(b"0000ftyp" + bytes(40))
            response.getheader = {"Content-Type": "video/mp4", "Content-Length": str(length)}.get
            if error:
                with self.assertRaises(error):
                    video.save(response, self.path)
            else:
                self.assertEqual(video.save(response, self.path)["bytes"], 48)

    def test_material(self):
        self.path.write_bytes(b"sample")
        dest = self.path.with_suffix(".json")
        call = Mock(return_value={"url": self.url})
        video.material(call, self.path, dest)
        self.assertEqual(json.loads(dest.read_text())["url"], self.url)
        self.assertEqual(call.call_args.args[0], "/toonflow/materials")
