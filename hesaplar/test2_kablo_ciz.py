# -*- coding: utf-8 -*-
"""TEST 2 kablo resmi: kesilmiş dağıtım kartı (kullanıcının fotoğrafındaki yönde) -> ESP32 pinleri."""
from PIL import Image, ImageDraw, ImageFont
S = 2
W, H = 1500, 1080
im = Image.new("RGB", (W * S, H * S), "white"); d = ImageDraw.Draw(im)
F = lambda n, b=False: ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf" if b else r"C:\Windows\Fonts\segoeui.ttf", n * S)
def s(*v): return [x * S for x in v]
def txt(x, y, t, n=22, b=False, col="#222", anchor="la"): d.text((x * S, y * S), t, font=F(n, b), fill=col, anchor=anchor)

txt(750, 40, "Kısa devre testi: kabloları böyle tak", 34, True, anchor="ma")
txt(750, 88, "Pil bağlı olmasın, ESP32 sadece USB ile bilgisayara bağlı.", 22, col="#555", anchor="ma")

# ---- dağıtım kartı (fotoğraftaki gibi: kondansatör üstte, kesik kenar sağda)
P = 46; X0, Y0 = 170, 190
cx = lambda c: X0 + 40 + c * P
ry = lambda r: Y0 + 40 + r * P
d.rounded_rectangle(s(X0, Y0, X0 + 80 + 3 * P, Y0 + 80 + 12 * P), radius=8 * S, fill="#2F7D46", outline="#1d5a31", width=2 * S)
for c in range(4):
    for r in range(13):
        d.ellipse(s(cx(c) - 7, ry(r) - 7, cx(c) + 7, ry(r) + 7), fill="#d9b36a")
        d.ellipse(s(cx(c) - 3, ry(r) - 3, cx(c) + 3, ry(r) + 3), fill="#1d5a31")
BLUE, RED, OR, GRN = "#2c5fd0", "#d23a3a", "#e08a1a", "#21a05b"
# alttaki köprüler (yarı saydam görünüm)
d.line(s(cx(3), ry(0), cx(3), ry(8)), fill=BLUE, width=12 * S)
d.line(s(cx(2), ry(0), cx(2), ry(8)), fill=RED, width=12 * S)
for r in (2, 4, 6, 8): d.line(s(cx(0), ry(r), cx(1), ry(r)), fill=OR, width=12 * S)
d.line(s(cx(1), ry(11), cx(3), ry(11)), fill=GRN, width=12 * S)
def pin(c, r):
    d.rectangle(s(cx(c) - 11, ry(r) - 11, cx(c) + 11, ry(r) + 11), fill="#1a1a1a")
    d.rectangle(s(cx(c) - 4, ry(r) - 4, cx(c) + 4, ry(r) + 4), fill="#e8c55a")
for r in range(1, 9): pin(2, r); pin(3, r)
for r in (2, 4, 6, 8): pin(0, r); pin(1, r)
for c in (1, 2, 3): pin(c, 11)
# kondansatör
d.line(s(cx(2), ry(0), cx(2), Y0 - 40), fill="#999", width=3 * S); d.line(s(cx(3), ry(0), cx(3), Y0 - 40), fill="#999", width=3 * S)
d.rounded_rectangle(s(cx(2) - 26, Y0 - 100, cx(3) + 26, Y0 - 38), radius=10 * S, fill="#3d6fb8")
d.rectangle(s(cx(3) + 6, Y0 - 100, cx(3) + 26, Y0 - 38), fill="#9db8e0")
txt(cx(2) - 40, Y0 - 82, "kondansatör", 18, col="#555", anchor="ra")
# sütun etiketleri
labs = [(0, "ESP'ye giden", OR), (1, "sinyal", OR), (2, "+ hattı", RED), (3, "GND hattı", BLUE)]
for i, (c, t, col) in enumerate(labs):
    yb = Y0 + 80 + 12 * P + 22 + i * 30
    d.line(s(cx(c), Y0 + 80 + 12 * P - 4, cx(c), yb + 10), fill=col, width=2 * S)
    d.line(s(cx(c), yb + 10, cx(3) + 80, yb + 10), fill=col, width=2 * S)
    txt(cx(3) + 86, yb - 4, t, 20, True, col)
txt(X0 - 12, ry(11) - 12, "3,3 V grubu", 18, True, GRN, anchor="ra")
txt(X0 + 80 + 3 * P + 8, Y0 + 250, "kenar", 16, col="#888")

# ---- ESP32 (USB üstte), sağ sıranın son pinleri
EX = 1010
names = ["G", "5V", "14", "13", "12", "11", "10", "9", "46", "3"]
ey = {n: 232 + k * 54 for k, n in enumerate(names)}
d.rounded_rectangle(s(EX - 70, 150, EX + 30, 800), radius=10 * S, fill="#1f1f24")
d.rounded_rectangle(s(EX - 50, 120, EX - 2, 168), radius=6 * S, fill="#b8bcc4"); txt(EX - 26, 128, "USB", 16, True, "#333", anchor="ma")
txt(EX - 20, 830, "ESP32 kartı", 22, True, "#333", anchor="ma")
for n in names:
    d.rectangle(s(EX - 11, ey[n] - 11, EX + 11, ey[n] + 11), fill="#111", outline="#666", width=S)
    d.rectangle(s(EX - 4, ey[n] - 4, EX + 4, ey[n] + 4), fill="#e8c55a")
    txt(EX + 44, ey[n] - 14, n, 22, True)
txt(EX + 44, ey["3"] + 30, "...", 22, True)

def kablo(c, r, n, col, yazi, yazi_col="#222"):
    x0, y0 = cx(c), ry(r); x1, y1 = EX, ey[n]
    pts = []
    for i in range(41):
        t = i / 40; a = (1 - t) ** 3; b = 3 * (1 - t) ** 2 * t; e = 3 * (1 - t) * t * t; f = t ** 3
        pts.append(((a * x0 + b * (x0 + 260) + e * (x1 - 300) + f * x1) * S, (a * y0 + b * y0 + e * y1 + f * y1) * S))
    d.line(pts, fill="white", width=11 * S, joint="curve"); d.line(pts, fill=col, width=6 * S, joint="curve")
    for (x, y) in (pts[0], pts[-1]): d.ellipse((x - 9 * S, y - 9 * S, x + 9 * S, y + 9 * S), fill=col, outline="white", width=2 * S)
    txt(EX + 100, y1 - 14, yazi, 21, True, yazi_col)
kablo(3, 1, "G", "#111", "GND hattı")
kablo(2, 3, "14", RED, "+ hattı  (GEÇİCİ: testten sonra çıkar)", RED)
kablo(0, 2, "13", "#16a085", "kondansatöre en yakın ESP pini")
kablo(0, 4, "12", "#8e44ad", "")
kablo(0, 6, "11", "#c9a400", "")
kablo(0, 8, "10", OR, "kondansatörden en uzak ESP pini")
kablo(1, 11, "9", GRN, "3,3 V grubu  (geçici)")
txt(EX + 100, ey["5V"] - 14, "boş bırak", 21, col="#888")
txt(750, 1030, "Ekranda gülen yüz = sorun yok.   Çarpı gözler = kısa devre.   Düz ağız = kablo eksik.", 23, True, "#333", anchor="ma")
im = im.resize((W, H), Image.LANCZOS); im.save("test2_kablolar.png"); print("ok")
