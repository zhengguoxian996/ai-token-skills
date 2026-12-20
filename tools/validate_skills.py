"""Validate an AI-TOKEN v2.1 skill tree as data. Never import or execute a skill."""

import argparse
import hashlib
import json
import os
import re
import stat
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

import yaml


KIB = 1024
# Keep the suffixes aligned with the market's skill_capability.is_script_path.
SCRIPT_SUFFIXES = (".py", ".pyw", ".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd",
                   ".js", ".mjs", ".cjs", ".ts", ".rb", ".pl", ".lua", ".php", ".vbs")
TARGETS = ("web", "office", "both")
ARK_ID = "2c7509ff-3f69-499e-bbb1-1a4bf6740de9"
CATEGORIES = ("基础", "电商", "漫剧", "获客", "办公")
OUTPUTS = ("image_prompt", "video_prompt", "text_prompt", "text", "image", "video")
# Frozen v2 entries only. A version or content change requires all eight sections.
V2_DIGESTS = {
    "36d49903f6bfd22f93bae76b1c446e90eb36386a4313bba6ebfb061ec1b3d22d",  # 图片生成-ai-token
    "3ed844443cfd7aa3b4297a69c545dc53217f50cc0bbe3b8c71feac0d0e36b1d2",  # 视频提示词-seedance-levyw-r
    "7e636b63bd8f146a22388080663c1cdb5a57fb8b9a7c3f043fb4c0ffa11f46cf",  # 视频提示词-seedance-ye4wzp
    "ac7181e23b41a590baa214181bf35cb430f2afb5102a467ed5b17fa1a120a474",  # 视频提示词-seedance-火山方舟
}
V2_SECTIONS = ("适用场景", "需要用户提供", "工作流程", "输出格式", "规则", "示例")
SECTIONS = (*V2_SECTIONS[:-1], "异常处理", "质量验收", "示例")
NOTICE = "> 本技能需要在 AI 办公室的 Codex 岗位中执行。"
LEGACY = {
    "71771dc1-c99e-4a23-974a-3d9d79b54d3e": "图像/生成与编辑/图片生成-ai-token",
    "658fb5a1-ad81-44ba-a87a-ef192789a533": "视频/提示词/视频提示词-seedance-levyw-r",
    "2c7d60d2-2be3-4bf8-9fce-644cddd0f05f": "视频/提示词/视频提示词-seedance-ye4wzp",
    ARK_ID: "视频/提示词/视频提示词-seedance-火山方舟",
}
VERSION = re.compile(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")
FAILURES = (ValueError, OSError, yaml.YAMLError, RecursionError, OverflowError)


class SkillLoader(yaml.SafeLoader):
    """No alias expansion or ambiguous mappings, even inside optional fields."""

    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise ValueError("禁止 YAML 别名，请展开为具体值")
        return super().compose_node(parent, index)

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key, _ in node.value:
            if not isinstance(key, yaml.ScalarNode) or key.tag != "tag:yaml.org,2002:str":
                raise ValueError("请仅使用字符串 YAML 键，不允许合并键")
            if key.value in seen:
                raise ValueError("存在重复 YAML 键，请仅保留一个定义")
            seen.add(key.value)
        return super().construct_mapping(node, deep)


def read_yaml(text):
    data = yaml.load(text, Loader=SkillLoader)
    if not isinstance(data, dict):
        raise ValueError("请将 YAML 写成键值映射")
    return data


def explain(exc):
    # Never include arbitrary source lines or credentials in CI logs.
    if isinstance(exc, UnicodeError):
        return "文件编码错误，请保存为 UTF-8"
    if isinstance(exc, OSError):
        return "文件不可读，请检查路径或权限"
    if isinstance(exc, ValueError) and str(exc).startswith(("禁止", "请", "存在")):
        return str(exc)
    return "内容解析失败，请检查格式和嵌套层数"


def text_value(s):
    return isinstance(s, str) and bool(s.strip())


def safe_path(s):
    return (text_value(s) and not re.search(r'[\x00-\x1f\x7f\\:*?"<>|%]', s)
            and all(part and not part.endswith((" ", ".")) for part in s.split("/")))


def validate_source(source, report):
    if not isinstance(source, dict) or not all(
        text_value(source.get(k)) for k in ("repo", "path", "commit", "license", "author")
    ):
        report("请完整填写 metadata.source：repo、path、commit、license、author")
        return
    repo = urlsplit(source["repo"])
    if (repo.scheme != "https" or not repo.hostname or repo.username is not None
            or repo.query or repo.fragment or re.search(r"[\s\\]", source["repo"])):
        report("source.repo 请填写不带凭据、查询或片段的 HTTPS 地址")
    if source["path"] != "." and not safe_path(source["path"]):
        report("source.path 请填写上游相对路径")
    if not re.fullmatch("[a-fA-F0-9]{40}", source["commit"]):
        report("source.commit 请填写 40 位 Git SHA")
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+-]*", source["license"])
            or source["license"].upper() in {
                "UNKNOWN", "UNLICENSED", "NONE", "NOASSERTION", "TBD", "TODO", "N/A", "SPDX",
            }):
        report("source.license 请填写 SPDX 标识符")


def validate_identity(meta, name, rel, identities, report):
    value = meta.get("skill_id")
    try:
        key = UUID(value) if isinstance(value, str) else None
    except ValueError:
        key = None
    if key is None or key.version != 4 or str(key) != value.lower():
        report("metadata.skill_id 请填写标准 UUID v4")
        identity = ""
    else:
        identity = str(key)
        if identity in identities:
            report(f"metadata.skill_id 与 {identities[identity]} 重复，请核对技能身份")
        identities[identity] = rel
    if not text_value(name) or name != rel.parent.name:
        report("请使 name 与技能目录名完全一致")
    legacy = LEGACY.get(identity)
    if legacy:
        if rel.parent.as_posix() != legacy or meta.get("category") != legacy.rsplit("/", 1)[0]:
            report("存量技能 ID、路径和 category 不匹配，请核对已发布身份")
    else:
        if not text_value(name) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
            report("新技能 name 请使用小写英文、数字和单连字符")
        if meta.get("category") not in CATEGORIES:
            report("metadata.category 请选择基础、电商、漫剧、获客或办公")
    version = meta.get("version")
    if not text_value(version) or not VERSION.fullmatch(version):
        report("metadata.version 请使用无前导零的三段式版本字符串")
    if meta.get("output") not in OUTPUTS:
        report("metadata.output 请使用 SPEC.md 中的输出类型")


def validate_tools(data, report):
    deps = data.get("dependencies", {}) if isinstance(data, dict) else None
    if not isinstance(deps, dict) or not isinstance(deps.get("tools", []), list):
        report("请将 dependencies.tools 声明为工具列表")
        return True
    tools = deps.get("tools", [])
    for t in tools:
        if (not isinstance(t, dict) or t.get("type") not in ("env_var", "mcp")
                or not text_value(t.get("value"))):
            report("请填写 dependencies.tools 中的 type（env_var 或 mcp）和 value")
        elif t["type"] == "env_var" and not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", t["value"]):
            report("env_var 的 value 请只写环境变量名")
    return bool(tools)


def validate_references(meta, files, body, report):
    documents = {"SKILL.md": body}
    refs = meta.get("references")
    total = len(body.encode("utf-8"))
    if meta.get("capability") != "reference":
        if "references" in meta:
            report("只有 reference 技能允许声明 references，请删除或更正能力等级")
    elif not isinstance(refs, list) or not 1 <= len(refs) <= 8:
        report("reference 技能请声明 1–8 项 references")
    else:
        seen = set()
        for index, ref in enumerate(refs):
            label = f"references[{index}]"
            if (not safe_path(ref) or not ref.startswith(("references/", "assets/"))
                    or not ref.endswith((".md", ".txt"))):
                report(f"{label} 请使用 references/ 或 assets/ 内的 .md / .txt 安全相对路径")
            elif ref.casefold() in seen:
                report(f"{label} 路径重复，请去重")
            elif ref not in files:
                report(f"{label} 文件不存在，请核对路径和大小写")
            else:
                seen.add(ref.casefold())
                path = files[ref]
                size = path.stat().st_size
                total += size
                if size > 32 * KIB:
                    report(f"{label} 请缩减至 32 KiB 以内")
                else:
                    content = path.read_bytes().decode("utf-8")
                    documents[ref] = content
                    if "\x00" in content or not content.removeprefix("\ufeff").strip():
                        report(f"{label} 请使用非空 UTF-8 纯文本")
    if total > 96 * KIB:
        report("请将正文与所有资料合计缩减至 96 KiB 以内")
    return documents


def check_target(cap, target, documents, files, reserve, report, note):
    if target in ("web", "both") and cap == "script":
        report("网页/画布不能执行脚本或调用工具。请确认办公室用途或另行设计独立文本版")
    if cap == "script":
        return
    units = sum(len(text.encode("utf-16-le")) // 2 for text in documents.values())
    size = sum(len(text.encode("utf-8")) for text in documents.values())
    note(f"正文与已声明资料 {size} 字节，{units} UTF-16 单元，另预留 {reserve} 单元。实际请求还须核对包装和模型预算")
    if target in ("web", "both") and units + reserve > 50_000:
        report("超过画布 50,000 字符预算，请精简内容或拆分任务")
    for path in sorted(files):
        if path.startswith(("references/", "assets/")) and path.endswith((".md", ".txt")) and path not in documents:
            note(f"{path} 未声明，网页和画布不会自动读取")
    for ref in re.findall(r"\]\((?:\./)?((?:references|assets)/[^)\n#]+)", documents["SKILL.md"]):
        if ref not in documents:
            note(f"正文链接 {ref} 未纳入模型输入，请核对文件和资料声明")
    for path, text in documents.items():
        for line, value in enumerate(text.splitlines(), 1):
            if re.search(r"https?\\?:", value, re.I):
                note(f"{path}:{line} 外链只作来源，人工核对必要知识已内置")


def validate_body(body, capability, report, required=SECTIONS):
    lines = body.splitlines()
    if len(lines) > 300:
        report("请将正文缩减至 300 行以内")
    if capability == "script" and (not lines or lines[0] != NOTICE):
        report(f"script 正文首行请写：{NOTICE}")
    sections = set()
    populated = set()
    current = None
    fence = None
    for line in lines:
        if fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{" + str(len(fence)) + r",}\s*", line):
                fence = None
            elif line.strip():
                populated.add(current)
        elif marker := re.match(r" {0,3}(\x60{3,}|~{3,})", line):
            fence = marker[1]
        elif line.startswith("## "):
            current = line[3:].rstrip()
            sections.add(current)
        elif line.strip():
            populated.add(current)
    for title in required:
        if title not in sections:
            report(f"请补齐正文章节 ## {title}")
        elif title not in populated:
            report(f"空章节 ## {title} 请填写实际内容")


def validate_skill(rel, files, dirs, identities, report, target, reserve, note):
    if len(files) > 200 or sum(p.stat().st_size for p in files.values()) > 20 * 1024 * KIB:
        report("请将单个技能限制为 200 个文件、20 MiB 以内")
        return
    for entry in ("SKILL.md", "agents/openai.yaml", "SKILL.json", "SOURCE.json"):
        if entry in files and files[entry].stat().st_size > 256 * KIB:
            report(f"请将 {entry} 缩减至 256 KiB 以内")
            return
    text = files["SKILL.md"].read_bytes().decode("utf-8-sig")
    header = re.match(r"\A---[ \t]*\r?\n(.*?)^---[ \t]*(?:\r?\n|\Z)", text, re.M | re.S)
    if not header:
        report("请用独立的 --- 行包围 YAML frontmatter")
        return
    data = read_yaml(header[1])
    body = text[header.end():]
    description = data.get("description")
    if not text_value(description) or len(description) > 1024:
        report("description 请填写用途和适用场景，最多 1024 字符")
    meta = data.get("metadata")
    if not isinstance(meta, dict):
        report("请填写 metadata 映射")
        return
    validate_identity(meta, data.get("name"), rel, identities, report)
    if "source" in meta:
        validate_source(meta["source"], report)
    elif "SOURCE.json" in files:
        origin = json.loads(files["SOURCE.json"].read_text(encoding="utf-8"))
        # Only this independently authored skill tracks an upstream ZIP for
        # comparison. It is not a Git import; do not synthesize a commit SHA.
        if not (meta.get("skill_id") == ARK_ID and rel.parent.as_posix() == LEGACY[ARK_ID]
                and isinstance(origin, dict) and origin.get("kind") == "agent-skills-index"
                and origin.get("skill") == "sd25-pe"):
            report("外部导入请补齐 metadata.source")
    cap = meta.get("capability")
    if cap not in ("prompt", "reference", "script"):
        report("metadata.capability 请选择 prompt、reference 或 script")
    scripts = [name for name in files if name.casefold().endswith(SCRIPT_SUFFIXES)]
    script_dirs = [d for d in dirs if d.split("/")[-1].casefold() == "scripts"]
    needs_script = bool(scripts or script_dirs or any(
        path.name.casefold() in ("requirements.txt", "package.json") for path in files.values()))
    if cap == "script":
        for directory in script_dirs:
            if directory != "scripts":
                report(f"{directory} 请统一使用技能根目录 scripts/")
        for name in scripts:
            if not name.startswith(("scripts/", "tests/")):
                report(f"{name} 请将执行脚本放入根目录 scripts/")
        if (scripts or script_dirs) and not any(
                name.startswith("scripts/") and files[name].read_bytes().strip() for name in scripts):
            report("scripts/ 需包含实际脚本，纯工具依赖请移除空目录")
    for config in ("agents/openai.yaml", "SKILL.json"):
        if config in files:
            raw = files[config].read_text(encoding="utf-8-sig")
            cfg = json.loads(raw) if config.endswith("json") else read_yaml(raw)
            needs_script |= validate_tools(cfg, report)
    if needs_script and cap != "script":
        report("发现脚本或工具依赖，请将 capability 改为 script")
    documents = validate_references(meta, files, body, report)
    if target:
        check_target(cap, target, documents, files, reserve, report, note)
    digest = hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()
    validate_body(body, cap, report, V2_SECTIONS if digest in V2_DIGESTS else SECTIONS)


def validate_repository(root, *, skill=None, target=None, reserve=0, note=print):
    root = Path(root).resolve()
    errors, identities = [], {}

    def walk_error(_error):
        errors.append(".: 无法扫描仓库，请检查目录和权限")

    # Walk once. Never follow links, including Windows junctions. Resolve
    # references only through this list of ordinary files (no open-by-input).
    skills = {}
    for base, dirs, names in os.walk(root, onerror=walk_error):
        path = Path(base)
        rel = path.relative_to(root)
        if path == root and ".git" in dirs:
            dirs.remove(".git")
        entries = {}
        for name in sorted(dirs + names):
            item = path / name
            try:
                info = item.lstat()
                reparse = getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                if not reparse and stat.S_ISREG(info.st_mode):
                    entries[name] = item
                    continue
                if not reparse and stat.S_ISDIR(info.st_mode):
                    continue
            except OSError:
                pass
            if name in dirs:
                dirs.remove(name)
            errors.append(f"{(rel / name).as_posix()}: 请移除链接或不可读的特殊文件")
        owner = next((p for p in (path, *path.parents) if p in skills), None)
        for name in entries:
            if name.casefold() == "skill.md" and name != "SKILL.md":
                errors.append(f"{(rel / name).as_posix()}: 请使用文件名 SKILL.md")
        if "SKILL.md" in entries:
            if owner is not None:
                errors.append(f"{rel.as_posix()}/SKILL.md: 存在嵌套 SKILL.md，请拆成平级目录")
            if rel.parts and rel.parts[0].lower() == "template":
                errors.append(f"{rel.as_posix()}/SKILL.md: 模板请使用 .tpl 后缀")
            owner = path
            skills[owner] = ({}, set())
        if owner is not None:
            files, folders = skills[owner]
            files.update({item.relative_to(owner).as_posix(): item for item in entries.values()})
            folders.update((path / name).relative_to(owner).as_posix() for name in dirs)
    if not skills:
        errors.append(".: 未找到 SKILL.md，请检查仓库根目录")
    if target and skill not in {path.relative_to(root) for path in skills}:
        errors.append("未找到指定技能，请传入仓库相对目录")
    for path, (files, dirs) in sorted(skills.items()):
        rel = path.relative_to(root) / "SKILL.md"

        def report(message):
            errors.append(f"{rel.as_posix()}: {message}")

        try:
            validate_skill(rel, files, dirs, identities, report,
                           target if rel.parent == skill else None, reserve, note)
        except FAILURES as exc:
            report(explain(exc))
    return [" ".join(line.splitlines()) for line in errors]



def self_test():
    """Positive fixtures and single-fault regressions, isolated from the checkout."""
    failures = []
    first_id = "5fe64d4b-deb8-48a4-bac0-624a761fa711"
    cases = {
        "prompt": None, "reference": None, "script": None,
        "alias": "别名", "duplicate-id": "重复", "script-as-prompt": "改为 script",
        "traversal": "安全相对路径", "oversize": "32 KiB", "section": "## 示例", "empty-section": "空章节",
        "nested": "嵌套", "legacy-lookalike": "新技能 name", "reserved-id": "存量技能",
        "duplicate-key": "重复 YAML", "invalid-category": "category",
        "source-absent": "metadata.source", "unknown-license": "source.license",
        "blank-ref": "非空", "large-config": "256 KiB",
    }
    for case, expected in cases.items():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = "camera-guide" if case != "legacy-lookalike" else "视频提示词-seedance-levyw-r"
            skill = root / name
            skill.mkdir()
            cap = ("reference" if case in ("reference", "traversal", "oversize", "blank-ref")
                   else "script" if case == "script" else "prompt")
            metadata = {
                "skill_id": next(iter(LEGACY)) if case == "reserved-id" else first_id,
                "version": "1.0.0", "category": "其他" if case == "invalid-category" else "基础",
                "capability": cap, "output": "video_prompt",
            }
            if cap == "reference":
                (skill / "references").mkdir()
                raw = b"a" * (32769 if case == "oversize" else 32768)
                (skill / "references/camera.md").write_bytes(b"  \t" if case == "blank-ref" else raw)
                metadata["references"] = ["references/../camera.md" if case == "traversal"
                                          else "references/camera.md"]
            if case in ("script", "script-as-prompt"):
                (skill / "scripts").mkdir()
                (skill / "scripts/main.py").write_text("print(1)", encoding="utf-8")
            if case == "source-absent":
                (skill / "SOURCE.json").write_text("{}", encoding="utf-8")
            if case == "unknown-license":
                metadata["source"] = dict(repo="https://example.org/fixture", path=".",
                                          commit="1" * 40, author="Fixture", license="UNKNOWN")
            if case == "large-config":
                (skill / "agents").mkdir()
                (skill / "agents/openai.yaml").write_bytes(b"#" * (256 * KIB + 1))
            fm = yaml.safe_dump({"name": name, "description": "分镜", "metadata": metadata},
                                allow_unicode=True, sort_keys=False)
            if case == "alias":
                fm += "one: &shared text\ntwo: *shared\n"
            if case == "duplicate-key":
                fm += "name: camera-guide\n"
            body = (NOTICE + "\n") if cap == "script" else ""
            body += "".join(f"## {title}\n示意\n" for title in SECTIONS)
            if case == "empty-section":
                body = body.replace("## 示例\n示意", "## 示例\n")
            if case == "section":
                body = body.replace("## 示例", "## 交付")
            doc = f"---\n{fm}---\n{body}"
            (skill / "SKILL.md").write_text(doc, encoding="utf-8")
            if case in ("duplicate-id", "nested"):
                other = (root if case == "duplicate-id" else skill) / "second-guide"
                other.mkdir()
                (other / "SKILL.md").write_text(doc.replace(name, other.name), encoding="utf-8")
            errors = validate_repository(root)
            if (expected is None and errors) or (expected and not any(expected in e for e in errors)):
                failures.append(f"self-test/{case}: 预期 {expected or '通过'}，结果 {errors}")
    print(f"自测 {len(cases) - len(failures)}/{len(cases)} 通过")
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--skill", type=Path, help="仓库相对技能目录")
    parser.add_argument("--target", choices=TARGETS, help="web 表示网页/画布，office 表示办公室，both 表示两端")
    parser.add_argument("--reserve-chars", type=int, default=0)
    args = parser.parse_args()
    if bool(args.skill) != bool(args.target) or args.reserve_chars < 0 or (
            args.target and args.self_test) or (args.reserve_chars and not args.target):
        parser.error("请配对指定 --skill 和 --target，预留字符数非负，--self-test 单独运行")
    root = args.root or args.directory or Path(__file__).resolve().parents[1]
    errors = self_test() if args.self_test else validate_repository(
        root, skill=args.skill, target=args.target, reserve=args.reserve_chars)
    if errors:
        print("\n".join(errors))
    elif not args.self_test:
        print("技能规范 v2.1 校验通过。")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
