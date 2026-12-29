import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:poker_log/main.dart';
import 'package:poker_log/models.dart';
import 'package:poker_log/pro.dart';
import 'package:poker_log/store.dart';

Future<AppStore> makeStore() async {
  final s = AppStore(storage: MemoryStorage(), catalog: const [
    Venue(id: 'pt-1', name: 'テストポーカー新宿', city: '東京', ward: '新宿区', source: 'pokertabi'),
    Venue(id: 'pt-2', name: 'なんばポーカー', city: '大阪', ward: '浪速区', source: 'pokertabi'),
  ]);
  await s.load();
  return s;
}

void main() {
  testWidgets('店を選んで記録すると、一覧と集計に出る', (t) async {
    t.view.physicalSize = const Size(1170, 2532);
    t.view.devicePixelRatio = 3;
    addTearDown(t.view.reset);
    final store = await makeStore();
    await t.pumpWidget(PokerLogApp(store: store, entitlements: Entitlements()));
    expect(find.textContaining('まだ記録がありません'), findsOneWidget);

    await t.tap(find.text('記録する'));
    await t.pumpAndSettle();
    await t.tap(find.byKey(const Key('pickVenue')));
    await t.pumpAndSettle();
    await t.enterText(find.byKey(const Key('venueSearch')), '新宿');
    await t.pumpAndSettle();
    await t.tap(find.text('テストポーカー新宿'));
    await t.pumpAndSettle();

    await t.enterText(find.byKey(const Key('f_entryFee')), '3000');
    await t.enterText(find.byKey(const Key('f_rebuys')), '2');
    await t.enterText(find.byKey(const Key('f_rebuyFee')), '2000');
    await t.pump();
    expect(find.text('合計 7,000 円'), findsOneWidget);
    await t.enterText(find.byKey(const Key('f_rank')), '3');
    await t.enterText(find.byKey(const Key('f_entrants')), '40');
    await t.enterText(find.byKey(const Key('f_points')), '1500');
    await t.tap(find.byKey(const Key('save')));
    await t.pumpAndSettle();

    expect(store.entries.length, 1);
    expect(find.text('テストポーカー新宿'), findsOneWidget);
    expect(find.text('3 位'), findsOneWidget);

    await t.tap(find.text('集計'));
    await t.pumpAndSettle();
    expect(find.text('7,000 円'), findsWidgets);
    expect(find.text('上位 7.5%'), findsWidgets);

    await t.tap(find.text('店'));
    await t.pumpAndSettle();
    expect(find.text('ふだん使う店（1）'), findsOneWidget);
  });

  testWidgets('順位が参加人数より大きいと保存しない', (t) async {
    final store = await makeStore();
    await t.pumpWidget(PokerLogApp(store: store, entitlements: Entitlements()));
    await t.tap(find.text('記録する'));
    await t.pumpAndSettle();
    await t.tap(find.byKey(const Key('pickVenue')));
    await t.pumpAndSettle();
    await t.enterText(find.byKey(const Key('venueSearch')), 'なんば');
    await t.pumpAndSettle();
    await t.tap(find.text('なんばポーカー'));
    await t.pumpAndSettle();
    await t.enterText(find.byKey(const Key('f_rank')), '50');
    await t.enterText(find.byKey(const Key('f_entrants')), '40');
    await t.tap(find.byKey(const Key('save')));
    await t.pump();
    expect(store.entries, isEmpty);
    expect(find.text('順位が参加人数より大きくなっています'), findsOneWidget);
  });

  testWidgets('書き出しは無料版では有料版の案内に進み、有料版ならコピーする', (t) async {
    final store = await makeStore();
    final ent = Entitlements();
    final copied = <String>[];
    t.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, (call) async {
      if (call.method == 'Clipboard.setData') copied.add((call.arguments as Map)['text'] as String);
      return null;
    });
    await t.pumpWidget(PokerLogApp(store: store, entitlements: ent));
    await t.tap(find.text('設定'));
    await t.pumpAndSettle();
    await t.tap(find.byKey(const Key('csv')));
    await t.pumpAndSettle();
    expect(find.text('準備中（月額・年額を予定）'), findsOneWidget);
    expect(copied, isEmpty);
    t.state<NavigatorState>(find.byType(Navigator).first).pop();
    await t.pumpAndSettle();
    ent.debugSetPro(true);
    await t.pumpAndSettle();
    await t.tap(find.byKey(const Key('csv')));
    await t.pumpAndSettle();
    expect(copied.single, startsWith('"日付"'));
  });
}
