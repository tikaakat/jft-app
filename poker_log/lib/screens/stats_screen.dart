import 'package:material_ui/material_ui.dart';

import '../format.dart';
import '../main.dart';
import '../stats.dart';

/// 月別・店別の集計
class StatsScreen extends StatelessWidget {
  const StatsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context).store;
    return DefaultTabController(
      length: 2,
      child: Scaffold(
        appBar: AppBar(title: const Text('集計'), bottom: const TabBar(tabs: [Tab(text: '月別'), Tab(text: '店別')])),
        body: ListenableBuilder(
          listenable: store,
          builder: (context, _) {
            if (store.entries.isEmpty) return const Center(child: Text('記録がたまると、ここに集計が出ます。'));
            final all = summarize('all', 'これまでの合計', store.entries);
            return TabBarView(children: [
              _List(total: all, items: byMonth(store.entries)),
              _List(total: all, items: byVenue(store.entries)),
            ]);
          },
        ),
      ),
    );
  }
}

class _List extends StatelessWidget {
  final Summary total;
  final List<Summary> items;
  const _List({required this.total, required this.items});
  @override
  Widget build(BuildContext context) => ListView(padding: const EdgeInsets.all(12), children: [
        SummaryCard(s: total, highlight: true),
        ...items.map((s) => SummaryCard(s: s)),
        const Padding(
          padding: EdgeInsets.all(8),
          child: Text('「払った額」は参加費・リバイ・アドオンの合計です。獲得したものは店のポイント・参加権・賞品として数えます（現金の収支ではありません）。',
              style: TextStyle(fontSize: 12)),
        ),
      ]);
}

class SummaryCard extends StatelessWidget {
  final Summary s;
  final bool highlight;
  const SummaryCard({super.key, required this.s, this.highlight = false});

  @override
  Widget build(BuildContext context) {
    final t = Theme.of(context).textTheme;
    Widget cell(String k, String v) => SizedBox(
          width: 104,
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text(k, style: t.bodySmall), Text(v, style: t.titleSmall)]),
        );
    return Card(
      color: highlight ? Theme.of(context).colorScheme.primaryContainer : null,
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(s.label, style: t.titleMedium),
          const SizedBox(height: 8),
          Wrap(spacing: 8, runSpacing: 8, children: [
            cell('回数', '${s.games} 回'),
            cell('払った額', yen(s.totalCost)),
            cell('1 回あたり', yen(s.games == 0 ? 0 : (s.totalCost / s.games).round())),
            cell('最高順位', s.bestRank == null ? '—' : '${s.bestRank} 位'),
            cell('平均の順位', s.avgRankRatio == null ? '—' : '上位 ${pct(s.avgRankRatio!)}'),
            cell('上位 10% 以内', '${s.top10} 回'),
            cell('ポイント', '${num3(s.points)} pt'),
            cell('参加権', '${s.tickets} 回'),
            cell('賞品', '${s.prizes} 回'),
          ]),
        ]),
      ),
    );
  }
}
