"""ポーカー旅（poker/data）の東京・大阪の店から、アプリに同梱する店の一覧（assets/venues.json）を作る。
載せるのは 店の名前・都市・区・住所 だけ。営業を確認できない店（Google で閉業など）は除く。
  python3 poker_log/tool/make_venues.py
"""
import hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
out = []
for city, f in [("東京", "poker/data/tokyo_venues.json"), ("大阪", "poker/data/osaka_venues.json")]:
    d = json.loads((ROOT / f).read_text())
    for v in d["venues"]:
        if v.get("google_status") in ("CLOSED_PERMANENTLY", "CLOSED_TEMPORARILY"):
            continue
        key = f'{city}|{v.get("ward","")}|{v["name"]}'
        out.append({"id": "pt-" + hashlib.sha1(key.encode()).hexdigest()[:10], "name": v["name"], "city": city,
                    "ward": v.get("ward", ""), "address": v.get("address", "")})
out.sort(key=lambda x: (x["city"] != "東京", x["ward"], x["name"]))
meta = {"source": "ポーカー旅（pokertabi.com）の店の一覧", "checked_on": max(json.loads((ROOT / f).read_text()).get("checked_on", "") for f in ["poker/data/tokyo_venues.json", "poker/data/osaka_venues.json"])}
(ROOT / "poker_log/assets/venues.json").write_text(json.dumps({**meta, "venues": out}, ensure_ascii=False, indent=0))
print(len(out), "venues", meta)
