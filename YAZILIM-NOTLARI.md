# Masa Robotu: yazılım için notlar

Bu dosya 17 Kasım 2026'daki 4. tam kontrolün (fizik simülasyonu, akım, ısı, pin ve kablo hesapları) yazılımda kullanılacak sonuçlarıdır.
**19 Kasım 2026:** basılacak gövde çizildi (`govde/` klasörü). Gerçek parça ölçülerine göre kalça milleri, bilek ekseni, ağırlık, yürüme payları ve kenar sensörü mesafeleri güncellendi; aşağıdaki sayılar yeni hal.
Sayıların hepsi `robot_ayarlar.h` içinde sabit olarak da var. "ÖLÇÜLECEK" yazanlar parçalar gelince denenip düzeltilecek başlangıç değerleri.
Hesapların kendisi `hesaplar/` klasöründe (Python), sayfaların kaynağı da orada.

- Bağlantı planı: hesaplar/robot-baglanti-plani.html
- Prototip (3B yerleşim): govde/robot-prototip.html

## 1. Kart ve derleme

- Kart: ESP32-S3-DevKitC-1 N16R8 (16 MB flash, 8 MB **octal** PSRAM, 3,3 V).
- Arduino IDE: "ESP32S3 Dev Module", Flash 16 MB, PSRAM = "OPI PSRAM". Programlama "COM" yazan USB-C'den.
- PSRAM 35, 36, 37 numaralı pinleri kullanıyor. Bu pinlere hiçbir şey bağlanmaz.

## 2. Pinler (son hal)

| İş | Pin | Not |
|---|---|---|
| Mikrofon INMP441 SCK / WS / SD | GPIO4 / 5 / 6 | I2S0, sadece okuma. L/R GND'ye bağlı: sol kanal |
| Amfi MAX98357 DIN / BCLK / LRC | GPIO7 / 15 / 16 | I2S1, sadece yazma. Kazanç 9 dB, SD boş: L+R karışık çalar |
| Ekran SSD1306 SDA / SCL | GPIO41 / GPIO42 | I2C0, adres 0x3C. **Ekran baş aşağı takılı: görüntüyü 180° çevir** |
| Hareket MPU6050 SDA / SCL | GPIO17 / GPIO18 | I2C1 (ayrı hat), adres 0x68 |
| Servo 1 sol kalça | GPIO10 | LEDC, 50 Hz |
| Servo 2 sağ kalça | GPIO11 | LEDC, 50 Hz |
| Servo 3 sol bilek | GPIO12 | LEDC, 50 Hz |
| Servo 4 sağ bilek | GPIO13 | LEDC, 50 Hz |
| Kenar sensörü VL53L0X SDA / SCL | GPIO39 / GPIO40 | **20 Kasım: gelen kart PWM'siz ("VL53LXX-V2", sadece I2C, 0x29).** Kendi pinlerinde; Wire1'i hareket sensörüyle sırayla kullanır. VIN 3,3 V'tan (plaketteki 3V3 rayı, mikrofonla ortak), XSHUT/GPIO1 boş |
| Dokunma TTP223 çıkışı | GPIO8 | giriş, dokununca HIGH |
| Dokunma TTP223 gücü | GPIO9 | **çıkış, açılışta HIGH yap**, sonra 500 ms bekle (sensör kendini ayarlar, o an dokunulmamalı) |

- Boş kalan güvenli pinler: 1, 2, 14, 21, 38, 47.
- Dokunulmayacaklar: 0, 3, 45, 46 (açılış), 19, 20 (USB), 35–37 (PSRAM), 43, 44 (seri port), 48 (renkli LED).
- Kenar sensörü ve hareket sensörü pil hattından, ekran ve mikrofon kartın 3,3 V'undan, ESP32 5 V modülünden beslenir.

## 3. Robotun ölçüleri (hesaplanan)

- Ağırlık ≈215 g (CAD hesabı, 200–240). Ağırlık merkezi masadan 64,5 mm yukarıda, ortadan 3,2 mm arkada.
- Ayak merkezleri x = ±21 mm (aralarında 42 mm). Kalça milleri x = ±19,4, y = −6 mm (ortadan 6 mm arkada). Ayaklar 46×30 mm.
- Bilek ekseni masadan 15,5 mm yukarıda. Gövde altı 44,85 mm'de, gövde 75×59×61,4 mm, panel dahil toplam yükseklik ≈113,5 mm.
- Dönme ataleti (ağırlık merkezinde, kg·m²): Ixx 2,54e-4, Iyy 2,97e-4, Izz 1,60e-4.

## 4. Yürüyüş

### Ağırlık aktarma (bilek servoları)
- Ağırlığı bir ayağın üstüne almak için gövde **≈23°** yana yatar (θ\* = 23,1°).
- Hareket eğrisi "min-jerk": `açı(t) = θ* · (10s³ − 15s⁴ + 6s⁵)`, `s = t / T`. Başta ve sonda hız ve ivme sıfır, servo sarsılmaz.
- Servo güç payı (aktarma süresi T'ye göre):

| T | Pil dolu (servoda ≈3,4 V) | Pil azken (≈3,0 V) | Kullanım |
|---|---|---|---|
| 0,50 sn | 2,51× | 2,18× | yavaş, pil azken |
| 0,40 sn | 2,22× | 1,91× | **normal** |
| 0,30 sn | 1,75× | 1,48× | hızlı hareket, dans (kısa süreli) |
| 0,25 sn | 1,41× | 1,18× | **kullanılmayacak** |

- Servonun fiziksel sınırı: 23° yatırmayı en hızlı ≈0,12 sn'de yapabilir.
- Hedef pay en az 2×: servo gücünün yarısından fazla zorlanırsa ısınır ve titrer.
- Gereken en büyük kuvvet: duruşta 0,45, T=0,5'te 0,52, T=0,4'te 0,56, T=0,3'te 0,67 kg·cm. MG90S'in verebildiği: 3,4 V'ta 1,42, 3,0 V'ta 1,25 kg·cm.

### Adım (kalça servoları)
- Kalça dönüşü ±20–25° (ÖLÇÜLECEK). Adım boyu ≈15 mm, yaklaşık saniyede bir adım.
- Kalça servosu gövdeyi döndürmek için gücünün sadece %5'ini kullanıyor.
- **Kayma:** tek ayak üstünde 25° dönüşü 0,3 sn'de yapmak 6,9 mN·m ister. PLA taban (sürtünme ≈0,3) 9,8 mN·m tutar (1,4×), kaydırmaz bantla (≈0,6) 19,5 mN·m (2,8×). Bant yoksa dönüş ≥0,5 sn olsun (2,5 mN·m, 3,9×).
- İleri adımda gereken sürtünme sadece 0,08 (T=0,4).
- Havadaki ayak masadan ≈12 mm kalkar (11,8).
- **Kalçalar ters yöne dönerken sınır:** ayak uçları içe en fazla 15° (17°'de ayaklar çarpışır), dışa en fazla 27° (29°'da çarpışır). Aynı yöne dönüşte sınır yok.
- Bilek (bacak ile ayak arası) 40°'ye kadar hiçbir yere değmiyor.

### Devrilme sınırları (düşme algılamada kullanılacak)
- İki ayak üstünde: öne 20,5°, arkaya 18,7°, yana 29° eğilince devrilir.
- Tek ayak üstünde (planlanan 23° yatışın üstüne): yana 12°, öne 19°, arkaya 18°.
- Servo açısı 1° şaşarsa ağırlık merkezi ≈1 mm kayar, sorun değil.
- **Başlangıç değeri (ÖLÇÜLECEK):** ölçülen eğim beklenenden 15°'ten fazla saparsa ya da öne/arkaya 20°'yi geçerse "düşüyor" say: hareketi durdur, servo sinyallerini kes (düşmüş robotta takılı servolar 0,5 A'er çeker).

### Servo kuralları
- Servoları **aynı anda başlatma.** Dördü birden kalkarsa birkaç ms ≈2,8 A çekiliyor, pil koruması 3 A'de devreyi keser. Açılışta servoları 20 ms arayla tek tek bağla; duruştan harekete geçerken de başlangıçları 20 ms kaydır.
- Robot dururken servo sinyalini kes (detach). Bekleme akımı düşer, servolar ısınmaz.
- Servo sinyali her 20 ms'de bir güncellenir; hareket eğrisi bu adımlarla örneklenir.
- **ESP32-S3'te LEDC en fazla 14 bit.** `ledcSetup(kanal, 50, 14)`, darbe = µs × 16383 / 20000. 16 bit verilirse kurulum sessizce başarısız olur, servo sinyal almaz (20 Kasım testinde görüldü).
- MG90S darbe aralığı ve orta nokta ÖLÇÜLECEK (genelde 500–2400 µs, orta 1500 µs). Montajdan önce hepsi 90°'ye getirilir.
- **Pil azalınca yavaşla:** ağırlık aktarma 0,4 → 0,5 sn. Hareket sensörüyle gerçek yatma hızı ölçülüp komutla karşılaştırılabilir; servo geride kalıyorsa pil azalmıştır (eşik ÖLÇÜLECEK).
- Servo bir yere takılırsa (komut ile ölçülen eğim 300 ms'den uzun tutmuyorsa) dur, sinyali kes.

## 5. Kenar sensörü (VL53L0X, 45° aşağı)

- Sensör masadan ≈54 mm yukarıda, ayak ucunun ≈54 mm önündeki masaya bakıyor (≈3,5 adım).
- Düz masada okuma ≈77 mm, robot bir ayağa yatmışken ≈83 mm.
- **Okuma > 105 mm → masa kenarı:** hemen dur, bir adım geri at.
- **Okuma gelmiyor (≈100 ms) → dur.** Pil çok azken servoların kalkış anında sensör bir an kapanabilir; robot o an adım atmaz.
- Cam masada lazer camdan geçer; robot kenar sanıp yürümez (güvenli taraf).
- Robot kenarı gördükten sonra en fazla bir adım (≈15 mm) daha atar.

## 6. Güç ve pil sayacı

- Pil ölçülmüyor (direnç yok). Yazılım çalışma süresini sayarak harcanan mAh'yi tahmin eder.
- Kullanılabilir kapasite ≈810 mAh (950 × 0,95 × 0,85).
- Pilden çekilen ortalama akım (3,75 V'ta):

| Durum | Akım |
|---|---|
| Bekleme, dinleme (servolar serbest) | 0,27 A |
| Konuşma | 0,38 A |
| Yürüme, ortalama | 0,83 A |
| Servolar birden kalkarken (ms) | ≈2,8 A |
| Bir servo takılı kalmış (3,4 V) | ≈0,53 A ek |

- Pil süresi: sadece bekleme ≈3 sa, az kullanım ≈2,6, orta ≈2,3, çok ≈2, sürekli yürüme ≈1 sa.
- Kenar sensörü uyutulabilirse (modülün komutuna bağlı, ÖLÇÜLECEK) bekleme ≈3,3 sa olur.
- Hat direnci ≈0,15 Ω. Yürürken servolar ≈0,12 V, kalkış anında ≈0,42 V kaybeder. Pil 3,3 V'a inmişken kalkışta hat ≈2,9 V'a düşer.
- ESP32 kartının 3,3 V regülatörü en fazla 0,37 / 1 A, 5 V modülü 0,37 / 1,2 A yükleniyor.
- **Karar verilecek:** sayaç ne zaman sıfırlansın? Robot şarjda kapalı olduğu için şarjı kendisi göremiyor. Seçenekler: açılışta ekranda/sesle sormak ya da "şarj ettim" sesli komutu.
- Uyarı sırası: ≈%80 harcanınca "şarj et" de; ≈%90'da yürümeyi kapat (ÖLÇÜLECEK).

## 7. Ses, ekran, dokunma

- Robot konuşurken mikrofon dinlemez (kendi sesini duymasın).
- Yürürken dinleme durur (servo sesi konuşma sanılmasın) ve ses kısık olur (akım).
- Amfi pilden en fazla ≈1–1,3 W verir, hoparlör 1,5 W. Ses seviyesine üst sınır koy.
- Ekran: görüntü 180° çevrilmiş. Yüz sürekli hareket etsin, uzun beklemede ekranı karart (OLED'de iz kalmasın).
- Dokunma: dokununca bütün hareketler durur. Okşama için kısa dokunuşlar ayrı tepki.

## 8. Kablosuz

- Telefon hotspot'u (ve isterse ev Wi-Fi'si ikinci ağ olarak) koda yazılır.
- PS4 kolu masadaki köprü ESP32'ye (klasik Bluetooth) bağlanır, köprü robota ESP-NOW ile iletir.
- ESP-NOW için köprü, robotun bağlı olduğu Wi-Fi ile **aynı kanalda** olmalı; köprü kanalları tarayıp bulacak.
- İnternet yoksa robot sadece yüzünü gösterir.

## 9. Isı (yazılımı ilgilendiren kısmı)

- Robot çalışırken içeride ≈0,8–1 W ısı çıkar, iç hava odadan ≈3–4 °C sıcak olur. PSRAM sınırı 65 °C, sorun yok.
- Şarj robot kapalıyken yapılır. Şarj modülü 1–1,8 W ısınır.

## 10. Basılan gövde (19 Kasım 2026)

- Parçalar ve dilimlenmiş dosyalar: `govde/` (ayrıntı `govde/BASKI-VE-MONTAJ.md`).
- ESP32 kartı kapağın altına çift taraflı köpük bantla, modülün metal kapağından yapışır; USB ucu sağ duvardaki çentiğe gelir.
- Dokunma sensörü sağ duvarın ortasında (dışta oyuk halka işaretli), ana anahtar sağ duvarın arka altında, panel anahtarı arka duvarda (x = 4).
- Pinler değişmedi.

## 11. Testler

- `firmware/test1_ekran_servo`: kart, ekran ve servoları ortaya alma. 20 Kasım 2026'da yüklendi: ESP32-S3, 16 MB flash, PSRAM 8 MB (7 MB görünüyor), ekran 0x3C'de bulundu. Kart COM5'te.
- Derleme: `arduino-cli compile --upload -p COM5 --fqbn esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M <klasör>` (arduino-cli Arduino IDE'nin içinde).
- **Kartın 5V pini USB'den çıkış vermiyor** (CH343'lü klon kart, "IN-OUT" pedi açık). Servo 5V pininden beslenince dönmedi, 3V3'ten beslenince döndü (20 Kasım). Robotta 5V pinine 5 V modülünden giriş verilecek; pedi birleştirme. Güç hattı kurulunca kontrol: USB çıkarılıp sadece 5 V modülüyle kart açılıyor mu.
- Test 1'de servo sinyali GPIO14'te (14-5V-G yan yana); robotta servolar 10-13'te.

## 12. Ana yazılım 1. sürüm (21 Kasım 2026): `firmware/robot_ana/`

- Dosyalar: `robot_ana.ino` (beden döngüsü + beyin görevi + seri komutlar), `ayarlar.h`, `ekran.h` (yüz), `beden.h` (servo, yürüyüş, sensörler), `ses.h` (dinleme/çalma), `beyin.h` (Wi-Fi, Gemini), `gizli.h` (Wi-Fi + anahtar: SADECE kullanıcı doldurur, sohbete yapıştırılmaz).
- Derleniyor (core 2.0.17, %68 alan). Henüz karta yüklenmedi, anahtarla denenmedi.
- Gemini (21 Kasım doküman): sohbet `gemini-3.5-flash-lite` (WAV ses girer, JSON cevap çıkar), ses `gemini-3.8-flash-lite-tts` (`responseFormat.audio` AUDIO_L16 16 kHz; 400 dönerse klasik `prebuiltVoiceConfig` + WAV 24 kHz biçimine geçer). Anahtar `x-goog-api-key` başlığında. HTTPS elle yazıldı: büyük gövde 4 KB parçalarla gidiyor (HTTPClient tek seferde yazmaya çalışıp büyük gövdede hata veriyor).
- Çekirdek 1 (loop): 20 ms'de servo kareleri (min-jerk), hareket/kenar sensörü sırayla, güvenlik, 50 ms'de yüz, dokunma, pil sayacı. Çekirdek 0 (beyin görevi): dinle -> Gemini -> konuş -> hareket isteği.
- Yürüyüş: yatma 20,5°, aktarma 400 ms (pil %60 harcanınca 500), kalça 22° / 500 ms. Ayak hareketi: destek ayağı üstünde iki kalça da aynı açıya gider (gövde döner, havadaki ayak ≈15 mm öne gelir). Dönüş: destek kalçası döner, sonra öbür ayak düzelir.
- Güvenlik: ileri yürürken kenar > 105 mm ya da 150 ms okuma yok -> dur + 1 adım geri; eğim beklenenden 15° fazla -> servoları bırak; dururken eğim > 20° -> "düştü", dik konunca 2 sn sonra devam. Dokunma: hareket/konuşma durur; 3 sn basılı tutma: uyku (dinlemez).
- Kalibrasyon seri komutları: `orta` (kolları takmak için), `aci <i> <d>`, `trim <i> <d>`, `yon <i>` (NVS'e kaydolur). Servo yönleri (yon) ve trimler henüz ölçülmedi: ilk yüklemede robot ayakta değilken `aci` ile tek tek bakılacak.
- Yapılmadı: PS4 kolu köprüsü (ESP-NOW), pil sayacının açılışta sorulması, ses yönüne bakma.

## 13. Yeni çekirdek + "Hey Buddy" (22 Kasım 2026)

- robot_ana artık **Arduino-ESP32 3.3.13** ile derleniyor (esp-sr 2.6.2 içinde). Çekirdek ayrı klasörde: `D:/arduino3` (kendi `arduino-cli.yaml`'ı). Eski 2.0.17 çekirdek yerinde duruyor (test kodları ve diğer projeler için).
- Derle + yükle: `firmware/yukle_robot_ana.sh [COM5]`. Bölüm şeması `esp_sr_16` (3 MB uygulama, 3,9 MB "model" bölümü 0xC10000).
- Uyandırma: WakeNet10 `wn10_en_heybuddy` (esp-sr deposundan, ESP32-S3 için `_p1` dosyaları, `pack_model.py` ile `D:/arduino3/sr_paket/srmodels.bin`). Kod: `robot_ana/uyanma.h` (doğrudan `esp_wn_iface`, Arduino ESP_SR sarmalayıcısı kullanılmıyor; eski I2S sürücüsü aynen kalıyor).
- Davranış: sohbet kapalıyken robot sadece "Hey Buddy" duyunca tık çalar ve 5 sn içinde başlayan cümleyi dinler. Cevaptan sonra 20 sn sohbet açık kalır (kelime gerekmez). Kelime internetsiz algılanır; diğer konuşmalar Gemini'ye gitmez.
- Servo LEDC çağrıları iki çekirdeğe göre `#if ESP_ARDUINO_VERSION_MAJOR >= 3` ile ayrıldı. Eski sürümün yedeği: `firmware/robot_ana_core2_yedek/`.
