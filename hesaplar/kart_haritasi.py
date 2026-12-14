# -*- coding: utf-8 -*-
"""Dağıtım kartı haritası: kullanıcının kartı (kondansatör üstte, raylar sağ kenarda), her pine ne takılıyor."""
from PIL import Image, ImageDraw, ImageFont
S = 2; W, H = 1560, 1180
im = Image.new("RGB", (W * S, H * S), "white"); d = ImageDraw.Draw(im)
def F(n, b=False): return ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf" if b else r"C:\Windows\Fonts\segoeui.ttf", n * S)
def s(*v): return [x * S for x in v]
def txt(x, y, t, n=20, b=False, col="#222", anchor="la"): d.text((x * S, y * S), t, font=F(n, b), fill=col, anchor=anchor)
RED, BLUE, OR, GRN, BRN, GRAY = "#d23a3a", "#2c5fd0", "#e08a1a", "#21a05b", "#6b3e1f", "#9a9a9a"
txt(W / 2, 24, "Dağıtım kartı: hangi pine ne takılıyor", 34, True, anchor="ma")
txt(W / 2, 72, "Kart üstten, kondansatör yukarıda. Sağ kenardaki uzun sıra GND, yanındaki +.", 21, col="#555", anchor="ma")
P = 50; BX, BY = 470, 200
cx = lambda c: BX + 30 + c * P; ry = lambda r: BY + 30 + r * P
d.rounded_rectangle(s(BX, BY, BX + 60 + 5 * P, BY + 60 + 14 * P), radius=8 * S, fill="#2F7D46")
for c in range(6):
    for r in range(15):
        d.ellipse(s(cx(c) - 7, ry(r) - 7, cx(c) + 7, ry(r) + 7), fill="#d9b36a"); d.ellipse(s(cx(c) - 3, ry(r) - 3, cx(c) + 3, ry(r) + 3), fill="#1d5a31")
d.line(s(cx(5), ry(0), cx(5), ry(8)), fill=BLUE, width=10 * S); d.line(s(cx(4), ry(0), cx(4), ry(9)), fill=RED, width=10 * S)
for r in (2, 4, 6, 8): d.line(s(cx(2), ry(r), cx(3), ry(r)), fill=OR, width=10 * S)
d.line(s(cx(3), ry(11), cx(5), ry(11)), fill=GRN, width=10 * S)
def pin(c, r):
    d.rectangle(s(cx(c) - 12, ry(r) - 12, cx(c) + 12, ry(r) + 12), fill="#1a1a1a"); d.rectangle(s(cx(c) - 4, ry(r) - 4, cx(c) + 4, ry(r) + 4), fill="#e8c55a")
for r in range(1, 9): pin(4, r); pin(5, r)
for r in (2, 4, 6, 8): pin(2, r); pin(3, r)
for c in (3, 4, 5): pin(c, 11)
d.line(s(cx(4), ry(0), cx(4), BY - 34), fill="#999", width=3 * S); d.line(s(cx(5), ry(0), cx(5), BY - 34), fill="#999", width=3 * S)
d.rounded_rectangle(s(cx(4) - 24, BY - 96, cx(5) + 24, BY - 32), radius=10 * S, fill="#3d6fb8")
# servo fişleri (sinyal + GND/+ üç pin üstünde)
servo = {8: "Servo 1 · sol kalça", 6: "Servo 2 · sağ kalça", 4: "Servo 3 · sol ayak", 2: "Servo 4 · sağ ayak"}
for r, t in servo.items():
    d.rounded_rectangle(s(cx(3) - 16, ry(r) - 15, cx(5) + 16, ry(r) + 15), radius=4 * S, fill="#262626")
    for c, col in ((5, BRN), (4, RED), (3, OR)):
        d.ellipse(s(cx(c) - 7, ry(r) - 7, cx(c) + 7, ry(r) + 7), fill=col)
X = cx(5) + 60
def sag(r, parts, dy=0):
    y = ry(r) + dy
    d.line(s(cx(5) + 18, y, X - 8, y), fill="#bbb", width=2 * S)
    x = X
    for t, col in parts:
        txt(x, y - 14, t, 20, True, col); x += d.textlength(t, font=F(20, True)) / S + 14
for r, t in servo.items(): sag(r, [(t, "#222"), ("kahverengi GND'ye, kırmızı +'ya, turuncu içe", "#777")])
sag(1, [("GND:", BLUE), ("güç girişi (OUT−'den gelen yeşil)", "#222"), ("+: boş", GRAY)])
sag(3, [("GND:", BLUE), ("amfi GND", "#222"), ("+:", RED), ("amfi Vin", "#222")])
sag(5, [("GND:", BLUE), ("hareket sensörü GND", "#222"), ("+:", RED), ("hareket sensörü VCC", "#222")])
sag(7, [("GND:", BLUE), ("kenar sensörü GND", "#222"), ("+: boş", GRAY)])
sag(9, [("+ deliği:", RED), ("güç girişi (anahtardan gelen yeşil, LEHİM)", "#222")])
d.ellipse(s(cx(4) - 15, ry(9) - 15, cx(4) + 15, ry(9) + 15), outline="#ffcc00", width=4 * S)
y = ry(11)
d.line(s(cx(5) + 18, y, X - 8, y), fill="#bbb", width=2 * S)
txt(X, y - 14, "3'lü grup (3,3 V):", 20, True, GRN)
txt(X, y + 14, "ESP32 3V3 · mikrofon VDD · kenar sensörü VIN (üçü, hangi pine olursa)", 20, True, "#222")
for r, g in ((8, "10'a"), (6, "11'e"), (4, "12'ye"), (2, "13'e")):
    y = ry(r); d.line(s(cx(2) - 18, y, BX - 30, y), fill="#bbb", width=2 * S)
    txt(BX - 40, y - 14, f"ESP32 {g}", 20, True, OR, "ra")
txt(BX - 40, ry(1) - 14, "en içteki tek pinler:", 18, col="#777", anchor="ra")
txt(W / 2, H - 60, "Pinler arası dar gelirse fişleri biraz eğik tak; zorlama. Hiçbir şeyi 3'lü gruba + ya da GND ile karıştırma.", 19, col="#555", anchor="ma")
im.resize((W, H), Image.LANCZOS).save("kart_haritasi.png"); print("ok")
