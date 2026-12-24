"""AI-TOKEN public video client. Python 3.10+, standard library."""
import argparse
import getpass
import http.client
import json
import mimetypes
import re
import sys
import uuid
from pathlib import Path

LISTS = ("reference_image_urls", "reference_video_urls", "reference_audio_urls")
FRAMES = ("first_frame_image_url", "last_frame_image_url")
REQUIRED = ("model", "prompt", "duration", "size", "mode")
OPTIONS = ("resolution", "ratio", "quality", "video_mode")
BOOL = ("generate_audio", "return_last_frame", "use_context_ir")
NUM = ("frame_rate", "num_frames")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def validate(p):
    check(isinstance(p, dict) and not set(p).difference(
        REQUIRED + OPTIONS + LISTS + FRAMES + BOOL + NUM), "未知字段或请求格式错误")
    for k in REQUIRED + OPTIONS:
        if k in REQUIRED or k in p:
            check(isinstance(p.get(k), str) and p[k].strip(), "缺少或无效字段 " + k)
    for k in BOOL:
        check(type(p.get(k, False)) is bool, k + " 需要布尔值")
    for k in NUM:
        check(type(p.get(k, 1)) is int and p.get(k, 1) > 0, k + " 需要正整数")
    for k in LISTS:
        check(isinstance(p.get(k, []), list) and len(p.get(k, [])) <= 100, "素材列表错误")
    refs = [v for k in LISTS for v in p.get(k, [])]
    frames = [p[k] for k in FRAMES if k in p]
    for url in refs + frames:
        check(isinstance(url, str) and re.fullmatch(r"https://[A-Za-z0-9.-]+/[^\s]+", url),
              "请提供 HTTPS 素材直链")
    images, videos, sounds = (p.get(k, []) for k in LISTS)
    check({
        "text-to-video": not refs and not frames,
        "image-to-video": len(images) == 1 and not (frames or videos or sounds),
        "multi-image-to-video": bool(refs) and not frames,
        "first-last-frame-to-video": FRAMES[0] in p and not images,
    }.get(p["mode"]), "模式和素材不匹配")


def parameters(call, model):
    check(model.strip() and ".." not in model.split("/"), "模型 ID 错误")
    encoded = "".join(chr(b) if b in b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_."
                      else "%%%02X" % b for b in model.encode())
    return call("/videos/models/" + encoded + "/parameters")["video_parameters"]


def prepare(call, p):
    validate(p)
    spec = parameters(call, p["model"])
    def options(key, parent):
        mapping = spec.get("video_" + key + "_options_by_" + parent) or {}
        return (mapping.get(p.get(parent)) or mapping.get("*")
                or spec.get("video_" + key + "_options"))
    for key, choices in [("mode", spec.get("video_visible_modes")),
                         ("duration", options("duration", "resolution")),
                         ("size", options("size", "duration")),
                         ("resolution", spec.get("video_resolution_options")),
                         ("ratio", spec.get("video_ratio_options"))]:
        if key in p and choices and all(isinstance(x, (str, int)) for x in choices):
            check(p[key] in map(str, choices), "当前模型不支持 " + key)
    return spec


def save(response, target):
    check(response.getheader("Content-Type", "").split(";")[0] in
          ("video/mp4", "video/webm", "video/quicktime", "application/octet-stream"),
          "响应不是受支持的视频")
    length = response.getheader("Content-Length")
    first = response.read(32)
    check(len(first) >= 12 and (first[4:8] == b"ftyp" or first.startswith(b"\x1aE\xdf\xa3")),
          "无法识别视频容器")
    with target.open("xb") as out:
        try:
            out.write(first)
            while chunk := response.read(1024 * 1024):
                out.write(chunk)
            check(out.tell() > 32 and (length is None or int(length) == out.tell()), "视频不完整")
            out.flush()
        except BaseException:
            out.close()
            target.unlink(missing_ok=True)
            raise
    return {"file": str(target.resolve()), "bytes": target.stat().st_size}


def client(key):
    check(key and key.isascii() and key.isprintable() and not any(c.isspace() for c in key),
          "凭据格式错误")
    def call(path, body=None, *, mime="application/json", ticket=None, target=None):
        headers = {"Authorization": "Bearer " + key}
        if body is not None:
            headers["Content-Type"] = mime
        if ticket:
            headers["Idempotency-Key"] = ticket
        conn = http.client.HTTPSConnection("ai-token.vip", timeout=120)
        try:
            conn.request("GET" if body is None else "POST", "/v1" + path, body, headers)
            response = conn.getresponse()
            check(response.status in (200, 201, 202), "HTTP %d" % response.status)
            if target:
                return save(response, target)
            return json.loads(response.read())
        finally:
            conn.close()
    return call


def material(call, source, dest):
    mime = mimetypes.guess_type(source.name)[0] or ""
    check(mime.startswith(("image/", "audio/", "video/")) and source.is_file()
          and 0 < source.stat().st_size <= 128 * 1024**2, "素材类型或大小不支持")
    check(not dest.exists(), "目标已存在")
    boundary = uuid.uuid4().hex
    suffix = re.fullmatch(r"\.[A-Za-z0-9]+", source.suffix)
    check(suffix, "素材扩展名错误")
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
            f'filename="media{source.suffix}"\r\nContent-Type: {mime}\r\n\r\n').encode()
    info = call("/toonflow/materials", body + source.read_bytes() +
                f"\r\n--{boundary}--\r\n".encode(), mime="multipart/form-data; boundary=" + boundary)
    check(info.get("url", "").startswith("https://"), "未获得素材地址")
    with dest.open("x", encoding="utf-8") as out:
        json.dump(info, out)
    return {"material": str(dest), "duration_seconds": info.get("duration_seconds")}


def perform(a, call):
    if a.action == "models":
        return [m for m in call("/models")["data"] if "video" in m["capabilities"]]
    if a.action == "params":
        return parameters(call, a.model)
    if a.action == "material":
        return material(call, a.source, a.dest)
    if a.action in ("check", "create"):
        p = json.loads(a.request.read_text(encoding="utf-8-sig"))
        spec = prepare(call, p)
        if a.action == "check":
            return {"basic_checks": True, "review": spec}
        check(a.confirm_charge and a.ticket.version == 4, "需要确认积分和 UUID v4")
        return call("/videos", json.dumps(p, ensure_ascii=False).encode(), ticket=str(a.ticket))
    check(a.task > 0, "任务编号错误")
    path = "/videos/" + str(a.task)
    task = call(path)
    if a.action == "resume":
        check(task.get("can_resume") is True, "当前任务不可恢复")
        return call(path + "/resume", b"{}")
    if a.action == "save":
        check(task["status"] == "completed" and task.get("content_url"), "暂无可下载结果")
        return call(path + "/content", target=a.dest)
    return task


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--key-file", type=Path)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("ticket")
    commands.add_parser("models")
    commands.add_parser("params").add_argument("model")
    media = commands.add_parser("material")
    media.add_argument("source", type=Path)
    media.add_argument("dest", type=Path)
    for name in ("check", "create"):
        cmd = commands.add_parser(name)
        cmd.add_argument("request", type=Path)
        if name == "create":
            cmd.add_argument("--ticket", required=True, type=uuid.UUID)
            cmd.add_argument("--confirm-charge", action="store_true", required=True)
    for name in ("status", "resume", "save"):
        cmd = commands.add_parser(name)
        cmd.add_argument("task", type=int)
        if name == "save":
            cmd.add_argument("dest", type=Path)
    a = parser.parse_args()
    if a.action == "ticket":
        print(uuid.uuid4())
        return
    if a.key_file:
        key = a.key_file.read_text(encoding="utf-8-sig").strip()
    else:
        check(sys.stdin.isatty(), "请在交互终端输入凭据或指定 --key-file")
        key = getpass.getpass("AI-TOKEN API Key: ").strip()
    print(json.dumps(perform(a, client(key)), ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        sys.exit(str(exc) if type(exc) is ValueError else "数据格式异常，请核对原任务")
    except (OSError, http.client.HTTPException, KeyError, TypeError, AttributeError) as exc:
        sys.exit(type(exc).__name__ + "，请检查网络和本地路径，保留原请求编号")
