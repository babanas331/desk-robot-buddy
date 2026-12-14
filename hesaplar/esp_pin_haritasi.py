# -*- coding: utf-8 -*-
"""ESP32-S3 pin haritası: hangi pine ne takılıyor (USB aşağıda, üstten görünüş)."""
from PIL import Image, ImageDraw, ImageFont
S = 2; W, H = 1500, 1450
im = Image.new("RGB", (W * S, H * S), "white"); d = ImageDraw.Draw(im)
def F(n, b=False): return ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf" if b else r"C:\Windows\Fonts\segoeui.ttf", n * S)
def s(*v): return [x * S for x in v]
def txt(x, y, t, n=22, b=False, col="#222", anchor="la"): d.text((x * S, y * S), t, font=F(n, b), fill=col, anchor=anchor)
C = {"guc": "#d23a3a", "ekran": "#7b4fd1", "mik": "#0f8f8f", "amfi": "#d9822b", "hareket": "#2c5fd0", "kenar": "#8a6d00",
     "dokun": "#c2185b", "servo": "#e08a1a", "kart": "#21a05b", "bos": "#b5b5b5"}
J1 = [("3V3", "3'lü pin grubu (dağıtım kartı)", "kart"), ("3V3", "Ekran VCC  (takılı)", "ekran"), ("RST", "", "bos"),
      ("4", "Mikrofon SCK", "mik"), ("5", "Mikrofon WS", "mik"), ("6", "Mikrofon SD", "mik"),
      ("7", "Amfi DIN", "amfi"), ("15", "Amfi BCLK", "amfi"), ("16", "Amfi LRC", "amfi"),
      ("17", "Hareket sensörü SDA", "hareket"), ("18", "Hareket sensörü SCL", "hareket"), ("8", "Dokunma OUT", "dokun"),
      ("3", "", "bos"), ("46", "", "bos"), ("9", "Dokunma VCC", "dokun"),
      ("10", "Servo 1 sinyali (karttan)", "servo"), ("11", "Servo 2 sinyali (karttan)", "servo"),
      ("12", "Servo 3 sinyali (karttan)", "servo"), ("13", "Servo 4 sinyali (karttan)", "servo"), ("14", "", "bos"),
      ("5V", "5V modülü +  (takılı)", "guc"), ("G", "5V modülü −  (takılı)", "guc")]
J3 = [("G", "Mikrofon GND", "mik"), ("TX", "", "bos"), ("RX", "", "bos"), ("1", "", "bos"), ("2", "", "bos"),
      ("42", "Ekran SCL  (takılı)", "ekran"), ("41", "Ekran SDA  (takılı)", "ekran"), ("40", "Kenar sensörü SCL", "kenar"),
      ("39", "Kenar sensörü SDA", "kenar"), ("38", "", "bos"), ("37", "", "bos"), ("36", "", "bos"), ("35", "", "bos"),
      ("0", "", "bos"), ("45", "", "bos"), ("48", "", "bos"), ("47", "", "bos"), ("21", "", "bos"), ("20", "", "bos"),
      ("19", "", "bos"), ("G", "Dokunma GND", "dokun"), ("G", "Ekran GND  (takılı)", "ekran")]
txt(W / 2, 26, "ESP32 pinleri: hangi pine ne takılıyor", 34, True, anchor="ma")
txt(W / 2, 74, "Kart üstten, USB girişleri aşağıda. (takılı) yazanlar şu an takılı. Gri pinler boş kalır.", 21, col="#555", anchor="ma")
BX0, BX1, Y0, P = 610, 890, 150, 52
d.rounded_rectangle(s(BX0, Y0 - 40, BX1, Y0 + 21 * P + 50), radius=14 * S, fill="#1f1f24")
d.rounded_rectangle(s(712, Y0 + 9 * P, 788, Y0 + 13 * P), radius=6 * S, fill="#3a3a44"); txt(750, Y0 + 11 * P, "ESP32", 17, True, "#ddd", "mm")
for ux in (BX0 + 70, BX1 - 140):
    d.rounded_rectangle(s(ux, Y0 + 21 * P + 30, ux + 70, Y0 + 21 * P + 80), radius=6 * S, fill="#b8bcc4")
txt((BX0 + BX1) / 2, Y0 + 21 * P + 92, "USB", 18, True, "#555", "ma")
for side, rows in (("L", J1), ("R", J3)):
    x = BX0 + 22 if side == "L" else BX1 - 22
    for i, (pn, lab, k) in enumerate(rows):
        y = Y0 + i * P
        col = C[k]
        d.rectangle(s(x - 12, y - 12, x + 12, y + 12), fill="#111", outline="#777", width=S); d.rectangle(s(x - 4, y - 4, x + 4, y + 4), fill="#e8c55a")
        txt(x + (24 if side == "L" else -24), y - 13, pn, 20, True, "#eee", "la" if side == "L" else "ra")
        if lab:
            if side == "L":
                d.line(s(x - 14, y, BX0 - 24, y), fill=col, width=4 * S); d.ellipse(s(BX0 - 34, y - 8, BX0 - 18, y + 8), fill=col)
                txt(BX0 - 44, y - 15, lab, 21, True, col, "ra")
            else:
                d.line(s(x + 14, y, BX1 + 24, y), fill=col, width=4 * S); d.ellipse(s(BX1 + 18, y - 8, BX1 + 34, y + 8), fill=col)
                txt(BX1 + 44, y - 15, lab, 21, True, col, "la")
txt(W / 2, H - 46, "Dağıtım kartının GND hattından ESP32'ye kablo yok: toprak bağlantısı 5V modülü üzerinden geliyor.", 20, col="#555", anchor="ma")
im.resize((W, H), Image.LANCZOS).save("esp_pin_haritasi.png"); print("ok")
