// Masa robotu ana yazılım: pinler ve sabitler. Ayrıntılar: ../../YAZILIM-NOTLARI.md
// 21 Kasım 2026: tam sistem (hareket + kenar + dokunma sensörü takılı), büyük gövde, ≈232,6 g.
#pragma once
#include <Arduino.h>

// ---------------- pinler (değişmedi)
const int MIC_SCK = 4, MIC_WS = 5, MIC_SD = 6;          // INMP441, I2S0 okuma
const int AMP_DIN = 7, AMP_BCLK = 15, AMP_LRC = 16;     // MAX98357, I2S1 yazma
const int OLED_SDA = 41, OLED_SCL = 42;                 // SSD1306, Wire
const int IMU_SDA = 17, IMU_SCL = 18;                   // MPU6050 (klon kimliği 0x70 olabilir), Wire1
const int TOF_SDA = 39, TOF_SCL = 40;                   // VL53L0X, Wire1 (sırayla)
const int TOUCH_OUT = 8, TOUCH_VCC = 9;                 // TTP223
// 22 Kasım 2026: bacaklar ters takıldıktan sonra "motor" testiyle bulundu (önden bakınca: pin 10 sağ ayak, 11 sağ bacak,
// 12 sol ayak, 13 sol bacak). Robotun solu = önden bakanın sağı.
const int SERVO_PIN[4] = {11, 13, 10, 12};              // sol kalça, sağ kalça, sol bilek, sağ bilek (robota göre)
enum { SOL_KALCA = 0, SAG_KALCA = 1, SOL_BILEK = 2, SAG_BILEK = 3 };
const bool EKRAN_TERS = true;                           // ekran baş aşağı takılı

// ---------------- yapay zekâ (Gemini, 21 Kasım 2026'daki model adları)
#define SOHBET_MODELI "gemini-3.5-flash-lite"           // sesi dinler, yazıyla cevap verir (ücretsiz katmanda var)
#define SES_MODELI    "gemini-3.8-flash-lite-tts"       // yazıyı sese çevirir (Türkçe destekli, en ucuzu)
#define SES_KARAKTERI "Puck"                            // erkek sesler: Achird (sıcak, dost), Puck (neşeli), Sadachbia (canlı)
#define SES_TARZI "warm, friendly and playful, like a small cute robot boy"   // Gemini'ye konuşma tarzı (İngilizce)
const float SES_INCELT = 1.12f;                         // 1.0 = normal; 1.12 = %12 hızlı ve ince (küçük robot sesi)
#define ROBOT_ADI     "Buddy"                           // robotun adı; uyandırma kelimesi "Hey Buddy" (robotun içinde algılanır)
const uint32_t SOHBET_ACIK_MS = 20000;                  // cevaptan sonra bu süre boyunca adını söylemeden konuşulabilir
const int GECMIS_SAYISI = 6;                            // hatırladığı son konuşma sayısı

// ---------------- ses
const int SR = 16000;                                   // mikrofon ve hoparlör örnekleme hızı
const int KAYIT_EN_UZUN_MS = 10000;                     // tek seferde en uzun dinleme (23 Kasım: 15 sn çok uzundu)
const int KAYIT_EN_KISA_MS = 400;                       // bundan kısa ses konuşma sayılmaz
const int SESSIZLIK_BITIS_MS = 700;                     // bu kadar sessizlik = cümle bitti
const int SESSIZLIK_UZUN_MS = 1100;                     // uzun soruda (1,5 sn+ konuşulduysa) bu kadar sessizlik = bitti
const int ON_KAYIT_MS = 300;                            // konuşma başlamadan önceki kısmı da al
const float KONUSMA_ESIK_KAT = 3.5f;                    // gürültünün kaç katı = konuşma
const float KONUSMA_ESIK_EN_AZ = 250.0f;
const int MIK_KAYDIR = 14;                              // 32 bit mikrofon örneği >> 14 -> 16 bit
const int SES_SEVIYE_VARSAYILAN = 60;                   // % (amfi pilden en fazla ~1,3 W verir, hoparlör 1,5 W)

// ---------------- servo
const int DARBE_MIN = 500, DARBE_MAX = 2400, DARBE_ORTA = 1500;    // OLCULECEK
const float US_DERECE = (DARBE_MAX - DARBE_MIN) / 180.0f;
const float KALCA_SINIR = 30.0f, BILEK_SINIR = 40.0f;
const int SERVO_BASLATMA_ARASI_MS = 20;                 // 4 servo aynı anda kalkmasın (pil koruması 3 A)
const int SERVO_BIRAK_MS = 1200;                        // hareket bitince bu kadar sonra sinyali kes

// ---------------- yürüyüş (21 Kasım tam sistem kontrolü: 232,6 g, ağırlık merkezi 70 mm)
// 22 Kasım denemesi (bacaklar ters, ağırlık arkada): 20,5° / 22° / 400 ms düşürdü; 14° / 18° / 700 ms düşmeden yürüdü.
// Seri porttan "yatma", "genlik", "aktarma", "kalcams" ile değişir ve kalıcı kaydedilir; buradakiler ilk açılış değerleri.
const float YATMA = 14.0f;                              // ağırlığı tek ayağa almak için yana yatma
const int AKTARMA_MS = 700;                             // ağırlığı öbür ayağa geçirme süresi
const int AKTARMA_YAVAS_MS = 500;                       // pil azken: 2,36x / 2,06x
const int AKTARMA_HIZLI_MS = 250;                       // sadece dans: 1,64x / 1,40x
const int KALCA_MS = 700;                               // bacak savurma süresi
const float KALCA_GENLIK = 18.0f;                       // bacak savurma açısı
const int EN_COK_ADIM = 9;

// ---------------- güvenlik
const int KENAR_ESIK_MM = 105;                          // düz masa ≈77, yatıkken ≈83
const int KENAR_ZAMAN_ASIMI_MS = 150;
const float DUSME_PAYI = 15.0f;                         // beklenen eğimden bu kadar fazla = düşüyor
const float DURUSTA_DUSME = 20.0f;

// ---------------- pil sayacı (ölçüm yok, süreden tahmin)
const float PIL_MAH = 810.0f;
const float AKIM_BEKLEME = 270, AKIM_KONUSMA = 380, AKIM_YURUME = 830;   // mA
const float PIL_UYARI = 0.80f, PIL_YURUME_YOK = 0.90f;                 // harcanan oran

// ---------------- ekran
const uint32_t KARART_MS = 120000;                      // 2 dk sessizlik -> ekran kısılır
const uint32_t UYKU_MS = 600000;                        // 10 dk -> uyuyan yüz
