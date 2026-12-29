# jft-app

- `poker/`：ポーカー旅（https://pokertabi.com）の静的サイト。`poker/build.py` で生成し、main に push すると Cloudflare が公開する。
  - 確かめ方：`cd poker && python3.11 -c "import ast;ast.parse(open('build.py').read())" && python3 build.py && python3 check_links.py`
  - 公開後：`python3 indexnow.py`（中身の変わったページを IndexNow に送る）
- Flutter の JFT アプリ（リポジトリ直下のほかのファイル）は凍結中。

## 一時的なもの（期限つき）
- **`/sitemap-noindex.xml`（2026-12-29 追加）**：noindex のページだけを並べた一時サイトマップ。Google に noindex を早く読み直させるためのもの。lastmod は noindex にした日（`poker/data/noindex_since.json`）。
  - **2027 年 1 月 26 日〜2 月 9 日（追加から 4〜6 週間後）に外す。**外すときは `build.py` の sitemap-noindex を作る部分と、robots.txt の `Sitemap: …/sitemap-noindex.xml` の行を消し、Search Console からもこのサイトマップを削除する（Search Console の作業は運営者が行う）。
  - メインの `sitemap.xml` には noindex のページを入れない。
