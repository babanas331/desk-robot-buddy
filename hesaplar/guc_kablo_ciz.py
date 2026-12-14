# -*- coding: utf-8 -*-
"""Güç hattı lehim resmi: TP4056 -> ana anahtar -> dağıtım kartı rayları, 5 V modülü girişi kaynağa yakın alınır."""
from PIL import Image, ImageDraw, ImageFont
S = 2; W, H = 1600, 1300
im = Image.new("RGB", (W * S, H * S), "white"); d = ImageDraw.Draw(im)
def F(n, b=False): return ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf" if b else r"C:\Windows\Fonts\segoeui.ttf", n * S)
def s(*v): return [x * S for x in v]
def txt(x, y, t, n=22, b=False, col="#222", anchor="la"): d.text((x * S, y * S), t, font=F(n, b), fill=col, anchor=anchor)
RED, BLK, BLUE, GRN, GRAY = "#d23a3a", "#222222", "#2c5fd0", "#21a05b", "#999999"
txt(W / 2, 28, "Güç kabloları: lehim sırası 1-2-3-4-5", 34, True, anchor="ma")
txt(W / 2, 76, "Pil hiçbir yere bağlı değilken. Pil en son, ayrı adımda.", 22, col="#555", anchor="ma")

# --- TP4056
TX, TY = 120, 200
d.rounded_rectangle(s(TX, TY, TX + 300, TY + 190), radius=10 * S, fill="#24468a")
pads = {"OUT+": TX + 40, "B+": TX + 115, "B−": TX + 185, "OUT−": TX + 260}
for k, x in pads.items():
    d.rectangle(s(x - 17, TY + 18, x + 17, TY + 52), fill="#d9d9d9"); d.ellipse(s(x - 6, TY + 29, x + 6, TY + 41), fill="#24468a")
    txt(x, TY + 62, k, 19, True, "white", "ma")
txt(TX + 150, TY + 120, "şarj modülü", 22, True, "#cfd8ff", "ma")
d.rectangle(s(TX + 125, TY + 190, TX + 175, TY + 210), fill="#888")

# --- ana anahtar (3 bacak, alttan)
SX, SY = 640, 160
d.rectangle(s(SX - 8, SY, SX + 8, SY + 70), fill="#bbb"); d.rectangle(s(SX - 26, SY + 60, SX + 26, SY + 95), fill="#c8c8c8")
d.rectangle(s(SX - 55, SY + 95, SX + 55, SY + 170), fill="#2a2a2a")
for k, x in (("uç", SX - 34), ("orta", SX), ("uç", SX + 34)):
    d.rectangle(s(x - 5, SY + 170, x + 5, SY + 215), fill="#d4d4d4"); txt(x, SY + 145, k, 14, True, "white", "ma")
txt(SX + 75, SY + 100, "ana anahtar", 22, True, anchor="la")
txt(SX + 75, SY + 130, "(2 bacaklıysa: iki bacağı)", 18, col="#777", anchor="la")
ORTA = (SX, SY + 212); UC = (SX + 34, SY + 212)

# --- 5 V modülü (USB aşağı bakıyor, giriş delikleri üst kenarda)
MX, MY = 150, 800
d.rounded_rectangle(s(MX, MY, MX + 260, MY + 150), radius=8 * S, fill="#2f8a4a")
d.rectangle(s(MX + 80, MY + 150, MX + 180, MY + 215), fill="#c9c9c9")
IN_M = (MX + 50, MY + 18); IN_P = (MX + 210, MY + 18)
for (x, y), t in ((IN_P, "IN+"), (IN_M, "IN−")):
    d.rectangle(s(x - 14, y - 14, x + 14, y + 14), fill="#d9d9d9"); d.ellipse(s(x - 5, y - 5, x + 5, y + 5), fill="#2f8a4a")
    txt(x, y + 22, t, 19, True, "white", "ma")
txt(MX + 130, MY + 95, "5V modülü", 22, True, "white", "ma")
d.line(s(MX + 110, MY + 215, MX + 110, MY + 250, MX + 330, MY + 250), fill=GRAY, width=4 * S); d.line(s(MX + 150, MY + 215, MX + 150, MY + 235, MX + 330, MY + 235), fill=GRAY, width=4 * S)
txt(MX + 340, MY + 228, "ESP32'ye (zaten bağlı)", 18, col=GRAY)

# --- dağıtım kartı (kullanıcının yönü: kondansatör üstte, raylar sağ kenarda)
P = 38; BX, BY = 1080, 220
cx = lambda c: BX + 30 + c * P; ry = lambda r: BY + 30 + r * P
d.rounded_rectangle(s(BX, BY, BX + 60 + 5 * P, BY + 60 + 14 * P), radius=8 * S, fill="#2F7D46")
for c in range(6):
    for r in range(15):
        d.ellipse(s(cx(c) - 6, ry(r) - 6, cx(c) + 6, ry(r) + 6), fill="#d9b36a"); d.ellipse(s(cx(c) - 2.5, ry(r) - 2.5, cx(c) + 2.5, ry(r) + 2.5), fill="#1d5a31")
d.line(s(cx(5), ry(0), cx(5), ry(8)), fill=BLUE, width=10 * S); d.line(s(cx(4), ry(0), cx(4), ry(8)), fill=RED, width=10 * S)
for r in (2, 4, 6, 8): d.line(s(cx(2), ry(r), cx(3), ry(r)), fill="#e08a1a", width=10 * S)
d.line(s(cx(3), ry(11), cx(5), ry(11)), fill=GRN, width=10 * S)
def pin(c, r):
    d.rectangle(s(cx(c) - 10, ry(r) - 10, cx(c) + 10, ry(r) + 10), fill="#1a1a1a"); d.rectangle(s(cx(c) - 3.5, ry(r) - 3.5, cx(c) + 3.5, ry(r) + 3.5), fill="#e8c55a")
for r in range(1, 9): pin(4, r); pin(5, r)
for r in (2, 4, 6, 8): pin(2, r); pin(3, r)
for c in (3, 4, 5): pin(c, 11)
d.line(s(cx(4), ry(0), cx(4), BY - 30), fill="#999", width=3 * S); d.line(s(cx(5), ry(0), cx(5), BY - 30), fill="#999", width=3 * S)
d.rounded_rectangle(s(cx(4) - 22, BY - 85, cx(5) + 22, BY - 28), radius=9 * S, fill="#3d6fb8")
txt(BX + 30 + 2.5 * P, BY + 90 + 14 * P, "dağıtım kartı", 22, True, anchor="ma")
txt(cx(5) + 40, ry(4), "GND hattı", 19, True, BLUE); txt(cx(5) + 40, ry(5) + 4, "+ hattı (içteki)", 19, True, RED)
txt(cx(5) + 40, ry(11) - 12, "3,3 V grubu", 18, True, GRN)
GIR_P = (cx(4), ry(9)); GIR_M = (cx(5), ry(9))
for p in (GIR_P, GIR_M): d.ellipse(s(p[0] - 13, p[1] - 13, p[0] + 13, p[1] + 13), outline="#ffcc00", width=4 * S)
txt(cx(5) + 40, ry(9) - 14, "rayın son pininin", 18, True, "#b8860b"); txt(cx(5) + 40, ry(9) + 12, "hemen altındaki delik", 18, True, "#b8860b")

def kablo(p0, p1, col, no, via=None, lab_t=0.5):
    pts = [p0] + (via or []) + [p1]
    xy = [(x * S, y * S) for x, y in pts]
    d.line(xy, fill="white", width=12 * S, joint="curve"); d.line(xy, fill=col, width=6 * S, joint="curve")
    for (x, y) in (pts[0], pts[-1]): d.ellipse(s(x - 9, y - 9, x + 9, y + 9), fill=col, outline="white", width=2 * S)
    i = len(pts) // 2; a, b = pts[i - 1], pts[i]
    mx, my = a[0] + (b[0] - a[0]) * lab_t, a[1] + (b[1] - a[1]) * lab_t
    d.ellipse(s(mx - 20, my - 20, mx + 20, my + 20), fill="white", outline=col, width=3 * S); txt(mx, my, str(no), 22, True, col, "mm")
OUTP = (pads["OUT+"], TY + 35); OUTM = (pads["OUT−"], TY + 35)
kablo(OUTP, ORTA, RED, 1, via=[(OUTP[0], 120), (560, 120), (560, 430), (ORTA[0], 430)])
kablo(UC, GIR_P, RED, 2, via=[(UC[0], 470), (1040, 470), (1040, GIR_P[1])])
kablo(OUTM, GIR_M, BLK, 4, via=[(OUTM[0], 160), (500, 160), (500, 640), (GIR_M[0], 640)], lab_t=0.55)
kablo(OUTM, IN_M, BLK, 5, via=[(OUTM[0], 160), (460, 160), (460, 445), (60, 445), (60, 740), (IN_M[0], 740)], lab_t=0.5)
kablo(UC, IN_P, RED, 3, via=[(UC[0], 700), (IN_P[0], 700)], lab_t=0.5)
d.ellipse(s(UC[0] - 15, 640 - 15, UC[0] + 15, 640 + 15), outline=RED, width=3 * S)  # kesişme: kablolar birbirine değmiyor
txt(TX + 150, TY - 34, "pil (en son)", 17, col=GRAY, anchor="ma")
ys = 1120
for i, t in enumerate(["1  OUT+  →  anahtarın ortadaki bacağı", "2  anahtarın uçtaki bacağı  →  kartın + hattı",
                       "3  anahtarın aynı uç bacağı  →  5V modülü IN+", "4  OUT−  →  kartın GND hattı",
                       "5  OUT−  →  5V modülü IN−"]):
    txt(120 + (i // 3) * 720, ys + (i % 3) * 40, t, 21, True, RED if i < 3 else BLK)
txt(W / 2, H - 34, "2 ile 4'ün lehimi kartta yan yana: rayları yaptığın gibi, birbirine değmesin.", 21, True, "#b8860b", "ma")
im.resize((W, H), Image.LANCZOS).save("guc_kablolari.png"); print("ok")
