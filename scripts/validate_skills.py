"""Validate distributable skills, categories, release versions and stable UUIDs."""
import re
import sys
from pathlib import Path
from uuid import UUID

import yaml
from skills_ref import validate


CATEGORIES = ("基础", "电商", "漫剧", "获客", "办公")
# The published image skill predates category directories.
LEGACY_ROOT_SKILLS = {
    "图片生成-ai-token": ("71771dc1-c99e-4a23-974a-3d9d79b54d3e", "基础/图像生成"),
}


def category_error(path, category, skill_id):
    if len(path.parts) == 2 and LEGACY_ROOT_SKILLS.get(path.parent.name) == (skill_id, category):
        return None
    if len(path.parts) != 3 or path.parts[0] not in CATEGORIES:
        return f"技能须位于 <分类>/<技能目录>/SKILL.md，一级分类须为{'、'.join(CATEGORIES)}之一"
    if category != path.parts[0]:
        return f'metadata.category 必须为 "{path.parts[0]}"，与所属分类目录一致'
    return None


def validate_repository(root):
    errors, identities = [], {}
    manifests = [p for p in Path(root).rglob("SKILL.md") if not any(part.startswith('.') for part in p.relative_to(root).parts)]
    if not manifests:
        return ["未找到 SKILL.md"]
    for manifest in manifests:
        path = manifest.relative_to(root)
        label = path.as_posix()
        errors.extend(f"{label}: {error}" for error in validate(manifest.parent))
        try:
            text = manifest.read_text(encoding="utf-8")
            match = re.match(r"^---\s*\n([\s\S]*?)\n---", text)
            metadata = yaml.safe_load(match[1]).get("metadata", {}) if match else {}
            version = metadata.get("version")
            if not isinstance(version, str) or not re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", version):
                errors.append(f'{label}: metadata.version 必须声明三段式版本字符串，例如 "1.0.0"')
            identity = metadata.get("skill_id")
            if not isinstance(identity, str) or not re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", identity):
                raise ValueError("metadata.skill_id 必须声明固定 UUID")
            identity = str(UUID(identity))
            error = category_error(path, metadata.get("category"), identity)
            if error:
                errors.append(f"{label}: {error}")
            if identity in identities:
                errors.append(f"{label}: 技能ID与 {identities[identity]} 重复：{identity}")
            else:
                identities[identity] = label
        except (ValueError, AttributeError, yaml.YAMLError) as error:
            errors.append(f"{label}: {error}")
    return errors


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    errors = validate_repository(root)
    print("\n".join(errors) if errors else "技能结构、分类、版本号和固定 ID 唯一性校验通过。")
    raise SystemExit(bool(errors))
