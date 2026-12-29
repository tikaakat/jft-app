# ポーカー記録（poker_log）

アミューズメントポーカーの大会の記録アプリ。第 1 段の最初の版（docs/ROADMAP.md の 4 章）。
凍結中の JFT アプリ（リポジトリ直下）とは**別のフォルダ**で、依存も設定も共有しない。

## できること（最初の版）
- **記録**：店、日付、大会の名前、参加費、リバイ（回数×料金）、アドオン（回数×料金）、順位、参加人数、獲得したポイント・参加権・賞品、メモ。合計は自動で出る。順位 > 参加人数は保存しない。
- **店**：ポーカー旅の東京・大阪の店（`assets/venues.json`、244 店）から探して★で「ふだん使う店」に。記録した店は自動で入る。一覧に無い店は自分で足せる。
- **集計**：月別・店別に、回数、払った額、1 回あたり、最高順位、平均の順位（上位何%）、上位 10% 以内の回数、ポイント、参加権、賞品。
- **有料版の枠**：`lib/pro.dart` の `Entitlements`。今は常に無料版。CSV の書き出しだけ有料版の機能として鍵をかけてある（課金は未実装）。
- **非公開**：記録は端末の中（SharedPreferences）だけ。通信はしない。設定から全部消せる。

## 構成
- `lib/models.dart` 記録と店の形 / `lib/store.dart` 保存 / `lib/stats.dart` 集計（純粋な関数）/ `lib/pro.dart` 有料版の枠 / `lib/screens/` 画面
- `tool/make_venues.py` ポーカー旅のデータから `assets/venues.json` を作る（名前・都市・区・住所だけ。閉業は除く）

## 確かめ方
```
cd poker_log
flutter pub get
flutter analyze
flutter test
python3 tool/make_venues.py   # 店の一覧を更新するとき（リポジトリ直下から実行してもよい）
```
Flutter 3.50（Material は `material_ui` パッケージ）。iPhone 向けのビルドは Mac か Codemagic が要る。
