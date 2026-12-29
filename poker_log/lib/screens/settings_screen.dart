import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';

import '../main.dart';
import '../pro.dart';

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final scope = AppScope.of(context);
    return Scaffold(
      appBar: AppBar(title: const Text('設定')),
      body: ListenableBuilder(
        listenable: scope.entitlements,
        builder: (context, _) => ListView(children: [
          ListTile(
            leading: const Icon(Icons.workspace_premium),
            title: Text(scope.entitlements.isPro ? '有料版（利用中）' : '有料版について'),
            subtitle: const Text('書き出し、期間を指定した集計、バックアップ'),
            onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const ProScreen())),
          ),
          ListTile(
            key: const Key('csv'),
            leading: const Icon(Icons.file_download_outlined),
            title: Text(ProFeature.csvExport.title),
            subtitle: Text(scope.entitlements.can(ProFeature.csvExport) ? '記録を CSV の形でコピーします' : '有料版の機能です'),
            trailing: scope.entitlements.can(ProFeature.csvExport) ? null : const Icon(Icons.lock_outline),
            onTap: () async {
              if (!scope.entitlements.can(ProFeature.csvExport)) {
                Navigator.push(context, MaterialPageRoute(builder: (_) => const ProScreen()));
                return;
              }
              await Clipboard.setData(ClipboardData(text: scope.store.toCsv()));
              if (context.mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('CSV をコピーしました')));
            },
          ),
          const Divider(),
          const ListTile(
            leading: Icon(Icons.lock),
            title: Text('記録の保存先'),
            subtitle: Text('記録と店の登録は、この端末の中にだけ保存されます。外部には送らず、ほかの人には見えません（初期設定は非公開）。アプリを消すと記録も消えます。'),
          ),
          ListTile(
            leading: const Icon(Icons.delete_forever_outlined),
            title: const Text('すべての記録を消す'),
            onTap: () async {
              final ok = await showDialog<bool>(
                  context: context,
                  builder: (c) => AlertDialog(content: const Text('すべての記録と店の登録を消します。元に戻せません。'), actions: [
                        TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('やめる')),
                        TextButton(onPressed: () => Navigator.pop(c, true), child: const Text('消す')),
                      ]));
              if (ok == true) await scope.store.clearAll();
            },
          ),
          const Divider(),
          const ListTile(
            leading: Icon(Icons.info_outline),
            title: Text('このアプリについて'),
            subtitle: Text('アミューズメントポーカー（お金を賭けない形）の大会の記録用です。賭博やオンラインカジノの案内はしません。'),
          ),
        ]),
      ),
    );
  }
}

/// 有料版の説明（課金は後で入れる。今は申し込めない）
class ProScreen extends StatelessWidget {
  const ProScreen({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('有料版')),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          const Text('記録と月別・店別の集計は、ずっと無料で使えます。有料版では、次の機能を使えるようにする予定です。'),
          const SizedBox(height: 12),
          ...ProFeature.values.map((f) => ListTile(leading: const Icon(Icons.check), title: Text(f.title))),
          const SizedBox(height: 12),
          const FilledButton(onPressed: null, child: Text('準備中（月額・年額を予定）')),
        ]),
      );
}
