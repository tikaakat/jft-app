// 表示の書式（円、日付）
const _wd = ['月', '火', '水', '木', '金', '土', '日'];

String yen(int v) {
  final s = v.abs().toString().replaceAllMapped(RegExp(r'\B(?=(\d{3})+(?!\d))'), (m) => ',');
  return '${v < 0 ? '-' : ''}$s 円';
}

String num3(int v) => v.toString().replaceAllMapped(RegExp(r'\B(?=(\d{3})+(?!\d))'), (m) => ',');

String jdate(DateTime d) => '${d.year}/${d.month}/${d.day}（${_wd[d.weekday - 1]}）';

String pct(double r) => '${(r * 100).toStringAsFixed(r < 0.1 ? 1 : 0)}%';
