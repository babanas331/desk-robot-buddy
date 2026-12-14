// Masa robotu - TEST 3: 5 V modülünün USB bacaklarına lehimlenen kabloların yönü doğru mu.
// PİL BAĞLI DEĞİLKEN. Modülün çıkışına ESP32 pininden zayıf 3,3 V verilir:
//   + sandığımız kablo -> GPIO14, - sandığımız kablo -> G.
//   Doğruysa modülün küçük LED'i (D2) yanıp söner. Ters ise yanmaz; çok zayıf akım olduğu için zarar da olmaz.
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
void yuz(bool acik) {          // ekran, LED ile aynı anda göz kırpar
  memset(fb, 0, sizeof(fb));
  if (acik) { daire(40, 26, 10); daire(88, 26, 10); } else { kutu(30, 25, 21, 3); kutu(78, 25, 21, 3); }
  for (int x = -18; x <= 18; x++) { int y = 46 + (324 - x * x) / 60; nokta(64 + x, y); nokta(64 + x, y + 1); }
  oledGoster();
}

void setup() {
  Serial.begin(115200);
  gpio_set_drive_capability((gpio_num_t)P_TEST, GPIO_DRIVE_CAP_0);   // en zayıf sürüş: ters takılsa da zarar yok
  digitalWrite(P_TEST, LOW);
  pinMode(P_TEST, OUTPUT);
  gpio_set_drive_capability((gpio_num_t)P_TEST, GPIO_DRIVE_CAP_0);
  Wire.begin(OLED_SDA, OLED_SCL, 400000);
  for (uint8_t a : {0x3C, 0x3D}) { Wire.beginTransmission(a); if (Wire.endTransmission() == 0) { oledAdr = a; break; } }
  if (oledAdr) oledBaslat();
  delay(1000);
  Serial.println("\n=== TEST 3: 5V modulu kablo yonu. GPIO14 1 sn acik 1 sn kapali; modulun LED'i yanip sonmeli ===");
}

void loop() {
  digitalWrite(P_TEST, HIGH); yuz(true);  Serial.println("GPIO14 acik (LED yanmali)"); delay(1000);
  digitalWrite(P_TEST, LOW);  yuz(false); Serial.println("GPIO14 kapali");               delay(1000);
}
