// Masa robotu - TEST 2: dağıtım kartında kısa devre testi. PİL BAĞLI DEĞİLKEN yapılır.
// Multimetre gerekmez: ESP32 pinleri zayıf akımla birbirini yoklar.
// Kart ayarı: ESP32S3 Dev Module, PSRAM = OPI PSRAM, Flash 16 MB.
//
// Kablolar (dişi-dişi):
//   3,3 V grubu (3'lü pinlerden biri)      -> GPIO9   (geçici, sonra 3V3'e taşınır)
//   ESP'ye giden sinyal pinleri             -> GPIO10, 11, 12, 13 (kalıcı)
//   + hattı (herhangi bir pini)             -> GPIO14  (GEÇİCİ: testten sonra MUTLAKA çıkar)
//   GND hattı (herhangi bir pini)           -> G
//
// + ile GND arasındaki 1000 µF kondansatör testin parçası: + hattı boşaltılıp yavaş çekme direnciyle
// okunduğunda kondansatör yüzünden LOW kalır. Böylece hem + kablosu, hem GND kablosu, hem de
// kondansatörün lehimi denetlenmiş olur.
// Ekran: gülen yüz = sorun yok, çarpı gözler = kısa devre, düz ağız = kablo / kondansatör eksik.

#include <Wire.h>
#include "driver/gpio.h"

const int OLED_SDA = 41, OLED_SCL = 42;
const bool EKRAN_TERS = true;

const int P_ARTI = 14, P_33 = 9;
const int NP = 6;
const int PIN[NP] = {P_ARTI, 10, 11, 12, 13, P_33};
const char *AD[NP] = {"+ hatti (GPIO14)", "sinyal GPIO10", "sinyal GPIO11", "sinyal GPIO12", "sinyal GPIO13", "3,3V grubu (GPIO9)"};

// ---------------- ekran (SSD1306, I2C), test1 ile aynı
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

enum Yuz { TEST, TAMAM, KISA, EKSIK };
void yuz(int y) {                                 // int: Arduino'nun otomatik bildirimi enum'dan önce düşüyor
  memset(fb, 0, sizeof(fb));
  if (y == TEST) { kutu(30, 25, 21, 3); kutu(78, 25, 21, 3); kutu(52, 48, 24, 3); }
  if (y == TAMAM) {
    daire(40, 26, 10); daire(88, 26, 10);
    for (int x = -18; x <= 18; x++) { int yy = 46 + (324 - x * x) / 60; nokta(64 + x, yy); nokta(64 + x, yy + 1); }
  }
  if (y == KISA) {
    capraz(40, 26); capraz(88, 26);
    for (int x = -18; x <= 18; x++) { int yy = 58 - (324 - x * x) / 60; nokta(64 + x, yy); nokta(64 + x, yy + 1); }
  }
  if (y == EKSIK) { daire(40, 26, 10); daire(88, 26, 10); kutu(46, 50, 36, 3); }
  oledGoster();
}

// ---------------- yoklama
void zayifCikis(int pin, int seviye) {           // en zayıf sürüş (~5 mA): kısa devrede de zarar vermez
  gpio_set_drive_capability((gpio_num_t)pin, GPIO_DRIVE_CAP_0);
  digitalWrite(pin, seviye);
  pinMode(pin, OUTPUT);
  gpio_set_drive_capability((gpio_num_t)pin, GPIO_DRIVE_CAP_0);
}
void hepsi(int mod) { for (int i = 0; i < NP; i++) pinMode(PIN[i], mod); }

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println("\n=== Masa robotu TEST 2: dagitim karti kisa devre testi ===");
  hepsi(INPUT_PULLDOWN);
  Wire.begin(OLED_SDA, OLED_SCL, 400000);
  for (uint8_t a : {0x3C, 0x3D}) { Wire.beginTransmission(a); if (Wire.endTransmission() == 0) { oledAdr = a; break; } }
  if (oledAdr) oledBaslat(); else Serial.println("(ekran bulunamadi, sonuc sadece seri portta)");
}

void loop() {
  yuz(TEST);
  int kisa = 0;
  bool artiKisa[NP] = {false};
  hepsi(INPUT_PULLDOWN);

  // 1) + hattını boşalt, çekme direnciyle oku: kondansatör bağlıysa LOW kalır (dolması ~1 dakika sürer)
  zayifCikis(P_ARTI, LOW); delay(2500);
  pinMode(P_ARTI, INPUT_PULLUP); delay(20);
  bool kondVar = digitalRead(P_ARTI) == LOW;

  // 2) + hattını doldur. GND'ye kısa devre varsa dolmaz.
  zayifCikis(P_ARTI, HIGH); delay(2500);
  for (int j = 1; j < NP; j++) if (digitalRead(PIN[j]) == HIGH) {     // dolarken diğerleri HIGH olduysa + ile kısa
    Serial.printf("KISA DEVRE: + hatti <-> %s\n", AD[j]); artiKisa[j] = true; kisa++;
  }
  pinMode(P_ARTI, INPUT_PULLUP); delay(20);
  bool artiGnd = digitalRead(P_ARTI) == LOW;
  if (artiGnd && kondVar) { Serial.println("KISA DEVRE: + hatti <-> GND hatti  (PIL BAGLANIRSA KISA DEVRE OLUR)"); kisa++; }

  // 3) + hattını tekrar boşalt (kondansatör boş kalsın)
  zayifCikis(P_ARTI, LOW); delay(2500);
  pinMode(P_ARTI, INPUT_PULLDOWN);

  // 4) diğer pinler GND'ye kısa mı (ötekiler boşta, yoksa iki pinin kısası GND gibi görünebilir)
  hepsi(INPUT);
  for (int j = 1; j < NP; j++) {
    if (artiKisa[j]) continue;
    pinMode(PIN[j], INPUT_PULLUP); delay(5);
    if (digitalRead(PIN[j]) == LOW) { Serial.printf("KISA DEVRE: %s <-> GND hatti\n", AD[j]); kisa++; }
    pinMode(PIN[j], INPUT);
  }

  // 5) diğer pinler birbirine kısa mı
  hepsi(INPUT_PULLDOWN);
  for (int i = 1; i < NP; i++) {
    if (artiKisa[i]) continue;
    zayifCikis(PIN[i], HIGH); delay(5);
    for (int j = i + 1; j < NP; j++)
      if (!artiKisa[j] && digitalRead(PIN[j]) == HIGH) { Serial.printf("KISA DEVRE: %s <-> %s\n", AD[i], AD[j]); kisa++; }
    pinMode(PIN[i], INPUT_PULLDOWN);
  }

  if (kisa) { Serial.printf("SONUC: SORUN VAR, %d kisa devre. Pil BAGLAMA.\n", kisa); yuz(KISA); }
  else if (!kondVar) {
    Serial.println("SONUC: EKSIK. + hatti (GPIO14) ya da GND hatti (G) kablosu takili degil, ya da kondansatorun lehimi tutmamis.");
    yuz(EKSIK);
  } else { Serial.println("SONUC: TAMAM, kisa devre yok. Kondansator ve GND/+ kablolari bagli."); yuz(TAMAM); }
  Serial.println("--- 3 sn sonra tekrar ---");
  delay(3000);
}
