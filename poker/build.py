"""ガイドの Markdown と大会の JSON から、静的なサイトを poker/site/ に生成する。"""
import datetime, hashlib, html, json, re, shutil
from pathlib import Path
import markdown

ROOT = Path(__file__).parent
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d")  # 日本時間の今日（終わった大会の判定に使う）
OUT = ROOT / "site"
SITE_NAME = "ポーカー旅"
BASE_URL = "https://pokertabi.com"

REGIONS = {
    "KR": ("韓国", "korea"),
    "TW": ("台湾", "taiwan"),
    "PH": ("フィリピン", "philippines"),
    "MO": ("マカオ", "macau"),
    "US": ("アメリカ", "lasvegas"),
    "EU": ("ヨーロッパ", "europe"),
}
COUNTRY = {"KR": ("韓国", "KR"), "TW": ("台湾", "TW"), "PH": ("フィリピン", "PH"), "MO": ("マカオ", "MO"), "US": ("アメリカ", "US"),
           "FR": ("フランス", "EU"), "MC": ("モナコ", "EU"), "ES": ("スペイン", "EU"), "MT": ("マルタ", "EU"), "CZ": ("チェコ", "EU"),
           "KH": ("カンボジア", None), "BS": ("バハマ", None), "AU": ("オーストラリア", None), "DO": ("ドミニカ共和国", None), "ME": ("モンテネグロ", None)}


def region_of(e): return COUNTRY[e["country"]][1]


CITY_ALIAS = {"済州": "済州・チェジュ", "仁川": "仁川・インチョン", "台北": "台北", "マニラ": "マニラ", "マカオ": "マカオ", "ラスベガス": "ラスベガス",
              "プラハ": "プラハ", "パリ": "パリ", "モナコ": "モナコ", "バルセロナ": "バルセロナ", "マルタ": "マルタ", "プノンペン": "プノンペン", "メルボルン": "メルボルン", "ブドヴァ": "ブドヴァ"}
TOKYO_WARD_HINT = {"新宿区": "歌舞伎町・高田馬場", "渋谷区": "渋谷・恵比寿", "港区": "六本木・新橋・赤坂", "豊島区": "池袋・大塚", "千代田区": "秋葉原・神田",
                   "中央区": "銀座・日本橋", "台東区": "上野・浅草", "品川区": "五反田・大井町", "大田区": "蒲田", "江東区": "亀戸", "墨田区": "錦糸町",
                   "中野区": "中野", "杉並区": "高円寺・荻窪", "北区": "赤羽・十条", "足立区": "北千住・竹ノ塚", "葛飾区": "新小岩・金町", "江戸川区": "葛西・小岩",
                   "世田谷区": "下北沢・三軒茶屋", "目黒区": "中目黒・目黒", "文京区": "湯島・水道橋", "板橋区": "大山・板橋", "練馬区": "練馬・桜台", "荒川区": "日暮里"}
OSAKA_WARD_HINT = {"北区": "梅田・北新地・天満", "中央区": "心斎橋・難波・日本橋", "浪速区": "なんば", "淀川区": "十三・西中島", "西区": "堀江・本町",
                   "天王寺区": "天王寺", "阿倍野区": "阿倍野・天王寺", "都島区": "京橋", "福島区": "福島", "城東区": "京橋・蒲生"}


NAME_KANA = [("Manila Megastack", "マニラ・メガスタック"), ("Manila Super Series", "マニラ・スーパーシリーズ"), ("Okada Manila Millions", "オカダ・マニラ・ミリオンズ"),
             ("Aussie Millions", "オージー・ミリオンズ"), ("Triton", "トライトン"), ("Montenegro", "モンテネグロ"), ("Macau Poker Classic", "マカオ・ポーカー・クラシック"),
             ("Samurai Circuit", "サムライサーキット"), ("Jeju", "チェジュ"), ("Incheon", "インチョン"), ("Taipei", "台北"), ("Cambodia", "カンボジア"), ("Monte-Carlo", "モンテカルロ"),
             ("Barcelona", "バルセロナ"), ("Paris", "パリ"), ("Prague", "プラハ"), ("Malta", "マルタ"), ("Taiwan", "台湾")]


def kana_of(name):
    for en, ja in NAME_KANA:
        if en.lower() in name.lower(): return ja
    return ""


def short_date(e):
    s, t = e["start"], e.get("end")
    if len(s) != 10: return f"{int(s[:4])}年{int(s[5:7])}月ごろ（未発表）"
    out = f"{int(s[:4])}/{int(s[5:7])}/{int(s[8:10])}"
    if t and len(t) == 10: out += f"〜{int(t[5:7])}/{int(t[8:10])}" if t[:4] == s[:4] else f"〜{int(t[:4])}/{int(t[5:7])}/{int(t[8:10])}"
    return out


TOURS = [  # (slug, 表示名, 題名, 名前の判定)
    ("wsop", "WSOP（ワールドシリーズ・オブ・ポーカー）", "WSOP 2027 日程一覧（ラスベガス・パラダイス・ヨーロッパほか）", lambda n: "wsop" in n),
    ("apt", "APT（アジアン・ポーカー・ツアー）", "APT 2027 日程一覧（済州・台北）｜アジアン・ポーカー・ツアー", lambda n: n.startswith("apt ")),
    ("ept", "EPT（ヨーロピアン・ポーカー・ツアー）", "EPT 2027 日程一覧（パリ・モンテカルロ・バルセロナ・マルタ・プラハ）", lambda n: n.startswith("ept ")),
    ("wpt", "WPT（ワールド・ポーカー・ツアー）", "WPT 2027 日程一覧（台湾・カンボジア・ロサンゼルスほか）", lambda n: n.startswith("wpt")),
    ("manila", "マニラ（PokerStars LIVE Manila）の大会", "マニラのポーカー大会 日程一覧（メガスタック・スーパーシリーズ・ミリオンズ）", lambda n: any(k in n for k in ["manila", "december special"])),
    ("macau", "マカオ（MGM Cotai）の大会", "マカオのポーカー大会 日程一覧（MPT・MGM）", lambda n: "macau" in n),
]


def tour_of(e):
    n = e["name"].lower()
    return next((t for t in TOURS if t[3](n)), None)


EVENT_SLUGS = {}  # 大会名 → ページの住所。同じ住所になる大会は、後のものに国の記号を付ける


def _base_slug(e):
    b = re.sub(r"[^a-z0-9]+", "-", e["name"].lower()).strip("-")
    return b if re.search(r"20\d\d", b) else f'{b}-{e["start"][:4]}'


def assign_event_slugs(evs):
    used = set()
    for e in evs:
        sl = _base_slug(e)
        if sl in used: sl = f'{sl}-{e["country"].lower()}'
        used.add(sl); EVENT_SLUGS[e["name"]] = sl


REDIRECTS = {}      # 終わった大会のページ → 同じシリーズの次回のページ（301）
REDIRECTED = {}     # 大会名 → 転送先の大会名


def series_next(e, evs):
    """同じシリーズ（名前の最初の 2 語が同じ）の、まだ終わっていない次回の大会"""
    pre = " ".join(e["name"].lower().split()[:2])
    return next((x for x in evs if x is not e and x["name"].lower().startswith(pre) and x["start"] > e["start"]
                 and (x.get("end") or x["start"]) >= TODAY[:len(x.get("end") or x["start"])]), None)


def assign_redirects(evs):
    for e in evs:
        if len(e.get("end") or "") == 10 and e["end"] < TODAY and not e.get("results"):  # 結果を載せた大会は転送せずに残す
            nxt = series_next(e, evs)
            if nxt:
                REDIRECTS[f"/events/{EVENT_SLUGS[e['name']]}/"] = f"/events/{EVENT_SLUGS[nxt['name']]}/"
                REDIRECTED[e["name"]] = nxt["name"]


def event_slug(e):
    name = REDIRECTED.get(e["name"], e["name"])
    return EVENT_SLUGS.get(name) or _base_slug(e)


COUNTRY_BRIEF = {
    "AU": ["日本国籍の観光は、電子渡航許可（ETA）の取得が必要（オーストラリア政府の ETA アプリで申請）", "カジノの入場は 18 歳以上。パスポートなど身分証が必要", "通貨はオーストラリア・ドル（AUD）"],
}
REGION_BRIEF = {
    "KR": ["日本国籍の短期滞在はビザ不要。電子渡航認証（K-ETA）は 2027 年末まで免除と報じられているが、その場合は電子入国申告書（e-Arrival Card）が必要", "会場の多くは外国人専用カジノ。入場はパスポートが必要で、19 歳以上", "通貨は韓国ウォン（KRW）"],
    "TW": ["日本国籍の短期滞在はビザ不要。オンライン入国カード（TWAC）の登録が必須（無料）", "大会はポーカーの専用会場で開かれることが多い。入場条件は会場の案内で確認", "通貨は新台湾ドル（TWD）"],
    "PH": ["日本国籍は 30 日以内ならビザ不要。到着の 72 時間前から eTravel の登録が必要（無料。料金を取る偽サイトに注意）", "カジノの入場は 21 歳以上、パスポートが必要", "通貨はフィリピン・ペソ（PHP）"],
    "MO": ["日本国籍の短期滞在はビザ不要。香港経由なら香港の入境条件も確認", "カジノの入場は 21 歳以上", "通貨はマカオ・パタカ（MOP）。参加費は香港ドル（HKD）表示が多い"],
    "US": ["電子渡航認証（ESTA）が必要（40.62 ドル）", "カジノの入場は 21 歳以上。1 万ドル相当以上の現金の持ち込み・持ち出しは申告が必要", "賞金からは原則 30% が源泉徴収される。日本の居住者は手続き（ITIN と W-8BEN）で源泉徴収されない扱いになり得る"],
    "EU": ["シェンゲン協定の地域は、180 日のうち 90 日までビザ不要。電子渡航認証（ETIAS）は導入予定のため、出発前に確認", "会場の入場はパスポートが必要。年齢条件は会場で確認", "通貨はユーロ（EUR）"],
}
def guide_href(e): return f"/guide/{REGIONS[region_of(e)][1]}/" if region_of(e) else "/guide/common/"
# 主催者がオンラインポーカーやオンラインカジノも運営している場合があるため、大会の出典は名前と確認日だけを示し、リンクはしない
STATUS = {
    "official": ("公式発表", "s-official"),
    "third_party": ("第三者情報", "s-third"),
    "expected": ("見込み", "s-expected"),
    "conflict": ("要確認：中止の情報あり", "s-third"),
}

CSS = """
:root{--bg:#f3f5f2;--fg:#14201a;--muted:#5b6a62;--line:#dbe2dc;--card:#fff;--accent:#0c6a4b;--gold:#9c7118;
--ok:#0c6a4b;--warn:#a05a00;--info:#3552b0;--felt:#0d5a41;--onfelt:#f4f0e3;--display:"Zen Kaku Gothic New",system-ui,"Hiragino Sans",sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#0b1310;--fg:#e7eee9;--muted:#98a79f;--line:#21302a;--card:#111c17;--accent:#4cc89c;--gold:#d8b058;
--ok:#4cc89c;--warn:#e2a54b;--info:#91a7ff;--felt:#0e3a2c;--onfelt:#f4f0e3;color-scheme:dark}}
:root[data-theme=dark]{--bg:#0b1310;--fg:#e7eee9;--muted:#98a79f;--line:#21302a;--card:#111c17;--accent:#4cc89c;--gold:#d8b058;--ok:#4cc89c;--warn:#e2a54b;--info:#91a7ff;--felt:#0e3a2c;--onfelt:#f4f0e3;color-scheme:dark}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:16px/1.75 system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif}
header,main,footer{max-width:1040px;margin:0 auto;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
.topbar{border-bottom:1px solid var(--line);background:var(--bg)}
header{display:flex;gap:8px 20px;align-items:center;flex-wrap:wrap;padding-top:14px;padding-bottom:12px}
header .logo{display:flex;align-items:center;gap:8px;font:700 1.25rem/1 var(--display);color:var(--fg);text-decoration:none;margin-right:auto;letter-spacing:.02em}
header .logo svg{width:28px;height:28px}
header nav{display:flex;gap:4px 16px;flex-wrap:wrap}header nav a{color:var(--fg);text-decoration:none;font-size:14px;opacity:.75}header nav a:hover{opacity:1;color:var(--accent)}
a{color:var(--accent)}h1,h2,h3{font-family:var(--display);text-wrap:balance}h1{font-size:1.75rem;line-height:1.35;letter-spacing:.01em}
h2{font-size:1.25rem;margin-top:2em;padding-bottom:6px;border-bottom:2px solid var(--line)}
.hero{background:radial-gradient(120% 140% at 85% 0%,color-mix(in srgb,var(--felt) 70%,#2a7a5c) 0%,var(--felt) 55%,color-mix(in srgb,var(--felt) 80%,#000) 100%);color:var(--onfelt)}
.hero-in{max-width:1040px;margin:0 auto;padding:40px max(16px,env(safe-area-inset-right,0px)) 36px max(16px,env(safe-area-inset-left,0px));display:grid;gap:14px}
.hero .eyebrow{font-size:13px;letter-spacing:.12em;color:color-mix(in srgb,var(--onfelt) 75%,var(--gold))}
.hero h1{font-size:clamp(1.7rem,4.5vw,2.6rem);margin:0;color:var(--onfelt)}
.hero p{margin:0;max-width:38em;opacity:.9}
.cta{display:flex;gap:10px;flex-wrap:wrap;margin-top:6px}.cta a{padding:10px 18px;border-radius:10px;text-decoration:none;font-weight:600;font-size:15px}
.cta .pri{background:var(--onfelt);color:var(--felt)}.cta .sec{border:1px solid color-mix(in srgb,var(--onfelt) 55%,transparent);color:var(--onfelt)}
.suits{font-size:14px;letter-spacing:.4em;opacity:.55}
.evcards{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px;margin-top:12px}
.ev{display:grid;grid-template-columns:auto 1fr;gap:12px;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px;text-decoration:none;color:var(--fg);min-width:0}
.ev:hover{border-color:var(--accent)}
.ev .date{display:grid;place-items:center;align-content:center;width:58px;height:62px;border-radius:10px;background:color-mix(in srgb,var(--accent) 10%,var(--card));color:var(--accent);font-family:var(--display);line-height:1.1}
.ev .date b{font-size:1.35rem}.ev .date span{font-size:11px}
.ev h3{font-size:.95rem;margin:0 0 2px;line-height:1.4;overflow-wrap:anywhere}.ev p{margin:0;font-size:12.5px;color:var(--muted)}
.ctag{display:inline-block;font-size:11px;padding:0 7px;border-radius:5px;background:color-mix(in srgb,var(--gold) 16%,transparent);color:var(--fg);margin-right:4px}
.dests{display:grid;grid-template-columns:repeat(auto-fill,minmax(128px,1fr));gap:10px;margin-top:12px}
.dest{display:block;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px;text-decoration:none;color:var(--fg)}
.dest:hover{border-color:var(--accent)}.dest b{display:block;font-family:var(--display);font-size:1.05rem}.dest span{font-size:12.5px;color:var(--muted)}
.vlink{color:var(--fg);text-decoration:none}.vlink:hover{color:var(--accent);text-decoration:underline}
.areachips{display:flex;flex-wrap:wrap;gap:6px}.areachip{font-size:13px;padding:6px 12px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--fg);text-decoration:none}.areachip:hover{border-color:var(--accent)}.areachip .cnt{margin-left:6px;font-size:11px;opacity:.7}
.aff{margin:24px 0;padding:12px 14px;border:1px dashed var(--line);border-radius:12px;background:var(--card)}.aff ul{margin:6px 0;padding-left:1.2em}.aff-h{margin:0;font-weight:700;font-size:14px}
.px{position:absolute;width:1px;height:1px;opacity:0}
.pr{display:inline-block;font-size:11px;font-weight:700;padding:0 6px;margin-right:6px;border-radius:4px;border:1px solid var(--muted);color:var(--muted)}
.callout{background:color-mix(in srgb,var(--gold) 12%,var(--card));border:1px solid color-mix(in srgb,var(--gold) 40%,var(--line));border-radius:12px;padding:12px 14px}.callout a{text-decoration:none;color:var(--fg)}
.evsum{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin-top:12px}.evsum dl{display:grid;grid-template-columns:7.5em 1fr;gap:6px 12px;margin:0 0 10px}.evsum dt{color:var(--muted);font-size:14px}.evsum dd{margin:0;font-weight:600}
.evlink{color:var(--fg);text-decoration:none}.evlink:hover{color:var(--accent)}
.trust{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:20px 0 4px;align-items:stretch}.trust div{border-left:3px solid var(--gold);padding:4px 0 4px 12px}
.trust b{display:block;font-family:var(--display);font-size:.98rem}.trust span{font-size:12.5px;color:var(--muted)}.trust a{grid-column:1/-1;font-size:13px}
@media(max-width:640px){.trust{grid-template-columns:1fr}}
.dest.jp{background:color-mix(in srgb,var(--accent) 8%,var(--card))}
blockquote{margin:1em 0;padding:8px 14px;border-left:4px solid var(--accent);background:var(--card);color:var(--muted)}
.checked{color:var(--muted);font-size:14px}
.tbl{width:100%;overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}.tablewrap{overflow-x:auto}
th,td{border-bottom:1px solid var(--line);padding:8px 6px;text-align:left;vertical-align:top}
th{color:var(--muted);font-weight:600;white-space:nowrap}
.badge{display:inline-block;font-size:12px;padding:1px 8px;border-radius:999px;border:1px solid currentColor;white-space:nowrap}
.s-official{color:var(--ok)}.s-third{color:var(--warn)}.s-expected{color:var(--info)}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px;padding:0;list-style:none}
.cards li{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.cards a{text-decoration:none;font-weight:600}
footer{margin-top:48px;padding-top:16px;padding-bottom:32px;border-top:1px solid var(--line);color:var(--muted);font-size:13px}
.venue{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:10px 0}
.venue h3{margin:0 0 4px;font-size:1.05rem}.venue dl{display:grid;grid-template-columns:5.5em 1fr;gap:2px 8px;margin:6px 0 0;font-size:14px}
.venue dt{color:var(--muted)}.venue dd{margin:0}.tags{display:flex;gap:6px;flex-wrap:wrap}
.filters{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}.filters label{font-size:14px;border:1px solid var(--line);border-radius:999px;padding:4px 10px;background:var(--card)}
.filters select{font:inherit;font-size:14px;padding:4px 8px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--fg)}

.lead{font-size:1.05rem}.muted{color:var(--muted)}.small{font-size:13px}.h-small{font-size:1rem;border:0;margin:1.4em 0 .6em;padding:0}
.crumb{font-size:13px;color:var(--muted);margin:12px 0 0}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:16px 0}.stats div{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px}
.stats b{display:block;font-size:1.7rem;line-height:1.2;font-variant-numeric:tabular-nums;color:var(--accent)}.stats span{font-size:13px;color:var(--muted)}
.two{display:grid;grid-template-columns:1fr 1fr;gap:24px}@media(max-width:640px){.two{grid-template-columns:1fr}}
.bars{list-style:none;padding:0;margin:0;display:grid;gap:6px}.bars li{display:grid;grid-template-columns:minmax(0,11em) 1fr 2.5em;gap:8px;align-items:center;font-size:13px}
.bl{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.bt{background:var(--line);border-radius:4px;height:10px;overflow:hidden}.bf{display:block;height:100%;background:var(--accent);border-radius:4px}.bn{text-align:right;font-variant-numeric:tabular-nums}
.finder{background:var(--bg);border-bottom:1px solid var(--line);padding:4px 0 8px;margin-top:20px}
.pchips{display:flex;flex-wrap:wrap;gap:6px}.pchip{font:inherit;font-size:13px;padding:6px 12px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer}
.pchip[aria-pressed=true]{background:var(--accent);border-color:var(--accent);color:var(--bg);font-weight:600}.pchip:focus-visible,.btn:focus-visible,.linkbtn:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.frow{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:8px}.frow select{font:inherit;font-size:14px;padding:6px 8px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--fg)}
.tog{font-size:14px}.linkbtn{font:inherit;font-size:13px;background:none;border:0;color:var(--accent);cursor:pointer;text-decoration:underline}
.fcount{margin:6px 0 0;font-size:14px;font-weight:600}
.group h2 span{font-size:.85rem;font-weight:400;margin-left:4px}
.vgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}
.v{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px;display:flex;flex-direction:column;gap:8px;min-width:0}
.v[hidden],.group[hidden]{display:none}
.v-head{display:flex;justify-content:space-between;gap:8px;align-items:flex-start}.v-head h3{margin:0;font-size:1rem;line-height:1.4;overflow-wrap:anywhere}
.kind{flex:none;font-size:11px;padding:2px 8px;border-radius:999px;border:1px solid currentColor;white-space:nowrap}.k-ok{color:var(--ok)}.k-chk{color:var(--warn)}
.v-loc{margin:0;font-size:13px;color:var(--muted);overflow-wrap:anywhere}
.chips{list-style:none;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:4px}.chips li{font-size:12px;padding:2px 8px;border-radius:6px;background:color-mix(in srgb,var(--accent) 14%,transparent);color:var(--fg)}
.v-actions{display:flex;gap:8px;flex-wrap:wrap}.btn{font-size:13px;padding:5px 12px;border-radius:8px;border:1px solid var(--accent);color:var(--accent);text-decoration:none}
details summary{cursor:pointer;font-size:13px;color:var(--muted)}details dl{display:grid;grid-template-columns:5.5em 1fr;gap:2px 8px;font-size:13px;margin:8px 0}details dt{color:var(--muted)}details dd{margin:0;overflow-wrap:anywhere}
.note{margin-top:32px}
.stats{grid-template-columns:repeat(4,1fr)}@media(max-width:520px){.stats{grid-template-columns:repeat(2,1fr)}}
.map{margin:16px 0;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:8px}.map svg{width:100%;height:auto;display:block}
.ward{fill-rule:evenodd;stroke:var(--bg);stroke-width:2;transition:opacity .15s}.ward:hover{opacity:.8}
.l0{fill:var(--line)}.l1{fill:color-mix(in srgb,var(--accent) 18%,var(--card))}.l2{fill:color-mix(in srgb,var(--accent) 35%,var(--card))}.l3{fill:color-mix(in srgb,var(--accent) 55%,var(--card))}.l4{fill:color-mix(in srgb,var(--accent) 78%,var(--card))}
.wl{font-size:17px;fill:var(--fg);text-anchor:middle;pointer-events:none;paint-order:stroke;stroke:var(--card);stroke-width:4px;opacity:.85}
.dot{fill:var(--warn);stroke:var(--card);stroke-width:2;cursor:pointer}.dot.off{opacity:.12}
.map figcaption{display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center;padding:6px 6px 2px}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:12px}.legend span{display:inline-flex;align-items:center;gap:5px}.sw{display:inline-block;width:14px;height:10px;border-radius:2px}
.sw.l1{background:color-mix(in srgb,var(--accent) 18%,var(--card))}.sw.l4{background:color-mix(in srgb,var(--accent) 78%,var(--card))}
@media(max-width:640px){.pchips{flex-wrap:nowrap;overflow-x:auto;padding-bottom:4px;scrollbar-width:thin}.pchip{flex:none}.wl{font-size:24px}}
.dot-i{display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--warn)}
.pchip .cnt{margin-left:6px;font-size:11px;opacity:.7;font-variant-numeric:tabular-nums}
.v{scroll-margin-top:12px}.v:target{outline:2px solid var(--warn)}

@media(min-width:900px){.finder{position:sticky;top:0;z-index:5}}
ul.task{list-style:none;padding-left:0}ul.task li{margin:2px 0}
.ck{display:flex;gap:10px;align-items:flex-start;padding:8px 10px;border-radius:10px;cursor:pointer}.ck:hover{background:var(--card)}
.ck input{flex:none;width:20px;height:20px;margin-top:4px;accent-color:var(--accent)}.ck input:checked+span{color:var(--muted);text-decoration:line-through;text-decoration-color:color-mix(in srgb,var(--muted) 60%,transparent)}
.ckbar{position:sticky;top:0;z-index:4;display:flex;gap:12px;align-items:center;flex-wrap:wrap;background:var(--bg);padding:8px 0;border-bottom:1px solid var(--line)}
.ckprog{flex:1 1 140px;height:8px;border-radius:4px;background:var(--line);overflow:hidden}.ckprog span{display:block;height:100%;width:0;background:var(--accent);transition:width .2s}
#cktext{font-size:14px;font-weight:600;font-variant-numeric:tabular-nums}
.cform{display:grid;gap:6px;max-width:640px;margin-top:16px}.cform label{font-size:14px;font-weight:600;margin-top:10px}
.cform input,.cform select,.cform textarea{font:inherit;font-size:15px;padding:10px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--fg);width:100%}
.cform .agree{display:flex;gap:8px;align-items:center;font-weight:400}.cform .agree input{width:auto}
.submit{margin-top:12px;font:inherit;font-weight:700;padding:12px;border:0;border-radius:10px;background:var(--accent);color:var(--bg);cursor:pointer}
.hp{position:absolute;left:-9999px;width:1px;height:1px;overflow:hidden}
.sent{padding:12px 14px;border-radius:10px;margin:12px 0;font-weight:600}.sent.ok{background:color-mix(in srgb,var(--ok) 15%,var(--card))}.sent.invalid,.sent.error{background:color-mix(in srgb,var(--warn) 18%,var(--card))}
.memo textarea{width:100%;font:inherit;font-size:15px;padding:10px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--fg)}
"""


def load_events():
    data = json.loads((ROOT / "data/overseas_events.json").read_text())
    evs = sorted(data["events"], key=lambda e: e["start"])
    return data["checked_on"], evs


def fmt_date(e):
    s, t = e["start"], e.get("end")
    def f(d):
        p = d.split("-")
        return f"{int(p[0])}年{int(p[1])}月" + (f"{int(p[2])}日" if len(p) == 3 else "ごろ")
    if not t:
        return f(s)
    if len(s) == 10 and len(t) == 10:
        if s[:4] == t[:4]:
            return f(s) + "〜" + f"{int(t[5:7])}月{int(t[8:10])}日"
    return f(s) + "〜" + f(t)


def events_table(evs, show_region=True):
    rows = []
    for e in evs:
        label, cls = STATUS[e["status"]]
        region = COUNTRY[e["country"]][0]
        venue = " / ".join(x for x in [e.get("city"), e.get("venue")] if x)
        buyin = e.get("main_buyin") or "—"
        memo = f"<br><small>{html.escape(e['memo'])}</small>" if e.get("memo") else ""
        rows.append(
            "<tr>"
            f"<td>{fmt_date(e)}</td>"
            f"<td><a class=\"evlink\" href=\"/events/{event_slug(e)}/\"><strong>{html.escape(e['name'])}</strong></a>{memo}</td>"
            + (f"<td><a href=\"{guide_href(e)}\">{region}</a></td>" if show_region else "")
            + f"<td>{html.escape(venue)}</td><td>{html.escape(buyin)}</td>"
            f"<td><span class=\"badge {cls}\">{label}</span><br><small class=\"muted\">出典：{html.escape(e.get('source_name', ''))}</small></td>"
            "</tr>")
    head = "<tr><th>日程</th><th>大会</th>" + ("<th>地域</th>" if show_region else "") + "<th>場所</th><th>メインの参加費</th><th>確かさ</th></tr>"
    return f'<div class="tbl"><table><thead>{head}</thead><tbody>{"".join(rows)}</tbody></table></div>'


def jsonld(evs):
    items = []
    for e in evs:
        if e["status"] != "official" or len(e["start"]) != 10:
            continue
        items.append({
            "@context": "https://schema.org", "@type": "Event", "name": e["name"],
            "startDate": e["start"], "endDate": e.get("end") or e["start"],
            "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
            "eventStatus": "https://schema.org/EventScheduled",
            "location": {"@type": "Place", "name": e.get("venue") or e["city"],
                         "address": {"@type": "PostalAddress", "addressLocality": e["city"], "addressCountry": e["country"]}},
            "image": [BASE_URL + "/og.png"],
            "description": f'{e["name"]}（{e.get("city") or ""}）。{("メインの参加費 " + e["main_buyin"] + "。") if e.get("main_buyin") else ""}日程と、日本から参加する前の準備。',
            "url": f"{BASE_URL}/events/{event_slug(e)}/",
            "organizer": {"@type": "Organization", "name": (e.get("source_name") or "").replace("主催者（", "").split("）")[0] or e["name"]},
        })
    if not items:
        return ""
    return '<script type="application/ld+json">' + json.dumps(items, ensure_ascii=False) + "</script>"


ORG_LD = '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "Organization", "name": "ポーカー旅",
    "alternateName": "ポーカー旅 編集部", "url": BASE_URL + "/", "logo": BASE_URL + "/og.png",
    "description": "海外のポーカー大会の日程と、日本から参加するための入国・お金・税金の情報を、公式発表と公的機関の情報で確かめて掲載する情報サイト。",
    "contactPoint": {"@type": "ContactPoint", "contactType": "訂正・掲載・通報の窓口", "url": BASE_URL + "/contact/", "availableLanguage": "Japanese"}}, ensure_ascii=False) + "</script>"
SECTIONS = {"events": ("世界の大会", "/"), "tours": ("ツアー", "/"), "guide": ("遠征ガイド", "/guide/"), "tokyo": ("東京のポーカー店", "/tokyo/"),
            "osaka": ("大阪のポーカー店", "/osaka/"), "venues": ("日本の店", "/japan/")}


def breadcrumb_ld(path, title):
    items = [("ポーカー旅", "/")]
    seg = path.strip("/").split("/")[0] if path != "/" else ""
    if seg in SECTIONS and SECTIONS[seg][1] != path and SECTIONS[seg][1] != "/":
        items.append(SECTIONS[seg])
    if path != "/":
        items.append((title, path))
    lst = [{"@type": "ListItem", "position": i + 1, "name": n, "item": BASE_URL + u} for i, (n, u) in enumerate(items)]
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": lst}, ensure_ascii=False) + "</script>"


NOINDEX = set()      # 検索に出さないページ（中身の薄いページ。リンクは残す）
PAGE_HASH = {}       # ページの中身のハッシュ（サイトマップの lastmod を、中身が変わった日にするため）


def official_feats(v):
    """店の公式サイトで確かめた特徴（掲載サイト由来の禁煙・深夜営業は数えない）"""
    return set(v.get("features", [])) - {"nonsmoking", "late_night"} if v.get("features_checked_on") else set()


def thin_list(lst):
    """区・駅・地区のページが薄いか：店が 5 店未満、または公式サイトで特徴を確かめた店が 2 店未満"""
    return len(lst) < 5 or sum(1 for v in lst if len(official_feats(v)) >= 2) < 2


def page(path, title, desc, body, extra_head="", hero="", noindex=False):
    full = f"{title} | {SITE_NAME}" if not title.startswith(SITE_NAME) else title
    # 回数を数えるための印（data-aff と t.js）は中身ではないので、lastmod の判定から外す
    hbody = re.sub(r' data-aff="[^"]*"', "", body).replace('<script src="/t.js" defer></script>', "")
    PAGE_HASH[path] = hashlib.sha1((title + "\n" + desc + "\n" + hbody).encode()).hexdigest()
    if noindex:
        NOINDEX.add(path)
        extra_head = '<meta name="robots" content="noindex,follow">' + extra_head
    extra_head = breadcrumb_ld(path, title) + ORG_LD + extra_head
    if path == "/":
        extra_head += '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME, "url": BASE_URL + "/", "inLanguage": "ja"}, ensure_ascii=False) + "</script>"
    doc = f"""<!doctype html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(full)}</title><meta name="claude:viewport-fit-sides" content="cover"><meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{BASE_URL}{path}">
<meta property="og:title" content="{html.escape(full)}"><meta property="og:description" content="{html.escape(desc)}">
<meta property="og:type" content="website"><meta property="og:url" content="{BASE_URL}{path}"><meta property="og:site_name" content="{SITE_NAME}"><meta property="og:image" content="{BASE_URL}/og.png"><meta property="og:locale" content="ja_JP"><meta name="twitter:card" content="summary_large_image"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Zen+Kaku+Gothic+New:wght@500;700&display=swap"><link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22%3E%3Ctext y=%22.9em%22 font-size=%2290%22%3E%E2%99%A0%3C/text%3E%3C/svg%3E"><style>{CSS}</style>{extra_head}</head><body>
<div class="topbar"><header><a class="logo" href="/"><svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="15" fill="var(--felt)"/><circle cx="16" cy="16" r="12" fill="none" stroke="var(--gold)" stroke-width="1.2" stroke-dasharray="3 2.2"/><path d="M16 8c-3 3.6-6 5.6-6 8.4a3.2 3.2 0 0 0 5.2 2.5L14.4 23h3.2l-.8-4.1a3.2 3.2 0 0 0 5.2-2.5C22 13.6 19 11.6 16 8z" fill="var(--onfelt)"/></svg>{SITE_NAME}</a><nav><a href="/">世界の大会</a><a href="/calendar/">カレンダー</a><a href="/guide/">遠征ガイド</a><a href="/japan/">日本の店</a><a href="/legal/">法律と掲載ルール</a></nav></header></div>{hero}
<main>{body}</main>
<footer>掲載内容は確認日時点のものです。参加や支払いの前に、必ず主催者と政府の公式情報を確認してください。
このサイトはオンラインポーカー・オンラインカジノを案内しません（<a href="/legal/">法律と掲載ルール</a>・<a href="/guide/legal-faq/">ポーカーは違法？</a>）。<a href="/about/">編集方針</a>・<a href="/owners/">店主の方へ</a>・<a href="/contact/">お問い合わせ・通報</a>・<a href="/privacy/">個人情報の扱い</a><br>運営：ポーカー旅 編集部（<a href="/about/">運営者と確認の方法</a>）　© {SITE_NAME}</footer></body></html>"""
    dest = OUT / path.strip("/") / "index.html" if path != "/" else OUT / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(doc)
    return path


def parse_md(p):
    meta_txt, body = p.read_text().split("\n---\n", 1)
    meta = dict(l.split(": ", 1) for l in meta_txt.strip().splitlines())
    return meta, body


CHECK_BAR = """<div class="ckbar" id="ckbar"><div class="ckprog"><span id="ckfill"></span></div><span id="cktext">0 / 0 完了</span>
<button type="button" class="linkbtn" id="ckreset">印をすべて外す</button></div><p class="muted small">項目を押すと印が付きます。印とメモは<strong>この端末のブラウザにだけ</strong>保存され、サーバーには送られません。</p>"""
MEMO = """<section class="memo"><h2>自分用メモ</h2><p class="muted small">予約番号、便名、ホテルの住所、大会のリンクなど。この端末のブラウザにだけ保存されます。<strong>パスワードやカード番号は書かないでください</strong>（パスワードは、端末のパスワード管理アプリに保存するのが安全です）。</p>
<textarea id="memo" rows="6" placeholder="例：1/22 成田 → 済州 便名 ○○、ホテル ○○、APT 済州 Day1 は 1/24 12:00"></textarea><p class="muted small" id="memost"></p></section>"""
CHECK_JS = """<script>(function(){var P='pt:'+location.pathname,st={};try{st=JSON.parse(localStorage.getItem(P+':ck')||'{}')}catch(e){}
var bs=[].slice.call(document.querySelectorAll('.ck input'));function up(){var n=bs.filter(function(b){return b.checked}).length;
document.getElementById('cktext').textContent=n+' / '+bs.length+' 完了';document.getElementById('ckfill').style.width=(bs.length?n/bs.length*100:0)+'%';}
bs.forEach(function(b){b.checked=!!st[b.dataset.k];b.addEventListener('change',function(){st[b.dataset.k]=b.checked;try{localStorage.setItem(P+':ck',JSON.stringify(st))}catch(e){}up()})});
document.getElementById('ckreset').addEventListener('click',function(){bs.forEach(function(b){b.checked=false});st={};try{localStorage.removeItem(P+':ck')}catch(e){}up()});up();
var m=document.getElementById('memo'),ms=document.getElementById('memost');try{m.value=localStorage.getItem(P+':memo')||''}catch(e){}
var t;m.addEventListener('input',function(){clearTimeout(t);t=setTimeout(function(){try{localStorage.setItem(P+':memo',m.value);ms.textContent='保存しました（この端末のみ）'}catch(e){ms.textContent='このブラウザでは保存できません'}},400)});})();</script>"""


CONTACT_HTML = """<h1>お問い合わせ・訂正・通報</h1>
<p class="lead">掲載内容の訂正、追加、削除と、違法・グレーの疑いの通報を受け付けます。店主の方からの掲載・訂正は無料です。</p>
<div id="sentmsg" class="sent" hidden></div>
<form class="cform" method="post" action="/api/contact">
<label for="kind">種類</label><select id="kind" name="kind" required>
<option value="">選んでください</option><option>掲載内容の訂正</option><option>掲載の追加</option><option>掲載の削除</option><option>違法・グレーの疑いの通報</option><option>その他</option></select>
<label for="target">対象（店名、大会名、ページの URL など）</label><input id="target" name="target" maxlength="200" placeholder="例：○○ポーカー 渋谷店">
<label for="body">内容</label><textarea id="body" name="body" rows="7" maxlength="3000" required placeholder="例：営業時間が 18:00〜24:00 に変わりました"></textarea>
<label for="source">出典（公式サイト、公式 SNS の URL など）</label><input id="source" name="source" maxlength="500" placeholder="https://">
<label for="contact">連絡先（任意。返信が必要な場合のみ）</label><input id="contact" name="contact" maxlength="200" placeholder="メールアドレスなど">
<div class="hp" aria-hidden="true"><label for="website">ウェブサイト</label><input id="website" name="website" tabindex="-1" autocomplete="off"></div>
<input type="hidden" name="ts" id="ts">
<label class="agree"><input type="checkbox" name="agree" id="agree" required> <span><a href="/privacy/">個人情報の扱い</a>に同意します</span></label>
<button type="submit" class="submit">送信する</button>
<p class="muted small">送られた内容は運営者が確認し、出典と照らし合わせて対応します。すべてに返信できるとは限りません。パスワードやカード番号は書かないでください。</p>
</form>
<script>(function(){document.getElementById('ts').value=Date.now();var q=new URLSearchParams(location.search).get('sent');if(!q)return;
var m=document.getElementById('sentmsg');m.hidden=false;m.className='sent '+q;
m.textContent=q==='ok'?'送信しました。ありがとうございます。内容を確認して対応します。':q==='invalid'?'送信できませんでした。種類、内容、同意の欄を確認してください。':'送信できませんでした。時間をおいてもう一度お試しください。';})();</script>"""


def affiliate_block(placement, title="遠征の手配"):
    """紹介料のあるリンクを、PR の表示付きでまとめて出す。該当が無ければ何も出さない。"""
    try:
        items = [x for x in json.loads((ROOT / "data/affiliates.json").read_text())["items"] if x.get("url") and placement in x.get("placements", [])]
    except FileNotFoundError:
        return ""
    if not items:
        return ""
    def li(x):
        note = '<span class="muted small">（' + html.escape(x["note"]) + "）</span>" if x.get("note") else ""
        px = '<img src="' + html.escape(x["pixel"]) + '" width="1" height="1" alt="" loading="lazy" class="px">' if x.get("pixel") else ""
        return f'<li><a href="{html.escape(x["url"])}" rel="sponsored noopener" target="_blank" data-aff="{html.escape(x["id"])}">{html.escape(x["label"])}</a>{note}{px}</li>'
    lis = "".join(li(x) for x in items)
    return (f'<aside class="aff" aria-label="紹介リンク"><p class="aff-h"><span class="pr">PR</span>{title}</p><ul>{lis}</ul>'
            '<p class="muted small">紹介料が発生するリンクです。紹介料の有無で、掲載の内容や順番は変えていません。</p></aside>'
            '<script src="/t.js" defer></script>')  # 紹介リンクが押された回数だけを数える（static/t.js）


def render_md(body, evs):
    def repl(m):
        sub = [e for e in evs if region_of(e) == m.group(1)]
        return events_table(sub, show_region=False) if sub else "<p>掲載できる大会はまだありません。</p>"
    out = markdown.markdown(body, extensions=["tables"])
    def chk(m):
        txt = re.sub(r"<[^>]+>", "", m.group(1)).strip()
        key = hashlib.sha1(txt.encode()).hexdigest()[:10]
        return f'<li><label class="ck"><input type="checkbox" data-k="{key}"><span>{m.group(1)}</span></label></li>'
    out = re.sub(r"<li>\[ \] (.*?)</li>", chk, out, flags=re.S)
    out = re.sub(r"<ul>(\s*<li><label class=\"ck\">)", r'<ul class="task">\1', out)
    return re.sub(r"<p>\{\{events:(\w\w)\}\}</p>", repl, out)


def EVCARD(e):
    st = e["start"].split("-"); md = (f'<b>{int(st[2])}</b><span>{int(st[1])}月</span>' if len(st) == 3 else f'<b>{int(st[1])}月</b><span>ごろ</span>')
    label, cls = STATUS[e["status"]]
    endtxt = ("・〜" + str(int(e["end"][5:7])) + "/" + str(int(e["end"][8:10]))) if e.get("end") and len(e["end"]) == 10 else ""
    return (f'<a class="ev" href="/events/{event_slug(e)}/"><div class="date">{md}</div><div><h3>{html.escape(e["name"])}</h3>'
            f'<p><span class="ctag">{COUNTRY[e["country"]][0]}</span>{html.escape(e.get("city") or "")}{endtxt}</p><p><span class="badge {cls}">{label}</span></p></div></a>')


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    checked, evs = load_events()
    assign_event_slugs(evs)
    assign_redirects(evs)
    (ROOT / "src/aff_ids.json").write_text(json.dumps(sorted(x["id"] for x in json.loads((ROOT / "data/affiliates.json").read_text())["items"])))
    (ROOT / "src/redirects.json").write_text(json.dumps(REDIRECTS, ensure_ascii=False, indent=1))
    paths = []

    upcoming = [e for e in evs if (e.get("end") or e["start"]) >= TODAY[:len(e.get("end") or e["start"])]]
    evcard = EVCARD
    dests = "".join(f'<a class="dest" href="/guide/{slug}/"><b>{name}</b><span>大会 {sum(1 for e in upcoming if region_of(e) == code)} 件・入国とお金</span></a>' for code, (name, slug) in REGIONS.items())
    tokyo_n = len([v for v in json.loads((ROOT / "data/tokyo_venues.json").read_text())["venues"] if v["in_23wards"]])
    osaka_cnt = len(json.loads((ROOT / "data/osaka_venues.json").read_text())["venues"])
    dests += f'<a class="dest jp" href="/japan/"><b>日本</b><span>東京 {tokyo_n} 店・大阪 {osaka_cnt} 店</span></a>'
    hero = f"""<section class="hero"><div class="hero-in"><span class="eyebrow">WORLD POKER TRAVEL GUIDE</span>
<h1>世界のポーカー大会へ、<br>損をしない旅を。</h1>
<p>アジアとラスベガスの大会日程と、入国・お金・税金の手順。すべて公式情報の出典と確認日付きです。</p>
<div class="cta"><a class="pri" href="#events">次の大会を見る</a><a class="sec" href="/guide/first-time/">初めての海外大会</a><a class="sec" href="/guide/common/">準備リスト</a></div>
<span class="suits" aria-hidden="true">♠ ♥ ♦ ♣</span></div></section>"""
    trust = """<section class="trust" aria-label="このサイトの約束"><div><b>オンラインカジノは案内しません</b><span>オンライン予選も載せず、運営会社のサイトにもリンクしません</span></div>
<div><b>グレーなものは載せません</b><span>換金や、国内で現金の賞金が出る大会は対象外</span></div>
<div><b>すべてに出典と確認日</b><span>公式発表・第三者情報・見込みを区別して表示</span></div>
<a href="/legal/">日本とアメリカの法律と、掲載のルール →</a></section>"""
    body = trust + f"""<h2 id="events">次の大会</h2><div class="evcards">{"".join(evcard(e) for e in upcoming[:8])}</div>
<div class="areachips" style="margin-top:12px">{"".join(f'<a class="areachip" href="/tours/{t[0]}/">{t[1].split("（")[0]} の日程</a>' for t in TOURS)}</div>
<p><a href="/calendar/">月別のカレンダーで全大会を見る →</a></p>
<h2>行き先から選ぶ</h2><div class="dests">{dests}</div>
<h2>手順で調べる</h2>{guide_cards()}
<h2>これからの大会の一覧</h2><p class="checked">確認日 {checked}。「公式発表」以外は、参加前に必ず主催者の発表を確認してください。</p>{events_table(upcoming)}"""
    paths.append(page("/", "ポーカー旅｜海外のポーカー大会 2027 日程と遠征ガイド（WSOP・APT・EPT・マニラ）", "WSOP、APT、EPT、WPT、マニラ、マカオなど海外のポーカー大会の 2026〜2027 年の日程と、日本から遠征するときの入国手続き、お金、税金のチェックリスト。出典と確認日付き。東京・大阪のポーカー店ガイドも。", body, jsonld(evs), hero))

    paths.append(page("/guide/", "遠征ガイド", "海外のポーカー大会に日本から参加するための、共通チェックリストと地域別ガイドの一覧。",
                      "<h1>遠征ガイド</h1><p>まず共通チェックリストを読み、次に行き先の地域のページを確認してください。</p>" + guide_cards()))

    for p in sorted((ROOT / "content/guide").glob("*.md")):
        meta, body = parse_md(p)
        sub = [e for e in evs if region_of(e) == meta.get("region")]
        html_body = render_md(body, evs)
        if meta.get("checked"):
            html_body = html_body.replace("</h1>", f"</h1><p class=\"checked\">最終確認日：{meta['checked']}</p>", 1)
        reg = meta.get("region")
        html_body += affiliate_block(f"region:{reg}" if reg else p.stem)
        if 'class="ck"' in html_body:
            html_body = html_body.replace("</h1>", "</h1>" + CHECK_BAR, 1) + MEMO + CHECK_JS
        paths.append(page(f"/guide/{p.stem}/", meta["title"], meta["description"], html_body, jsonld(sub)))

    event_pages(paths, evs, checked)
    japanese_players_page(paths, evs)
    tour_pages(paths, evs, checked)
    calendar_page(paths, evs, checked)
    tv = json.loads((ROOT / "data/tokyo_venues.json").read_text())["venues"]
    ov = json.loads((ROOT / "data/osaka_venues.json").read_text())["venues"]
    tv23 = [v for v in tv if v["in_23wards"]]
    for v in tv23 + ov:
        if venue_qualifies(v): VENUE_SLUGS[(v["name"], v["ward"])] = venue_slug(v)
    global TOKYO_VENUES, OSAKA_VENUES
    TOKYO_VENUES, OSAKA_VENUES = tv, ov
    venue_pages(paths, [("東京", "/tokyo/", tv23, TOKYO_WARD_HINT), ("大阪", "/osaka/", ov, OSAKA_WARD_HINT)])
    tokyo_pages(paths)
    osaka_n = osaka_pages(paths)
    japan_page(paths, tokyo_n, osaka_n)
    meta, body = parse_md(ROOT / "content/legal.md")
    lb = render_md(body, evs).replace("</h1>", f"</h1><p class=\"checked\">最終確認日：{meta['checked']}</p>", 1)
    paths.append(page("/legal/", meta["title"], meta["description"], lb))
    meta, body = parse_md(ROOT / "content/privacy.md")
    paths.append(page("/privacy/", meta["title"], meta["description"], render_md(body, evs)))
    paths.append(page("/contact/", "お問い合わせ・訂正・通報", "掲載内容の訂正、追加、削除と、違法・グレーの疑いの通報を受け付けるフォーム。", CONTACT_HTML))
    meta, body = parse_md(ROOT / "content/owners.md")
    paths.append(page("/owners/", meta["title"], meta["description"], render_md(body, evs)))
    meta, body = parse_md(ROOT / "content/about.md")
    paths.append(page("/about/", meta["title"], meta["description"], render_md(body, evs)))

    page("/404/", "ページが見つかりません", "ページが見つかりません。", '<h1>ページが見つかりません</h1><p><a href="/">トップへ戻る</a></p>')
    (OUT / "404.html").write_text((OUT / "404/index.html").read_text())
    for f in (ROOT / "static").glob("*"):
        shutil.copy(f, OUT / f.name)
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\nSitemap: {BASE_URL}/sitemap-noindex.xml\n")
    # lastmod は、ページの中身（題名・説明・本文）が前回の記録から変わった日。記録は data/page_lastmod.json に残す
    lm_file = ROOT / "data/page_lastmod.json"
    lm = json.loads(lm_file.read_text()) if lm_file.exists() else {}
    for p in paths:
        h = PAGE_HASH.get(p)
        if p not in lm or lm[p]["hash"] != h:
            lm[p] = {"hash": h, "lastmod": TODAY}
    lm_file.write_text(json.dumps(dict(sorted(lm.items())), ensure_ascii=False, indent=0))
    indexed = [p for p in paths if p not in NOINDEX and p != "/404/"]
    urls = "".join(f"<url><loc>{BASE_URL}{p}</loc><lastmod>{lm[p]['lastmod']}</lastmod></url>" for p in indexed)
    print(f"sitemap: {len(indexed)} pages, noindex: {len(NOINDEX)} pages")
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    # 一時的なサイトマップ：noindex のページだけを並べ、Google に早く読み直させる（lastmod は noindex にした日）。
    # 2027 年 1 月末〜2 月上旬（4〜6 週間後）に外す。CLAUDE.md を参照
    ni_file = ROOT / "data/noindex_since.json"
    ni_old = json.loads(ni_file.read_text()) if ni_file.exists() else {}
    ni = {p: ni_old.get(p, TODAY) for p in sorted(NOINDEX) if p in paths and p != "/404/"}
    ni_file.write_text(json.dumps(ni, ensure_ascii=False, indent=0))
    nurls = "".join(f"<url><loc>{BASE_URL}{p}</loc><lastmod>{d}</lastmod></url>" for p, d in ni.items())
    (OUT / "sitemap-noindex.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{nurls}</urlset>')
    print(f"sitemap-noindex: {len(ni)} pages")
    print(f"built {len(paths)} pages -> {OUT}")


WARDS = {"千代田区":"chiyoda","中央区":"chuo","港区":"minato","新宿区":"shinjuku","文京区":"bunkyo","台東区":"taito","墨田区":"sumida","江東区":"koto","品川区":"shinagawa","目黒区":"meguro","大田区":"ota","世田谷区":"setagaya","渋谷区":"shibuya","中野区":"nakano","杉並区":"suginami","豊島区":"toshima","北区":"kita","荒川区":"arakawa","板橋区":"itabashi","練馬区":"nerima","足立区":"adachi","葛飾区":"katsushika","江戸川区":"edogawa"}
VSTATUS = {"store_listing": "店舗の掲載情報", "press": "記事など", "google": "Google マップ"}
AREAS = [
    ("shinjuku-area", "新宿・高田馬場", ["新宿区"]),
    ("shibuya-area", "渋谷・恵比寿・目黒", ["渋谷区", "目黒区"]),
    ("minato-area", "六本木・赤坂・新橋", ["港区"]),
    ("central-area", "銀座・日本橋・秋葉原・神田", ["中央区", "千代田区"]),
    ("ikebukuro-area", "池袋・大塚・巣鴨", ["豊島区", "文京区"]),
    ("east-area", "上野・浅草・錦糸町", ["台東区", "墨田区", "江東区", "荒川区"]),
    ("north-area", "北千住・赤羽・葛西ほか", ["足立区", "北区", "葛飾区", "江戸川区", "板橋区"]),
    ("south-area", "品川・五反田・蒲田", ["品川区", "大田区"]),
    ("setagaya-area", "下北沢・三軒茶屋", ["世田谷区"]),
    ("west-area", "中野・高円寺・荻窪・練馬", ["中野区", "杉並区", "練馬区"]),
]
WARD_AREA = {w: (aid, an) for aid, an, ws in AREAS for w in ws}
FEATS = [
    ("lesson", "初心者講習あり", "はじめてでも安心"),
    ("tournament", "トーナメントあり", "トーナメントに出たい"),
    ("ring", "リングゲームあり", "リングゲームで遊びたい"),
    ("satellite", "大会の予選・提携あり", "大きな大会を目指したい"),
    ("drink_free", "飲み放題あり", "飲み放題で遊びたい"),
    ("nonsmoking", "全席禁煙", "たばこの煙が苦手"),
    ("late_night", "深夜営業", "仕事帰りに遅くまで"),
    ("rental", "貸切・貸卓あり", "仲間内で貸し切りたい"),
    ("women_student", "女性・学生割引", "女性・学生の割引"),
]
FEAT_LABEL = {k: l for k, l, _ in FEATS}
KIND_SHORT = {"ポーカー専門": "ポーカー専門店", "カジノバー（ポーカーを含む）": "カジノバー", "ポーカーも遊べるバー": "ポーカーも遊べるバー", "レンタルスペース": "レンタルスペース", "要確認": "ポーカーの有無を確認中"}


VENUE_SLUGS = {}


def venue_slug(v):
    import unicodedata
    base = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKC", v["name"]).lower()).strip("-")
    h = hashlib.sha1((v["name"] + v.get("ward", "")).encode()).hexdigest()[:6]
    return (base[:40].strip("-") + "-" if len(base) >= 4 else "") + h


def venue_qualifies(v):
    return bool(v.get("address")) and (len(v.get("features", [])) >= 2 or bool(v.get("hours")))


def venue_title_html(v):
    sl = VENUE_SLUGS.get((v["name"], v["ward"]))
    return f'<a class="vlink" href="/venues/{sl}/">{html.escape(v["name"])}</a>' if sl else html.escape(v["name"])


def venue_card(v):
    kind = KIND_SHORT.get(v["kind"], v["kind"])
    area = WARD_AREA.get(v["ward"], ("", v["ward"]))
    loc = re.sub(r"^(〒\S+\s*)?東京都", "", v.get("address") or v["ward"])
    chips = "".join(f'<li>{FEAT_LABEL[f]}</li>' for f, _, _ in FEATS if f in v.get("features", []))
    chips = f'<ul class="chips">{chips}</ul>' if chips else ""
    meta = []
    if v.get("hours"): meta.append(("営業時間", v["hours"]))
    if v.get("closed"): meta.append(("定休日", v["closed"]))
    if v.get("access"): meta.append(("行き方", v["access"]))
    if v.get("smoking"): meta.append(("たばこ", v["smoking"]))
    if v.get("tables"): meta.append(("卓の数", f'{v["tables"]} 卓（公式サイトの記載）'))
    NOLINK = ("ggpoker", "kklive", "pokerfans", "sakura-poker")  # sakura-poker は公式サイトにポーカーの Web ゲームがあるため念のため。 オンラインポーカーとのつながりがある、またはその疑いがある店の公式サイトにはリンクしない
    btns = []
    if v.get("google_place_id"): btns.append(f'<a class="btn" href="https://www.google.com/maps/place/?q=place_id:{v["google_place_id"]}" rel="nofollow noopener">地図を開く</a>')
    if v.get("official") and not any(k in v["official"].lower() for k in NOLINK): btns.append(f'<a class="btn" href="{html.escape(v["official"])}" rel="noopener">公式サイト</a>')
    srcs = [f'店の情報：{VSTATUS[v["status"]]}' + ("" if v["status"] == "google" else f'（<a href="{html.escape(v["source"])}" rel="nofollow noopener">出典</a>）') + f'、{v["checked_on"]}確認']
    if v.get("features_checked_on"): srcs.append(f'特徴：公式サイトの記載から読み取り、{v["features_checked_on"]}確認（記載が見つからない項目は表示していません）')
    if v.get("note"): srcs.append(html.escape(v["note"]))
    dl = "".join(f"<dt>{k}</dt><dd>{html.escape(x)}</dd>" for k, x in meta)
    details = f'<details><summary>詳しい情報と出典</summary>{"<dl>" + dl + "</dl>" if dl else ""}<p class="muted small">{"<br>".join(srcs)}</p></details>'
    vid = "v-" + (v.get("google_place_id") or re.sub(r"\W", "", v["name"]))[-16:]
    return (f'<article class="v" id="{vid}" data-kind="{html.escape(v["kind"])}" data-area="{area[0]}" data-f="{" ".join(v.get("features", []))}">'
            f'<div class="v-head"><h3>{venue_title_html(v)}</h3><span class="kind k-{"chk" if v["kind"] == "要確認" else "ok"}">{kind}</span></div>'
            f'<p class="v-loc">{html.escape(loc)}</p>{chips}'
            f'<div class="v-actions">{"".join(btns)}</div>{details}</article>')


def filter_ui(show_area=True, counts=None):
    counts = counts or {}
    chips = "".join(f'<button type="button" class="pchip" data-f="{k}" aria-pressed="false">{p}<span class="cnt">{counts.get(k, "")}</span></button>' for k, _, p in FEATS if not counts or counts.get(k))
    areas = "".join(f'<option value="{aid}">{an}</option>' for aid, an, _ in AREAS)
    area_sel = f'<select id="farea" aria-label="エリア"><option value="">すべてのエリア</option>{areas}</select>' if show_area else ""
    return f"""<section class="finder" aria-label="店を探す"><div class="pchips">{chips}</div>
<div class="frow">{area_sel}<label class="tog"><input type="checkbox" id="fpro"> ポーカー専門店だけ</label><button type="button" id="freset" class="linkbtn">条件をクリア</button></div>
<p class="fcount" id="fcount" aria-live="polite"></p></section>
<script>(function(){{function f(){{const on=[...document.querySelectorAll('.pchip[aria-pressed=true]')].map(b=>b.dataset.f);
const a=document.getElementById('farea'),pro=document.getElementById('fpro');let n=0;
document.querySelectorAll('.v').forEach(v=>{{const fs=v.dataset.f.split(' ');const ok=on.every(x=>fs.includes(x))&&(!a||!a.value||v.dataset.area===a.value)&&(!pro.checked||v.dataset.kind==='ポーカー専門');v.hidden=!ok;if(ok)n++}});
document.querySelectorAll('.group').forEach(g=>{{g.hidden=![...g.querySelectorAll('.v')].some(v=>!v.hidden)}});
document.querySelectorAll('.dot').forEach(c=>{{const v=document.getElementById(c.dataset.v);c.classList.toggle('off',!v||v.hidden)}});
document.getElementById('fcount').textContent=n+' 店が見つかりました'+(on.length?'（'+on.length+' つの条件）':'');}}
document.querySelectorAll('.pchip').forEach(b=>b.addEventListener('click',()=>{{b.setAttribute('aria-pressed',b.getAttribute('aria-pressed')!=='true');f()}}));
const a=document.getElementById('farea');if(a)a.addEventListener('change',f);document.getElementById('fpro').addEventListener('change',f);
document.getElementById('freset').addEventListener('click',()=>{{document.querySelectorAll('.pchip').forEach(b=>b.setAttribute('aria-pressed','false'));if(a)a.value='';document.getElementById('fpro').checked=false;f()}});
document.addEventListener('DOMContentLoaded',f);if(document.readyState!=='loading')f();}})();</script>"""


def bars(items, total):
    mx = max(n for _, n, _ in items) or 1
    rows = "".join(f'<li><span class="bl">{html.escape(l)}</span><span class="bt"><span class="bf" style="width:{n / mx * 100:.1f}%"></span></span><span class="bn">{n}</span></li>' for l, n, _ in items)
    return f'<ul class="bars">{rows}</ul>'


def ward_map(vs, svgfile="data/tokyo_wards_svg.json", slugs=None, prefix="/tokyo/", label="東京 23 区"):
    slugs = slugs or WARDS
    m = json.loads((ROOT / svgfile).read_text()); pr = m["proj"]
    cnt = {}
    for v in vs: cnt[v["ward"]] = cnt.get(v["ward"], 0) + 1
    mx = max(cnt.values())
    def lvl(n): return 0 if not n else min(4, 1 + int(n / mx * 4))
    shapes = "".join(f'<a href="{prefix}{slugs[w]}/"><path class="ward l{lvl(cnt.get(w, 0))}" d="{g["d"]}"><title>{w}：{cnt.get(w, 0)} 店</title></path></a>' for w, g in m["wards"].items())
    labels = "".join(f'<text class="wl" x="{g["cx"]}" y="{g["cy"]}">{w[:-1]}</text>' for w, g in m["wards"].items())
    dots = ""
    for v in vs:
        if not v.get("lat"): continue
        x = (v["lng"] - pr["lon0"]) * pr["k"] * pr["s"]; y = (pr["lat0"] - v["lat"]) * pr["s"]
        vid = "v-" + (v.get("google_place_id") or re.sub(r"\W", "", v["name"]))[-16:]
        dots += f'<a href="#{vid}"><circle class="dot" data-v="{vid}" cx="{x:.1f}" cy="{y:.1f}" r="6"><title>{html.escape(v["name"])}</title></circle></a>'
    legend = '<div class="legend"><span><i class="sw l1"></i>少ない</span><span><i class="sw l4"></i>多い</span><span><i class="dot-i"></i>店の場所（住所を確認できた店）</span></div>'
    return (f'<figure class="map"><svg viewBox="{m["viewBox"]}" role="img" aria-label="{label}のポーカー店の分布">{shapes}{labels}{dots}</svg>'
            f'<figcaption>{legend}<span class="muted small">区を押すと区のページへ。地図：{m["source"]}</span></figcaption></figure>')


def venue_jsonld(vs):
    items = [{"@context": "https://schema.org", "@type": "EntertainmentBusiness", "name": v["name"],
              "address": {"@type": "PostalAddress", "streetAddress": v["address"], "addressRegion": "東京都", "addressCountry": "JP"}}
             for v in vs if v.get("address")]
    return '<script type="application/ld+json">' + json.dumps(items, ensure_ascii=False) + "</script>" if items else ""


HUBS = [  # 駅・繁華街の中心（緯度, 経度）と、店名に出てくる呼び方
    ("shibuya", "渋谷", 35.6590, 139.7006, ["渋谷", "shibuya", "宇田川"]),
    ("shinjuku", "新宿・歌舞伎町", 35.6930, 139.7020, ["新宿", "歌舞伎町", "shinjuku", "kabukicho"]),
    ("ikebukuro", "池袋", 35.7295, 139.7109, ["池袋", "ikebukuro"]),
    ("roppongi", "六本木", 35.6628, 139.7314, ["六本木", "roppongi"]),
    ("akihabara", "秋葉原・神田", 35.6984, 139.7731, ["秋葉原", "アキバ", "akiba", "akihabara", "神田"]),
    ("ueno", "上野・御徒町", 35.7110, 139.7745, ["上野", "御徒町", "湯島", "ueno"]),
    ("shimbashi", "新橋・浜松町", 35.6640, 139.7570, ["新橋", "浜松町", "shimbashi"]),
    ("ginza", "銀座・日本橋", 35.6760, 139.7680, ["銀座", "日本橋", "ginza"]),
    ("takadanobaba", "高田馬場", 35.7128, 139.7038, ["高田馬場", "takadanobaba"]),
    ("ebisu", "恵比寿・中目黒", 35.6467, 139.7050, ["恵比寿", "中目黒", "代官山", "ebisu", "nakameguro"]),
    ("gotanda", "五反田・目黒", 35.6262, 139.7200, ["五反田", "目黒", "gotanda"]),
    ("kamata", "蒲田", 35.5627, 139.7161, ["蒲田", "kamata"]),
    ("akasaka", "赤坂", 35.6764, 139.7378, ["赤坂", "akasaka"]),
    ("shimokitazawa", "下北沢", 35.6613, 139.6680, ["下北沢", "下北", "shimokita"]),
    ("kinshicho", "錦糸町・亀戸", 35.6963, 139.8140, ["錦糸町", "亀戸", "kinshicho"]),
    ("kitasenju", "北千住・竹ノ塚", 35.7497, 139.8049, ["北千住", "竹ノ塚", "竹の塚"]),
    ("nakano", "中野・高円寺", 35.7058, 139.6657, ["中野", "高円寺", "nakano"]),
]


def hub_of(v):
    import math
    if v.get("lat"):
        best = min(HUBS, key=lambda h: math.dist((h[2], h[3] * 0.81), (v["lat"], v["lng"] * 0.81)))
        if math.dist((best[2], best[3] * 0.81), (v["lat"], v["lng"] * 0.81)) < 0.012:  # 約 1.3 km
            return best
    n = v["name"].lower()
    for h in HUBS:
        if any(k.lower() in n for k in h[4]): return h
    return None


def area_pages(paths, vs):
    by = {}
    for v in vs:
        h = hub_of(v)
        if h: by.setdefault(h[0], (h, []))[1].append(v)
    links = []
    for slug, (h, lst) in sorted(by.items(), key=lambda x: -len(x[1][1])):
        if len(lst) < 3: continue
        links.append(f'<a class="areachip" href="/tokyo/area/{slug}/">{h[1]}<span class="cnt">{len(lst)}</span></a>')
        fi = {k: sum(1 for v in lst if k in v.get("features", [])) for k, _, _ in FEATS}
        b = f"""<p class="crumb"><a href="/tokyo/">東京のポーカー店ガイド</a> › {h[1]}</p><h1>{h[1]}のポーカー店</h1>
<p class="lead">{h[1]}駅の周辺にあるアミューズメントポーカーの店 {len(lst)} 店。初心者講習やトーナメントなどの特徴で絞り込めます。</p>
{filter_ui(show_area=False, counts=fi)}<section class="group"><div class="vgrid">{"".join(venue_card(v) for v in lst)}</div></section>"""
        paths.append(page(f"/tokyo/area/{slug}/", f"{h[1]}のポーカー店（{len(lst)}店）", f"{h[1]}周辺のアミューズメントポーカーの店 {len(lst)} 店。初心者講習、トーナメント、リングゲーム、飲み放題、禁煙などの特徴と場所。", b, venue_jsonld(lst), noindex=thin_list(lst)))
    return '<div class="areachips">' + "".join(links) + "</div>"


def tokyo_pages(paths):
    d = json.loads((ROOT / "data/tokyo_venues.json").read_text())
    vs = [v for v in d["venues"] if v["in_23wards"]]
    KORDER = {"ポーカー専門": 0, "カジノバー（ポーカーを含む）": 1, "ポーカーも遊べるバー": 2, "レンタルスペース": 3, "要確認": 4}
    vs.sort(key=lambda v: (KORDER.get(v["kind"], 9), -len(v.get("features", [])), v["name"]))
    by_area = {aid: [v for v in vs if WARD_AREA.get(v["ward"], ("",))[0] == aid] for aid, _, _ in AREAS}
    pro = sum(1 for v in vs if v["kind"] == "ポーカー専門")
    area_items = sorted([(an, len(by_area[aid]), aid) for aid, an, _ in AREAS], key=lambda x: -x[1])
    feat_items = [(l, sum(1 for v in vs if k in v.get("features", [])), k) for k, l, _ in FEATS]
    groups = "".join(f'<section class="group" id="{aid}"><h2>{an}<span class="muted">（{len(by_area[aid])} 店）</span></h2>'
                     
                     f'<div class="vgrid">{"".join(venue_card(v) for v in by_area[aid])}</div></section>' for aid, an, ws in AREAS if by_area[aid])
    lead_names = "、".join(html.escape(l["name"]) for l in d["leads"] if l.get("in_23wards"))
    fcounts = {k: sum(1 for v in vs if k in v.get("features", [])) for k, _, _ in FEATS}
    area_links = area_pages(paths, vs)
    body = f"""<h1>東京のポーカー店ガイド</h1>
<p class="lead">23 区の {len(vs)} 店を、講習・トーナメント・大会の予選など<strong>ポーカーならではの特徴</strong>で探せます。</p>
<div class="stats"><div><b>{len(vs)}</b><span>店</span></div><div><b>{pro}</b><span>専門店</span></div><div><b>{fcounts["lesson"]}</b><span>講習あり</span></div><div><b>{fcounts["tournament"]}</b><span>大会あり</span></div></div>
{ward_map(vs)}
<h2 class="h-small">駅から探す</h2>{area_links}
{filter_ui(counts=fcounts)}{groups}
<p class="muted small note">確認日 {d['checked_on']}。来店前に店の公式情報を確認してください。<a href="/owners/">店主の方へ（掲載・訂正は無料）</a></p>"""
    paths.append(page("/tokyo/", "東京のポーカー店ガイド", f"東京 23 区のアミューズメントポーカーの店 {len(vs)} 店を、初心者講習、トーナメント、リングゲーム、大会の予選、飲み放題、禁煙などの特徴で探せます。", body))
    by = {}
    for v in vs: by.setdefault(v["ward"], []).append(v)
    for w in [w for w in WARDS if w in by]:
        fi = [(l, sum(1 for v in by[w] if k in v.get("features", [])), k) for k, l, _ in FEATS]
        b = f"""<p class="crumb"><a href="/tokyo/">東京のポーカー店ガイド</a> › {w}</p><h1>{w}のポーカー店</h1>
<p class="lead">{len(by[w])} 店。特徴で絞り込めます。</p>
{filter_ui(show_area=False, counts={k: sum(1 for v in by[w] if k in v.get("features", [])) for k, _, _ in FEATS})}<section class="group"><div class="vgrid">{"".join(venue_card(v) for v in by[w])}</div></section>"""
        hint = TOKYO_WARD_HINT.get(w)
        paths.append(page(f"/tokyo/{WARDS[w]}/", f"{w}{'（' + hint + '）' if hint else ''}のポーカー店（{len(by[w])}店）", f"{w}のアミューズメントポーカーの店 {len(by[w])} 店。初心者講習、トーナメント、リングゲーム、飲み放題、禁煙などの特徴と場所。", b, venue_jsonld(by[w]), noindex=thin_list(by[w])))


FX = json.loads((ROOT / "data/fx.json").read_text())


def yen_text(buyin):
    m = re.match(r"([A-Z]{3})\s*([\d,]+)", buyin or "")
    if not m or m.group(1) not in FX["per_jpy"]: return ""
    cur, amt = m.group(1), int(m.group(2).replace(",", ""))
    yen = amt / FX["per_jpy"][cur]
    rate = 1 / FX["per_jpy"][cur]
    r = f"{rate:,.0f}" if rate >= 10 else (f"{rate:.2f}" if rate >= 0.1 else f"{rate:.3f}")
    amount = f"{yen / 1e8:.1f} 億円" if yen >= 1e8 else (f"{yen / 1e4:,.0f} 万円" if yen >= 1e6 else f"{round(yen, -3):,.0f} 円")
    return f"約 {amount}（1 {cur} = {r} 円で換算。{FX['source']}、{FX['date']}）"


ENTRY_LINKS = {  # 入国の手続きの公式サイト（政府が運営するもの）
    "KR": [("K-ETA（電子渡航認証）", "https://www.k-eta.go.kr/"), ("e-Arrival Card（電子入国申告書）", "https://www.e-arrivalcard.go.kr/")],
    "TW": [("TWAC（オンライン入国カード）", "https://twac.immigration.gov.tw/")],
    "PH": [("eTravel", "https://etravel.gov.ph/")],
    "US": [("ESTA（電子渡航認証）", "https://esta.cbp.dhs.gov/")],
    "KH": [("e-Visa（カンボジア政府）", "https://www.evisa.gov.kh/")],
    "DO": [("e-Ticket（ドミニカ共和国の出入国申告）", "https://eticket.migracion.gob.do/")],
    "FR": [("EES／ETIAS（EU の公式案内）", "https://travel-europe.europa.eu/")],
}
JAPAN_INFO_UNTIL = "2027-02-28"  # この日までに始まる大会に「日本から行く人へ」を出す


def japan_html(e):
    if e["start"] > JAPAN_INFO_UNTIL or (e.get("end") or e["start"]) < TODAY[:len(e.get("end") or e["start"])]: return ""
    items = [f'<li>{html.escape(n["text"])}<span class="muted small">（出典：<a href="{n["url"]}" rel="noopener">{html.escape(n["source_name"])}</a>、{n["checked_on"]} 確認）</span></li>' for n in e.get("japan_notes", [])]
    links = ENTRY_LINKS.get(e["country"])
    if links:
        items.append("<li>入国の手続きは政府の公式サイトで：" + "、".join(f'<a href="{u}" rel="noopener">{html.escape(t)}</a>' for t, u in links)
                     + '。料金を取る代行サイトと間違えないよう、アドレスを確かめてから使う。</li>')
    pr = e.get("prev_results")
    prev = ""
    if pr:
        rows = [("大会", pr.get("edition")), ("イベント", pr.get("event")), ("エントリー数", f'{pr["entries"]:,}' if pr.get("entries") else None),
                ("賞金総額", pr.get("prize_pool")), ("円換算（目安）", yen_text(pr.get("prize_pool")) if pr.get("prize_pool") else None),
                ("優勝者", pr.get("winner")), ("優勝賞金", pr.get("first_prize"))]
        dl = "".join(f"<dt>{k}</dt><dd>{html.escape(str(v))}</dd>" for k, v in rows if v)
        prev = (f'<h3>前回の結果（規模の目安）</h3><div class="evsum"><dl>{dl}</dl><p class="muted small">出典：{html.escape(pr["source_name"])}（{pr["checked_on"]} 確認）。'
                '主催者や会場のサイトにはリンクしていません。</p></div>')
    if not items and not prev: return ""
    return "<h2>日本から行く人へ（出典付き）</h2>" + (f"<ul>{''.join(items)}</ul>" if items else "") + prev


WD = "月火水木金土日"


def jdate(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.month}/{d.day}（{WD[d.weekday()]}）"


def festival_html(e):
    """主催者が発表した大会の中身（主なイベント、メインの日程、参加の条件）と、そこから計算した日程の目安"""
    f = e.get("festival")
    if not f: return ""
    rows = "".join(f'<tr><td>{jdate(dt)}</td><td>{html.escape(nm)}</td><td>{html.escape(bi)}'
                   + (f'<br><span class="muted small">{yen_text(bi).split("（")[0]}</span>' if yen_text(bi) else "")
                   + f'</td><td>{html.escape(gt)}</td></tr>' for dt, nm, bi, gt in f["highlights"])
    plan = []
    m = f.get("main")
    if m:
        fl = m["flights"]
        if len(fl) > 1:
            plan.append(f"メインイベントのスタートの回（フライト）は {jdate(fl[0])}〜{jdate(fl[-1])}。どれか 1 回に出ればよいので、最後の回に出るなら前日の {jdate((datetime.date.fromisoformat(fl[-1]) - datetime.timedelta(days=1)).isoformat())} までに現地に着いていれば間に合う。")
        else:
            plan.append(f"メインイベントは {jdate(fl[0])} に始まる。")
        plan.append(f"決勝まで残ると {jdate(m['final'])} まで続く。帰りの便は、その翌日以降にすると勝ち残ったときに慌てずに済む。")
        if m.get("fee"):
            pct = m["fee"] / m["buyin"] * 100
            plan.append(f"メインの参加費 {m['cur']} {m['buyin']:,} のうち {m['cur']} {m['fee']:,}（約 {pct:.0f}%）は運営の手数料で、賞金には回らない（主催者の内訳による）。")
    req = "".join(f"<li>{html.escape(r)}</li>" for r in f.get("requirements", []))
    return (f'<h2>大会の中身（主催者の発表）</h2><p>{html.escape(f["summary"])}</p>'
            f'<h3>主なイベント</h3><div class="tablewrap"><table><thead><tr><th>開始日</th><th>イベント</th><th>参加費</th><th>保証額</th></tr></thead><tbody>{rows}</tbody></table></div>'
            + (f'<h3>日本から行く場合の日程の目安</h3><ul>{"".join(f"<li>{html.escape(p)}</li>" for p in plan)}</ul>' if plan else "")
            + (f"<h3>参加の条件</h3><ul>{req}</ul>" if req else "")
            + f'<p class="muted small">出典：{html.escape(f["source_name"])}（{f["checked_on"]} 確認）。日程と参加費は変わることがあるため、出発前に主催者の発表を確かめてください。円換算は目安。主催者のサイトにはリンクしていません。</p>')


def results_html(e):
    """主催者が発表した結果。公式発表が無ければ何も出さない"""
    r = e.get("results")
    if not r: return ""
    rows = [("イベント", r.get("event")), ("エントリー数", f'{r["entries"]:,}' if r.get("entries") else None),
            ("賞金総額", r.get("prize_pool")), ("円換算（目安）", yen_text(r.get("prize_pool")) if r.get("prize_pool") else None),
            ("優勝者", r.get("winner")), ("優勝賞金", r.get("first_prize"))]
    dl = "".join(f"<dt>{k}</dt><dd>{html.escape(str(v))}</dd>" for k, v in rows if v)
    return (f'<h2>結果（メインイベント）</h2><div class="evsum"><dl>{dl}</dl>'
            f'<p class="muted small">出典：{html.escape(r["source_name"])}（{r["checked_on"]} 確認）。主催者のサイトにはリンクしていません。</p></div>')


def event_pages(paths, evs, checked):
    byname = {x["name"]: x for x in evs}
    for e in evs:
        if e["name"] in REDIRECTED: continue  # 次回のページへ 301 で転送する
        label, cls = STATUS[e["status"]]
        reg = region_of(e); cname = COUNTRY[e["country"]][0]
        rows = [("日程", fmt_date(e)), ("場所", " / ".join(x for x in [cname, e.get("city"), e.get("venue")] if x)),
                ("メインの参加費", e.get("main_buyin") or "未発表または未確認")]
        yt = yen_text(e.get("main_buyin"))
        if yt: rows.append(("円換算（目安）", yt))
        dl = "".join(f"<dt>{k}</dt><dd>{html.escape(v)}</dd>" for k, v in rows)
        memo = f'<p class="muted small">{html.escape(e["memo"])}</p>' if e.get("memo") else ""
        brief = REGION_BRIEF.get(reg) or COUNTRY_BRIEF.get(e["country"])
        brief_html = ("<ul>" + "".join(f"<li>{html.escape(b)}</li>" for b in brief) + "</ul>") if brief else "<p>入国の条件は、外務省の海外安全ホームページと渡航先の政府の案内で確認してください。</p>"
        guide = f'<a href="{guide_href(e)}">{REGIONS[reg][0] if reg else "共通"}のガイド</a>'
        same = [x for x in evs if region_of(x) == reg and x is not e and reg] if reg else []
        same_html = "".join(f'<li><a href="/events/{event_slug(x)}/">{html.escape(x["name"])}</a>（{fmt_date(x)}）</li>' for x in same[:8])
        caution = {"official": "主催者の発表で確認した情報です。", "third_party": "第三者の一覧にだけ載っている情報です。参加を決める前に、主催者の発表を確認してください。",
                   "expected": "まだ発表されていません。例年の時期から見込みを載せています。", "conflict": "情報源によって内容が食い違っています（中止の情報など）。主催者の発表を必ず確認してください。"}[e["status"]]
        tour = tour_of(e)
        ended = len(e.get("end") or "") == 10 and e["end"] < TODAY
        nxt = None
        if ended and tour:
            cands = [x for x in evs if tour_of(x) == tour and (x.get("end") or x["start"]) >= TODAY]
            pre = " ".join(e["name"].lower().split()[:2])
            nxt = next((x for x in cands if x["name"].lower().startswith(pre)), cands[0] if cands else None)
        banner = ""
        if ended:
            banner = '<p class="callout"><b>この大会は終了しました。</b>' + (f' 次の開催：<a href="/events/{event_slug(nxt)}/">{html.escape(nxt["name"])}</a>（{fmt_date(nxt)}）' if nxt else "") + "</p>"
        cal = ""
        if len(e["start"]) == 10:
            import urllib.parse as _up
            end_excl = (datetime.date.fromisoformat(e.get("end") or e["start"]) + datetime.timedelta(days=1)).strftime("%Y%m%d")
            q = _up.urlencode({"action": "TEMPLATE", "text": e["name"], "dates": e["start"].replace("-", "") + "/" + end_excl,
                               "details": f"{BASE_URL}/events/{event_slug(e)}/（ポーカー旅）", "location": ", ".join(x for x in [e.get("venue"), e.get("city"), COUNTRY[e["country"]][0]] if x)})
            cal = f'<p><a class="btn" href="https://calendar.google.com/calendar/render?{html.escape(q)}" rel="nofollow noopener" target="_blank">Google カレンダーに追加</a></p>'
        tour_link = f'<p class="muted small">ツアー：<a href="/tours/{tour[0]}/">{tour[1]}の日程一覧</a></p>' if tour else ""
        sib = byname.get(e.get("sibling") or "")
        month = f'{int(e["start"][5:7])}月' if len(e["start"]) >= 7 else ""
        sib_html = (f'<p class="callout">この大会は<b>{e["start"][:4]}年{month}開催</b>です。名前の似た別の大会：'
                    f'<a href="/events/{event_slug(sib)}/">{html.escape(sib["name"])}</a>（{fmt_date(sib)}）</p>') if sib else ""
        body = f"""<p class="crumb"><a href="/">世界の大会</a> › {html.escape(cname)}</p>
<h1>{html.escape(e["name"])}{"（" + month + "）" if sib else ""}</h1>{banner}{sib_html}{tour_link}
<div class="evsum"><dl>{dl}</dl>{cal if not ended else ""}<p><span class="badge {cls}">{label}</span> <span class="muted small">{caution}出典：{html.escape(e.get("source_name", ""))}（{checked} 確認）</span></p>{memo}</div>
{results_html(e)}{festival_html(e)}{japan_html(e)}{'<p class="callout">この大会での日本人の実績：<a href="' + JP_PATH + '">日本人プレイヤーの海外大会実績</a></p>' if e['name'] in JP_LINKED else ''}
<h2>この大会に行く前に</h2>{brief_html}
{'<p class="callout"><a href="/guide/wsop/"><b>WSOP に出るまでの手順</b>（ESTA、ITIN、現金の申告、源泉徴収）→</a></p>' if "WSOP" in e["name"] else ""}
<p>詳しくは{guide}と<a href="/guide/common/">共通チェックリスト</a>（印を付けて使えます）を見てください。初めての人は<a href="/guide/first-time/">初めての海外ポーカー大会</a>から。</p>
<p class="muted small">オンラインでの予選や、お金を賭けるオンラインポーカーは、日本から参加すると違法です（<a href="/guide/legal-faq/">ポーカーは違法？遊び方ごとの早見表</a>）。このサイトはこれらを案内しません。</p>
{affiliate_block(f"region:{reg}") if reg else ""}
{f"<h2>同じ地域のほかの大会</h2><ul>{same_html}</ul>" if same_html else ""}"""
        place = CITY_ALIAS.get(e.get("city") or "", e.get("city") or "")
        kana = kana_of(e["name"])
        where = cname + ("・" + place if place and place != cname else "")
        ttl = f'{e["name"]}{"（" + month + "開催）" if sib else ""}{"（" + kana + "）" if kana and not sib and kana not in place and "（" not in e["name"] else ""} 日程 {short_date(e)}｜{where}'
        buy = f'メインの参加費 {e["main_buyin"]}。' if e.get("main_buyin") else ""
        desc = f'{e["name"]}は{fmt_date(e)}、{where}で開催（{label}）。{buy}日本から参加する前に確認すること（入国、お金、税金）も掲載。'
        if e.get("results"):
            r = e["results"]
            desc = f'{e["name"]}（{fmt_date(e)}、{where}）の結果：エントリー {r["entries"]:,}、賞金総額 {r["prize_pool"]}、優勝 {r["winner"]}。出典と確認日付き。'
            ttl = f'{e["name"]} 結果（優勝者・エントリー数・賞金総額）｜{where}'
        paths.append(page(f"/events/{event_slug(e)}/", ttl, desc, body, jsonld([e]), noindex=ended and not e.get("results")))


OSAKA_WARDS = {"北区": "kita", "都島区": "miyakojima", "福島区": "fukushima", "此花区": "konohana", "中央区": "chuo", "西区": "nishi", "港区": "minato",
    "大正区": "taisho", "天王寺区": "tennoji", "浪速区": "naniwa", "西淀川区": "nishiyodogawa", "淀川区": "yodogawa", "東淀川区": "higashiyodogawa",
    "東成区": "higashinari", "生野区": "ikuno", "旭区": "asahi", "城東区": "joto", "鶴見区": "tsurumi", "阿倍野区": "abeno", "住之江区": "suminoe",
    "住吉区": "sumiyoshi", "東住吉区": "higashisumiyoshi", "平野区": "hirano", "西成区": "nishinari"}
OSAKA_HUBS = [
    ("umeda", "梅田・北新地", 34.7025, 135.4959, ["梅田", "北新地", "曽根崎", "umeda"]),
    ("namba", "難波・心斎橋", 34.6687, 135.5013, ["難波", "なんば", "心斎橋", "周防町", "日本橋", "namba", "shinsaibashi"]),
    ("tennoji", "天王寺・阿倍野", 34.6466, 135.5133, ["天王寺", "阿倍野", "あべの"]),
    ("kyobashi", "京橋", 34.6967, 135.5340, ["京橋"]),
    ("juso", "十三", 34.7213, 135.4851, ["十三", "juso"]),
    ("fukushima", "福島", 34.6973, 135.4848, ["福島"]),
]


def osaka_pages(paths):
    import math
    d = json.loads((ROOT / "data/osaka_venues.json").read_text())
    KORDER = {"ポーカー専門": 0, "カジノバー（ポーカーを含む）": 1, "ポーカーも遊べるバー": 2, "レンタルスペース": 3, "要確認": 4}
    vs = sorted(d["venues"], key=lambda v: (KORDER.get(v["kind"], 9), -len(v.get("features", [])), v["name"]))
    def hub(v):
        if v.get("lat"):
            b = min(OSAKA_HUBS, key=lambda h: math.dist((h[2], h[3] * 0.82), (v["lat"], v["lng"] * 0.82)))
            if math.dist((b[2], b[3] * 0.82), (v["lat"], v["lng"] * 0.82)) < 0.012: return b
        n = v["name"].lower()
        return next((h for h in OSAKA_HUBS if any(k.lower() in n for k in h[4])), None)
    byhub = {}
    for v in vs:
        h = hub(v)
        if h: byhub.setdefault(h[0], (h, []))[1].append(v)
    chips = []
    for slug, (h, lst) in sorted(byhub.items(), key=lambda x: -len(x[1][1])):
        if len(lst) < 3: continue
        chips.append(f'<a class="areachip" href="/osaka/area/{slug}/">{h[1]}<span class="cnt">{len(lst)}</span></a>')
        fi = {k: sum(1 for v in lst if k in v.get("features", [])) for k, _, _ in FEATS}
        b = f"""<p class="crumb"><a href="/osaka/">大阪のポーカー店ガイド</a> › {h[1]}</p><h1>{h[1]}のポーカー店</h1>
<p class="lead">{h[1]}の周辺にあるアミューズメントポーカーの店 {len(lst)} 店。</p>
{filter_ui(show_area=False, counts=fi)}<section class="group"><div class="vgrid">{"".join(venue_card(v) for v in lst)}</div></section>"""
        paths.append(page(f"/osaka/area/{slug}/", f"{h[1]}のポーカー店（{len(lst)}店）", f"大阪・{h[1]}周辺のアミューズメントポーカーの店 {len(lst)} 店。初心者講習、トーナメント、リングゲームなどの特徴と場所。", b, venue_jsonld(lst), noindex=thin_list(lst)))
    byw = {}
    for v in vs: byw.setdefault(v["ward"], []).append(v)
    for w, lst in byw.items():
        if w not in OSAKA_WARDS: continue
        fi = {k: sum(1 for v in lst if k in v.get("features", [])) for k, _, _ in FEATS}
        b = f"""<p class="crumb"><a href="/osaka/">大阪のポーカー店ガイド</a> › {w}</p><h1>大阪市{w}のポーカー店</h1><p class="lead">{len(lst)} 店。特徴で絞り込めます。</p>
{filter_ui(show_area=False, counts=fi)}<section class="group"><div class="vgrid">{"".join(venue_card(v) for v in lst)}</div></section>"""
        hint = OSAKA_WARD_HINT.get(w)
        paths.append(page(f"/osaka/{OSAKA_WARDS[w]}/", f"大阪市{w}{'（' + hint + '）' if hint else ''}のポーカー店（{len(lst)}店）", f"大阪市{w}のアミューズメントポーカーの店 {len(lst)} 店。特徴と場所。", b, venue_jsonld(lst), noindex=thin_list(lst)))
    fc = {k: sum(1 for v in vs if k in v.get("features", [])) for k, _, _ in FEATS}
    groups = "".join(f'<section class="group"><h2><a href="/osaka/{OSAKA_WARDS[w]}/">{w}</a><span class="muted">（{len(byw[w])} 店）</span></h2><div class="vgrid">{"".join(venue_card(v) for v in byw[w])}</div></section>'
                     for w in sorted(byw, key=lambda w: -len(byw[w])) if w in OSAKA_WARDS)
    pro = sum(1 for v in vs if v["kind"] == "ポーカー専門")
    body = f"""<p class="crumb"><a href="/japan/">日本の店</a> › 大阪</p><h1>大阪のポーカー店ガイド</h1>
<p class="lead">大阪市の {len(vs)} 店を、講習・トーナメント・大会の予選など<strong>ポーカーならではの特徴</strong>で探せます。</p>
<div class="stats"><div><b>{len(vs)}</b><span>店</span></div><div><b>{pro}</b><span>専門店</span></div><div><b>{fc["lesson"]}</b><span>講習あり</span></div><div><b>{fc["tournament"]}</b><span>大会あり</span></div></div>
{ward_map(vs, "data/osaka_wards_svg.json", OSAKA_WARDS, "/osaka/", "大阪市")}
<h2 class="h-small">駅から探す</h2><div class="areachips">{"".join(chips)}</div>
{filter_ui(show_area=False, counts=fc)}{groups}
<p class="muted small note">確認日 {d['checked_on']}。来店前に店の公式情報を確認してください。<a href="/owners/">店主の方へ（掲載・訂正は無料）</a></p>"""
    paths.append(page("/osaka/", "大阪のポーカー店ガイド", f"大阪市のアミューズメントポーカーの店 {len(vs)} 店を、初心者講習、トーナメント、リングゲーム、大会の予選、飲み放題、禁煙などの特徴で探せます。", body))
    return len(vs)


def japan_page(paths, tokyo_n, osaka_n):
    body = f"""<h1>日本のポーカー店</h1><p class="lead">国内のアミューズメントポーカーの店を、地域ごとに特徴で探せます。</p>
<div class="dests"><a class="dest jp" href="/tokyo/"><b>東京</b><span>23 区の {tokyo_n} 店</span></a><a class="dest jp" href="/osaka/"><b>大阪</b><span>大阪市の {osaka_n} 店</span></a></div>
<p class="muted small">国内では、換金や、参加費をもとに現金の賞金が出る大会は扱いません（<a href="/legal/">法律と掲載ルール</a>）。</p>"""
    paths.append(page("/japan/", "日本のポーカー店（東京・大阪）", "東京と大阪のアミューズメントポーカーの店を、初心者講習やトーナメントなどの特徴で探せるガイド。", body))


def tour_pages(paths, evs, checked):
    for slug, label, ttl, _ in TOURS:
        lst = [e for e in evs if tour_of(e) and tour_of(e)[0] == slug]
        if not lst: continue
        up = [e for e in lst if (e.get("end") or e["start"]) >= TODAY[:len(e.get("end") or e["start"])]]
        past = [e for e in lst if e not in up and e["name"] not in REDIRECTED]
        body = f"""<p class="crumb"><a href="/">世界の大会</a> › ツアー</p><h1>{html.escape(label)}の日程一覧</h1>
<p class="lead">{html.escape(label)}の今後の大会 {len(up)} 件。日程、場所、メインの参加費と確かさ（公式発表・第三者情報・見込み）を、確認日 {checked} の時点でまとめています。</p>
<div class="evcards">{"".join(EVCARD(e) for e in up)}</div>
<h2>一覧</h2>{events_table(up)}
{"<h2>終わった大会</h2><ul>" + "".join(f'<li><a href="/events/{event_slug(e)}/">{html.escape(e["name"])}</a>（{fmt_date(e)}）</li>' for e in past) + "</ul>" if past else ""}
<p class="muted small">オンラインでの予選や、お金を賭けるオンラインポーカーは、日本から参加すると違法です（<a href="/guide/legal-faq/">ポーカーは違法？遊び方ごとの早見表</a>）。このサイトはこれらを案内しません。</p>"""
        desc = f"{label}の今後の大会 {len(up)} 件の日程・場所・参加費の一覧。日本から参加する前の準備（入国、お金、税金）へのリンク付き。"
        paths.append(page(f"/tours/{slug}/", ttl, desc, body, jsonld(up)))


def venue_pages(paths, cities):
    for city, prefix, vs, hint in cities:
        for v in vs:
            sl = VENUE_SLUGS.get((v["name"], v["ward"]))
            if not sl: continue
            kind = KIND_SHORT.get(v["kind"], v["kind"])
            area = (hint or {}).get(v["ward"], "")
            feats = [FEAT_LABEL[f] for f, _, _ in FEATS if f in v.get("features", [])]
            near = sorted([x for x in vs if x is not v and x["ward"] == v["ward"] and x["kind"] != "要確認"],
                          key=lambda x: (VENUE_SLUGS.get((x["name"], x["ward"])) is None, x["name"]))[:6]
            rows = [("種類", kind), ("場所", v.get("address", "")), ("行き方", v.get("access", "")), ("営業時間", v.get("hours", "")),
                    ("定休日", v.get("closed", "")), ("たばこ", v.get("smoking", "")), ("卓の数", f'{v["tables"]} 卓（公式サイトの記載）' if v.get("tables") else "")]
            dl = "".join(f"<dt>{k}</dt><dd>{html.escape(x)}</dd>" for k, x in rows if x)
            ward_url = f'{prefix}{(WARDS if prefix == "/tokyo/" else OSAKA_WARDS)[v["ward"]]}/' if v["ward"] in (WARDS if prefix == "/tokyo/" else OSAKA_WARDS) else prefix
            card = venue_card(v)
            body = f"""<p class="crumb"><a href="{prefix}">{city}のポーカー店</a> › <a href="{ward_url}">{v["ward"]}</a></p>
<h1>{html.escape(v["name"])}</h1><p class="lead">{city}・{v["ward"]}{"（" + area + "）" if area else ""}の{kind}。{"特徴：" + "、".join(feats) + "。" if feats else ""}</p>
<div class="evsum"><dl>{dl}</dl></div>
<h2>地図・公式情報・出典</h2>{card}
<p class="muted small">掲載内容は確認日時点のものです。来店前に、店の公式情報で最新の営業状況を確認してください。店主の方は<a href="/contact/">掲載内容の訂正を無料で受け付けます</a>。</p>
{"<h2>" + v["ward"] + "のほかの店</h2><ul>" + "".join(f'<li>{venue_title_html(x)}（{KIND_SHORT.get(x["kind"], x["kind"])}）</li>' for x in near) + "</ul>" if near else ""}
<p><a href="{ward_url}">{v["ward"]}のポーカー店の一覧へ</a></p>"""
            ttl = f'{v["name"]}｜{v["ward"]}{"（" + area.split("・")[0] + "）" if area else ""}のポーカー店（営業時間・特徴）'
            desc = f'{city}{v["ward"]}の{kind}「{v["name"]}」の場所、営業時間、{("、".join(feats[:3]) + "などの特徴") if feats else "特徴"}。出典と確認日付き。'
            paths.append(page(f"/venues/{sl}/", ttl, desc, body, venue_jsonld([v]), noindex=True))  # 12/29：店のページはすべて noindex,follow（リンクは残す）


def calendar_page(paths, evs, checked):
    up = [e for e in evs if (e.get("end") or e["start"]) >= TODAY[:len(e.get("end") or e["start"])]]
    months = {}
    for e in up: months.setdefault(e["start"][:7], []).append(e)
    nav = "".join(f'<a class="areachip" href="#m{m}">{int(m[:4])}年{int(m[5:7])}月<span class="cnt">{len(v)}</span></a>' for m, v in sorted(months.items()))
    secs = "".join(f'<section id="m{m}"><h2>{int(m[:4])}年{int(m[5:7])}月のポーカー大会（{len(v)}件）</h2><div class="evcards">{"".join(EVCARD(e) for e in v)}</div></section>'
                   for m, v in sorted(months.items()))
    years = sorted({m[:4] for m in months})
    body = f"""<p class="crumb"><a href="/">世界の大会</a> › カレンダー</p><h1>ポーカー大会カレンダー {"〜".join([years[0], years[-1]]) if len(years) > 1 else years[0]}</h1>
<p class="lead">世界のポーカー大会 {len(up)} 件を、開始月ごとに並べました。確認日 {checked}。「公式発表」以外は、参加前に主催者の発表を確認してください。</p>
<div class="areachips">{nav}</div>{secs}
<p class="muted small">オンラインでの予選や、お金を賭けるオンラインポーカーは、日本から参加すると違法です（<a href="/guide/legal-faq/">ポーカーは違法？</a>）。このサイトはこれらを案内しません。</p>"""
    paths.append(page("/calendar/", f"ポーカー大会カレンダー 2027（月別の日程一覧・海外）", f"WSOP、APT、EPT、WPT、マニラなど世界のポーカー大会 {len(up)} 件を月別に並べたカレンダー。日程、場所、確かさ付き。", body, jsonld(up)))


JP = json.loads((ROOT / "data/japanese_players.json").read_text())
JP_PATH = "/guide/japanese-players/"
JP_LINKED = {n for t in JP["trends"] for n in t["event_names"]}  # 日本人の実績がある大会のページだけ、このページへリンクする


def jp_rows(rows):
    tr = "".join(f'<tr><td>{x["year"]}</td><td>{html.escape(x["series"])}</td><td>{html.escape(x["event"])}'
                 + (f'<br><small class="muted">{html.escape(x["note"])}</small>' if x.get("note") else "")
                 + f'</td><td>{html.escape(x["player"])}</td><td>{x["place"]} 位</td><td>{x["entries"]:,}</td><td>{html.escape(x["prize"])}</td>'
                 f'<td><small>{html.escape(x["source_name"])}（{x["checked_on"]} 確認）</small></td></tr>' for x in rows)
    return ('<div class="tablewrap"><table class="events"><thead><tr><th>年</th><th>大会</th><th>イベント</th><th>選手</th><th>順位</th>'
            f'<th>エントリー</th><th>賞金</th><th>出典</th></tr></thead><tbody>{tr}</tbody></table></div>')


def japanese_players_page(paths, evs):
    byname = {e["name"]: e for e in evs}
    br, me = JP["bracelets"], JP["main_events"]
    players = sorted({x["player"] for x in br})
    def trend(t):
        links = "".join(f' <a href="/events/{event_slug(byname[n])}/">{html.escape(n)}の日程</a>' for n in t["event_names"] if n in byname)
        return f'<h3>{html.escape(t["name"])}</h3><p>{html.escape(t["text"])}{(" →" + links) if links else ""}</p>'
    body = f"""<p class="crumb"><a href="/guide/">遠征ガイド</a> › 日本人プレイヤーの海外大会実績</p>
<h1>日本人ポーカープレイヤーの海外大会実績</h1><p class="checked">最終確認日：{JP["checked_on"]}</p>
<p>海外のライブ大会で、日本人が WSOP のブレスレットを取ったイベントと、主な国際大会のメインイベントでの上位入賞を、主催者の公式発表で確かめられたものだけ一覧にしました。選手は主催者の発表のとおりの名前（ローマ字）で載せています。</p>
<ul><li>WSOP のブレスレット：{len(br)} 本（{len(players)} 人）</li><li>メインイベントの上位入賞：{len(me)} 件</li></ul>
<h2>WSOP のブレスレットを取った日本人</h2>
<p class="muted small">ブレスレットは WSOP の各イベントの優勝者に贈られます。オンラインのイベントは載せていません。</p>{jp_rows(br)}
<h2>主な国際大会のメインイベントでの上位入賞</h2>
<p class="muted small">APT は優勝と決勝卓、WSOP のメインイベント（参加費 $10,000）はその年の日本人の最上位です。</p>{jp_rows(me)}
<h2>大会ごとの傾向</h2>{"".join(trend(t) for t in JP["trends"])}
<h2>載せ方</h2><ul>
<li>出典は主催者（WSOP、APT）の公式発表だけです。報道サイトにしか数字が無いもの、確かめられないものは載せていません。主催者のサイトにはリンクしていません。</li>
<li>国は主催者の結果の表示に従っています。</li>
<li>オンラインポーカー・オンラインカジノの結果、日本国内の大会は載せていません。</li>
<li>賞金は主催者の発表の通貨のままです（為替が年ごとに違うため円換算はしていません）。</li>
<li>載っていない実績や誤りに気づいたら<a href="/contact/">お問い合わせ</a>から知らせてください。</li></ul>
<p>これから海外の大会に出るなら：<a href="/guide/first-time/">初めての海外ポーカー大会</a>・<a href="/guide/wsop/">WSOP に出るまでの手順</a>・<a href="/calendar/">大会カレンダー</a></p>"""
    paths.append(page(JP_PATH, "日本人ポーカープレイヤーの海外大会実績｜WSOP・APT・EPT",
                      f"日本人の WSOP ブレスレット {len(br)} 本と、APT などのメインイベントでの上位入賞を、大会・年・順位・賞金で一覧に。出典は主催者の公式発表だけ。大会ごとの日本人の傾向も。",
                      body))


def guide_cards():
    items = ['<li><a href="/guide/first-time/">初めての海外ポーカー大会</a><br><small>行き先選びから帰国までの手順</small></li>',
             '<li><a href="/guide/wsop/">WSOP に出るまでの手順</a><br><small>ESTA、ITIN、現金の申告、源泉徴収</small></li>',
             '<li><a href="/guide/common/">共通チェックリスト</a><br><small>渡航前、お金、参加登録、入賞後、帰国後</small></li>',
             '<li><a href="/guide/legal-faq/">ポーカーは違法？</a><br><small>アミューズメント、オンライン、海外の大会の違い</small></li>',
             '<li><a href="/guide/japanese-players/">日本人プレイヤーの海外大会実績</a><br><small>WSOP のブレスレット、APT のメインイベント</small></li>']
    for code, (name, slug) in REGIONS.items():
        items.append(f'<li><a href="/guide/{slug}/">{name}</a><br><small>入国、会場、お金、今後の大会</small></li>')
    return f'<ul class="cards">{"".join(items)}</ul>'


if __name__ == "__main__":
    main()
