import 'package:material_ui/material_ui.dart';

import '../main.dart';
import '../models.dart';

/// 店を選ぶ。上に「ふだん使う店」、検索するとポーカー旅の東京・大阪の店と、自分で足した店から探す。
class VenuePicker extends StatefulWidget {
  const VenuePicker({super.key});
  @override
  State<VenuePicker> createState() => _VenuePickerState();
}

class _VenuePickerState extends State<VenuePicker> {
  String q = '';

  Future<void> _addCustom() async {
    final name = TextEditingController(text: q);
    final ok = await showDialog<bool>(
        context: context,
        builder: (c) => AlertDialog(
              title: const Text('店を足す'),
              content: TextField(key: const Key('customName'), controller: name, autofocus: true, decoration: const InputDecoration(labelText: '店の名前')),
              actions: [
                TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('やめる')),
                TextButton(key: const Key('customOk'), onPressed: () => Navigator.pop(c, true), child: const Text('足す')),
              ],
            ));
    if (ok == true && name.text.trim().isNotEmpty && mounted) {
      final v = await AppScope.of(context).store.addCustomVenue(name.text);
      if (mounted) Navigator.pop(context, v);
    }
  }

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context).store;
    final mine = store.myVenues;
    final found = q.isEmpty ? <Venue>[] : store.search(q).take(80).toList();
    Widget tile(Venue v) => ListTile(
          title: Text(v.name),
          subtitle: Text(v.place.isEmpty ? '自分で足した店' : v.place),
          onTap: () => Navigator.pop(context, v),
        );
    return Scaffold(
      appBar: AppBar(title: const Text('店を選ぶ')),
      body: Column(children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
          child: TextField(
            key: const Key('venueSearch'),
            decoration: const InputDecoration(prefixIcon: Icon(Icons.search), hintText: '店の名前や区（例：新宿、難波）'),
            onChanged: (s) => setState(() => q = s),
          ),
        ),
        Expanded(
          child: ListView(children: [
            if (q.isEmpty) ...[
              if (mine.isNotEmpty) const ListTile(dense: true, title: Text('ふだん使う店')),
              ...mine.map(tile),
              if (mine.isEmpty) const ListTile(title: Text('店の名前や区で探してください。東京と大阪の店は、ポーカー旅の一覧から選べます。')),
            ] else ...[
              ...found.map(tile),
              if (found.isEmpty) const ListTile(title: Text('見つかりません。下のボタンで店を足せます。')),
            ],
            ListTile(key: const Key('addCustom'), leading: const Icon(Icons.add), title: const Text('一覧に無い店を足す'), onTap: _addCustom),
          ]),
        ),
      ]),
    );
  }
}
