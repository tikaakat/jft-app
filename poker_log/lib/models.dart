// 記録アプリのデータの形。すべて端末の中にだけ保存する（外部には送らない）。

/// 店。ポーカー旅の一覧から選んだ店（source = 'pokertabi'）と、自分で足した店（'custom'）がある。
class Venue {
  final String id;
  final String name;
  final String city; // 東京、大阪、その他
  final String ward;
  final String address;
  final String source;

  const Venue({required this.id, required this.name, this.city = '', this.ward = '', this.address = '', this.source = 'custom'});

  String get place => [city, ward].where((s) => s.isNotEmpty).join('・');

  factory Venue.fromJson(Map<String, dynamic> j, {String source = 'custom'}) => Venue(
        id: j['id'] as String,
        name: j['name'] as String,
        city: (j['city'] ?? '') as String,
        ward: (j['ward'] ?? '') as String,
        address: (j['address'] ?? '') as String,
        source: (j['source'] ?? source) as String,
      );

  Map<String, dynamic> toJson() => {'id': id, 'name': name, 'city': city, 'ward': ward, 'address': address, 'source': source};
}

/// 大会 1 回分の記録。お金は「店に払った額（円）」だけを扱う。獲得したものは、店のポイント、参加権、賞品として記録する。
class Entry {
  final String id;
  final DateTime date;
  final String venueId;
  final String venueName; // 記録したときの店の名前（店の一覧が変わっても残す）
  final String title; // 大会の名前（任意）
  final int entryFee; // 参加費（円）
  final int rebuys; // リバイの回数
  final int rebuyFee; // リバイ 1 回の料金（円）
  final int addons; // アドオンの回数
  final int addonFee; // アドオン 1 回の料金（円）
  final int? rank; // 順位
  final int? entrants; // 参加人数
  final int points; // 獲得したポイント（店のポイント）
  final String ticket; // 獲得した参加権（例：〇〇大会の参加権）
  final String prize; // 獲得した賞品
  final String memo;

  const Entry({
    required this.id,
    required this.date,
    required this.venueId,
    required this.venueName,
    this.title = '',
    this.entryFee = 0,
    this.rebuys = 0,
    this.rebuyFee = 0,
    this.addons = 0,
    this.addonFee = 0,
    this.rank,
    this.entrants,
    this.points = 0,
    this.ticket = '',
    this.prize = '',
    this.memo = '',
  });

  /// この大会に払った合計（参加費 + リバイ + アドオン）
  int get totalCost => entryFee + rebuys * rebuyFee + addons * addonFee;

  /// 順位の割合（1 位で参加人数が多いほど 0 に近い）。順位か人数が無ければ null
  double? get rankRatio => (rank != null && entrants != null && entrants! > 0 && rank! >= 1) ? rank! / entrants! : null;

  bool get hasTicket => ticket.trim().isNotEmpty;
  bool get hasPrize => prize.trim().isNotEmpty;

  factory Entry.fromJson(Map<String, dynamic> j) => Entry(
        id: j['id'] as String,
        date: DateTime.parse(j['date'] as String),
        venueId: (j['venueId'] ?? '') as String,
        venueName: (j['venueName'] ?? '') as String,
        title: (j['title'] ?? '') as String,
        entryFee: (j['entryFee'] ?? 0) as int,
        rebuys: (j['rebuys'] ?? 0) as int,
        rebuyFee: (j['rebuyFee'] ?? 0) as int,
        addons: (j['addons'] ?? 0) as int,
        addonFee: (j['addonFee'] ?? 0) as int,
        rank: j['rank'] as int?,
        entrants: j['entrants'] as int?,
        points: (j['points'] ?? 0) as int,
        ticket: (j['ticket'] ?? '') as String,
        prize: (j['prize'] ?? '') as String,
        memo: (j['memo'] ?? '') as String,
      );

  Map<String, dynamic> toJson() => {
        'id': id,
        'date': '${date.year.toString().padLeft(4, '0')}-${date.month.toString().padLeft(2, '0')}-${date.day.toString().padLeft(2, '0')}',
        'venueId': venueId,
        'venueName': venueName,
        'title': title,
        'entryFee': entryFee,
        'rebuys': rebuys,
        'rebuyFee': rebuyFee,
        'addons': addons,
        'addonFee': addonFee,
        'rank': rank,
        'entrants': entrants,
        'points': points,
        'ticket': ticket,
        'prize': prize,
        'memo': memo,
      };
}
