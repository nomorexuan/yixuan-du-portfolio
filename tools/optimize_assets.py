#!/usr/bin/env python3
"""素材瘦身：RGBA/超大 PNG -> JPEG（白底压平），超大 JPEG 重编码。
只处理 >1.5MB 且压缩后省 40% 以上的文件；原图备份到 /workspace/work/backup/assets/。
用法: python3 tools/optimize_assets.py [--apply]
"""
import os, sys, json, shutil, pathlib
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
BACKUP = ROOT.parent / "assets-original-backup"   # 原图备份目录（可在仓库外，避免被提交）
MIN_BYTES = 700_000
RATIO = 0.60
SKIP_DIRS = {"og", "fonts"}


def target_path(p: pathlib.Path) -> pathlib.Path:
    # 已经是 jpg -> 原地覆盖（同名同格式，无需改引用）
    if p.suffix.lower() in (".jpg", ".jpeg"):
        return p
    cand = p.with_suffix(".jpg")
    if cand.exists():
        cand = p.with_name(p.stem + "-w.jpg")
    return cand


def process(p: pathlib.Path):
    size = p.stat().st_size
    if size < MIN_BYTES:
        return None
    try:
        im = Image.open(p)
        im.load()
    except Exception as e:
        print("  skip", p, e)
        return None
    # 带 EXIF 方向标记的图不能碰：浏览器按 orientation 旋转显示，
    # 重编码丢掉 EXIF 会让图在页面里的显示高度完全变样（实测 the-apple 页高 +1153px）
    try:
        exif = im.getexif()
        orient = exif.get(274) if exif else None
    except Exception:
        orient = None
    if orient and orient != 1:
        print(f"  skip  {p.relative_to(ROOT)}  (EXIF orientation={orient})")
        return None
    q = 92 if p.suffix.lower() == ".png" else 90
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert("RGB")
    out = target_path(p)
    tmp = out.with_suffix(".tmp.jpg")
    try:
        exif_bytes = im.getexif().tobytes() if im.getexif() else None
    except Exception:
        exif_bytes = None
    im.save(tmp, "JPEG", quality=q, optimize=True, progressive=True, exif=exif_bytes)
    nsize = tmp.stat().st_size
    if nsize > size * RATIO:
        tmp.unlink()
        print(f"  keep  {p.relative_to(ROOT)}  {size//1024}KB (best {nsize//1024}KB)")
        return None
    return (p, out, tmp, size, nsize)


def main():
    apply = "--apply" in sys.argv
    plan = []
    for dirpath, dirnames, filenames in os.walk(ASSETS):
        rel = pathlib.Path(dirpath).relative_to(ASSETS)
        if rel.parts and rel.parts[0] in SKIP_DIRS:
            continue
        for fn in filenames:
            p = pathlib.Path(dirpath) / fn
            if p.suffix.lower() not in (".png", ".jpg", ".jpeg"):
                continue
            r = process(p)
            if r:
                plan.append(r)
    mapping = {}
    for old, new, tmp, size, nsize in plan:
        rel_old = old.relative_to(ROOT).as_posix()
        rel_new = new.relative_to(ROOT).as_posix()
        mapping[rel_old] = rel_new
        print(f"  {rel_old}  {size//1024}KB -> {nsize//1024}KB")
        if apply:
            BACKUP.mkdir(parents=True, exist_ok=True)
            b = BACKUP / rel_old
            b.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(old, b)
            tmp.replace(new)
            old.unlink()
    if apply and mapping:
        (ROOT / "tools" / "asset_map.json").write_text(json.dumps(mapping, indent=2, ensure_ascii=False), encoding="utf-8")
        # 替换引用
        for f in list(ROOT.glob("*.html")) + list(ROOT.glob("*.css")) + list(ROOT.glob("*.js")) + list((ROOT / "tools").glob("*.py")):
            s = f.read_text(encoding="utf-8")
            orig = s
            for old, new in mapping.items():
                s = s.replace(old, new)
            if s != orig:
                f.write_text(s, encoding="utf-8")
                print("  refs updated:", f.name)
    print("total:", len(plan), "files", ("APPLIED" if apply else "DRY-RUN"))


if __name__ == "__main__":
    main()
