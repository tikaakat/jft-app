// 有料版の仕組みの枠。課金（App Store のアプリ内課金）は後で入れる。今は常に無料版として動く。
import 'package:flutter/foundation.dart';

enum ProFeature { csvExport, periodFilter, backup }

extension ProFeatureText on ProFeature {
  String get title => switch (this) {
        ProFeature.csvExport => '記録の書き出し（CSV）',
        ProFeature.periodFilter => '期間を指定した集計',
        ProFeature.backup => '機種変更のためのバックアップ',
      };
}

/// 有料版かどうかを持つ。後で課金の仕組み（StoreKit など）の結果をここに反映する。
class Entitlements extends ChangeNotifier {
  bool _pro;
  Entitlements({bool pro = false}) : _pro = pro; // ignore: prefer_initializing_formals

  bool get isPro => _pro;
  bool can(ProFeature f) => _pro;

  /// 開発中の確認用。課金を入れたら、購入の結果からだけ変わるようにする。
  @visibleForTesting
  void debugSetPro(bool v) {
    _pro = v;
    notifyListeners();
  }
}
