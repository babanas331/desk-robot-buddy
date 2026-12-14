// Masa robotu: pinler ve hesaplardan çıkan sabitler (4. kontrol 17 Kasım, basılacak gövdeye göre güncelleme 19 Kasım 2026).
// Ayrıntı ve gerekçeler: YAZILIM-NOTLARI.md. "OLCULECEK" yazanlar parçalar gelince düzeltilecek.
#pragma once
#include <stdint.h>

namespace pin {
  // Mikrofon INMP441, I2S0 (sadece okuma), L/R -> GND = sol kanal
  constexpr int MIC_SCK = 4, MIC_WS = 5, MIC_SD = 6;
  // Amfi MAX98357, I2S1 (sadece yazma)
  constexpr int AMP_DIN = 7, AMP_BCLK = 15, AMP_LRC = 16;
  // Ekran SSD1306, I2C0. Ekran baş aşağı takılı: görüntüyü 180° çevir
  constexpr int OLED_SDA = 41, OLED_SCL = 42;
  constexpr uint8_t OLED_ADDR = 0x3C;
  // Hareket sensörü MPU6050, I2C1 (ayrı hat)
  constexpr int IMU_SDA = 17, IMU_SCL = 18;
  constexpr uint8_t IMU_ADDR = 0x68;
  // Servolar (LEDC, 50 Hz)
  constexpr int SERVO_SOL_KALCA = 10, SERVO_SAG_KALCA = 11, SERVO_SOL_BILEK = 12, SERVO_SAG_BILEK = 13;
  // Kenar sensörü VL53L0X (gelen kart "VL53LXX-V2": PWM yok, sadece I2C, adres 0x29).
  // Kendi pinlerinde: SDA 39, SCL 40. Wire1'i hareket sensörüyle sırayla paylaşır (Wire1.begin pin değiştirerek).
  // VIN 3,3 V'tan (plaketteki 3V3 rayı); XSHUT ve GPIO1 boş.
  constexpr int TOF_SDA = 39, TOF_SCL = 40;
  constexpr uint8_t TOF_ADDR = 0x29;
  // Dokunma TTP223: OUT giriş (dokununca HIGH), VCC bir GPIO'dan beslenir
  constexpr int TOUCH_OUT = 8, TOUCH_VCC = 9;
  // Boş güvenli pinler: 1, 2, 14, 21, 38, 47
  // Dokunma: 0, 3, 45, 46 (açılış), 19, 20 (USB), 35-37 (PSRAM), 43, 44 (seri), 48 (LED)
}

namespace robot {
  constexpr float KUTLE_G = 215.0f;          // CAD hesabı, 200-240
  constexpr float AGIRLIK_MERKEZI_Z_MM = 64.5f;
  constexpr float AGIRLIK_MERKEZI_Y_MM = -3.2f;  // arkaya
  constexpr float AYAK_MERKEZI_X_MM = 21.0f;     // ±21
  constexpr float BILEK_EKSENI_Z_MM = 15.5f;
  constexpr float KALCA_MILI_X_MM = 19.4f;      // ±19,4
  constexpr float KALCA_MILI_Y_MM = -6.0f;      // ortadan 6 mm arkada
}

namespace yuruyus {
  constexpr float YATMA_ACISI_DERECE = 23.1f;      // ağırlık merkezi tek ayağın üstüne gelir
  constexpr uint16_t AKTARMA_NORMAL_MS = 400;      // pay 2,22x (3,0 V'ta 1,91x)
  constexpr uint16_t AKTARMA_YAVAS_MS = 500;       // pil azken, pay 2,51x / 2,18x
  constexpr uint16_t AKTARMA_HIZLI_MS = 300;       // dans, kısa süreli, 1,75x / 1,48x
  constexpr uint16_t AKTARMA_EN_KISA_MS = 300;     // 250 ms ve altı yasak (1,41x / 1,18x)
  constexpr uint16_t KALCA_DONUS_BANTSIZ_MS = 500; // PLA tabanda kaymasın
  constexpr uint16_t KALCA_DONUS_BANTLI_MS = 300;  // kaydırmaz bantla
  constexpr float KALCA_GENLIK_DERECE = 22.0f;     // OLCULECEK (20-25)
  constexpr float KALCA_TERS_ICE_MAX = 15.0f;      // iki kalça ters yöne dönerken ayak uçları içe: 17°'de ayaklar çarpışır
  constexpr float KALCA_TERS_DISA_MAX = 27.0f;     // ayak uçları dışa (topuklar içe): 29°'de çarpışır
  constexpr float BILEK_GORECELI_MAX = 40.0f;      // bacak-ayak arası açı, 40°'ye kadar çarpışma yok
  constexpr uint16_t SERVO_PERIYOT_MS = 20;        // 50 Hz
  constexpr uint16_t SERVO_BASLATMA_ARASI_MS = 20; // 4 servo aynı anda kalkmasın (2,8 A > 3 A sınırına yakın)
  constexpr uint16_t SERVO_DARBE_MIN_US = 500;     // OLCULECEK
  constexpr uint16_t SERVO_DARBE_MAX_US = 2400;    // OLCULECEK
  constexpr uint16_t SERVO_DARBE_ORTA_US = 1500;   // OLCULECEK

  // min-jerk eğrisi: s = 0..1 -> 0..1, başta ve sonda hız ve ivme sıfır
  inline float minJerk(float s) {
    if (s <= 0) return 0; if (s >= 1) return 1;
    return s * s * s * (10.0f - 15.0f * s + 6.0f * s * s);
  }
}

namespace denge {
  // Devrilme açıları (hesap). Düşme eşikleri başlangıç değeri, OLCULECEK.
  constexpr float IKI_AYAK_ONE = 20.5f, IKI_AYAK_ARKAYA = 18.7f, IKI_AYAK_YANA = 29.1f;
  constexpr float TEK_AYAK_YANA_EK = 12.0f;        // planlanan 23° yatışın üstüne
  constexpr float DUSME_SAPMA_DERECE = 15.0f;      // beklenen eğimden bu kadar sapma -> düşüyor
  constexpr float DUSME_ONE_ARKA_DERECE = 20.0f;
  constexpr uint16_t TAKILMA_SURESI_MS = 300;      // servo komutu tutmuyorsa dur, sinyali kes
}

namespace kenar {
  constexpr uint16_t MASA_MM = 77;                 // düz masada
  constexpr uint16_t YATIKKEN_MM = 83;             // bir ayağa yatmışken
  constexpr uint16_t KENAR_ESIK_MM = 105;          // üstü -> dur, geri adım at
  constexpr uint16_t OKUMA_ZAMAN_ASIMI_MS = 100;   // okuma yoksa dur
  constexpr uint16_t ILERI_BAKIS_MM = 54;          // ayak ucundan önde (≈3,5 adım)
}

namespace guc {
  constexpr float KULLANILABILIR_MAH = 810.0f;     // 950 x 0,95 x 0,85
  constexpr float BEKLEME_MA = 270.0f;             // servolar serbest, dinliyor
  constexpr float KONUSMA_MA = 380.0f;
  constexpr float YURUME_MA = 830.0f;
  constexpr float SARJ_UYARI_ORANI = 0.80f;        // OLCULECEK
  constexpr float YURUMEYI_KAPAT_ORANI = 0.90f;    // OLCULECEK
  constexpr uint16_t DOKUNMA_ACILIS_BEKLE_MS = 500; // TTP223 kendini ayarlar
}
