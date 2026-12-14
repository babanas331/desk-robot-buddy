# Buddy: iki bacaklı, konuşan masa robotu

[English](README.md) | **Türkçe**

<p align="center">
<img src="docs/robot-front.jpg" height="300"> <img src="docs/robot-sleep.jpg" height="300"> <img src="docs/robot-top.jpg" height="300">
</p>
<p align="center"><i>Basılmış gerçek robot: uyanık, uykuda ve üstündeki güneş paneli.</i></p>

<p align="center"><b>Konuşabildiğin, ~230 gramlık, 3D baskı bir masa arkadaşı. Maliyeti bir oyun fiyatı kadar.</b></p>

## Bu projeyi ilginç yapan ne?

- 🗣️ **Ucuz bir çipte gerçek sohbet.** Uyandırma kelimesi cihazın üzerinde algılanır, ses doğrudan Gemini'ye gider. Raspberry Pi de telefon uygulaması da yok.
- 🇹🇷🇬🇧 **İki dilli.** Türkçe ya da İngilizce konuş, "bu İngilizcede ne demek?" diye sor. Masada İngilizce pratik arkadaşı olsun diye yapıldı.
- 🦿 **Tahminle değil hesapla tasarlandı.** Her gövde sürümü Python'da kontrol edildi: çakışma, ağırlık merkezi, devrilme açıları, MG90S tork eğrisiyle servo payı.
- 🧩 **Baştan sona belgeli:** marka marka parça listesi, pin haritaları, pertinaks yerleşimi, güç kabloları, baskı dosyaları ve adım adım 3D montaj rehberi.
- 🎮 **Üç kontrol yolu:** ses, aynı Wi-Fi'daki herhangi bir telefon tarayıcısı ya da ESP-NOW köprüsüyle PS4 kolu.

Buddy masada duran, yaklaşık 230 g ağırlığında küçük, iki bacaklı (Otto tarzı) bir robot. Ona Türkçe ya da İngilizce konuşursun; OLED ekrandaki yüzü ve sesiyle cevap verir. Telefon tarayıcısından veya PS4 koluyla da yönetilebilir. Beyni ESP32-S3; konuşmayı anlama ve ses Google Gemini API'den geliyor. Gövdesi PLA ile 3D yazıcıda basıldı.

## Donanım (parça listesi)

| Parça | Kullanılan modül | Görevi |
|---|---|---|
| Ana kart | **ESP32-S3-DevKitC-1 klonu, N16R8** (16 MB flash, 8 MB PSRAM, CH343 USB) | Her şeyi çalıştırır |
| Mikrofon | **INMP441** I2S MEMS mikrofon | Dinleme, uyandırma kelimesi |
| Amfi | **MAX98357A** I2S D sınıfı amfi (GAIN boşta) | Ses çıkışı |
| Hoparlör | 50 mm, 8 Ω, 0,5 W | Konuşma |
| Yüz | **0,96" SSD1306** 128×64 I2C OLED (0x3C) | Gözler, ağız, ses kotası bitince yazı |
| Servolar | 4 × **TowerPro MG90S** metal dişli (2 kalça, 2 bilek) | Yürüme |
| Mesafe sensörü | **VL53L0X** ToF ("VL53LXX-V2", I2C) | Masa kenarını görme |
| İvme/eğim | **MPU6050** kartı (klon, WHO_AM_I = 0x70, MPU6500 uyumlu) | Devrilme algılama |
| Dokunma | **TTP223** kapasitif dokunma, 2 mm PLA duvarın içinden algılar | Sevme / uyandırma |
| Pil | 1S **LiPo 3,7 V ~1000 mAh** (JST) | Güç |
| Şarj | **TP4056** USB-C korumalı modül | Şarj (USB-A → USB-C kablo; C-C hızlı şarjda çalışmaz) |
| 5 V besleme | küçük 5 V yükseltici modül | ESP32'nin 5 V pinini besler |
| Ana anahtar | **IC139 / MTS-1xx** mini toggle | Aç/kapa |
| Kondansatör | 1000 µF 10 V, servo hattında | Servo akım darbelerini emer |
| Dağıtım | delikli pertinaks (GND / + / sinyal sıraları), jumper kablolar | Bağlantılar |
| Kol köprüsü (isteğe bağlı) | **ESP32-WROOM-32D** + **Sony DualShock 4** | PS4 kolu → ESP-NOW → robot |

ESP32-S3'te klasik Bluetooth olmadığı için PS4 kolu ayrı bir ESP32-WROOM kartına bağlanır (`firmware/kumanda_kopru`, Bluepad32). Bu kart kol verisini **ESP-NOW** ile robota iletir.

## Nasıl çalışıyor

1. **Uyandırma:** "Hey Buddy" cihazın üzerinde Espressif **ESP-SR WakeNet** (`wn10_en_heybuddy`) ile algılanır. Model `srmodels.bin` olarak ayrı bir `model` bölümüne yazılır.
2. **Dinleme:** Uyanınca 300 ms geriden başlayarak kayıt yapar. En yakındaki kişi 0,9 sn susunca kayıt biter. Gürültü seviyesinin 4 katından kısık kayıtlar (TV, yazıcı sesi) atılır.
3. **Anlama:** WAV doğrudan **Gemini Flash-Lite**'a gider (ses girer, JSON çıkar). Büyük gövdelerde `HTTPClient` bozulduğu için HTTPS elle yazıldı. JSON'da cevap metni, dil, yüz ifadesi ve hareket bulunur.
4. **Konuşma:** Ağda bilgisayar ses sunucusu açıksa ses ondan gelir. Değilse **Gemini TTS** akış hâlinde (24 kHz 16 bit PCM) kullanılır ve ağız ses şiddetine göre oynar. Ücretsiz katmanda her TTS modeli günde yaklaşık 10 istek verdiği için yazılım 4 model arasında döner, biten modelleri o gün için NVS'e kaydeder. Hepsi biterse cevap OLED'de yazı olarak çıkar.
5. **Hareket:** 4 servo, eğil-ve-adım at yürüyüşü yapar (ağırlık merkezi bileğin üstüne gelecek şekilde yumuşak eğilme, sonra diğer bacağı savurma). Mesafe sensörü ve MPU, masa kenarında ya da devrilirken yürüyüşü durdurur.
6. **Kumanda:** Robot yerel ağda küçük bir web sayfası açar (`telefon.h`, isteğe bağlı PIN); aynı ağdaki her telefon uygulamasız kullanabilir. PS4 köprüsüyle joystick kontrolü olur.

## Görseller

| 3D görüntü (ön) | 3D görüntü (iç) |
|---|---|
| ![ön](govde/resim/on.png) | ![iç](govde/resim/ic.png) |

| Dış görünüş | Etiketli parçalar |
|---|---|
| ![görünüş](govde/resim/_dis_hepsi_v7.png) | ![parçalar](govde/resim/parcalar_etiketli.png) |

| ESP32-S3 pin haritası | Güç kabloları |
|---|---|
| ![pinler](hesaplar/esp_pin_haritasi_v3.png) | ![güç](hesaplar/guc_kablolari.png) |

## Mekanik tasarım

- Gövde Python + **manifold3d** ile çizildi (`govde/govde_cad.py`): 85 × 64,8 × 79,4 mm, 1,0 mm duvar, önde 14 mm 45° pah, etekli kapak, bacak, ayak ve ara parçalar.
- `govde/kontrol.py` her sürümde çakışma, kütle ve ağırlık merkezi, devrilme açıları ve MG90S tork-hız eğrisiyle yürüme simülasyonu yapar. Güncel sürüm yaklaşık 233 g, ağırlık merkezi 70 mm yükseklikte; 0,4 sn ağırlık aktarımında bilek tork payı yaklaşık 2,1×.
- Servo kolu yuvaları basılan deneme parçalarıyla ayarlandı (`kol_deneme.py`). Fotoğraftan ölçmek yerine gerçek oturma esas alındı.
- **Anycubic Kobra X** ve Anycubic Slicer Next ile 0,20 mm Standard profil, PLA basıldı. Dilimlenmiş plakalar `govde/*.3mf`, baskı/montaj notları `govde/BASKI-VE-MONTAJ.md`, adım adım 3D montaj rehberi `govde/montaj-rehberi.html`.

## Yazılım

- Ana yazılım **Arduino-ESP32 3.3.x** (ESP-SR için), eski tezgâh testleri (`test1`–`test7`) 2.0.17.
- Kütüphaneler: **Pololu VL53L0X**, **Adafruit GFX** + **BusIO**, ESP-SR, ESP-NOW, elle yazılmış SSD1306 sürücüsü; köprüde **Bluepad32**.
- `robot_ayarlar.h`, `firmware/robot_ana/ayarlar.h`: pinler, yürüyüş zamanlamaları, güvenlik sınırları, kalibrasyon (servo yönleri NVS'te).
- `hesaplar/`: fizik ve yerleşim hesapları, pin haritaları, pertinaks çizimleri, kablo şemaları.
- `ses-sunucusu/`: isteğe bağlı **bilgisayar ses sunucusu**. Metni **Microsoft edge-tts** (`tr-TR-AhmetNeural`) ile ücretsiz Türkçe sese çevirip robota akıtır. Robot onu UDP 8766 yayınıyla bulur, sunucu sadece yerel ağ adreslerini kabul eder. Bilgisayar kapalıysa robot Gemini sesine döner.
- `ses_ornekleri/`: örnek Gemini sesleri (Achird, Puck, Sadachbia), normal ve inceltilmiş.

## Derleme

1. `firmware/robot_ana/gizli.ornek.h` dosyasını `gizli.h` adıyla kopyala, Wi-Fi ve Gemini anahtarını yaz. `gizli.h` `.gitignore`'da, asla yükleme.
2. `firmware/yukle_robot_ana.sh <PORT>` ile derle ve yükle (`esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,PartitionScheme=esp_sr_16`, `srmodels.bin` de yazılır). Betiğin başındaki yolları kendine göre düzelt.
3. Seri komutlar (115200): `motor`, `orta`, `tara`, `sifirla` kalibrasyona yardım eder.

## Durum

Elektronik tezgâhta doğrulandı. Uyandırma, sohbet ve ses çalışıyor. Bacak kalibrasyonu ve ilk yürüme testleri sürüyor.

## Lisans

MIT, bkz. [LICENSE](LICENSE). ESP-SR modeli Espressif'e aittir.
