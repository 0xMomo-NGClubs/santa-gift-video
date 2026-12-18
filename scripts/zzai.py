"""ZZAI image, video and insert-shot jobs. Python 3.9+, standard library only."""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import time
import uuid
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib import error, parse, request

import account
from account import UserError

BASE = "https://api.seedance.nz/v1/"
MODELS = {"image": "zhenzhen-image-g-v2.6-lowprice",
          "video": "pixverse-v7", "ending": "minimax-h3-comfyui-max"}


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def api(route, key, body=None, cap=None, mime="application/json"):
    if not key or not key.isascii() or not key.isprintable() or any(c.isspace() for c in key):
        raise UserError("请检查 Key 格式。")
    headers = {"Authorization": "Bearer " + key, "Content-Type": mime,
               "User-Agent": "Santa-Gift-Video/1.0"}
    if cap is not None:
        headers["X-Max-Cost"] = format(cap, "f")
    if isinstance(body, dict):
        body = json.dumps(body, ensure_ascii=False).encode()
    req = request.Request(BASE + route, data=body, headers=headers)
    with request.build_opener(NoRedirect()).open(req, timeout=100) as f:
        return json.load(f)


def upload(path, key):
    data = path.read_bytes()
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        ext, mime = "png", "image/png"
    elif data.startswith(b"\xff\xd8\xff"):
        ext, mime = "jpg", "image/jpeg"
    else:
        raise UserError("请提供 PNG 或 JPEG 图片。")
    if len(data) > 10 * 1024 * 1024:
        raise UserError("请将单张参考图压到 10 MiB 以内。")
    sep = uuid.uuid4().hex
    body = (f'--{sep}\r\nContent-Disposition: form-data; name="file"; filename="ref.{ext}"'
            f'\r\nContent-Type: {mime}\r\n\r\n').encode() + data + f'\r\n--{sep}--\r\n'.encode()
    r = api("files/upload", key, body, mime="multipart/form-data; boundary=" + sep)
    url = r.get("url") or (r.get("data") or {}).get("url")
    if not url or not url.startswith("https://"):
        raise UserError("上传失败，未收到 HTTPS 素材地址。")
    return url


def payload(kind, text, urls, seconds, ratio):
    p = {"model": MODELS[kind], "prompt": text}
    if urls:
        p["images"] = urls
    if kind == "image":
        p.update(size=ratio, resolution="1k", quality="high", output_format="png", n=1)
    else:
        p["seconds"] = str(seconds)
        meta = {"ratio": ratio}
        if kind == "video":
            meta.update(generation_type="reference" if urls else "text",
                        resolution="720p", generate_audio=True)
        else:
            meta["resolution"] = "768p"
        p["metadata"] = meta
    return p


def endpoint(kind):
    return ("image" if kind == "image" else "video") + "/generations"


def estimate(kind, key, p):
    r = api(endpoint(kind) + "/estimate", key, p)
    if not r.get("estimate_available") or r.get("currency") not in ("¥", "￥", "CNY"):
        raise UserError("暂无人民币报价，未提交。请在控制台核对。")
    amount = Decimal(str(r.get("amount")))
    if not amount.is_finite() or amount < 0:
        raise UserError("报价异常，未提交。")
    label = "预估" if r.get("approximate", True) else "报价"
    print(f"{MODELS[kind]} {label} ¥{amount}", flush=True)
    return amount


def verify(key):
    estimate("image", key, payload("image", "A snow-covered pine tree.", [], 0, "9:16"))
    print("ZZAI 图像报价验证通过，未生成或扣费。")


def download(url, dest):
    # Media requests never carry API authorization.
    if not url or parse.urlsplit(url).scheme != "https":
        raise UserError("缺少可下载的 HTTPS 结果，请查询原任务。")
    fd, tmp = tempfile.mkstemp(dir=dest.parent, suffix=".part")
    try:
        with os.fdopen(fd, "wb") as out, request.urlopen(
                request.Request(url, headers={"User-Agent": "Santa-Gift-Video/1.0"}),
                timeout=180) as f:
            head = f.read(32)
            if dest.suffix.lower() == ".png":
                valid = head.startswith(b"\x89PNG\r\n\x1a\n")
            else:
                valid = head[4:8] == b"ftyp"
            if not valid:
                raise UserError("媒体格式异常，保留任务记录。")
            out.write(head)
            shutil.copyfileobj(f, out)
            if f.headers.get("Content-Length") and out.tell() != int(f.headers["Content-Length"]):
                raise UserError("下载不完整，请恢复原任务。")
        if dest.exists():
            raise UserError("目标已存在，未覆盖。")
        os.replace(tmp, dest)
    finally:
        Path(tmp).unlink(missing_ok=True)


def write_job(path, job):
    tmp = path.with_suffix(".part")
    with tmp.open("x", encoding="utf-8") as f:
        json.dump(job, f)
    os.replace(tmp, path)


def run(a):
    dest = a.out
    if dest.exists():
        raise UserError("目标文件已存在，请先检查成品。")
    receipt = dest.with_name(dest.name + ".job.json")
    if a.action == "resume":
        job = json.loads(receipt.read_text(encoding="utf-8"))
        kind = job["kind"]
        if kind not in MODELS or not job.get("id"):
            raise UserError("提交状态未明，请查平台任务记录，勿重复提交。")
        key = account.load()
    else:
        kind = a.action
        if dest.suffix.lower() != (".png" if kind == "image" else ".mp4"):
            raise UserError("生图用 .png，视频用 .mp4。")
        if receipt.exists():
            raise UserError("已有提交记录，请用 resume 查询。")
        if a.submit and (a.max_cny is None or not a.max_cny.is_finite() or a.max_cny <= 0):
            raise UserError("提交需指定已授权的单次预估限额 --max-cny。")
        if a.ref and not a.allow_upload:
            raise UserError("带图报价也会上传图片。获得素材授权后添加 --allow-upload。")
        if kind == "ending" and len(a.ref) != 1:
            raise UserError("补镜请提供一张衔接帧。")
        seconds = a.seconds if getattr(a, "seconds", None) is not None else (3 if kind == "ending" else 12)
        if kind != "image" and not 3 <= seconds <= (15 if kind == "ending" else 60):
            raise UserError("时长超出模型范围。")
        if len(a.ref) > (16 if kind == "image" else 30):
            raise UserError("参考图数量超限。")
        text = a.prompt.read_text(encoding="utf-8-sig").strip()
        if not text or (kind == "video" and len(text) > 5000):
            raise UserError("请检查提示词长度。")
        if kind == "video":
            ids = re.findall(r"@image(\d+)(?=\s)", text)
            if set(ids) != {str(i + 1) for i in range(len(a.ref))} or text.count("@image") != len(ids):
                raise UserError("逐一引用参考图，例如 @image1 后加空格。")
        if kind == "ending" and "<Picture 1>" not in text:
            text = "以 <Picture 1> 作为首帧延续。" + text
        key = account.load()
        urls = [upload(path, key) for path in a.ref]
        p = payload(kind, text, urls, seconds, a.ratio)
        cost = estimate(kind, key, p)
        if not a.submit:
            print("仅报价，未提交。")
            return
        if cost > a.max_cny:
            raise UserError("报价超过限额，未提交。")
        dest.parent.mkdir(parents=True, exist_ok=True)
        job = {"kind": kind, "status": "submitting"}
        with receipt.open("x", encoding="utf-8") as f:
            json.dump(job, f)
        r = api(endpoint(kind), key, p, cap=a.max_cny)
        d = r.get("data") or r
        tid = r.get("task_id") or r.get("id") or d.get("task_id") or d.get("id")
        if not tid:
            raise UserError("未返回任务号，请查控制台，勿重提。")
        job.update(id=tid, status="accepted")
        write_job(receipt, job)
        print("已提交，恢复时使用 resume --out 和原文件名。", flush=True)
    tid = str(job["id"])
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,180}", tid):
        raise UserError("任务号格式异常。")
    last = None
    for _ in range(120):
        r = api(endpoint(kind) + "/" + tid, key)
        d = r.get("data") or r
        status = str(d.get("status", "")).lower()
        if status in ("success", "completed", "succeeded"):
            usage = d.get("usage") or r.get("usage") or {}
            job["status"] = "success"
            if isinstance(usage.get("amount"), (int, float)) and usage.get("currency") in ("¥","￥","CNY"):
                job["cny"] = usage["amount"]
                print("实扣 ¥" + str(job["cny"]))
            else:
                print("实扣金额请查控制台。")
            write_job(receipt, job)
            download(d.get("result_url") or (d.get("metadata") or {}).get("url") or d.get("url"), dest)
            print("已保存", dest.name)
            return
        if status in ("failure", "failed", "cancelled", "canceled", "error"):
            job["status"] = "failed"
            write_job(receipt, job)
            raise UserError("任务失败，请在控制台查看原因。未自动重试。")
        if status != last:
            print("排队或生成中…", flush=True)
            last = status
        time.sleep(10)
    raise UserError("仍在处理中，请用 resume 查询原任务。")


def main():
    parser = argparse.ArgumentParser(description="Santa Gift Video · ZZAI")
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("doctor", "check", "setup", "quote"):
        p = sub.add_parser(name)
        if name == "quote":
            p.add_argument("--seconds", type=int, default=12, choices=range(3, 61))
    for kind in (*MODELS, "resume"):
        p = sub.add_parser(kind)
        p.add_argument("--out", type=Path, required=True)
        if kind != "resume":
            p.add_argument("--prompt", type=Path, required=True)
            p.add_argument("--ref", type=Path, action="append", default=[])
            p.add_argument("--allow-upload", action="store_true", help="允许上传指定的参考图片")
            p.add_argument("--ratio", choices=("9:16", "16:9"), default="9:16")
            if kind != "image":
                p.add_argument("--seconds", type=int)
            p.add_argument("--max-cny", type=Decimal)
            p.add_argument("--submit", action="store_true")
    a = parser.parse_args()
    if a.action == "doctor":
        print("ZZAI", account.source() or "未配置")
        for tool in ("ffmpeg", "ffprobe"):
            print(tool, "可用" if shutil.which(tool) else "未找到")
    elif a.action == "check":
        verify(account.load())
    elif a.action == "setup":
        account.setup(verify)
    elif a.action == "quote":
        key = account.load()
        def unit(kind):
            return estimate(kind, key, payload(kind, "A Christmas surprise.", [], a.seconds, "9:16"))
        print("按四张文生图和一条无参考视频粗估，具体按实际参数重新报价。")
        print("合计约 ¥" + str(4 * unit("image") + unit("video")))
    else:
        run(a)


if __name__ == "__main__":
    try:
        main()
    except error.HTTPError as exc:
        sys.exit(f"ZZAI 或素材服务返回 HTTP {exc.code}。若有任务记录请先核对，勿直接重提。")
    except (OSError, EOFError, Warning, InvalidOperation, KeyboardInterrupt):
        sys.exit("网络、输入或本地读写中断。若有任务记录请先恢复，勿直接重提。")
    except UserError as exc:
        sys.exit(str(exc))
    except Exception:
        sys.exit("接口或本地环境异常。请检查任务记录，勿直接重提。")
