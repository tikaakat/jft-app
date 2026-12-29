import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';

import '../format.dart';
import '../main.dart';
import '../models.dart';
import '../store.dart';
import 'venue_picker.dart';

/// 大会 1 回分の記録を入力する（新規と編集）
class EntryForm extends StatefulWidget {
  final Entry? initial;
  const EntryForm({super.key, this.initial});
  @override
  State<EntryForm> createState() => _EntryFormState();
}

class _EntryFormState extends State<EntryForm> {
  final _form = GlobalKey<FormState>();
  late DateTime date;
  Venue? venue;
  late String venueName;
  final c = <String, TextEditingController>{};

  static const intFields = ['entryFee', 'rebuys', 'rebuyFee', 'addons', 'addonFee', 'rank', 'entrants', 'points'];

  @override
  void initState() {
    super.initState();
    final e = widget.initial;
    date = e?.date ?? DateUtils.dateOnly(DateTime.now());
    venueName = e?.venueName ?? '';
    final j = e?.toJson() ?? {};
    for (final k in [...intFields, 'title', 'ticket', 'prize', 'memo']) {
      final v = j[k];
      c[k] = TextEditingController(text: (v == null || v == 0 || v == '') ? '' : '$v')..addListener(() => setState(() {}));
    }
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final e = widget.initial;
    if (e != null && venue == null) venue = AppScope.of(context).store.venueById(e.venueId);
  }

  @override
  void dispose() {
    for (final x in c.values) {
      x.dispose();
    }
    super.dispose();
  }

  int _i(String k) => int.tryParse(c[k]!.text.replaceAll(',', '')) ?? 0;
  int? _n(String k) => int.tryParse(c[k]!.text.replaceAll(',', ''));
  int get total => _i('entryFee') + _i('rebuys') * _i('rebuyFee') + _i('addons') * _i('addonFee');

  Widget num(String k, String label, {String? suffix, bool required = false}) => TextFormField(
        key: Key('f_$k'),
        controller: c[k],
        decoration: InputDecoration(labelText: label, suffixText: suffix),
        keyboardType: TextInputType.number,
        inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(9)],
        validator: required ? (v) => (v == null || v.isEmpty) ? '入力してください' : null : null,
      );

  Widget text(String k, String label, {int lines = 1}) => TextFormField(
        key: Key('f_$k'),
        controller: c[k],
        decoration: InputDecoration(labelText: label, counterText: lines > 1 ? null : ''),
        maxLines: lines,
        maxLength: lines > 1 ? 500 : 100,
      );

  Future<void> _pickVenue() async {
    final v = await Navigator.push<Venue>(context, MaterialPageRoute(builder: (_) => const VenuePicker()));
    if (v != null) {
      setState(() {
        venue = v;
        venueName = v.name;
      });
    }
  }

  Future<void> _save() async {
    if (venueName.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('店を選んでください')));
      return;
    }
    if (!_form.currentState!.validate()) return;
    final rank = _n('rank'), entrants = _n('entrants');
    if (rank != null && entrants != null && rank > entrants) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('順位が参加人数より大きくなっています')));
      return;
    }
    final store = AppScope.of(context).store;
    await store.upsertEntry(Entry(
      id: widget.initial?.id ?? newId(),
      date: date,
      venueId: venue?.id ?? widget.initial?.venueId ?? '',
      venueName: venueName,
      title: c['title']!.text.trim(),
      entryFee: _i('entryFee'),
      rebuys: _i('rebuys'),
      rebuyFee: _i('rebuyFee'),
      addons: _i('addons'),
      addonFee: _i('addonFee'),
      rank: rank == 0 ? null : rank,
      entrants: entrants == 0 ? null : entrants,
      points: _i('points'),
      ticket: c['ticket']!.text.trim(),
      prize: c['prize']!.text.trim(),
      memo: c['memo']!.text.trim(),
    ));
    if (mounted) Navigator.pop(context);
  }

  Future<void> _delete() async {
    final ok = await showDialog<bool>(
        context: context,
        builder: (c) => AlertDialog(content: const Text('この記録を消しますか？'), actions: [
              TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('やめる')),
              TextButton(onPressed: () => Navigator.pop(c, true), child: const Text('消す')),
            ]));
    if (ok == true && mounted) {
      await AppScope.of(context).store.deleteEntry(widget.initial!.id);
      if (mounted) Navigator.pop(context);
    }
  }

  @override
  Widget build(BuildContext context) {
    final gap = const SizedBox(width: 12);
    return Scaffold(
      appBar: AppBar(
        title: Text(widget.initial == null ? '記録する' : '記録を直す'),
        actions: [
          if (widget.initial != null) IconButton(onPressed: _delete, icon: const Icon(Icons.delete_outline), tooltip: '消す'),
          TextButton(key: const Key('save'), onPressed: _save, child: const Text('保存')),
        ],
      ),
      body: Form(
        key: _form,
        child: ListView(padding: const EdgeInsets.all(16), children: [
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: const Icon(Icons.event),
            title: Text(jdate(date)),
            subtitle: const Text('日付'),
            onTap: () async {
              final d = await showDatePicker(context: context, initialDate: date, firstDate: DateTime(2015), lastDate: DateTime.now().add(const Duration(days: 366)));
              if (d != null) setState(() => date = d);
            },
          ),
          ListTile(
            key: const Key('pickVenue'),
            contentPadding: EdgeInsets.zero,
            leading: const Icon(Icons.storefront),
            title: Text(venueName.isEmpty ? '店を選ぶ' : venueName),
            subtitle: Text(venue?.place.isNotEmpty == true ? venue!.place : '店'),
            trailing: const Icon(Icons.chevron_right),
            onTap: _pickVenue,
          ),
          text('title', '大会の名前（任意）'),
          const SizedBox(height: 8),
          Text('払った額', style: Theme.of(context).textTheme.titleSmall),
          num('entryFee', '参加費', suffix: '円'),
          Row(children: [Expanded(child: num('rebuys', 'リバイ', suffix: '回')), gap, Expanded(child: num('rebuyFee', 'リバイ 1 回', suffix: '円'))]),
          Row(children: [Expanded(child: num('addons', 'アドオン', suffix: '回')), gap, Expanded(child: num('addonFee', 'アドオン 1 回', suffix: '円'))]),
          Padding(padding: const EdgeInsets.symmetric(vertical: 8), child: Text('合計 ${yen(total)}', key: const Key('total'), style: Theme.of(context).textTheme.titleMedium)),
          Text('結果', style: Theme.of(context).textTheme.titleSmall),
          Row(children: [Expanded(child: num('rank', '順位', suffix: '位')), gap, Expanded(child: num('entrants', '参加人数', suffix: '人'))]),
          num('points', '獲得したポイント', suffix: 'pt'),
          text('ticket', '獲得した参加権（例：〇〇大会の参加権）'),
          text('prize', '獲得した賞品'),
          text('memo', 'メモ', lines: 3),
        ]),
      ),
    );
  }
}
