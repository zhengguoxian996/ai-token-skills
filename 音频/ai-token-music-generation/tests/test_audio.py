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
        self.body = dict(request_id=str(uuid.uuid4()), model_id=3, mode="inspiration", description="片头")
        a.write_json(self.path, self.body)

    def test_valid(self):
        a.validate(self.body)
        a.validate(dict(request_id=self.body["request_id"], model_id=1, mode="custom", title="标题",
                        instrumental=True))

    def test_invalid(self):
        for patch in [dict(request_id=""), dict(extra=1), dict(description=""), dict(lyrics="冲突"),
                      dict(instrumental=True, vocal_gender="m")]:
            with self.assertRaises(ValueError):
                a.validate(dict(self.body, **patch))

    def test_submit(self):
        args = SimpleNamespace(command="create", confirm_charge=False, body=self.path, quote=self.path.with_suffix(".quote"))
        call = Mock()
        with self.assertRaises(ValueError):
            a.perform(args, call)
        call.assert_not_called()
        a.write_json(args.quote, {"model_id": 3, "quote_id": "test"})
        call.return_value = {"id": 42}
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
            stream = io.BytesIO(b"0000ftypM4A " + bytes(48))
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

    def test_quote_and_wrong_model(self):
        dest = self.path.with_suffix(".quote")
        call = Mock(return_value={"max_charge": "5", "quote_id": "fixture"})
        view = a.perform(SimpleNamespace(command="quote", model=4, dest=dest), call)
        self.assertEqual(view, {"max_charge": "5"})
        with self.assertRaises(ValueError):
            a.perform(SimpleNamespace(command="create", body=self.path, quote=dest, confirm_charge=True), call)
        self.assertEqual(call.call_count, 1)

    def test_missing_track(self):
        call = Mock(return_value={"status": "succeeded", "tracks": [{"clip": 1}]})
        with self.assertRaises(ValueError):
            a.perform(SimpleNamespace(command="save", task=2, clip=2), call)
        self.assertEqual(call.call_count, 1)
