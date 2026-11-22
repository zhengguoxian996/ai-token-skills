import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location("check_skill_sources", Path(__file__).parents[1] / "scripts/check_skill_sources.py")
sources = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sources)


def write_source(root, source):
    record = root / "视频/提示词/测试技能/SOURCE.json"
    record.parent.mkdir(parents=True)
    record.write_text(json.dumps(source), encoding="utf-8")
    return record


class SourceUpdateTests(unittest.TestCase):
    def test_github_reports_branch_revision_without_rewriting_source_record(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = {"kind": "github", "repository": "https://github.com/owner/prompt-skill",
                      "branch": "main", "revision": "a" * 40}
            record = write_source(root, source)
            revision = "b" * 40
            with patch.object(sources, "fetch", return_value=json.dumps({"sha": revision}).encode()) as fetch:
                result = sources.check_sources(root)[0]
            fetch.assert_called_once_with("https://api.github.com/repos/owner/prompt-skill/commits/main",
                                          sources.MAX_METADATA)
            self.assertEqual(result["status"], "update_available")
            self.assertEqual(result["latest"]["revision"], revision)
            self.assertEqual(result["latest"]["archive"], f"https://codeload.github.com/owner/prompt-skill/zip/{revision}")
            self.assertEqual(json.loads(record.read_text(encoding="utf-8")), source)

    def test_registry_archive_is_saved_only_when_its_digest_matches(self):
        archive = b"archive for review"
        revision = "sha256:" + hashlib.sha256(archive).hexdigest()
        for payload in (archive, b"unexpected response"):
            with self.subTest(payload=payload), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                registry = f"https://{sources.ARK_HOST}/skills/.well-known/agent-skills/index.json"
                address = f"https://{sources.ARK_HOST}/skills/artifacts/sd25-pe/0.1.1/sd25-pe-0.1.1.zip"
                write_source(root / "repo", {"kind": "agent-skills-index", "registry": registry,
                                             "skill": "sd25-pe", "revision": revision})
                index = {"skills": [{"name": "sd25-pe", "type": "archive", "url": address, "digest": revision}]}
                with patch.object(sources, "fetch", side_effect=(json.dumps(index).encode(), payload)):
                    result = sources.check_sources(root / "repo", root / "review")[0]
                target = root / "review/视频/提示词/测试技能/upstream.zip"
                if payload == archive:
                    self.assertEqual(result["status"], "current")
                    self.assertEqual(result["latest"]["version"], "0.1.1")
                    self.assertEqual(target.read_bytes(), archive)
                else:
                    self.assertEqual(result["status"], "error")
                    self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
