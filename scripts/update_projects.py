#!/usr/bin/env python3
"""
تحديث يومي لمشاريع "قيد الإنشاء" في index.html.
يستخدم Claude API مع البحث على الويب (مواقع المطورين، الأخبار، جوجل...) ثم يدمج النتائج
في window.PROJECTS دون المساس بالصور أو المخططات أو رقم التصريح.
"""
import json, os, re, sys, datetime, urllib.request

INDEX = os.environ.get("INDEX_FILE", "index.html")
REPORT = os.environ.get("REPORT_FILE", "update-report.md")
MODEL = os.environ.get("MODEL", "claude-sonnet-5-5")
KEY = os.environ.get("ANTHROPIC_API_KEY", "")
MOCK = os.environ.get("MOCK_RESPONSE_FILE", "")
MAX_NEW, MAX_UPD = 5, 15

# حقول مسموح للنموذج بتعديلها. الصور والمخططات والبروشور ورقم التصريح محمية.
FIELDS = ["type", "status", "progress", "location", "units", "area", "price", "handover",
          "payment", "plan", "tagline", "ownership", "serviceCharge", "roi", "goldenVisa",
          "amenities", "nearby", "unitTypes", "brochure", "postHandover", "map", "mapUrl"]
PATTERN = re.compile(r"window\.PROJECTS=(\[.*?\n\]);", re.S)

def clean(v):
    if isinstance(v, str):
        return re.sub(r"\s+", " ", re.sub(r"<[^>]*>|[<>`]", "", v)).strip()[:400]
    if isinstance(v, (bool, int, float)) or v is None:
        return v
    if isinstance(v, list):
        return [clean(x) for x in v[:30]]
    if isinstance(v, dict):
        return {str(k)[:40]: clean(x) for k, x in list(v.items())[:12]}
    return ""

def num(x):
    m = re.search(r"[\d,]+(?:\.\d+)?", str(x or ""))
    return float(m.group(0).replace(",", "")) if m else 0.0

def norm_units(units):
    """يبقي name/area/price/psf/prem فقط، ويحسب سعر القدم لو ناقص (السعر ÷ أصغر مساحة)."""
    out = []
    for u in (units if isinstance(units, list) else [])[:8]:
        if not isinstance(u, dict) or not u.get("name"):
            continue
        r = {k: u.get(k, "") for k in ("name", "area", "price", "psf")}
        if not r["psf"] and num(r["price"]) and num(r["area"]):
            r["psf"] = f"{round(num(r['price']) / num(r['area'])):,}"
        if u.get("prem"):
            r["prem"] = True
        out.append(r)
    return out

def ask_claude(projects):
    slim = [{k: p.get(k) for k in ("id", "name", "developer", "location", "status", "progress",
                                   "price", "handover", "payment")} for p in projects]
    today = datetime.date.today().isoformat()
    prompt = f"""تاريخ اليوم {today}. أنت باحث عقاري لموقع مستشار عقاري في دبي.
المهمة: ابحث على الويب (مواقع المطورين الرسمية، دائرة الأراضي والأملاك، صفحات المطورين على إنستجرام ولينكدإن،
مواقع الوساطة المعروفة، الأخبار) عن مشاريع دبي قيد الإنشاء (Off-Plan) التي أُطلقت أو تغيّرت بياناتها خلال آخر 7 أيام.

المشاريع الموجودة حاليًا في الموقع:
{json.dumps(slim, ensure_ascii=False)}

أعد JSON فقط بدون أي نص آخر وبدون Markdown، بهذا الشكل:
{{"new":[{{"id":"slug-english","name":"","developer":"","type":"سكني","status":"قيد الإنشاء","progress":null,"location":"","units":"استوديو، غرفة وصالة، غرفتين وصالة","area":"340 – 2,630 قدم²","price":"يبدأ من X ألف درهم","handover":"الربع الرابع 2027","payment":"","plan":[["30%","خلال الإنشاء"],["70%","عند التسليم"]],"tagline":"","ownership":"تملك حر (Freehold)","serviceCharge":"16 درهم/قدم²","roi":"","goldenVisa":false,"amenities":["حمام سباحة","جيم"],"nearby":[["مطار دبي","10 دقائق"]],"unitTypes":[{{"name":"استوديو","area":"340 – 470","price":"460,000","psf":"1,353"}},{{"name":"غرفة وصالة","area":"758 – 1,075","price":"1,014,600","psf":"1,339"}},{{"name":"غرفتين وصالة","area":"1,075","price":"1,390,000","psf":"1,293"}}],"brochure":"https://...pdf","postHandover":false,"map":"Project Name, Community, Dubai","mapUrl":"","source":"https://موقع-المطور-الرسمي","notes":"أي تعارض بين المصادر"}}],
"updates":[{{"id":"existing-id","fields":{{"price":"...","handover":"..."}},"source":"https://..."}}]}}

المطلوب لكل مشروع جديد (ابحث عنه في أكثر من مصدر ولا تكتفِ بصفحة واحدة):
- أنواع الوحدات بالعربية: استوديو، غرفة وصالة، غرفتين وصالة، 3 غرف، بنتهاوس... لكل نوع المساحة بالقدم² وأقل سعر وسعر القدم (psf).
- المرافق والخدمات، والمعالم القريبة مع الزمن، ورسوم الخدمة، وخطة الدفع بالتفصيل، والبروشور الرسمي.
- map: عبارة بحث بالإنجليزية لخرائط جوجل بصيغة "اسم المشروع، المنطقة، Dubai". mapUrl رابط Embed دقيق (يبدأ بـ https://www.google.com/maps/embed) فقط لو متاح، وإلا اتركه فارغًا.
- postHandover: true فقط لو جزء من الأقساط يُدفع بعد تاريخ التسليم (Post Handover)، وfalse لو الدفع ينتهي عند التسليم. لو غير مذكور في المصدر اتركه null.
- فضّل موقع المطور الرسمي كمصدر أول، ثم دائرة الأراضي، ثم مواقع الوساطة. ضع رابط المصدر الرسمي في source.
- لو تعارضت المصادر (سعر، موعد تسليم...) اختر ما ينشره المطور وسجّل التعارض في notes.

قواعد صارمة:
- لا تكتب أي معلومة غير موجودة صراحة في مصدر موثوق. اترك الحقل فارغًا ("" أو [] أو null) بدل التخمين.
- لا تذكر رقم تصريح ولا عائد استثماري ولا Golden Visa إلا لو ذُكرت في مصدر رسمي.
- كل عنصر لازم يحتوي source برابط مباشر للمصدر.
- التعديل (updates) فقط لو تغيّر السعر أو موعد التسليم أو خطة الدفع أو نسبة الإنجاز أو الحالة فعلًا.
- النصوص بالعربية بنفس أسلوب المشاريع الموجودة. اسم المشروع والمطور بالإنجليزية.
- الحد الأقصى {MAX_NEW} مشاريع جديدة و{MAX_UPD} تحديثًا. لو مفيش جديد أعد {{"new":[],"updates":[]}}."""
    body = {"model": MODEL, "max_tokens": 8000,
            "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 15}],
            "messages": [{"role": "user", "content": prompt}]}
    msgs = body["messages"]
    for _ in range(6):
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages", data=json.dumps(body).encode(),
            headers={"content-type": "application/json", "x-api-key": KEY,
                     "anthropic-version": "2023-06-01"})
        data = json.load(urllib.request.urlopen(req, timeout=300))
        if data.get("stop_reason") != "pause_turn":
            break
        msgs.append({"role": "assistant", "content": data["content"]})
    text = "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
    return text

def parse(text):
    a, b = text.find("{"), text.rfind("}")
    return json.loads(text[a:b + 1])

def main():
    html = open(INDEX, encoding="utf-8").read()
    m = PATTERN.search(html)
    if not m:
        sys.exit("لم أجد window.PROJECTS في index.html")
    projects = json.loads(m.group(1))
    by_id = {p["id"]: p for p in projects}
    names = {p["name"].strip().lower() for p in projects}

    if MOCK:
        text = open(MOCK, encoding="utf-8").read()
    else:
        if not KEY:
            print("ANTHROPIC_API_KEY غير موجود، مفيش تحديث."); return
        text = ask_claude(projects)
    try:
        res = parse(text)
    except Exception as e:
        sys.exit(f"تعذر قراءة رد النموذج: {e}\n{text[:500]}")

    report, changed = [], False
    for n in (res.get("new") or [])[:MAX_NEW]:
        n = clean(n)
        pid = str(n.get("id", ""))
        if not re.fullmatch(r"[a-z0-9-]{3,60}", pid) or pid in by_id:
            continue
        if not (n.get("name") and n.get("developer") and n.get("location") and n.get("source")):
            continue
        if n["name"].strip().lower() in names:
            continue
        proj = {k: n.get(k, "") for k in ["id", "name", "developer"] + FIELDS}
        proj["unitTypes"] = norm_units(n.get("unitTypes"))
        if not re.match(r"^https://", str(proj.get("brochure", ""))):
            proj["brochure"] = ""
        if not str(proj.get("mapUrl", "")).startswith("https://www.google.com/maps/embed"):
            proj["mapUrl"] = ""
        if not proj.get("map"):
            proj["map"] = f"{proj['name']}, Dubai"
        proj["status"] = "قيد الإنشاء"
        proj.update(images=[], cover="", floorplans=[], videos=[], brochure="", permit="")
        projects.append(proj); by_id[pid] = proj; changed = True
        report.append(f"### 🆕 مشروع جديد: {proj['name']} ({proj['developer']})\n"
                      f"- السعر: {proj['price'] or '—'} | التسليم: {proj['handover'] or '—'}\n"
                      f"- المصدر: {n['source']}\n- أنواع الوحدات: {len(proj['unitTypes'])} | المرافق: {len(proj.get('amenities') or [])}\n"
                      + (f"- ⚠️ تعارض في المصادر: {n['notes']}\n" if n.get("notes") else "")
                      + f"- 📁 للصور: ارفعها في `projects/{pid}/` وتتربط تلقائيًا (cover.jpg للغلاف، plan-*.jpg للمخططات).\n"
                      + "- ⚠️ رقم التصريح فارغ، أضفه يدويًا.\n")

    for u in (res.get("updates") or [])[:MAX_UPD]:
        u = clean(u)
        p = by_id.get(u.get("id"))
        if not p or not u.get("source"):
            continue
        diffs = []
        for k, v in (u.get("fields") or {}).items():
            if k == "unitTypes":
                v = norm_units(v)
            if k == "brochure" and not str(v).startswith("https://"):
                continue
            if k == "mapUrl" and not str(v).startswith("https://www.google.com/maps/embed"):
                continue
            if k in FIELDS and v not in ("", None, []) and p.get(k) != v:
                diffs.append(f"  - {k}: `{p.get(k)}` ← `{v}`"); p[k] = v
        if diffs:
            changed = True
            report.append(f"### ✏️ تحديث: {p['name']}\n" + "\n".join(diffs) +
                          f"\n- المصدر: {u['source']}\n")

    if not changed:
        print("مفيش تحديثات اليوم."); return
    block = "window.PROJECTS=" + json.dumps(projects, ensure_ascii=False, indent=1) + ";"
    open(INDEX, "w", encoding="utf-8").write(html[:m.start()] + block + html[m.end():])
    open(REPORT, "w", encoding="utf-8").write(
        f"## تحديث المشاريع {datetime.date.today()}\n\n" + "\n".join(report) +
        "\n---\n⚠️ البيانات مجمّعة آليًا من الويب. راجع كل مصدر قبل الدمج.\n")
    print(f"تم. {len(report)} تغيير.")

if __name__ == "__main__":
    main()
