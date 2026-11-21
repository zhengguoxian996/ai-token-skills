import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("validate_skills", Path(__file__).parents[1] / "scripts/validate_skills.py")
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)

TEST_SKILL_ID = "11111111-1111-4111-8111-111111111111"


def write_skill(root, directory, *, skill_id=TEST_SKILL_ID, version="1.0.0", category="基础"):
    skill = root / directory
    skill.mkdir(parents=True, exist_ok=True)
    metadata = {"skill_id": skill_id, "version": version, "category": category}
    fields = "".join(f"  {key}: {json.dumps(value, ensure_ascii=False)}\n"
                     for key, value in metadata.items() if value is not None)
    (skill / "SKILL.md").write_text(f"---\nname: {skill.name}\ndescription: 测试技能\nmetadata:\n{fields}---\n测试正文\n", encoding="utf-8")


class ReleaseValidationTests(unittest.TestCase):
    def test_duplicate_id_is_rejected_even_after_name_and_directory_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_skill(root, "基础/图片生成")
            write_skill(root, "电商/主图生成", category="电商")
            errors = validator.validate_repository(root)
            self.assertEqual(len(errors), 1)
            self.assertIn("重复", errors[0])

    def test_missing_and_invalid_ids_fail_publication_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for skill_id in (None, "not-a-uuid"):
                with self.subTest(skill_id=skill_id):
                    write_skill(root, "基础/图片生成", skill_id=skill_id)
                    self.assertTrue(any("metadata.skill_id" in error for error in validator.validate_repository(root)))

    def test_missing_invalid_and_non_string_versions_fail_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for version in (None, "1.0", "v1.0.0", "01.0.0", "1.0.-1", 1):
                with self.subTest(version=version):
                    write_skill(root, "基础/图片生成", version=version)
                    self.assertTrue(any("metadata.version" in error for error in validator.validate_repository(root)))

    def test_release_versions_keep_the_same_skill_identity_valid(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for version in ("1.0.0", "1.0.1", "1.1.0", "1.10.0", "2.0.0"):
                with self.subTest(version=version):
                    write_skill(root, "基础/图片生成", version=version)
                    self.assertEqual(validator.validate_repository(root), [])

    def test_each_category_accepts_a_skill_with_matching_metadata(self):
        for category in ("基础", "电商", "漫剧", "获客", "办公"):
            with self.subTest(category=category), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                write_skill(root, f"{category}/测试技能", category=category)
                self.assertEqual(validator.validate_repository(root), [])

    def test_category_metadata_must_match_the_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for category in (None, "基础", "电商/主图", "电商 ", ["电商"]):
                with self.subTest(category=category):
                    write_skill(root, "电商/主图生成", category=category)
                    self.assertTrue(any('metadata.category 必须为 "电商"' in error
                                        for error in validator.validate_repository(root)))

    def test_nonstandard_skill_paths_are_rejected(self):
        for path in ("测试技能", "基础", "其他/测试技能", "基础/子目录/测试技能"):
            with self.subTest(path=path), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                write_skill(root, path)
                self.assertTrue(any("<分类>/<技能目录>/SKILL.md" in error
                                    for error in validator.validate_repository(root)))

    def test_only_published_image_skill_can_stay_in_its_legacy_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_skill(root, "图片生成-ai-token", skill_id="71771dc1-c99e-4a23-974a-3d9d79b54d3e",
                        version="1.0.1", category="基础/图像生成")
            self.assertEqual(validator.validate_repository(root), [])
            write_skill(root, "图片生成-ai-token", category="基础/图像生成")
            self.assertTrue(any("<分类>/<技能目录>/SKILL.md" in error
                                for error in validator.validate_repository(root)))


if __name__ == "__main__":
    unittest.main()
