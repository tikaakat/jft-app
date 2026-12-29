// 月別・店別の集計（画面とは切り離した計算だけ。テストしやすいように純粋な関数にする）。
import 'models.dart';

class Summary {
  final String key; // 月（2027-01）か店の id
  final String label;
  final int games;
  final int totalCost;
  final int points;
  final int tickets;
  final int prizes;
  final int? bestRank;
  final double? avgRankRatio; // 順位の割合の平均（小さいほど上位）
  final int top10; // 上位 10% 以内に入った回数

  const Summary({required this.key, required this.label, required this.games, required this.totalCost, required this.points,
      required this.tickets, required this.prizes, this.bestRank, this.avgRankRatio, required this.top10});
}

Summary summarize(String key, String label, Iterable<Entry> list) {
  final xs = list.toList();
  final ratios = xs.map((e) => e.rankRatio).whereType<double>().toList();
  final ranks = xs.map((e) => e.rank).whereType<int>().toList();
  return Summary(
    key: key,
    label: label,
    games: xs.length,
    totalCost: xs.fold(0, (s, e) => s + e.totalCost),
    points: xs.fold(0, (s, e) => s + e.points),
    tickets: xs.where((e) => e.hasTicket).length,
    prizes: xs.where((e) => e.hasPrize).length,
    bestRank: ranks.isEmpty ? null : ranks.reduce((a, b) => a < b ? a : b),
    avgRankRatio: ratios.isEmpty ? null : ratios.reduce((a, b) => a + b) / ratios.length,
    top10: ratios.where((r) => r <= 0.10).length,
  );
}

String monthKey(DateTime d) => '${d.year}-${d.month.toString().padLeft(2, '0')}';

/// 月別（新しい月から）
List<Summary> byMonth(Iterable<Entry> entries) {
  final m = <String, List<Entry>>{};
  for (final e in entries) {
    m.putIfAbsent(monthKey(e.date), () => []).add(e);
  }
  final keys = m.keys.toList()..sort((a, b) => b.compareTo(a));
  return [for (final k in keys) summarize(k, '${int.parse(k.substring(0, 4))}年${int.parse(k.substring(5))}月', m[k]!)];
}

/// 店別（回数の多い店から）
List<Summary> byVenue(Iterable<Entry> entries) {
  final m = <String, List<Entry>>{};
  for (final e in entries) {
    m.putIfAbsent(e.venueId.isEmpty ? e.venueName : e.venueId, () => []).add(e);
  }
  final out = [for (final k in m.keys) summarize(k, m[k]!.last.venueName, m[k]!)];
  out.sort((a, b) => b.games != a.games ? b.games.compareTo(a.games) : a.label.compareTo(b.label));
  return out;
}
