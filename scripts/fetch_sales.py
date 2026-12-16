#!/usr/bin/env python3
"""يسحب صفقات البيع من البيانات المفتوحة لدائرة الأراضي بدبي ويكتب sales.json"""
import json, time, urllib.request
from datetime import datetime, timedelta, timezone

URL = "https://gateway.dubailand.gov.ae/open-data/transactions"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/141.0 Safari/537.36",
           "Content-Type": "application/json", "Accept": "application/json",
           "Origin": "https://dubailand.gov.ae", "Referer": "https://dubailand.gov.ae/"}
DUBAI = timezone(timedelta(hours=4))

def page(day, skip):
    d = day.strftime("%m/%d/%Y")
    body = {"P_FROM_DATE": d, "P_TO_DATE": d, "P_GROUP_ID": "1", "P_IS_OFFPLAN": "", "P_IS_FREE_HOLD": "",
            "P_AREA_ID": "", "P_USAGE_ID": "", "P_PROP_TYPE_ID": "", "P_SORT": "TRANSACTION_NUMBER_ASC",
            "P_TAKE": "2000", "P_SKIP": str(skip)}
    req = urllib.request.Request(URL, json.dumps(body).encode(), HEADERS)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)["response"]["result"] or []
        except Exception:
            if attempt == 2:
                raise
            time.sleep(10)

def fetch(day):
    rows = []
    while True:
        p = page(day, len(rows))
        rows += p
        if not p or len(rows) >= p[0]["TOTAL"]:
            return rows

def build(day, rows):
    deals, areas, v2, q = [], {}, 0, 0
    for r in rows:
        value, sqm = float(r.get("TRANS_VALUE") or 0), float(r.get("ACTUAL_AREA") or 0)
        area = r.get("AREA_EN") or "Dubai"
        a = areas.setdefault(area, [r.get("AREA_AR") or area, 0, 0])
        a[1] += 1
        a[2] += round(value)
        if value and sqm:
            v2, q = v2 + value, q + sqm
        deals.append({"type": r.get("PROP_SB_TYPE_EN") or r.get("PROP_TYPE_EN") or "Property",
                      "type_ar": r.get("PROP_SB_TYPE_AR") or r.get("PROP_TYPE_AR"),
                      "area": area, "area_ar": r.get("AREA_AR"), "project": r.get("PROJECT_EN"),
                      "rooms": r.get("ROOMS_EN"), "sqm": round(sqm), "value": round(value),
                      "offplan": r.get("IS_OFFPLAN_EN"), "time": r.get("INSTANCE_DATE")})
    deals.sort(key=lambda x: str(x["time"]), reverse=True)
    return {"day": day.isoformat(), "updated": datetime.now(DUBAI).isoformat(timespec="seconds"),
            "total": sum(x["value"] for x in deals), "count": len(deals), "psm": round(v2 / q) if q else 0,
            "areas": sorted(areas.values(), key=lambda a: -a[1])[:10], "deals": deals}

def main():
    today = datetime.now(DUBAI).date()
    for back in range(7):  # لو النهارده لسه فاضي (ويك إند أو الصبح بدري) خد آخر يوم فيه صفقات
        day = today - timedelta(days=back)
        rows = fetch(day)
        if rows:
            with open("sales.json", "w", encoding="utf-8") as f:
                json.dump(build(day, rows), f, ensure_ascii=False, separators=(",", ":"))
            print(day, len(rows), "deals")
            return
    print("no deals found; keeping the old file")

if __name__ == "__main__":
    main()
