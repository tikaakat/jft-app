import 'package:material_ui/material_ui.dart';

import '../main.dart';
import '../models.dart';

/// ふだん使う店の登録。ポーカー旅の東京・大阪の店から選ぶか、自分で足す。
class VenuesScreen extends StatefulWidget {
  const VenuesScreen({super.key});
  @override
  State<VenuesScreen> createState() => _VenuesScreenState();
}

class _VenuesScreenState extends State<VenuesScreen> {
  String q = '';

  @override
  Widget build(BuildContext context) {
    final scope = AppScope.of(context);
    final store = scope.store;
    return Scaffold(
      appBar: AppBar(title: const Text('店')),
      body: ListenableBuilder(
        listenable: store,
        builder: (context, _) {
          final mine = store.myVenues;
          final found = q.isEmpty ? <Venue>[] : store.search(q).take(100).toList();
          Widget tile(Venue v) => ListTile(
                title: Text(v.name),
                subtitle: Text(v.place.isEmpty ? '自分で足した店' : v.place),
                trailing: IconButton(
                  icon: Icon(store.isMine(v.id) ? Icons.star : Icons.star_border),
                  tooltip: store.isMine(v.id) ? 'ふだん使う店から外す' : 'ふだん使う店にする',
                  onPressed: () => store.toggleMine(v.id),
                ),
              );
          return ListView(children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
              child: TextField(
                decoration: const InputDecoration(prefixIcon: Icon(Icons.search), hintText: '店の名前や区で探す（東京・大阪）'),
                onChanged: (s) => setState(() => q = s),
              ),
            ),
            if (q.isEmpty) ...[
              ListTile(dense: true, title: Text('ふだん使う店（${mine.length}）')),
              if (mine.isEmpty) const ListTile(title: Text('★を付けた店と、記録した店がここに並びます。')),
              ...mine.map(tile),
            ] else
              ...found.map(tile),
            Padding(
              padding: const EdgeInsets.all(16),
              child: Text('東京・大阪の店の一覧は、ポーカー旅（pokertabi.com）のデータです（${scope.catalogCheckedOn} 時点）。営業時間などは店の案内で確かめてください。',
                  style: Theme.of(context).textTheme.bodySmall),
            ),
          ]);
        },
      ),
    );
  }
}
