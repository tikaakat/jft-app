import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:poker_log/models.dart';
import 'package:poker_log/stats.dart';
import 'package:poker_log/store.dart';

Entry e(String id, String date, String venue, {int fee = 3000, int rebuys = 0, int rebuyFee = 0, int addons = 0, int addonFee = 0, int? rank, int? entrants, int points = 0, String ticket = '', String prize = ''}) =>
    Entry(id: id, date: DateTime.parse(date), venueId: venue, venueName: '店$venue', entryFee: fee, rebuys: rebuys, rebuyFee: rebuyFee, addons: addons, addonFee: addonFee, rank: rank, entrants: entrants, points: points, ticket: ticket, prize: prize);

void main() {
  test('合計は参加費 + リバイ × 料金 + アドオン × 料金', () {
    expect(e('1', '2027-01-05', 'a', fee: 3000, rebuys: 2, rebuyFee: 2000, addons: 1, addonFee: 1500).totalCost, 8500);
  });

  test('順位の割合は順位と人数が揃ったときだけ', () {
    expect(e('1', '2027-01-05', 'a', rank: 3, entrants: 30).rankRatio, closeTo(0.1, 1e-9));
    expect(e('1', '2027-01-05', 'a', rank: 3).rankRatio, isNull);
    expect(e('1', '2027-01-05', 'a', rank: 0, entrants: 10).rankRatio, isNull);
  });

  test('JSON で往復しても同じ', () {
    final x = e('1', '2027-01-05', 'a', rebuys: 1, rebuyFee: 2000, rank: 2, entrants: 40, points: 1200, ticket: 'JOPT の参加権', prize: 'Tシャツ');
    final y = Entry.fromJson(jsonDecode(jsonEncode(x.toJson())) as Map<String, dynamic>);
    expect(y.toJson(), x.toJson());
  });

  test('月別の集計（新しい月から）と店別の集計（回数の多い店から）', () {
    final xs = [
      e('1', '2027-01-05', 'a', rank: 1, entrants: 20, points: 500, ticket: '参加権'),
      e('2', '2027-01-20', 'b', fee: 5000, rank: 10, entrants: 20),
      e('3', '2027-02-01', 'a', rebuys: 1, rebuyFee: 3000, prize: '賞品'),
    ];
    final m = byMonth(xs);
    expect(m.map((s) => s.key), ['2027-02', '2027-01']);
    expect(m[1].games, 2);
    expect(m[1].totalCost, 8000);
    expect(m[1].bestRank, 1);
    expect(m[1].avgRankRatio, closeTo((0.05 + 0.5) / 2, 1e-9));
    expect(m[1].top10, 1);
    expect(m[1].points, 500);
    expect(m[1].tickets, 1);
    final v = byVenue(xs);
    expect(v.first.key, 'a');
    expect(v.first.games, 2);
    expect(v.first.totalCost, 9000);
    expect(v.first.prizes, 1);
  });

  test('保存して読み直すと、記録と店の登録が残る。消すと空になる', () async {
    final mem = MemoryStorage();
    const cat = [Venue(id: 'pt-1', name: 'テスト店', city: '東京', ward: '新宿区', source: 'pokertabi')];
    final s1 = AppStore(storage: mem, catalog: cat);
    await s1.load();
    await s1.upsertEntry(e('1', '2027-01-05', 'pt-1'));
    final mine = await s1.addCustomVenue('自宅の近くの店');
    final s2 = AppStore(storage: mem, catalog: cat);
    await s2.load();
    expect(s2.entries.length, 1);
    expect(s2.myVenues.map((v) => v.id), ['pt-1', mine.id]); // 記録した店は自動で「ふだん使う店」に入る
    expect(s2.search('新宿').map((v) => v.name), ['テスト店']);
    await s2.clearAll();
    final s3 = AppStore(storage: mem, catalog: cat);
    await s3.load();
    expect(s3.entries, isEmpty);
    expect(s3.myVenues, isEmpty);
  });

  test('CSV は見出しと 1 行ずつ。引用符はエスケープする', () async {
    final s = AppStore(storage: MemoryStorage(), catalog: const []);
    await s.upsertEntry(Entry(id: '1', date: DateTime(2027, 1, 5), venueId: 'x', venueName: '店"A"', entryFee: 3000));
    final lines = s.toCsv().split('\n');
    expect(lines.length, 2);
    expect(lines[1], startsWith('"2027-01-05","店""A"""'));
  });
}
