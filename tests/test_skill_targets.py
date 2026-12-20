"""Local target checks never execute the fixture skills."""
import tempfile
import unittest
from pathlib import Path
from runpy import run_path

import yaml

v2 = run_path(str(Path(__file__).parents[1] / "tools/validate_skills.py"))


class SkillTargets(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.skill = self.root / "demo"
        self.skill.mkdir()
        self.notes = []

    def put(self, path, contents):
        file = self.skill / path
        file.parent.mkdir(exist_ok=True, parents=True)
        file.write_text(contents, encoding="utf-8")

    def check(self, cap, target, *, refs=None, reserve=0, extra=""):
        meta = dict(skill_id="4a7d3b01-c3b7-4206-8c48-3f2f6b994391", category="基础",
                    version="1.0.0", output="text", capability=cap)
        if refs is not None:
            meta["references"] = refs
        header = yaml.safe_dump(dict(name="demo", description="测试", metadata=meta))
        body = v2["NOTICE"] + "\n" if cap == "script" else ""
        body += "".join(f"## {title}\n说明\n" for title in v2["SECTIONS"])
        self.put("SKILL.md", f"---\n{header}---\n{body}{extra}")
        self.notes.clear()
        return v2["validate_repository"](self.root, skill=Path("demo"), target=target,
                                         reserve=reserve, note=self.notes.append)

    def test_v21_sections(self):
        self.assertEqual(self.check("prompt", "web"), [])
        entry = self.skill / "SKILL.md"
        original = entry.read_text(encoding="utf-8")
        for title in ("异常处理", "质量验收"):
            for replacement in ("", f"## {title}\n"):
                with self.subTest(title=title, replacement=replacement):
                    self.put("SKILL.md", original.replace(f"## {title}\n说明\n", replacement))
                    errors = v2["validate_repository"](self.root)
                    self.assertTrue(any(f"## {title}" in error for error in errors), errors)

    def test_text_has_no_script_requirement(self):
        for target in v2["TARGETS"]:
            self.assertEqual(self.check("prompt", target), [])
        self.assertFalse((self.skill / "scripts").exists())

    def test_office_script_is_not_a_shared_skill(self):
        self.put("scripts/main.py", "raise AssertionError()")
        self.assertEqual(self.check("script", "office"), [])
        for target in ("web", "both"):
            self.assertIn("网页/画布", str(self.check("script", target)))
            self.assertIn("改为 script", str(self.check("prompt", target)))

    def test_tools_only_and_empty_directory(self):
        self.put("agents/openai.yaml", "dependencies: {tools: [{type: mcp, value: demo}]}")
        self.assertEqual(self.check("script", "office"), [])
        self.assertIn("改为 script", str(self.check("prompt", "web")))
        self.put("scripts/.gitkeep", "")
        self.assertIn("实际脚本", str(self.check("script", "office")))
        self.put("scripts/main.py", "  ")
        self.assertIn("实际脚本", str(self.check("script", "office")))

    def test_misplaced_script(self):
        self.put("assets/Run.PS1", "fixture")
        self.assertIn("改为 script", str(self.check("prompt", "web")))
        self.assertIn("根目录", str(self.check("script", "office")))

    def test_optional_links_and_undeclared_files(self):
        self.put("references/a.md", r"[link](https\://example.org)")
        self.put("references/b.txt", "not included")
        self.assertEqual(self.check("reference", "both", refs=["references/a.md"],
                                    extra="https://example.org"), [])
        self.assertEqual(sum("外链" in item for item in self.notes), 2)
        self.assertEqual(sum("未声明" in item for item in self.notes), 1)

    def test_missing_markdown_reference_is_reported(self):
        self.check("prompt", "web", extra="[guide](./references/missing.md)")
        self.assertIn("references/missing.md", str(self.notes))

    def test_budget_includes_all_references_and_reserve(self):
        refs = ["references/a.txt", "references/b.txt"]
        for ref in refs:
            self.put(ref, "x" * 24000)
        self.assertEqual(self.check("reference", "both", refs=refs), [])
        self.assertIn("50,000", str(self.check("reference", "both", refs=refs, reserve=2000)))
        self.assertEqual(self.check("reference", "office", refs=refs, reserve=2000), [])
