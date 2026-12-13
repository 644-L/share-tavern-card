"""Rebuild from src/card.json and the original archive's image bytes. Python 3.9+."""
import argparse
import base64
import json
import re
import struct
import zipfile
import zlib
from pathlib import Path

base = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--png", action="store_true", help="同时生成含全部面板素材的 CCv3 图片卡")
args = parser.parse_args()
source = json.loads((base / "card.json").read_text(encoding="utf-8"))
archive = base.parent / "幻想乡浮生·风物篇.charx"
target = base.parent / "风物篇-重建.charx"
png_target = target.with_suffix(".png")
if target.exists() or (args.png and png_target.exists()):
    raise FileExistsError("请先另存或移走已有的重建包。")

def write_entry(z, key, body):
    info = zipfile.ZipInfo(key, date_time=(2026, 1, 1, 0, 0, 0))
    info.create_system = 0
    method = zipfile.ZIP_DEFLATED if key == "card.json" else zipfile.ZIP_STORED
    z.writestr(info, body, compress_type=method)

with zipfile.ZipFile(archive) as old:
    refs = {item["uri"] for item in source["data"]["assets"]}
    images = [key for key in old.namelist() if key.startswith("assets/")]
    if len(images) != len(refs) or refs != {"embeded://" + key for key in images}:
        raise ValueError("图像清单与原包不一致，请核对资源路径。")
    body = json.dumps(source, ensure_ascii=False, separators=(",", ":")).encode()
    with zipfile.ZipFile(target, "x") as new:
        write_entry(new, "card.json", body)
        for key in images:
            write_entry(new, key, old.read(key))
with zipfile.ZipFile(target) as check:
    if check.testzip() or json.loads(check.read("card.json")) != source:
        raise ValueError("重建校验失败。")
print(target.name, len(images), "images")

if args.png:
    with zipfile.ZipFile(target) as z:
        card = json.loads(z.read("card.json"))
        data = card["data"]
        icon, *art = data["assets"]
        if icon["uri"] != "embeded://assets/icon/main.png":
            raise ValueError("本转换仅适用于风物篇的 PNG 封面。")
        cover = z.read("assets/icon/main.png")
        hud, = [r for r in data["extensions"]["regex_scripts"] if r["scriptName"] == "MVU 状态视图"]
        pattern = r"embeded://assets/hud-\w+\.webp"
        if sorted(re.findall(pattern, hud["replaceString"])) != sorted(a["uri"] for a in art):
            raise ValueError("面板图像引用与清单不一致。")

        def inline(match):
            image = z.read(match[0].removeprefix("embeded://"))
            return "data:image/webp;base64," + base64.b64encode(image).decode("ascii")

        hud["replaceString"] = re.sub(pattern, inline, hud["replaceString"])
        data["assets"] = [dict(icon, uri="ccdefault:")]
    payload = json.dumps(card, ensure_ascii=False, separators=(",", ":")).encode()
    if b"embeded://" in payload or cover[-12:] != bytes.fromhex("0000000049454e44ae426082"):
        raise ValueError("含未解析的资源，或 PNG 封面结束块异常。")
    chunk = b"tEXtccv3\0" + base64.b64encode(payload)
    with png_target.open("xb") as f:
        f.write(cover[:-12])
        f.write(struct.pack(">I", len(chunk) - 4))
        f.write(chunk)
        f.write(struct.pack(">I", zlib.crc32(chunk)))
        f.write(cover[-12:])
    print(png_target.name, len(art), "inline images")
