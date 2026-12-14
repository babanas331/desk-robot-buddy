// Masa robotu - TEST 1: kart, ekran ve servoları ortaya alma
// Kütüphane gerekmez. Kart ayarı: ESP32S3 Dev Module, PSRAM = OPI PSRAM, Flash 16 MB.
// Bağlantı (lehim yok):
//   Ekran: GND -> GND, VCC -> 3V3, SCL -> 42, SDA -> 41
//   Servo (tek tek): fişi doğrudan sıranın sonundaki 14 - 5V - G pinlerine (kahverengi G'ye)
// Ekran robotta baş aşağı takılacağı için yüz masada ters görünür; bu normal.

#include <Wire.h>

const int OLED_SDA = 41, OLED_SCL = 42;
const bool EKRAN_TERS = true;          // robotta baş aşağı takılı
const int SERVO_PIN = 14;              // test için: 14, 5V, G yan yana, servo fişi doğrudan takılır
const int SERVO_ORTA_US = 1500;        // orta konum (90°)

uint8_t oledAdr = 0;
uint8_t fb[1024];                      // 128 x 64 ekran görüntüsü

// ---------------- ekran (SSD1306, I2C)
void oledKomut(uint8_t c) {
  Wire.beginTransmission(oledAdr); Wire.write(0x00); Wire.write(c); Wire.endTransmission();
}
void oledBaslat() {
  const uint8_t k[] = {0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0x8D, 0x14, 0x20, 0x00,
                       (uint8_t)(EKRAN_TERS ? 0xA0 : 0xA1), (uint8_t)(EKRAN_TERS ? 0xC0 : 0xC8),
                       0xDA, 0x12, 0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF};
  for (uint8_t c : k) oledKomut(c);
}
void oledGoster() {
  oledKomut(0x21); oledKomut(0); oledKomut(127);
  oledKomut(0x22); oledKomut(0); oledKomut(7);
  for (int i = 0; i < 1024; i += 16) {
    Wire.beginTransmission(oledAdr); Wire.write(0x40); Wire.write(fb + i, 16); Wire.endTransmission();
  }
}
void nokta(int x, int y) {
  if (x < 0 || x > 127 || y < 0 || y > 63) return;
  fb[x + (y / 8) * 128] |= 1 << (y & 7);
}
void dolu_daire(int cx, int cy, int r) {
  for (int y = -r; y <= r; y++) for (int x = -r; x <= r; x++) if (x * x + y * y <= r * r) nokta(cx + x, cy + y);
}
void dolu_kutu(int x0, int y0, int w, int h) {
  for (int x = x0; x < x0 + w; x++) for (int y = y0; y < y0 + h; y++) nokta(x, y);
}
void yuz(bool gozlerAcik) {
  memset(fb, 0, sizeof(fb));
  if (gozlerAcik) { dolu_daire(40, 26, 10); dolu_daire(88, 26, 10); }
  else { dolu_kutu(30, 25, 21, 3); dolu_kutu(78, 25, 21, 3); }
  for (int x = -18; x <= 18; x++) {          // gülümseme
    int y = 46 + (324 - x * x) / 60;
    nokta(64 + x, y); nokta(64 + x, y + 1);
  }
  oledGoster();
}

// ---------------- servo (50 Hz, 14 bit: ESP32-S3'te LEDC en fazla 14 bit)
void servoYaz(int us) { ledcWrite(0, (uint32_t)us * 16383UL / 20000UL); }

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println();
  Serial.println("=== Masa robotu TEST 1 ===");
  Serial.printf("Cip: %s, cekirdek %d, flash %u MB\n", ESP.getChipModel(), ESP.getChipCores(), ESP.getFlashChipSize() / (1024 * 1024));
  Serial.printf("PSRAM: %u MB %s\n", ESP.getPsramSize() / (1024 * 1024), ESP.getPsramSize() > 0 ? "(tamam)" : "(YOK: Araclar > PSRAM = OPI PSRAM sec)");

  Wire.begin(OLED_SDA, OLED_SCL, 400000);
  Serial.print("I2C taramasi:");
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) { Serial.printf(" 0x%02X", a); if (a == 0x3C || a == 0x3D) oledAdr = a; }
  }
  Serial.println();
  if (oledAdr) { oledBaslat(); yuz(true); Serial.printf("Ekran bulundu (0x%02X), yuz cizildi.\n", oledAdr); }
  else Serial.println("EKRAN BULUNAMADI: GND, VCC, SCL (42) ve SDA (41) kablolarini kontrol et.");

  if (ledcSetup(0, 50, 14) == 0) Serial.println("SERVO PWM KURULAMADI");
  ledcAttachPin(SERVO_PIN, 0);
  servoYaz(SERVO_ORTA_US);
  Serial.println("Servo pini 14 orta konumda (1500 us). Servo fisini 14-5V-G pinlerine tak (kahverengi G), 2 sn bekle, cikar.");
}

// Servo her 5 sn'de bir sola, sağa gidip ortaya döner; ortadayken yüzün gözleri açık.
// Gözler açıkken fişi çıkarırsan servo ortada kalır.
void loop() {
  static int faz = -1;
  uint32_t m = millis() % 5000;
  int yeni = m < 800 ? 0 : (m < 1600 ? 1 : 2);
  if (yeni != faz) {
    faz = yeni;
    if (faz == 0) { servoYaz(1000); if (oledAdr) yuz(false); Serial.println("servo: sol"); }
    if (faz == 1) { servoYaz(2000); Serial.println("servo: sag"); }
    if (faz == 2) { servoYaz(SERVO_ORTA_US); if (oledAdr) yuz(true); Serial.println("servo: ORTA (simdi cikarabilirsin)"); }
  }
}
