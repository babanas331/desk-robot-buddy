# -*- coding: utf-8 -*-
"""Pertinaks (9 x 13 delik) delik delik yerleşimi: üstten (pinler) ve alttan (lehim köprüleri) görünüş, SVG."""
import os
P = 26          # delik aralığı (px)
COLS, ROWS = 9, 13
SERVO_ROWS = [0, 2, 4, 6]
GPIO = {0: "GPIO10", 2: "GPIO11", 4: "GPIO12", 6: "GPIO13"}
NEG, POS, SIG, V33 = "#3A6FD8", "#D9534F", "#E38B1F", "#2E9E6A"

def board(ox, oy, mirror, title):
    s = []
    def X(c): return ox + 30 + ((COLS - 1 - c) if mirror else c) * P
    def Y(r): return oy + 46 + r * P
    w = (COLS - 1) * P + 60; h = (ROWS - 1) * P + 76
    s.append(f'<rect x="{ox}" y="{oy}" width="{w}" height="{h}" rx="8" class="pk-pcb"/>')
    s.append(f'<text x="{ox + w/2}" y="{oy - 12}" text-anchor="middle" class="pk-ttl">{title}</text>')
    for c in range(COLS):
        s.append(f'<text x="{X(c)}" y="{oy + 22}" text-anchor="middle" class="pk-ix">{c + 1}</text>')
    for r in range(ROWS):
        s.append(f'<text x="{ox - 14}" y="{Y(r) + 4}" text-anchor="middle" class="pk-ix">{chr(65 + r)}</text>')
    for c in range(COLS):
        for r in range(ROWS):
            s.append(f'<circle cx="{X(c)}" cy="{Y(r)}" r="3.2" class="pk-hole"/>')
    if mirror:   # alttan: lehim köprüleri
        s.append(f'<line x1="{X(0)}" y1="{Y(0)}" x2="{X(0)}" y2="{Y(12)}" stroke="{NEG}" class="pk-br"/>')
        s.append(f'<line x1="{X(1)}" y1="{Y(0)}" x2="{X(1)}" y2="{Y(12)}" stroke="{POS}" class="pk-br"/>')
        for r in SERVO_ROWS:
            s.append(f'<line x1="{X(2)}" y1="{Y(r)}" x2="{X(4)}" y2="{Y(r)}" stroke="{SIG}" class="pk-br"/>')
        s.append(f'<line x1="{X(6)}" y1="{Y(10)}" x2="{X(8)}" y2="{Y(10)}" stroke="{V33}" class="pk-br"/>')
        # dışarıdan gelen lehimli kablolar (rayların alt ucuna)
        for (c, r, col, lab, dy) in ((1, 11, POS, "ana anahtardan + (2 kablo)", 0), (0, 12, NEG, "TP4056 OUT− (2 kablo)", 22),
                                     (1, 3, POS, "5 V modülü girişi +", 0), (0, 3, NEG, "5 V modülü girişi −", 22)):
            x0, y0 = X(c), Y(r)
            s.append(f'<path d="M{x0} {y0} L{ox + w + 34} {y0 + dy}" stroke="{col}" class="pk-wire"/>')
            s.append(f'<circle cx="{x0}" cy="{y0}" r="5" fill="{col}"/>')
            s.append(f'<text x="{ox + w + 40}" y="{y0 + dy + 4}" class="pk-lb">{lab}</text>')
    else:        # üstten: pinler ve parçalar
        for r in SERVO_ROWS:
            s.append(f'<rect x="{X(0) - 9}" y="{Y(r) - 11}" width="{2 * P + 18}" height="22" rx="4" class="pk-plug"/>')
            for c, col in ((0, NEG), (1, POS), (2, SIG)):
                s.append(f'<rect x="{X(c) - 6}" y="{Y(r) - 6}" width="12" height="12" rx="2" fill="{col}"/>')
            s.append(f'<rect x="{X(4) - 6}" y="{Y(r) - 6}" width="12" height="12" rx="2" fill="{SIG}" class="pk-out"/>')
            s.append(f'<line x1="{X(4) + 7}" y1="{Y(r)}" x2="{ox + w + 12}" y2="{Y(r)}" class="pk-ld"/>')
            s.append(f'<text x="{ox + w + 16}" y="{Y(r) + 4}" class="pk-lb">Servo {SERVO_ROWS.index(r) + 1} soketi, sinyal pini → {GPIO[r]}</text>')
        for (c, r, col) in ((0, 8, NEG), (1, 8, POS), (0, 9, NEG), (1, 9, POS), (0, 10, NEG)):
            s.append(f'<rect x="{X(c) - 6}" y="{Y(r) - 6}" width="12" height="12" rx="2" fill="{col}"/>')
        for r, t, c0 in ((8, "amfi: − GND, + Vin", 1), (9, "hareket sensörü: − GND, + VCC", 1), (10, "kenar sensörü GND", 0)):
            s.append(f'<line x1="{X(c0) + 7}" y1="{Y(r)}" x2="{ox + w + 12}" y2="{Y(r)}" class="pk-ld"/>')
            s.append(f'<text x="{ox + w + 16}" y="{Y(r) + 4}" class="pk-lb">{t}</text>')
        for c in (6, 7, 8):
            s.append(f'<rect x="{X(c) - 6}" y="{Y(10) - 6}" width="12" height="12" rx="2" fill="{V33}"/>')
        s.append(f'<line x1="{X(8)}" y1="{Y(10) + 7}" x2="{X(8)}" y2="{Y(11)}" class="pk-ld"/>')
        s.append(f'<line x1="{X(8)}" y1="{Y(11)}" x2="{ox + w + 12}" y2="{Y(11)}" class="pk-ld"/>')
        s.append(f'<text x="{ox + w + 16}" y="{Y(11) + 4}" class="pk-lb">3,3 V rayı: ESP 3V3 · mikrofon VDD · kenar VIN</text>')
        # kondansatör: bacakları 1M (−) ve 2M (+), gövdesi kartın dışına yatık
        cx, cy = (X(0) + X(1)) / 2, Y(12) + 34
        s.append(f'<line x1="{X(0)}" y1="{Y(12)}" x2="{X(0)}" y2="{cy - 14}" class="pk-leg"/>')
        s.append(f'<line x1="{X(1)}" y1="{Y(12)}" x2="{X(1)}" y2="{cy - 14}" class="pk-leg"/>')
        s.append(f'<rect x="{cx - 17}" y="{cy - 14}" width="34" height="40" rx="6" class="pk-cap"/>')
        s.append(f'<rect x="{cx - 17}" y="{cy - 14}" width="8" height="40" fill="{NEG}" opacity="0.8"/>')
        s.append(f'<text x="{cx + 24}" y="{cy + 8}" class="pk-lb">1000 µF: şeritli bacak 1M (−), uzun bacak 2M (+)</text>')
        s.append(f'<text x="{X(0)}" y="{oy + h + 8}" text-anchor="middle" class="pk-rl" fill="{NEG}">−</text>')
        s.append(f'<text x="{X(1)}" y="{oy + h + 8}" text-anchor="middle" class="pk-rl" fill="{POS}">+</text>')
    return "\n".join(s)

def svg():
    W, H = 1240, 540
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Pertinaks yerleşimi, 9 sütun 13 sıra delik. Üstten: 1. sütun eksi, 2. sütun artı ray; A, C, E, G sıralarında 4 servo soketi ve 5. sütunda sinyal pinleri; I sırasında amfi gücü, J sırasında hareket sensörü gücü, K1 kenar sensörü GND, K7-K9 3,3 volt rayı; M sırasında kondansatör. Alttan: raylar ve köprüler lehimle birleştirilir, güç kabloları raylara alttan lehimlenir">']
    out.append('''<style>
.pk-pcb{fill:#2F6B3A;opacity:.18;stroke:var(--line,#999)} .pk-hole{fill:none;stroke:#B98A3E;stroke-width:1.6}
.pk-ttl{font:700 17px var(--font-head,sans-serif);fill:var(--ink,#222)} .pk-ix{font:600 11px var(--font-mono,monospace);fill:var(--muted,#666)}
.pk-lb{font:500 12px var(--font-body,sans-serif);fill:var(--ink,#222)} .pk-rl{font:700 18px var(--font-mono,monospace)}
.pk-br{stroke-width:7;stroke-linecap:round;opacity:.85} .pk-wire{stroke-width:3;fill:none}
.pk-plug{fill:#222;opacity:.12} .pk-ld{stroke:var(--muted,#888);stroke-width:1;stroke-dasharray:3 3} .pk-out{stroke:#000;stroke-width:1} .pk-leg{stroke:#999;stroke-width:2} .pk-cap{fill:#3b3b45;opacity:.85}
</style>''')
    out.append(board(40, 50, False, "Üstten (pinlerin çıktığı yüz)"))
    out.append(board(700, 50, True, "Alttan (lehim yüzü, aynalı)"))
    out.append('</svg>')
    return "\n".join(out)

if __name__ == "__main__":
    D = os.path.dirname(os.path.abspath(__file__))
    s = svg()
    open(os.path.join(D, "plaket.svg"), "w", encoding="utf-8").write(s)
    html = '<!doctype html><meta charset="utf-8"><body style="margin:0;background:#fff">' + s + '</body>'
    open(os.path.join(D, "plaket_onizleme.html"), "w", encoding="utf-8").write(html)
    print("ok")
