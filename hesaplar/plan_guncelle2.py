# -*- coding: utf-8 -*-
"""Bağlantı planı, 20 Kasım: gelen kenar sensörü I2C'li (PWM yok), 3,3 V rayı, delik delik pertinaks çizimi.
plan_guncelle.py çıktısının üstüne uygulanır."""
import os
D = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(D, "robot-baglanti-plani.html")
s = open(p, encoding="utf-8").read()
svg = open(os.path.join(D, "plaket.svg"), encoding="utf-8").read()
R = []
def r(a, b): R.append((a, b))

r('<div class="stat"><i class="ok-t">yetiyor</i><b>17 / 24</b>', '<div class="stat"><i class="ok-t">yetiyor</i><b>18 / 24</b>')
r('<div class="stat"><i class="ok-t">2 yedek</i><b>38 / 40</b>', '<div class="stat"><i class="warn-t">yedek yok</i><b>40 / 40</b>')
r('<li><span class="n">J1-1</span><span class="g">3V3</span><i class="dot" style="background:var(--v33)"></i><span>Mikrofon VDD</span></li>',
  '<li><span class="n">J1-1</span><span class="g">3V3</span><i class="dot" style="background:var(--v33)"></i><span>Plaketteki 3,3 V rayı (mikrofon, kenar sensörü)</span></li>')
r('<li><span class="n">J3-9</span><span class="g">GPIO39</span><i class="dot" style="background:var(--bt)"></i><span>Kenar sensörü (PWM)</span></li>',
  '<li><span class="n">J3-8</span><span class="g">GPIO40</span><i class="dot" style="background:var(--i2c)"></i><span>Kenar sensörü SCL</span></li>\n'
  '            <li><span class="n">J3-9</span><span class="g">GPIO39</span><i class="dot" style="background:var(--i2c)"></i><span>Kenar sensörü SDA</span></li>')
r('<li><b>Boş kalan güvenli pinler:</b> 1, 2, 14, 21, 38, 40, 47.</li>', '<li><b>Boş kalan güvenli pinler:</b> 1, 2, 14, 21, 38, 47.</li>')
r('<tr><td class="m">VDD</td><td>ESP32 3V3 (J1-1)</td><td><span class="wire"><i class="sw" style="background:var(--v33)"></i>dişi-dişi</span></td><td>Sadece 3,3 V. 5 V verilirse bozulur.</td></tr>',
  '<tr><td class="m">VDD</td><td>Plaketteki 3,3 V rayı (K8)</td><td><span class="wire"><i class="sw" style="background:var(--v33)"></i>dişi-dişi</span></td><td>Sadece 3,3 V. 5 V verilirse bozulur. Ray ESP32\'nin 3V3 pininden (J1-1) beslenir.</td></tr>')
r('<tr><td class="m">VCC · GND</td><td>Plaketteki sensör gücü pinleri (pil hattı)</td><td><span class="wire"><i class="sw" style="background:var(--pos)"></i>dişi-dişi ×2</span></td><td>3–5 V ile çalışıyor. Pil çok azken servolar kalkarken bir an kapanabilir; okuma gelmezse robot durur.</td></tr>\n'
  '          <tr><td class="m">PWM</td><td>GPIO39 (J3-9)</td><td><span class="wire"><i class="sw" style="background:var(--bt)"></i>dişi-dişi</span></td><td>Pinleri lehimsiz geliyor; alt kenara lehimlenir ki fişler plakete değmesin. Sensör ön alt köşedeki pahın arkasında.</td></tr>',
  '<tr><td class="m">VIN · GND</td><td>Plaket: 3,3 V rayı (K9) · GND (K1)</td><td><span class="wire"><i class="sw" style="background:var(--v33)"></i>dişi-dişi ×2</span></td><td>Gelen kart "VL53LXX-V2": PWM yok, sadece I2C (adres 0x29). Pinleri ESP32\'yi zorlamasın diye 3,3 V ile beslenir.</td></tr>\n'
  '          <tr><td class="m">SDA · SCL</td><td>GPIO39 · GPIO40 (J3-9, J3-8)</td><td><span class="wire"><i class="sw" style="background:var(--i2c)"></i>dişi-dişi ×2</span></td><td>XSHUT ve GPIO1 boş. Pinler sensörün olmadığı yüzden çıkar, sensör pahtaki pencereye bakar.</td></tr>\n'
  '          <tr><td class="m">3,3 V rayı girişi</td><td>ESP32 3V3 (J1-1) → plaket K7</td><td><span class="wire"><i class="sw" style="background:var(--v33)"></i>dişi-dişi</span></td><td>Mikrofon ve kenar sensörü buradan beslenir.</td></tr>')
r('<tr><td>1×40 erkek pin header</td><td>Plaketteki soketler</td><td><span class="mk ok">22 pin kullanılacak</span></td>',
  '<tr><td>1×40 erkek pin header</td><td>Plaketteki soketler</td><td><span class="mk ok">24 pin kullanılacak</span></td>')
r('<tr><td>Pertinaks, 22 pin, 1000 µF</td>', '<tr><td>Pertinaks, 24 pin, 1000 µF</td>')

# pertinaks bölümü
i0 = s.index('  <section id="plaket">'); i1 = s.index('</section>', i0) + len('</section>')
plaket = f'''  <section id="plaket">
    <h2>Plaket yerleşimi</h2>
    <p class="sub">Pertinaksdan 9 sütun × 13 sıra delik (≈2,3×3,4 cm) kes. 24 erkek pin kullanılır. Solda 1. sütun − rayı, 2. sütun + rayı; ikisi de A'dan M'ye kadar alttan lehimle birleştirilir ama <b>birbirine asla değmez</b>. Servo fişi kahverengi kablo 1. sütuna gelecek şekilde takılır.</p>
    <div class="diagram">
{svg}
    </div>
    <div class="legend">
      <span><i class="sw" style="background:#3A6FD8"></i>− rayı ve GND pinleri</span>
      <span><i class="sw" style="background:#D9534F"></i>+ rayı (pil, ana anahtardan sonra)</span>
      <span><i class="sw" style="background:#E38B1F"></i>servo sinyali: 3. sütundan 5. sütuna köprü</span>
      <span><i class="sw" style="background:#2E9E6A"></i>3,3 V rayı (K7–K9), pil hattından ayrı</span>
    </div>
    <div class="note">
      <h3>Pin parçaları (pin şeridinden kopar)</h3>
      <ul>
        <li>4 tane 3'lü: servo soketleri A1–A3, C1–C3, E1–E3, G1–G3.</li>
        <li>4 tek pin: servo sinyal pinleri A5, C5, E5, G5.</li>
        <li>2 tane 2'li: amfi gücü I1–I2, hareket sensörü gücü J1–J2. 1 tek pin: kenar sensörü GND K1.</li>
        <li>1 tane 3'lü: 3,3 V rayı K7–K9.</li>
        <li>Kısa uçları üstten geçir, alttan lehimle. Köprüleri lehimle ya da şeritten çekilmiş bir pini tel gibi yatırıp yap.</li>
      </ul>
    </div>
  </section>'''
s = s[:i0] + plaket + s[i1:]
r("Evdeki pertinaksdan 2,2×3,4 cm kes. 4 servo soketi (4×3 pin), 4 sinyal pini, 2 amfi gücü pini ve 4 sensör gücü pinini lehimle. + ve − raylarını çek, kondansatörü uzun bacağı + rayına gelecek şekilde tak.",
  "Pertinaksdan 9×13 delik kes. Çizimdeki 24 pini lehimle: 4 servo soketi, 4 sinyal pini, amfi ve hareket sensörü gücü, kenar sensörü GND'si, 3,3 V rayı. Alttan 1. ve 2. sütunu A'dan M'ye birleştir (ikisi birbirine değmesin), sinyal ve 3,3 V köprülerini yap. Kondansatörün uzun bacağı M2'ye, şeritli bacağı M1'e.")
missing = [a[:80] for a, b in R if a not in s]
assert not missing, missing
for a, b in R:
    s = s.replace(a, b)
open(p, "w", encoding="utf-8").write(s)
print("ok", len(s))
