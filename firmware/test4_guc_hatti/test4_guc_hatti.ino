// Masa robotu - TEST 4: güç kabloları lehimlendikten sonra, PİL LEHİMLENMEDEN önce.
// Kartın + hattı ile GND hattı arasında kısa devre var mı, 5V modülünün girişi doğru yönde mi.
// Bağlantı:
//   kartın + hattında boş bir pin -> GPIO14 (GEÇİCİ: testten sonra MUTLAKA çıkar, pil gelince 4,2 V olur)
//   5V modülünün + kablosu ESP'nin 5V pininden ÇIKARILIR, ucu boşta (hiçbir yere değmesin); - kablosu G'de kalır.
//   GND hattı zaten ESP'nin G'sinde.
// GPIO14 zayıf akımla (~5 mA) + hattını 3,3 V'a çekmeye çalışır, arada kısa süre ADC ile ölçer:
//   kısa devre varsa ~0 V, 5V modülünün girişi tersse ~1 V civarı, her şey doğruysa 2 V üstü.
//   Doğruysa 5V modülünün LED'i de yanar (akım modülün diyotundan LED'e geçer).
// Kart ayarı: ESP32S3 Dev Module, PSRAM = OPI PSRAM, Flash 16 MB.

#include <Wire.h>
#include "driver/gpio.h"

const int P_TEST = 14;
const int OLED_SDA = 41, OLED_SCL = 42;
const bool EKRAN_TERS = true;

uint8_t oledAdr = 0;
uint8_t fb[1024];
void oledKomut(uint8_t c) { Wire.beginTransmission(oledAdr); Wire.write(0x00); Wire.write(c); Wire.endTransmission(); }
void oledBaslat() {
  const uint8_t k[] = {0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0x8D, 0x14, 0x20, 0x00,
                       (uint8_t)(EKRAN_TERS ? 0xA0 : 0xA1), (uint8_t)(EKRAN_TERS ? 0xC0 : 0xC8),
                       0xDA, 0x12, 0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF};
  for (uint8_t c : k) oledKomut(c);
}
void oledGoster() {
  if (!oledAdr) return;
  oledKomut(0x21); oledKomut(0); oledKomut(127);
  oledKomut(0x22); oledKomut(0); oledKomut(7);
  for (int i = 0; i < 1024; i += 16) { Wire.beginTransmission(oledAdr); Wire.write(0x40); Wire.write(fb + i, 16); Wire.endTransmission(); }
}
void nokta(int x, int y) { if (x >= 0 && x < 128 && y >= 0 && y < 64) fb[x + (y / 8) * 128] |= 1 << (y & 7); }
void daire(int cx, int cy, int r) { for (int y = -r; y <= r; y++) for (int x = -r; x <= r; x++) if (x * x + y * y <= r * r) nokta(cx + x, cy + y); }
void kutu(int x0, int y0, int w, int h) { for (int x = x0; x < x0 + w; x++) for (int y = y0; y < y0 + h; y++) nokta(x, y); }
void capraz(int cx, int cy) { for (int t = -9; t <= 9; t++) for (int k = -1; k <= 1; k++) { nokta(cx + t + k, cy + t); nokta(cx + t + k, cy - t); } }
void yuz(int y) {   // 1 tamam, 2 kısa devre, 3 şüpheli
  memset(fb, 0, sizeof(fb));
  if (y == 2) { capraz(40, 26); capraz(88, 26); } else { daire(40, 26, 10); daire(88, 26, 10); }
  if (y == 1) for (int x = -18; x <= 18; x++) { int yy = 46 + (324 - x * x) / 60; nokta(64 + x, yy); nokta(64 + x, yy + 1); }
  if (y == 2) for (int x = -18; x <= 18; x++) { int yy = 58 - (324 - x * x) / 60; nokta(64 + x, yy); nokta(64 + x, yy + 1); }
  if (y == 3) kutu(46, 50, 36, 3);
  oledGoster();
}

void zayifYuksek() {
  gpio_set_drive_capability((gpio_num_t)P_TEST, GPIO_DRIVE_CAP_0);
  digitalWrite(P_TEST, HIGH);
  pinMode(P_TEST, OUTPUT);
  gpio_set_drive_capability((gpio_num_t)P_TEST, GPIO_DRIVE_CAP_0);
}

void setup() {
  Serial.begin(115200);
  Wire.begin(OLED_SDA, OLED_SCL, 400000);
  for (uint8_t a : {0x3C, 0x3D}) { Wire.beginTransmission(a); if (Wire.endTransmission() == 0) { oledAdr = a; break; } }
  if (oledAdr) oledBaslat();
  analogSetPinAttenuation(P_TEST, ADC_11db);
  zayifYuksek();
  delay(1500);
  Serial.println("\n=== TEST 4: + hatti / GND hatti ve 5V modulu girisi (pil YOK) ===");
}

void loop() {
  zayifYuksek();
  delay(2500);                                   // 1000 µF dolsun
  uint32_t mv = analogReadMilliVolts(P_TEST);    // pin bir anlığına ölçüme geçer, kondansatör gerilimi tutar
  zayifYuksek();
  const char *sonuc;
  int y;
  if (mv < 300) { sonuc = "KISA DEVRE: + hatti ile GND hatti birbirine degiyor. PIL LEHIMLEME."; y = 2; }
  else if (mv < 1800) { sonuc = "SUPHELI: 5V modulunun IN+ / IN- kablolari ters olabilir ya da + hattinda yuk var."; y = 3; }
  else { sonuc = "TAMAM: kisa devre yok."; y = 1; }
  Serial.printf("+ hatti: %u mV  ->  %s\n", mv, sonuc);
  yuz(y);
}
