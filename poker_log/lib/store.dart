// 記録と店の保存。保存先は端末の中だけ（SharedPreferences）。テストでは MemoryStorage を使う。
import 'dart:convert';
import 'dart:math';

import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'models.dart';

abstract class Storage {
  Future<String?> read(String key);
  Future<void> write(String key, String value);
  Future<void> remove(String key);
}

class PrefsStorage implements Storage {
  @override
  Future<String?> read(String key) async => (await SharedPreferences.getInstance()).getString(key);
  @override
  Future<void> write(String key, String value) async => (await SharedPreferences.getInstance()).setString(key, value);
  @override
  Future<void> remove(String key) async => (await SharedPreferences.getInstance()).remove(key);
}

class MemoryStorage implements Storage {
  final Map<String, String> data = {};
  @override
  Future<String?> read(String key) async => data[key];
  @override
  Future<void> write(String key, String value) async => data[key] = value;
  @override
  Future<void> remove(String key) async => data.remove(key);
}

String newId() {
  final r = Random();
  return '${DateTime.now().microsecondsSinceEpoch.toRadixString(36)}${r.nextInt(1 << 30).toRadixString(36)}';
}

class AppStore extends ChangeNotifier {
  static const kEntries = 'entries.v1';
  static const kMyVenues = 'my_venues.v1'; // ふだん使う店の id の並び
  static const kCustomVenues = 'custom_venues.v1'; // 自分で足した店

  final Storage storage;
  final List<Venue> catalog; // ポーカー旅の店の一覧（アプリに同梱）
  final List<Entry> _entries = [];
  final List<String> _myVenueIds = [];
  final List<Venue> _custom = [];

  AppStore({required this.storage, required this.catalog});

  List<Entry> get entries => List.unmodifiable(_entries);
  List<Venue> get customVenues => List.unmodifiable(_custom);

  Future<void> load() async {
    final e = await storage.read(kEntries);
    if (e != null) _entries.addAll((jsonDecode(e) as List).map((x) => Entry.fromJson(x as Map<String, dynamic>)));
    _sort();
    final m = await storage.read(kMyVenues);
    if (m != null) _myVenueIds.addAll((jsonDecode(m) as List).cast<String>());
    final c = await storage.read(kCustomVenues);
    if (c != null) _custom.addAll((jsonDecode(c) as List).map((x) => Venue.fromJson(x as Map<String, dynamic>)));
    notifyListeners();
  }

  void _sort() => _entries.sort((a, b) => b.date.compareTo(a.date));

  Future<void> _save() async {
    await storage.write(kEntries, jsonEncode(_entries.map((e) => e.toJson()).toList()));
    await storage.write(kMyVenues, jsonEncode(_myVenueIds));
    await storage.write(kCustomVenues, jsonEncode(_custom.map((v) => v.toJson()).toList()));
  }

  // ---- 記録 ----
  Future<void> upsertEntry(Entry e) async {
    final i = _entries.indexWhere((x) => x.id == e.id);
    if (i >= 0) {
      _entries[i] = e;
    } else {
      _entries.add(e);
    }
    _sort();
    if (e.venueId.isNotEmpty && !_myVenueIds.contains(e.venueId)) _myVenueIds.add(e.venueId); // 記録した店は「ふだん使う店」に入れる
    await _save();
    notifyListeners();
  }

  Future<void> deleteEntry(String id) async {
    _entries.removeWhere((x) => x.id == id);
    await _save();
    notifyListeners();
  }

  // ---- 店 ----
  Venue? venueById(String id) {
    for (final v in _custom) {
      if (v.id == id) return v;
    }
    for (final v in catalog) {
      if (v.id == id) return v;
    }
    return null;
  }

  List<Venue> get myVenues => [for (final id in _myVenueIds) ?venueById(id)];
  bool isMine(String id) => _myVenueIds.contains(id);

  Future<void> toggleMine(String id) async {
    if (!_myVenueIds.remove(id)) _myVenueIds.add(id);
    await _save();
    notifyListeners();
  }

  Future<Venue> addCustomVenue(String name, {String city = '', String ward = ''}) async {
    final v = Venue(id: 'my-${newId()}', name: name.trim(), city: city.trim(), ward: ward.trim());
    _custom.add(v);
    _myVenueIds.add(v.id);
    await _save();
    notifyListeners();
    return v;
  }

  /// 店の名前・区・住所で探す（ポーカー旅の一覧と、自分で足した店）
  List<Venue> search(String q) {
    final s = q.trim().toLowerCase();
    final all = [..._custom, ...catalog];
    if (s.isEmpty) return all;
    return all.where((v) => '${v.name} ${v.city} ${v.ward} ${v.address}'.toLowerCase().contains(s)).toList();
  }

  // ---- すべて消す（設定から） ----
  Future<void> clearAll() async {
    _entries.clear();
    _myVenueIds.clear();
    _custom.clear();
    await storage.remove(kEntries);
    await storage.remove(kMyVenues);
    await storage.remove(kCustomVenues);
    notifyListeners();
  }

  /// CSV（有料版の書き出し用）
  String toCsv() {
    String q(Object? v) => '"${(v ?? '').toString().replaceAll('"', '""')}"';
    final head = ['日付', '店', '大会', '参加費', 'リバイ回数', 'リバイ料金', 'アドオン回数', 'アドオン料金', '合計', '順位', '参加人数', 'ポイント', '参加権', '賞品', 'メモ'];
    final rows = _entries.map((e) => [
          e.toJson()['date'], e.venueName, e.title, e.entryFee, e.rebuys, e.rebuyFee, e.addons, e.addonFee, e.totalCost,
          e.rank, e.entrants, e.points, e.ticket, e.prize, e.memo
        ].map(q).join(','));
    return [head.map(q).join(','), ...rows].join('\n');
  }
}
