import 'package:material_ui/material_ui.dart';

import '../format.dart';
import '../main.dart';
import '../models.dart';
import 'entry_form.dart';

class EntriesScreen extends StatelessWidget {
  const EntriesScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context).store;
    return Scaffold(
      appBar: AppBar(title: const Text('大会の記録')),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const EntryForm())),
        icon: const Icon(Icons.add),
        label: const Text('記録する'),
      ),
      body: ListenableBuilder(
        listenable: store,
        builder: (context, _) {
          final xs = store.entries;
          if (xs.isEmpty) {
            return const Center(
                child: Padding(
              padding: EdgeInsets.all(32),
              child: Text('まだ記録がありません。\n右下の「記録する」から、出た大会を記録しましょう。\n記録はこの端末の中にだけ保存されます。', textAlign: TextAlign.center),
            ));
          }
          return ListView.separated(
            padding: const EdgeInsets.only(bottom: 96),
            itemCount: xs.length,
            separatorBuilder: (_, _) => const Divider(height: 1),
            itemBuilder: (context, i) => EntryTile(entry: xs[i]),
          );
        },
      ),
    );
  }
}

class EntryTile extends StatelessWidget {
  final Entry entry;
  const EntryTile({super.key, required this.entry});

  @override
  Widget build(BuildContext context) {
    final e = entry;
    final got = [
      if (e.points > 0) '${num3(e.points)} pt',
      if (e.hasTicket) '参加権',
      if (e.hasPrize) '賞品',
    ].join('・');
    return ListTile(
      title: Text(e.title.isEmpty ? e.venueName : '${e.venueName}　${e.title}', maxLines: 1, overflow: TextOverflow.ellipsis),
      subtitle: Text([jdate(e.date), yen(e.totalCost), if (got.isNotEmpty) got].join('　')),
      trailing: e.rank == null
          ? null
          : Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.end, children: [
              Text('${e.rank} 位', style: Theme.of(context).textTheme.titleMedium),
              if (e.entrants != null) Text('/ ${e.entrants} 人', style: Theme.of(context).textTheme.bodySmall),
            ]),
      onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => EntryForm(initial: e))),
    );
  }
}
