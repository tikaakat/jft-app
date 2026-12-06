"""SNS で共有されたときの画像（1200x630）を作る。"""
import sys
from PIL import Image, ImageDraw, ImageFont
font = sys.argv[1]
W, H = 1200, 630
img = Image.new("RGB", (W, H), "#0d5a41")
d = ImageDraw.Draw(img)
for y in range(H):  # 上が少し明るいフェルトの色
    t = y / H
    d.line([(0, y), (W, y)], fill=(int(20 - 8 * t), int(110 - 40 * t), int(80 - 28 * t)))
cx, cy, r = 150, 170, 70
d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#0b4a36", outline="#d8b058", width=4)
# スペード
d.polygon([(cx, cy - 42), (cx - 38, cy + 2), (cx - 30, cy + 26), (cx, cy + 12), (cx + 30, cy + 26), (cx + 38, cy + 2)], fill="#f4f0e3")
d.ellipse([cx - 40, cy - 12, cx - 2, cy + 26], fill="#f4f0e3"); d.ellipse([cx + 2, cy - 12, cx + 40, cy + 26], fill="#f4f0e3")
d.polygon([(cx - 8, cy + 18), (cx + 8, cy + 18), (cx + 16, cy + 50), (cx - 16, cy + 50)], fill="#f4f0e3")
d.text((250, 120), "ポーカー旅", font=ImageFont.truetype(font, 96), fill="#f4f0e3")
d.text((80, 300), "世界のポーカー大会へ、", font=ImageFont.truetype(font, 64), fill="#f4f0e3")
d.text((80, 385), "損をしない旅を。", font=ImageFont.truetype(font, 64), fill="#f4f0e3")
d.text((80, 520), "大会日程・入国・お金・税金のチェックリスト｜出典と確認日付き", font=ImageFont.truetype(font, 30), fill="#d8b058")
d.text((960, 570), "pokertabi.com", font=ImageFont.truetype(font, 28), fill="#cfe3d8")
img.save("static/og.png", optimize=True)
print("ok")
