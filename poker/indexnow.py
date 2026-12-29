"""IndexNow：中身の変わったページを検索エンジン（Bing など）に知らせる。

本番に反映したあとに実行する（本番でキーのファイルが見えることを確かめてから送る）。
  python indexnow.py                 # 今日（日本時間）以降に中身が変わったページ
  python indexnow.py --since 2026-12-23
  python indexnow.py --dry-run       # 送らずに一覧だけ出す
  python indexnow.py --sitemap sitemap-noindex.xml   # noindex にしたページ（一時サイトマップ）
送る対象は site/sitemap.xml の URL（noindex のページは含まれない）のうち、lastmod が --since 以降のもの。
"""
import argparse, datetime, json, re, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
HOST = "pokertabi.com"
ENDPOINT = "https://api.indexnow.org/indexnow"


def key():
    keys = [p.stem for p in (ROOT / "static").glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem)]
    if len(keys) != 1: sys.exit("static/ にキーのファイル（32 桁の16進数.txt）が 1 つだけ必要です")
    return keys[0]


def main():
    ap = argparse.ArgumentParser()
    jst = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date().isoformat()
    ap.add_argument("--since", default=jst)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--sitemap", default="sitemap.xml", help="noindex にしたページを知らせるときは sitemap-noindex.xml")
    a = ap.parse_args()
    xml = (ROOT / "site" / a.sitemap).read_text()
    urls = [u for u, lm in re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", xml) if lm >= a.since]
    print(f"{len(urls)} URL（lastmod >= {a.since}）")
    for u in urls: print(" ", u)
    if not urls or a.dry_run: return
    k = key(); loc = f"https://{HOST}/{k}.txt"
    live = urllib.request.urlopen(urllib.request.Request(loc, headers={"User-Agent": "pokertabi-indexnow"}), timeout=20).read().decode().strip()
    if live != k: sys.exit(f"本番のキーのファイルが一致しません：{loc}（先に本番に反映してください）")
    body = json.dumps({"host": HOST, "key": k, "keyLocation": loc, "urlList": urls[:10000]}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": "pokertabi-indexnow"})
    with urllib.request.urlopen(req, timeout=30) as r:
        print("IndexNow:", r.status)  # 200 または 202 なら受け付け済み


if __name__ == "__main__":
    main()
