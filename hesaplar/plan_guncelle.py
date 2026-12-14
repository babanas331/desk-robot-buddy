# -*- coding: utf-8 -*-
"""Bağlantı planı sayfasını basılacak gövdeye göre günceller (19 Kasım 2026). Yedek: robot-baglanti-plani_v11.html"""
import os, shutil
D = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(D, "robot-baglanti-plani.html")
bk = os.path.join(D, "robot-baglanti-plani_v11.html")
if not os.path.exists(bk):
    shutil.copy(p, bk)
s = open(bk, encoding="utf-8").read()
R = []
def r(a, b): R.append((a, b))

r('<p class="eyebrow">ESP32-S3 · iki ayaklı masa robotu · 4. kontrol</p>', '<p class="eyebrow">ESP32-S3 · iki ayaklı masa robotu · basılacak gövde</p>')
r('<p class="lead">Her şey baştan kontrol edildi: sepetlerdeki parçalar, parça sayfalarındaki değerler, pinler, güç, akım ve yürüyüş. Parçalar gelince ölçüp kesinleştireceğim.</p>',
  '<p class="lead">Her şey baştan kontrol edildi: sepetlerdeki parçalar, parça sayfalarındaki değerler, pinler, güç, akım ve yürüyüş. Gövde de çizildi ve dilimlendi; sayılar artık çizilen gerçek parçalardan. Parçalar gelince ölçüp kesinleştireceğim.</p>')
r('<div class="stat"><i class="ok-t">küçük gövdeyle</i><b>≈225 g</b><span>robotun ağırlığı (205–245)</span></div>',
  '<div class="stat"><i class="ok-t">çizimden</i><b>≈215 g</b><span>robotun ağırlığı (200–240)</span></div>')
r('<div class="stat"><i class="ok-t">simülasyonla</i><b>2,1×</b><span>bilek servosu payı, normal yürüyüş</span></div>',
  '<div class="stat"><i class="ok-t">simülasyonla</i><b>2,2×</b><span>bilek servosu payı, normal yürüyüş</span></div>')

NEW_DEG = '''  <section id="degisenler">
    <h2>Gövde çizilince neler değişti</h2>
    <p class="sub">19 Kasım: gövde, kapak, bacaklar ve ayaklar 3 boyutlu çizildi, servolar ve kartlarla tek tek çarpıştırılarak kontrol edildi, Slicer'ın kendi dilimleyicisiyle dilimlendi. Ayrıntılar ve 3 boyutlu model: <a href="#">Masa Robotu Prototipi</a>.</p>
    <ul class="checks">
      <li><span class="chip ok">Tamam</span><span><b>Basılacak dosyalar hazır.</b> Önce ≈18 dakikalık deneme parçası (servo yuvası, kol yuvası, anahtar ve USB delikleri, mikrofon halkası, ekran penceresi), sonra bütün parçalar tek tablada 1 saat 58 dakika, 47 g. Destek gerekmiyor. Dosyalar <code>masa-robotu\\govde</code> klasöründe.</span></li>
      <li><span class="chip warn">Dikkat</span><span><b>Servo ölçüleri üreticiye göre değişiyor.</b> MG90S'in kulak yüksekliği ve kol ölçüleri yayınlanmıyor, kaynaklar birbirini tutmuyor. Yuvalar 0,3 mm boşluklu, kol yuvalarının uçları açık; kollar yapıştırılacak. Kol mesafesinin 6,5–12 mm arası her değeri denendi, hiçbirinde çarpışma yok.</span></li>
      <li><span class="chip ok">Düzeltme</span><span><b>Kalça milleri 4 mm arkaya, 1,4 mm dışa alındı (±19,4, ortadan 6 mm arkada).</b> Eski yerde kalça servosunun ön kulağı ön alt pahın içine giriyordu. Ayaklar yerinde kaldı, denge değişmedi.</span></li>
      <li><span class="chip ok">Düzeltme</span><span><b>Gövde 3 mm yükseldi, boy panel dahil ≈113 mm.</b> Bacağın içindeki bilek servosunun kulağına ve kalça kolunun altına yer gerekti. Bilek ekseni 15,5 mm'de.</span></li>
      <li><span class="chip ok">Tamam</span><span><b>Ağırlık çizimden ≈215 g, yürüme payı 2,2×.</b> Basılan parçalar eski tahminden hafif çıktı (gövde ve kapak ≈35 g). Ağırlığı 0,4 sn'de aktarınca pay 2,22× (pil azken 1,91×), yana yatış 23°.</span></li>
      <li><span class="chip rule">Kural</span><span><b>Kalçalar ters yöne dönerken sınır var.</b> Ayak uçları içe 17°'de, dışa 29°'da birbirine değiyor; yazılım 15° ve 27°'de duracak. Aynı yöne dönüşte sınır yok, bilek 40°'ye kadar serbest.</span></li>
      <li><span class="chip ok">Düzeltme</span><span><b>Dokunma sensörü sağ duvarın ortasına indi.</b> Şarj USB-C'sinin penceresi eski yerine denk geliyordu. Dışta oyuk bir halka nereye dokunulacağını gösteriyor. Pinler aynı.</span></li>
      <li><span class="chip ok">Tamam</span><span><b>ESP32 kapağın altına yapışıyor.</b> Modülün metal kapağına çift taraflı köpük bant; USB ucu sağ duvarın üstündeki çentiğe gelir. Kartın boyu kaynaklara göre 63,5–70 mm, çentik hepsine uyuyor.</span></li>
      <li><span class="chip ok">Tamam</span><span><b>Kenar sensörü biraz yükseldi.</b> Masadan ≈54 mm yukarıda, ayak ucunun 54 mm önünü görüyor. Düz masada ≈77 mm okur, eşik 105 mm.</span></li>
      <li><span class="chip warn">Dikkat</span><span><b>Şarj modülü ısınıyor.</b> 1 A şarjda 1–1,8 W ısı çıkarır. Çipli yüzü içe bakıyor, arka duvardan 3,5 mm uzakta iki dikmeye dayalı, arkasında 4 havalandırma yarığı, pilin 5 mm üstünde.</span></li>
      <li><span class="chip warn">Dikkat</span><span><b>Güneşte panel ısınır.</b> Cam arkasında güneş alan panel çevresinden ≈20–25 °C daha sıcak olur. Panel 4 küçük ayak üstünde, kapaktan 3 mm yukarıda. Yazın öğlen güneşinde saatlerce bırakılmamalı: LiPo 45 °C'nin üstünde şarj edilmemeli.</span></li>
      <li><span class="chip rule">Kural</span><span><b>Servolar aynı anda kalkmaz.</b> Dördü birden harekete başlarsa birkaç milisaniye ≈2,8 A çekiliyor; pil koruması 3 A'de keser. Yazılım servoları 20 ms arayla başlatacak, yürürken ses kısık olacak.</span></li>
      <li><span class="chip rule">Kural</span><span><b>Dönüşte ayak kaymasın.</b> Tek ayak üstünde dönerken PLA taban masada sınıra yakın (1,4×). Ayak altına kaydırmaz bant yapıştırılınca pay 2,8× olur; ya da dönüş 0,5 sn'den hızlı yapılmaz.</span></li>
      <li><span class="chip ok">Tamam</span><span><b>Sepette değişiklik gerekmedi.</b> Vida da gerekmiyor: servoların kendi vidaları yetiyor.</span></li>
    </ul>
  </section>'''
i0 = s.index('  <section id="degisenler">'); i1 = s.index('</section>', i0) + len('</section>')
s = s[:i0] + NEW_DEG + s[i1:]

r('<li><b>Evde olmalı:</b> micro-USB veri kablosu (köprü kart için), izole bant, sıcak silikon ya da çift taraflı bant, ayak altı için kaydırmaz bant.</li>',
  '<li><b>Evde olmalı:</b> micro-USB veri kablosu (köprü kart için), izole bant, sıcak silikon ya da Japon yapıştırıcı (servo kolları için), çift taraflı köpük bant (ESP32 için), ayak altı için kaydırmaz bant.</li>')
r('<li><b>Belki:</b> birkaç M2 vida, gövde tasarımı bitince netleşir.</li>', '<li><b>Vida gerekmiyor:</b> kalça servoları ve bilek servolarının üst kulağı servoların kendi vidalarıyla tutturuluyor.</li>')
r('<td>Önce mikrofonun 6 pinini lehimle.</td>', '<td>Önce mikrofonun 6 pinini çipin olduğu yüze lehimle; ses deliği olan düz yüz duvara bakacak.</td>')
r('<td>Sağ yan duvarın üst ortasına içten yapışır, dokunuşu 1 mm duvardan algılar.</td>', '<td>Sağ yan duvarın ortasına, dıştaki halka işaretinin arkasına içten yapışır; dokunuşu 1 mm duvardan algılar.</td>')
r("Okuma 100 mm'yi geçerse (masa kenarı) durup geri adım atar.", "Okuma 105 mm'yi geçerse (masa kenarı) durup geri adım atar.")
r('Çipli yüz içe bakar, kart kenarlarından tutulur, arkasında havalandırma, pilin 5 mm üstünde.', 'Çipli yüz içe bakar, arka duvardan 3,5 mm uzakta iki dikmeye dayalı, arkasında havalandırma, pilin 5 mm üstünde.')

r('<tr><td>Gövde kabuğu ve tutucular (1 mm duvar, yüzey alanından hesap)</td><td>≈39 g</td></tr>', '<tr><td>Gövde ve kapak (çizimden, 1 mm duvar)</td><td>34,7 g</td></tr>')
r('<tr><td>2 bacak, 2 ayak (hesap)</td><td>≈20 g</td></tr>', '<tr><td>2 bacak, 2 ayak (çizimden)</td><td>16,2 g</td></tr>')
r('<tr><td>Hoparlör, amfi (sayfa: 3 g), mikrofon</td><td>≈9,5 g</td></tr>', '<tr><td>Hoparlör (sayfa: 3 g), amfi (sayfa: 3 g), mikrofon</td><td>≈7,5 g</td></tr>')
r('<tfoot><tr><td>Toplam</td><td>≈225 g (205–245)</td></tr></tfoot>', '<tfoot><tr><td>Toplam</td><td>≈215 g (200–240)</td></tr></tfoot>')
r('aria-label="Bilek servosundan istenen kuvvet, servonun hızlanınca kaybettiği kuvvet dahil, kg·cm: normal yürüyüşte 0,69, hızlı harekette 0,88;',
  'aria-label="Bilek servosundan istenen kuvvet, servonun hızlanınca kaybettiği kuvvet dahil, kg·cm: normal yürüyüşte 0,64, hızlı harekette 0,81;')
r('<span>Gereken · normal yürüyüş (0,4 sn)</span><b>0,69</b></div><div class="track"><div class="fill need" style="left:0;width:28.8%"></div>',
  '<span>Gereken · normal yürüyüş (0,4 sn)</span><b>0,64</b></div><div class="track"><div class="fill need" style="left:0;width:26.7%"></div>')
r('<span>Gereken · hızlı hareket, dans (0,3 sn)</span><b>0,88</b></div><div class="track"><div class="fill need" style="left:0;width:36.7%"></div>',
  '<span>Gereken · hızlı hareket, dans (0,3 sn)</span><b>0,81</b></div><div class="track"><div class="fill need" style="left:0;width:33.8%"></div>')
r('<tr><td>0,5 sn · yavaş</td><td>2,3×</td><td>2,0×</td></tr>', '<tr><td>0,5 sn · yavaş</td><td>2,5×</td><td>2,2×</td></tr>')
r('<tr><td>0,4 sn · normal</td><td>2,1×</td><td>1,8×</td></tr>', '<tr><td>0,4 sn · normal</td><td>2,2×</td><td>1,9×</td></tr>')
r('<tr><td>0,3 sn · hızlı, dans</td><td>1,6×</td><td>1,4×</td></tr>', '<tr><td>0,3 sn · hızlı, dans</td><td>1,75×</td><td>1,5×</td></tr>')
r('<tr><td>0,25 sn · kullanılmayacak</td><td>1,3×</td><td>1,1×</td></tr>', '<tr><td>0,25 sn · kullanılmayacak</td><td>1,4×</td><td>1,2×</td></tr>')
r('<b>Yürür; normal yürüyüşte 2,1× pay</b>', '<b>Yürür; normal yürüyüşte 2,2× pay</b>')
r('<span>Hesap: gövde ağırlığı bir ayağın üstüne gelsin diye ≈25° yatıyor.', '<span>Hesap: gövde ağırlığı bir ayağın üstüne gelsin diye ≈23° yatıyor.')
r('<li><b>Devrilme:</b> iki ayaktayken öne 22°, arkaya 19°, yana 30° eğilince devrilir. Tek ayaktayken yana 13°; servo konumu 1° şaşsa ağırlık merkezi sadece 1 mm kayar.</li>',
  '<li><b>Devrilme:</b> iki ayaktayken öne 20,5°, arkaya 18,7°, yana 29° eğilince devrilir. Tek ayaktayken yana 12°; servo konumu 1° şaşsa ağırlık merkezi sadece 1 mm kayar.</li>')
r('<li><b>Adım yüksekliği:</b> havadaki ayak ≈13 mm kalkıyor.</li>',
  "<li><b>Adım yüksekliği:</b> havadaki ayak ≈12 mm kalkıyor.</li>\n            <li><b>Kalçalar ters yöne:</b> ayak uçları içe 15°, dışa 27°'den fazla dönmeyecek; aynı yöne dönüşte sınır yok.</li>")

NEW_GOVDE = '''  <section id="govde">
    <h2>Gövde</h2>
    <div class="two">
      <div class="note">
        <h3>Ölçü ve yerleşim</h3>
        <ul>
          <li><b>Gövde:</b> 75×59×61,4 mm, üstü açık kutu, yan duvarlar 1 mm, taban 1,6 mm, ön alt köşesi 14 mm 45° pah. Kapak dıştan 4 mm etekle geçer. Boy panel dahil ≈113 mm.</li>
          <li><b>Kalça servoları:</b> içeriden tabandaki deliğe girer, kulakları 2 mm'lik altlıklara kendi vidasıyla vidalanır. Milleri ±19,4 mm, ortadan 6 mm arkada.</li>
          <li><b>Bacak:</b> bilek servosu içinde dik, mili öne bakar. Üstteki plakada kalça servosunun çift kolu yana doğru yatar.</li>
          <li><b>Ayak:</b> 46×30 mm taban; önündeki kanatta bilek servosunun tek kolu yukarı bakar. Bacak hangi açıda olursa olsun tabana değmiyor.</li>
          <li><b>En altta:</b> pil (arka duvarda dik, yan dolgu ve ön dudakla tutulur) ve plaket (iki kalça servosunun arası). Ağırlık merkezi masadan 64,5 mm yukarıda.</li>
          <li><b>Anten:</b> ESP32 modülünün USB'nin karşı ucu, gövdenin sol üst köşesi. Pilden ve servolardan uzakta; güneş panelinin altında kaldığı için Wi-Fi zayıf kalırsa panel ayakları uzatılabilir.</li>
          <li><b>Havalandırma:</b> şarj modülünün arkasında 4 yarık, kapakta şarj modülünün üstünde 3 yarık. Panel 3 mm ayaklar üstünde olduğu için tepede de hava dolaşır.</li>
        </ul>
      </div>
      <div class="note">
        <h3>Dışarıdan erişilecekler</h3>
        <ul>
          <li><b>Sağ yan:</b> arka üstte şarj USB-C'si (12,5×7 mm pencere), ön üstte ESP32'nin USB'si (çentik), arka altta ana anahtar (6,4 mm delik), ortada dokunma halkası.</li>
          <li><b>Arka:</b> panel anahtarı (4,4 mm delik) ve havalandırma yarıkları.</li>
          <li><b>Ön:</b> ortada 25×15 mm ekran penceresi; robotun solunda (karşıdan bakınca sağda) 3 mm mikrofon deliği; alt pahda kenar sensörünün penceresi.</li>
          <li><b>Sol yan:</b> hoparlörün 41 delikli ızgarası.</li>
          <li><b>Panel:</b> kapağın üstünde 4 küçük ayakta, kablosu kapağın arkasındaki delikten.</li>
          <li><b>Ayak altı:</b> kaydırmaz bant yapıştırılacak düz yüzey.</li>
        </ul>
      </div>
    </div>
  </section>'''
i0 = s.index('  <section id="govde">'); i1 = s.index('</section>', i0) + len('</section>')
s = s[:i0] + NEW_GOVDE + s[i1:]

r('      <li><div><h3>Plaketi hazırla</h3>',
  "      <li><div><h3>Deneme parçasını bas</h3><p>Parçalar gelince önce <code>1_deneme_parcasi.3mf</code> (≈18 dk). Servo yuvasına, kol yuvasına, anahtar ve USB deliklerine, mikrofon halkasına ve ekran penceresine parçaları takıp dene. Uyarsa <code>2_robot_parcalari.3mf</code>'yi bas (≈2 saat); uymayan olursa ölçüsünü söyle, düzeltirim.</p></div></li>\n"
  "      <li><div><h3>Plaketi hazırla</h3>")
r('<li><div><h3>Servoları tek tek tak</h3><p>Her servoyu orta konuma (90°) getir, sonra gövdeye monte et. Önce tek servo, sonra hepsi.</p></div></li>',
  '<li><div><h3>Servoları ve bacakları tak</h3><p>Her servoyu kolu takılmadan orta konuma (90°) getir. Kalça servolarını içeriden tabana vidala. Çift kolu bacağın üst plakasına yapıştır, bacağı ileri bakacak şekilde kalça miline tak, vidasını alttan bacağın içinden sık. Sonra bilek servosunu bacağa önden kaydırıp üst kulağını vidala; tek kolu ayağın kanadına yukarı bakacak şekilde yapıştır, ayağı düz basarken bilek miline tak, vidasını önden sık. Bilek kablosu bacağın üstündeki yarıktan, kalçanın yanındaki taban yarığından gövdeye girer.</p></div></li>')
r("Henüz takılmamış parçaların yerine gövdeye bozuk para koyup toplamı ≈225 g'a getir,", "Henüz takılmamış parçaların yerine gövdeye bozuk para koyup toplamı ≈215 g'a getir,")
r('<li><div><h3>Pille ilk açılış</h3><p>USB kablosunu çıkar, ana anahtarı aç. Robot pille açılıyorsa gövdeyi kapat.',
  "<li><div><h3>Kartları yerleştir</h3><p>Ekranı baş aşağı rayların arasına koyup görüntü pencerenin ortasına gelene kadar kaydır, yapıştır. Hoparlör sol duvardaki raylara, şarj modülü arka sağa (USB-C sağ duvardaki pencereye), 5 V modülü arka sola, kenar sensörü pahın arkasındaki raylara, dokunma sensörü sağ duvardaki halkanın arkasına. ESP32'yi modülünün metal kapağından köpük bantla kapağın altına yapıştır; USB ucu sağ duvardaki çentiğe gelsin.</p></div></li>\n"
  "      <li><div><h3>Pille ilk açılış</h3><p>USB kablosunu çıkar, ana anahtarı aç. Robot pille açılıyorsa kapağı kapat.")
r('<footer>4. kontrol · 17 Kasım 2026 · Fizik ve matematikle baştan:',
  '<footer>Basılacak gövde · 19 Kasım 2026 · Gövde çizildi ve dilimlendi; ağırlık, yürüme payı, devrilme ve kenar sensörü sayıları çizilen parçalardan yeniden hesaplandı. Önceki 4. kontrol (17 Kasım), fizik ve matematikle baştan:')
r('Gövde küçültüldü. Robotun 3 boyutlu yerleşimi ve dış tasarımı: <a href="#">Masa Robotu Prototipi</a>.',
  'Gövde küçültüldü. Basılacak parçaların 3 boyutlu modeli ve iç yerleşim: <a href="#">Masa Robotu Prototipi</a>.')

missing = [a[:90] for a, b in R if a not in s]
assert not missing, missing
for a, b in R:
    s = s.replace(a, b)
open(p, "w", encoding="utf-8").write(s)
print("ok", len(s))
