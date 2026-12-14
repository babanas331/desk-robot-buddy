# Robot gövdesi: baskı ve montaj

19 Kasım 2026. Parçalar `govde_cad.py` ile çizildi, `kontrol.py` ile kontrol edildi, Anycubic Slicer Next'in kendi dilimleyicisiyle dilimlendi.

## Dosyalar

| Dosya | Ne | Süre, filament |
|---|---|---|
| `1_deneme_parcasi.3mf` | Önce bunu bas: servo yuvası, kol yuvası, anahtar ve USB delikleri, mikrofon halkası, ekran penceresi | ≈18 dk, 6,4 g |
| `2_robot_parcalari.3mf` | Gövde, kapak, 2 bacak, 2 ayak, 4 panel ayağı (tek tabla) | 1 sa 58 dk, 47,2 g |
| `stl/` | Parçaların tek tek STL dosyaları (baskı yönünde) | |
| `onizleme.html`, `resim/` | Montajlı robot ve kesit görüntüleri | |

Ayarlar: Kobra X 0,4 nozul, Slicer'ın varsayılan "0.20mm Standard" ayarı (2 duvar, %15 dolgu; parçalar hafif kalsın diye), filament "Anycubic PLA @Anycubic Kobra X 0.4 nozzle - guvenli" (212 °C), destek yok, dokulu PEI tabla. 19 Kasım'da Slicer'da bu ayarla dilimlenip kaydedildi.
Dosyayı Slicer'da açınca yazıcı "Anycubic Kobra X 0.4 nozzle" olmalı. Gönderirken hangi renkte basmak istiyorsan o makarayı seç.

## Önce deneme parçası

Parçalar gelince deneme parçasında şunları dene:
1. MG90S yuvaya girip kulakları altlıklara oturuyor mu, servonun kendi vidası tutuyor mu.
2. Servonun çift kolu kol yuvasına giriyor mu (biraz boşluk normal, yapıştırılacak).
3. Ana anahtar (IC139) 6,4 mm deliğe, panel anahtarının düğmesi 4,4 mm deliğe giriyor mu.
4. USB-C kablosu 12,5×7 mm pencereden TP4056'ya ve ESP32'ye takılıyor mu.
5. Mikrofon kartı halkanın içine oturuyor mu, ekran 27,6 mm aralıklı rayların arasına giriyor mu.

Hepsi uyuyorsa 2. dosyayı bas. Uymayan olursa ölçüsünü söyle, düzeltip yeniden dilimlerim.

## Montaj sırası

1. Dört servoyu da kolları takmadan önce ortaya (90°) getir.
2. **Kalça servoları:** gövdenin içinden, mil aşağıda, tabandaki deliğe sok; kulaklar altlıklara oturur. Servonun 2 vidasıyla vidala.
3. **Bacak:** çift kolu bacağın üst plakasındaki yuvaya yapıştır (kol yana doğru). Bacağı ileri bakacak şekilde kalça miline tak, vidayı alttan bacağın içinden (5 mm delik) sık. Bunu bilek servosunu koymadan yap.
4. **Bilek servosu:** bacağa önden kaydır, mil öne, kablo ucu yukarı. Kulaklar arkadaki dayanaklara oturur, üst kulağı vidala.
5. **Ayak:** tek kolu ayak kanadının arkasındaki yuvaya yukarı bakacak şekilde yapıştır. Ayak masaya düz basarken bilek miline tak, vidayı öndeki delikten sık.
6. Bilek kablosu: bacağın üstündeki yarıktan çık, kalçanın yanındaki taban yarığından gövdeye gir. Bacak dönebilsin diye biraz bol bırak.
7. Pil arka duvardaki yuvaya (dik), pertinaks iki kalça servosunun arasına tabana.
8. **TP4056:** USB-C ucu sağ duvardaki pencereye, kart arka duvara paralel, iki küçük takozun üstünde, iki dikmeyle duvardan 3,5 mm uzakta. Çip içe baksın.
9. 5 V modülü arka sol üstte küçük takoza oturur, yapıştır.
10. Panel anahtarı içeriden arka duvardaki deliğe (iki tutucunun arası), yapıştır. Ana anahtar sağ duvardaki deliğe, somunuyla.
11. Hoparlör sol duvardaki rayların arasına, zarı ızgaraya bakacak; kenarını yapıştır. Amfi hoparlörün arkasına.
12. **Mikrofon:** pinleri çipin olduğu yüze lehimle; düz arka yüz (ses deliği) duvara bakacak, halkanın içine.
13. **Ekran:** baş aşağı (pinler altta) rayların arasına. Ekranı yakıp görüntü pencerenin ortasına gelene kadar kaydır, sonra yapıştır.
14. Kenar sensörü ön alt pahın arkasındaki iki rayın üstüne, sensör pencereye bakacak.
15. Dokunma sensörü sağ duvarın içine, dıştaki halka işaretinin arkasına. Hareket sensörü sağ duvarın önüne.
16. **ESP32:** modülün metal kapağına çift taraflı köpük bant, kapağın altına yapıştır; USB ucu kapak takılınca sağ duvardaki çentiğe gelsin. Kabloları tak, kapağı kapat.
17. Panel: 4 ayağı kapaktaki deliklere tak, paneli ayakların üstüne yapıştır. Panel kabloları arkadaki delikten girer.

## Kontrol sonuçları (`kontrol_sonuc.json`)

- Servolar yuvalarına çakışmadan oturuyor. Servo ölçüsü üreticiye göre değiştiği için kol mesafesi 6,5–12 mm arası denendi, hepsinde sorun yok.
- Kalça ±30° dönerken bacak gövdeye ve servoya değmiyor. Bacak altı ile gövde altı arası 3,6 mm (en kötü 1,1 mm).
- Bilek ±40° dönerken ayak bacağa değmiyor.
- İki kalça ters yöne dönerken: ayak uçları içe 17°'de, dışa 29°'da çarpışıyor; yazılımda sınır 15° ve 27°.
- İç parçalar (pil, kartlar, fişler, ESP32'nin 63,5–70 mm'lik tüm boyları) birbirine ve gövdeye değmiyor.
- Gövde duvarları dilimde 2 sıra ve aradaki ince dolguyla tam dolu (1,07 mm). Destek gerekmiyor: sarkan yerler 45° pah ve kısa köprüler.
- Ağırlık ≈215 g, ağırlık merkezi 64,5 mm yukarıda. Yürüme payı 0,4 sn'de 2,22× (pil azken 1,91×), yana yatış 23°, havadaki ayak 12 mm kalkıyor.
- Devrilme: öne 20,5°, arkaya 18,7°, yana 29°.

## Bilinmeyenler

- MG90S kol ölçüleri yayınlanmıyor; kol yuvalarının uçları açık ve 0,3 mm boşluklu. Kolu yapıştırınca boşluk kapanır.
- IC139 anahtarın boyun çapı yazmıyor. Delik 6,4 mm: 6 mm boyuna tam oturur, daha inceyse pul kullan.
- ESP32 kartının boyu kaynaklara göre 63,5–70 mm; çentik ve kapak hepsine uyuyor.

## Yeniden üretmek için

```bash
python -X utf8 govde_cad.py
```

```bash
python -X utf8 kontrol.py
```

Dilimleme komutları `dilim/` klasöründe (ayar dosyaları `islem_robot.json`, `filament_guvenli.json`).
