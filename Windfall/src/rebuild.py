"""Rebuild from src/card.json and the original archive's image bytes. Python 3.9+."""
import json
import zipfile
from pathlib import Path

base = Path(__file__).resolve().parent
source = json.loads((base / "card.json").read_text(encoding="utf-8"))
archive = base.parent / "幻想乡浮生·风物篇.charx"
target = base.parent / "风物篇-重建.charx"
if target.exists():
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
