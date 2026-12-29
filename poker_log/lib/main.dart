import 'dart:convert';

import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';

import 'models.dart';
import 'pro.dart';
import 'screens/entries_screen.dart';
import 'screens/settings_screen.dart';
import 'screens/stats_screen.dart';
import 'screens/venues_screen.dart';
import 'store.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final raw = jsonDecode(await rootBundle.loadString('assets/venues.json')) as Map<String, dynamic>;
  final catalog = (raw['venues'] as List).map((x) => Venue.fromJson(x as Map<String, dynamic>, source: 'pokertabi')).toList();
  final store = AppStore(storage: PrefsStorage(), catalog: catalog);
  await store.load();
  runApp(PokerLogApp(store: store, entitlements: Entitlements(), catalogCheckedOn: (raw['checked_on'] ?? '') as String));
}

/// 画面のどこからでも記録と有料版の状態を使えるようにする
class AppScope extends InheritedWidget {
  final AppStore store;
  final Entitlements entitlements;
  final String catalogCheckedOn;
  const AppScope({super.key, required this.store, required this.entitlements, required this.catalogCheckedOn, required super.child});

  static AppScope of(BuildContext c) => c.dependOnInheritedWidgetOfExactType<AppScope>()!;
  @override
  bool updateShouldNotify(AppScope old) => store != old.store || entitlements != old.entitlements;
}

class PokerLogApp extends StatelessWidget {
  final AppStore store;
  final Entitlements entitlements;
  final String catalogCheckedOn;
  const PokerLogApp({super.key, required this.store, required this.entitlements, this.catalogCheckedOn = ''});

  @override
  Widget build(BuildContext context) {
    const seed = Color(0xFF0C6A4B); // ポーカー旅と同じ緑
    return AppScope(
      store: store,
      entitlements: entitlements,
      catalogCheckedOn: catalogCheckedOn,
      child: MaterialApp(
        title: 'ポーカー記録',
        debugShowCheckedModeBanner: false,
        locale: const Locale('ja'),
        supportedLocales: const [Locale('ja')],
        localizationsDelegates: GlobalMaterialLocalizations.delegates,
        theme: ThemeData(colorSchemeSeed: seed, useMaterial3: true),
        darkTheme: ThemeData(colorSchemeSeed: seed, brightness: Brightness.dark, useMaterial3: true),
        home: const HomeShell(),
      ),
    );
  }
}

class HomeShell extends StatefulWidget {
  const HomeShell({super.key});
  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int tab = 0;
  @override
  Widget build(BuildContext context) {
    final pages = const [EntriesScreen(), StatsScreen(), VenuesScreen(), SettingsScreen()];
    return Scaffold(
      body: pages[tab],
      bottomNavigationBar: NavigationBar(
        selectedIndex: tab,
        onDestinationSelected: (i) => setState(() => tab = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.list_alt), label: '記録'),
          NavigationDestination(icon: Icon(Icons.bar_chart), label: '集計'),
          NavigationDestination(icon: Icon(Icons.storefront), label: '店'),
          NavigationDestination(icon: Icon(Icons.settings), label: '設定'),
        ],
      ),
    );
  }
}
