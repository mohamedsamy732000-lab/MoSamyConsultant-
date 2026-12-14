#!/usr/bin/env python3
"""
يربط الملفات المرفوعة في projects/<project-id>/ بالمشروع داخل index.html تلقائيًا.

  projects/lusin-residences/cover.jpg     ← الغلاف (لو مفيش cover تُستخدم أول صورة)
  projects/lusin-residences/1.jpg, 2.jpg  ← معرض الصور بالترتيب
  projects/lusin-residences/plan-studio.jpg  (اسم يبدأ بـ plan أو floor) ← مخططات الوحدات
  projects/lusin-residences/brochure.pdf  ← البروشور
  projects/lusin-residences/tour.mp4      ← فيديوهات

اسم المجلد = قيمة id للمشروع. الصور بتتصغّر لعرض 1600px وتتحوّل WebP لتخفيف الموقع.
"""
import json, os, re, sys

INDEX = os.environ.get("INDEX_FILE", "index.html")
ROOT = os.environ.get("PROJECTS_DIR", "projects")
MAXW = 1600
IMG = (".jpg", ".jpeg", ".png", ".webp")
VID = (".mp4", ".webm", ".mov")
PATTERN = re.compile(r"window\.PROJECTS=(\[.*?\n\]);", re.S)

try:
    from PIL import Image, ImageOps
except ImportError:
    Image = None

def natural(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]

def optimise(path):
    """يحوّل الصورة WebP بعرض أقصى 1600px ويحذف الأصل. يرجع المسار الجديد."""
    base, ext = os.path.splitext(path)
    if Image is None or ext.lower() == ".webp" and os.path.getsize(path) < 400_000:
        return path
    try:
        im = ImageOps.exif_transpose(Image.open(path))
        if im.width > MAXW:
            im = im.resize((MAXW, round(im.height * MAXW / im.width)))
        im = im.convert("RGB")
        out = base + ".webp"
        im.save(out, "WEBP", quality=80, method=6)
        if out != path:
            os.remove(path)
        return out
    except Exception as e:
        print(f"تعذر تحسين {path}: {e}")
        return path

def main():
    html = open(INDEX, encoding="utf-8").read()
    m = PATTERN.search(html)
    if not m:
        sys.exit("لم أجد window.PROJECTS")
    projects = json.loads(m.group(1))
    changed = []
    for p in projects:
        folder = os.path.join(ROOT, p["id"])
        if not os.path.isdir(folder):
            continue
        files = sorted(os.listdir(folder), key=natural)
        cover, images, plans, vids, brochure = "", [], [], [], ""
        for f in files:
            low = f.lower()
            full = os.path.join(folder, f)
            if low.endswith(IMG):
                full = optimise(full)
                rel = f"{ROOT}/{p['id']}/{os.path.basename(full)}"
                stem = os.path.splitext(os.path.basename(full))[0].lower()
                if stem.startswith(("plan", "floor")):
                    plans.append(rel)
                elif stem.startswith("cover"):
                    cover = rel
                else:
                    images.append(rel)
            elif low.endswith(VID):
                vids.append(f"{ROOT}/{p['id']}/{f}")
            elif low.endswith(".pdf"):
                if not brochure or "brochure" in low:
                    brochure = f"{ROOT}/{p['id']}/{f}"
        if cover and cover not in images:
            images.insert(0, cover)
        if not cover and images:
            cover = images[0]
        new = {}
        if images:
            new["images"], new["cover"] = images, cover
        if plans:
            new["floorplans"] = plans
        if vids:
            new["videos"] = vids
        if brochure:
            new["brochure"] = brochure
        if any(p.get(k) != v for k, v in new.items()):
            p.update(new)
            changed.append(f"{p['id']}: {len(images)} صور، {len(plans)} مخططات، {len(vids)} فيديو"
                           + ("، بروشور" if brochure else ""))
    if not changed:
        print("مفيش ملفات جديدة للربط.")
        return
    block = "window.PROJECTS=" + json.dumps(projects, ensure_ascii=False, indent=1) + ";"
    open(INDEX, "w", encoding="utf-8").write(html[:m.start()] + block + html[m.end():])
    print("تم الربط:\n  " + "\n  ".join(changed))

if __name__ == "__main__":
    main()
