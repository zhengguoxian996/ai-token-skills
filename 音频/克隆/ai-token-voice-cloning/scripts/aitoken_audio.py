"""AI-TOKEN audio tasks. Standard library only."""
import argparse
import getpass
import http.client
import json
import re
import sys
import uuid
from pathlib import Path

ROOT = "/v1/voice-cloning"
EXT = ".wav"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def api(key, path, data=None, mime="application/json"):
    require(key.isascii() and key.isprintable() and key.strip() == key and key, "凭据格式错误")
    conn = http.client.HTTPSConnection("ai-token.vip", timeout=90)
    try:
        body = json.dumps(data, ensure_ascii=False).encode() if isinstance(data, dict) else data
        conn.request("GET" if data is None else "POST", path, body,
                     {"Authorization": "Bearer " + key, "Content-Type": mime})
        response = conn.getresponse()
        require(response.status in (200, 201, 202), f"HTTP {response.status}")
        return json.loads(response.read())
    finally:
        conn.close()


def write_json(path, value):
    with path.open("x", encoding="utf8") as out:
        json.dump(value, out, ensure_ascii=False, indent=2)


def store_audio(response, path):
    require(response.status == 200, f"音频 HTTP {response.status}")
    length = response.getheader("Content-Length")
    head = response.read(32)
    require(len(head) == 32 and (head[:4] == b"RIFF" and head[8:12] == b"WAVE"), "音频容器不匹配")
    with path.open("xb") as out:
        try:
            out.write(head)
            while chunk := response.read(1024 * 512):
                out.write(chunk)
            require(out.tell() > 44 and (length is None or int(length) == out.tell()), "音频不完整")
            out.flush()
        except BaseException:
            out.close()
            path.unlink(missing_ok=True)
            raise
    return {"file": str(path.resolve()), "bytes": path.stat().st_size}


def save(url, path):
    require(path.suffix.lower() == EXT and not path.exists(), "请指定新的 " + EXT + " 文件")
    match = re.fullmatch(r"https://([a-zA-Z0-9.-]+)(?::443)?(/[^\s#]+)", url)
    require(match and "." in match[1] and not match[1].endswith(".local"), "无效的存储链接")
    conn = http.client.HTTPSConnection(match[1], timeout=120)
    try:
        conn.request("GET", match[2])
        return store_audio(conn.getresponse(), path)
    finally:
        conn.close()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def valid_id(value):
    return type(value) is int and value > 0


def validate(body):
    require(isinstance(body, dict), "请求需要 JSON 对象")
    require(uuid.UUID(str(body.get("request_id", ""))).version == 4, "请用 ticket 建立编号")
    weights = {"emo_" + name for name in "happy calm sad angry afraid disgusted surprised melancholic".split()}
    strings = {"model", "text", "reference_audio", "emotion_audio"}
    require(not set(body) - strings - weights - {"request_id", "api_integration_id", "emo_random",
                                                "emotion_control"}, "未知字段")
    for k in strings:
        if k != "emotion_audio" or k in body:
            require(isinstance(body.get(k), str) and body[k].strip(), "缺少 " + k)
    for k in ("reference_audio", "emotion_audio"):
        if k in body:
            require(re.fullmatch(r"https://[a-zA-Z0-9.-]+/[^\s]+", body[k]), "需要 HTTPS 音频地址")
    require(valid_id(body.get("api_integration_id")), "线路编号错误")
    require(type(body.get("emo_random", False)) is bool and
            body.get("emotion_control", "same_as_reference") == "same_as_reference", "控制方式错误")
    for k in weights & set(body):
        require(type(body[k]) in (int, float) and 0 <= body[k] <= 1, "情绪权重错误")


def perform(args, call):
    op = args.command
    if op == "models":
        return call(ROOT + "/models")
    if op == "receipt":
        return call(ROOT + "/requests/" + str(args.ticket))
    if op == "create":
        require(args.confirm_charge, "需确认费用")
        body = read(args.body)
        validate(body)
        require(args.voice_authorized, "请确认声音使用权")
        models = call(ROOT + "/models")
        require(any(m["model"] == body["model"] and m["api_integration_id"] == body["api_integration_id"]
                    and len(body["text"].strip()) <= m["max_input_chars"] for m in models),
                "请核对语音模型、线路和字数")
        return call(ROOT + "/tasks", body)
    if op == "material":
        require(args.voice_authorized and not args.dest.exists(), "需要授权和新路径")
        suffix = args.source.suffix.lower()
        mime = {".wav": "audio/wav", ".mp3": "audio/mpeg", ".m4a": "audio/mp4"}.get(suffix)
        require(mime and args.source.is_file() and 0 < args.source.stat().st_size <= 64 * 1024**2,
                "仅接受 64 MiB 内 WAV、MP3、M4A")
        tag = uuid.uuid4().hex
        head = (f'--{tag}\r\nContent-Disposition: form-data; name="file"; filename="voice{suffix}"\r\n'
                f'Content-Type: {mime}\r\n\r\n').encode()
        data = head + args.source.read_bytes() + f"\r\n--{tag}--\r\n".encode()
        info = call("/v1/toonflow/materials", data, "multipart/form-data; boundary=" + tag)
        require(info["media_type"] == "audio" and info["url"].startswith("https://"), "无有效音频")
        write_json(args.dest, info)
        return {"material": str(args.dest), "duration_seconds": info.get("duration_seconds")}
    require(valid_id(args.task), "任务编号错误")
    route = ROOT + "/tasks/" + str(args.task)
    task = call(route)
    if op == "status":
        return task
    if op == "resume":
        require(task["status"] in ("query_paused", "download_paused") and
                task.get("can_resume", True), "当前不可恢复")
        return call(route + "/resume", {})
    if op == "settle":
        require(args.confirm_charge and task["status"] == "awaiting_payment", "无已确认的待结算任务")
        return call(route + "/settle", {})
    require(task["status"] == "succeeded", "音频未就绪")
    return save(call(route + "/audio")["download_url"], args.dest)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--key-file", type=Path)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("models")
    sub.add_parser("ticket")
    sub.add_parser("receipt").add_argument("ticket", type=uuid.UUID)
    for name in ("check", "create"):
        cmd = sub.add_parser(name)
        cmd.add_argument("body", type=Path)
        if name == "create":
            cmd.add_argument("--confirm-charge", action="store_true", required=True)
            cmd.add_argument("--voice-authorized", action="store_true", required=True)
    for name in ("status", "resume", "save", "settle"):
        cmd = sub.add_parser(name)
        cmd.add_argument("task", type=int)
        if name == "save":
            cmd.add_argument("dest", type=Path)
        if name == "settle":
            cmd.add_argument("--confirm-charge", action="store_true", required=True)
    cmd = sub.add_parser("material")
    cmd.add_argument("source", type=Path)
    cmd.add_argument("dest", type=Path)
    cmd.add_argument("--voice-authorized", action="store_true", required=True)
    args = parser.parse_args()
    if args.command == "ticket":
        print(uuid.uuid4())
        return
    if args.command == "check":
        validate(read(args.body))
        print("本地格式检查通过，仍需核对在线参数")
        return
    if args.key_file:
        key = args.key_file.read_text(encoding="utf-8-sig").strip()
    else:
        require(sys.stdin.isatty(), "请指定私有凭据路径或使用交互终端")
        key = getpass.getpass("AI-TOKEN API Key: ").strip()
    result = perform(args, lambda *values: api(key, *values))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        sys.exit(str(exc) if type(exc) is ValueError else "数据格式不合法")
    except (OSError, TypeError, AttributeError, KeyError, http.client.HTTPException) as exc:
        sys.exit(type(exc).__name__ + "，请检查路径或网络，提交异常先查原回执")
