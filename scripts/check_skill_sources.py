"""Check public upstream revisions and optionally fetch archives for review."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


GITHUB_REPOSITORY = re.compile(r"https://github\.com/([A-Za-z0-9-]+)/([A-Za-z0-9_.-]+)")
COMMIT = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
ARK_HOST = "arkdocs.tos-cn-beijing.volces.com"
PUBLIC_HOSTS = {"api.github.com", "codeload.github.com", ARK_HOST}
MAX_METADATA = 2 * 1024 * 1024
MAX_ARCHIVE = 32 * 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(url, max_bytes):
    address = urlsplit(url)
    if address.scheme != "https" or address.netloc not in PUBLIC_HOSTS:
        raise ValueError("上游地址必须使用受支持的公开 HTTPS 域名")
    request = Request(url, headers={"User-Agent": "AI-TOKEN-Skills-Upstream"})
    with build_opener(NoRedirect()).open(request, timeout=20) as response:
        payload = response.read(max_bytes + 1)
    if len(payload) > max_bytes:
        raise ValueError("上游响应超出大小限制")
    return payload


def latest_source(source):
    if source["kind"] == "github":
        repo = GITHUB_REPOSITORY.fullmatch(source["repository"])
        if not repo or repo[2] in {".", ".."} or not source["branch"].strip():
            raise ValueError("GitHub 上游仓库或跟踪分支无效")
        if not COMMIT.fullmatch(source["revision"]):
            raise ValueError("GitHub 来源缺少固定提交")
        repository = "/".join(repo.groups())
        branch = quote(source["branch"], safe="")
        data = json.loads(fetch(f"https://api.github.com/repos/{repository}/commits/{branch}", MAX_METADATA))
        revision = data["sha"]
        if not COMMIT.fullmatch(revision):
            raise ValueError("GitHub 未返回有效提交")
        return {"revision": revision, "archive": f"https://codeload.github.com/{repository}/zip/{revision}"}

    if source["kind"] == "agent-skills-index":
        if urlsplit(source["registry"]).netloc != ARK_HOST or not DIGEST.fullmatch(source["revision"]):
            raise ValueError("技能发布索引或已记录的摘要无效")
        index = json.loads(fetch(source["registry"], MAX_METADATA))
        matches = [row for row in index["skills"] if row.get("name") == source["skill"]]
        if len(matches) != 1 or matches[0].get("type") != "archive":
            raise ValueError("发布索引没有唯一对应的技能归档")
        entry = matches[0]
        archive = urlsplit(entry["url"])
        if archive.scheme != "https" or archive.netloc != ARK_HOST or not DIGEST.fullmatch(entry["digest"]):
            raise ValueError("上游归档地址或摘要无效")
        result = {"revision": entry["digest"], "archive": entry["url"]}
        version = entry.get("version") or PurePosixPath(archive.path).parent.name
        if re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", str(version)):
            result["version"] = version
        return result

    raise ValueError("不支持此上游来源类型")


def check_sources(root, review_dir=None):
    results = []
    for file in sorted(root.glob("*/*/*/SOURCE.json")):
        skill = file.parent.relative_to(root)
        item = {"skill": skill.as_posix()}
        try:
            source = json.loads(file.read_text(encoding="utf-8"))
            latest = latest_source(source)
            item.update(pinned_revision=source["revision"], latest=latest,
                        status="current" if source["revision"] == latest["revision"] else "update_available")
            if review_dir is not None:
                archive = fetch(latest["archive"], MAX_ARCHIVE)
                revision = latest["revision"]
                if revision.startswith("sha256:") and hashlib.sha256(archive).hexdigest() != revision[7:]:
                    raise ValueError("上游归档与发布索引的 SHA-256 摘要不一致")
                target = review_dir / skill / "upstream.zip"
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive)
                item["review_archive"] = str(target)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            item.update(status="error", error=str(error))
        results.append(item)
    return results


def main():
    parser = argparse.ArgumentParser(description="查询公开技能来源的最新修订")
    parser.add_argument("--fetch", action="store_true", help="将最新源包下载到临时目录供检查")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    review_dir = Path(tempfile.mkdtemp(prefix="aitoken-skill-upstream-")) if args.fetch else None
    results = check_sources(root, review_dir)
    if not results:
        parser.error("未找到技能来源记录 SOURCE.json")
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return any(row["status"] == "error" for row in results)


if __name__ == "__main__":
    sys.exit(main())
