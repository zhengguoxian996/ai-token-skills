import io
import tempfile
import unittest
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from scripts import aitoken_audio as a


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "request.json"
        self.body = dict(request_id=str(uuid.uuid4()), model="sample", api_integration_id=2, text="你好",
                         reference_audio="https://example.org/voice.wav")
        a.write_json(self.path, self.body)

    def test_valid(self):
        a.validate(self.body)
        a.validate(dict(request_id=self.body["request_id"], model="sample", api_integration_id=2,
                        text="测试", reference_audio=self.body["reference_audio"], emo_random=False, emo_calm=0.6))

    def test_invalid(self):
        for patch in [dict(request_id=""), dict(extra=1), dict(text=""), dict(emo_happy=2),
                      dict(reference_audio="file:///invalid")]:
            with self.assertRaises(ValueError):
                a.validate(dict(self.body, **patch))

    def test_submit(self):
        args = SimpleNamespace(command="create", confirm_charge=False, body=self.path, voice_authorized=True)
        call = Mock()
        with self.assertRaises(ValueError):
            a.perform(args, call)
        call.assert_not_called()
        call.side_effect = [[dict(model="sample", api_integration_id=2, max_input_chars=10)], {"id": 42}]
        args.confirm_charge = True
        self.assertEqual(a.perform(args, call)["id"], 42)
        self.assertEqual(call.call_args.args[0], a.ROOT + "/tasks")
        self.assertEqual(call.call_args.args[1]["request_id"], self.body["request_id"])

    def test_offline(self):
        call = Mock(side_effect=TimeoutError)
        with self.assertRaises(TimeoutError):
            a.perform(SimpleNamespace(command="receipt", ticket=self.body["request_id"]), call)
        self.assertEqual(call.call_count, 1)

    def test_resume(self):
        args = SimpleNamespace(command="resume", task=1)
        call = Mock(return_value={"status": "running"})
        with self.assertRaises(ValueError):
            a.perform(args, call)
        call.return_value = {"status": "query_paused"}
        a.perform(args, call)
        call.assert_called_with(a.ROOT + "/tasks/1/resume", {})

    def test_container(self):
        path = self.path.with_suffix(a.EXT)
        for size, error in [(100, ValueError), (60, None), (60, FileExistsError)]:
            stream = io.BytesIO(b"RIFF0000WAVE" + bytes(48))
            stream.status = 200
            stream.getheader = lambda name: str(size)
            if error:
                with self.assertRaises(error):
                    a.store_audio(stream, path)
            else:
                self.assertEqual(a.store_audio(stream, path)["bytes"], 60)


    def test_receipt_uses_original_uuid(self):
        call = Mock(return_value={"id": 12})
        ticket = uuid.UUID(self.body["request_id"])
        self.assertEqual(a.perform(SimpleNamespace(command="receipt", ticket=ticket), call)["id"], 12)
        self.assertEqual(call.call_args.args[0].split("/")[-1], str(ticket))
        self.assertEqual(len(call.call_args.args), 1)

    def test_invalid_media(self):
        stream = io.BytesIO(b"<html>" * 20)
        stream.status = 200
        stream.getheader = lambda name: None
        path = self.path.with_suffix(a.EXT)
        with self.assertRaises(ValueError):
            a.store_audio(stream, path)
        self.assertFalse(path.exists())

    def test_consent_required(self):
        call = Mock()
        with self.assertRaises(ValueError):
            a.perform(SimpleNamespace(command="create", body=self.path, confirm_charge=True,
                                      voice_authorized=False), call)
        call.assert_not_called()

    def test_settle(self):
        args = SimpleNamespace(command="settle", task=2, confirm_charge=True)
        call = Mock(return_value={"status": "succeeded"})
        with self.assertRaises(ValueError):
            a.perform(args, call)
        call.return_value = {"status": "awaiting_payment"}
        a.perform(args, call)
        call.assert_called_with(a.ROOT + "/tasks/2/settle", {})
