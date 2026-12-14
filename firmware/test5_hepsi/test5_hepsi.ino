// Masa robotu - TEST 5: her şey takılıyken hepsini birlikte dene.
// ESP32 USB ile bilgisayarda, ana anahtar açık (servolar ve amfi pilden beslenir).
// Kart ayarı: ESP32S3 Dev Module, PSRAM = OPI PSRAM, Flash 16 MB. Kütüphane: Pololu VL53L0X.
//
// Ne olmalı:
//   Açılışta hoparlörden "bip bip".
//   Ekrandaki gözler robotu eğince o yöne kayar (hareket sensörü).
//   Konuşunca / alkışlayınca ağız açılır (mikrofon).
//   Dokunma sensörüne dokununca gözler kapanır ve "bip" (dokunma + amfi).
//   Servolar orta konumda durur (1500 us).
//   Seri portta her yarım saniyede bir hepsinin değeri yazar.

#include <Wire.h>
#include <driver/i2s.h>
#include "driver/gpio.h"
#include <VL53L0X.h>

// pinler (robot_ayarlar.h ile aynı)
const int OLED_SDA = 41, OLED_SCL = 42;
const int IMU_SDA = 17, IMU_SCL = 18;
const int TOF_SDA = 39, TOF_SCL = 40;
const int MIC_SCK = 4, MIC_WS = 5, MIC_SD = 6;
const int AMP_DIN = 7, AMP_BCLK = 15, AMP_LRC = 16;
const int TOUCH_OUT = 8, TOUCH_VCC = 9;
const int SERVO[4] = {10, 11, 12, 13};
const bool EKRAN_TERS = true;

// ---------------- ekran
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
void kemer(int cx, int cy) { for (int x = -10; x <= 10; x++) { int y = cy - (100 - x * x) / 14; nokta(cx + x, y); nokta(cx + x, y + 1); } }

// ---------------- servo (LEDC 50 Hz, 14 bit)
void servoYaz(int k, int us) { ledcWrite(k, (uint32_t)us * 16383UL / 20000UL); }

// ---------------- I2C1: hareket sensörü ve kenar sensörü sırayla
int wire1Pin = -1;
void wire1(int sda, int scl) {
  if (wire1Pin == sda) return;
  Wire1.end();
  Wire1.begin(sda, scl, 400000);
  wire1Pin = sda;
}
bool imuVar = false;
uint8_t imuKim = 0;
int16_t ax, ay, az;
bool imuOku() {
  wire1(IMU_SDA, IMU_SCL);
  Wire1.beginTransmission(0x68); Wire1.write(0x3B);
  if (Wire1.endTransmission(false) != 0) return false;
  if (Wire1.requestFrom((uint8_t)0x68, (uint8_t)6) != 6) return false;
  ax = (Wire1.read() << 8) | Wire1.read(); ay = (Wire1.read() << 8) | Wire1.read(); az = (Wire1.read() << 8) | Wire1.read();
  return true;
}
VL53L0X tof;
bool tofVar = false;
int tofMm = -1;

// ---------------- ses
const int SR = 16000;
float mikSeviye = 0;
void sesBaslat() {
  i2s_config_t m = {};
  m.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX);
  m.sample_rate = SR; m.bits_per_sample = I2S_BITS_PER_SAMPLE_32BIT;
  m.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT;           // L/R pini belirsizse iki kanalı da oku
  m.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  m.dma_buf_count = 4; m.dma_buf_len = 256;
  i2s_driver_install(I2S_NUM_0, &m, 0, NULL);
  i2s_pin_config_t mp = {};
  mp.mck_io_num = I2S_PIN_NO_CHANGE; mp.bck_io_num = MIC_SCK; mp.ws_io_num = MIC_WS;
  mp.data_out_num = I2S_PIN_NO_CHANGE; mp.data_in_num = MIC_SD;
  i2s_set_pin(I2S_NUM_0, &mp);

  i2s_config_t a = {};
  a.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_TX);
  a.sample_rate = SR; a.bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT;
  a.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT;
  a.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  a.dma_buf_count = 4; a.dma_buf_len = 256; a.tx_desc_auto_clear = true;   // veri yokken sessizlik
  i2s_driver_install(I2S_NUM_1, &a, 0, NULL);
  i2s_pin_config_t ap = {};
  ap.mck_io_num = I2S_PIN_NO_CHANGE; ap.bck_io_num = AMP_BCLK; ap.ws_io_num = AMP_LRC;
  ap.data_out_num = AMP_DIN; ap.data_in_num = I2S_PIN_NO_CHANGE;
  i2s_set_pin(I2S_NUM_1, &ap);
}
void bip(int hz, int ms) {
  static int16_t buf[512];
  int n = SR * ms / 1000; float f = 0;
  for (int i = 0; i < n; i += 256) {
    int m = min(256, n - i);
    for (int j = 0; j < m; j++) { int16_t v = (int16_t)(4000 * sinf(f)); f += 6.2831853f * hz / SR; buf[2 * j] = v; buf[2 * j + 1] = v; }
    size_t w; i2s_write(I2S_NUM_1, buf, m * 4, &w, portMAX_DELAY);
  }
}
void mikOku() {
  static int32_t buf[512];
  size_t r = 0;
  i2s_read(I2S_NUM_0, buf, sizeof(buf), &r, 5);
  int n = r / 4; if (n < 2) return;
  double s[2] = {0, 0}, m[2] = {0, 0};
  for (int i = 0; i < n; i++) m[i & 1] += (buf[i] >> 14);
  m[0] /= n / 2; m[1] /= n / 2;
  for (int i = 0; i < n; i++) { double v = (buf[i] >> 14) - m[i & 1]; s[i & 1] += v * v; }
  float rms = sqrt(max(s[0], s[1]) / (n / 2));
  mikSeviye = 0.7f * mikSeviye + 0.3f * rms;
}

void setup() {
  Serial.begin(115200);
  delay(1200);
  Serial.println("\n=== Masa robotu TEST 5: hepsi birlikte ===");
  // servolar orta
  for (int k = 0; k < 4; k++) { ledcSetup(k, 50, 14); ledcAttachPin(SERVO[k], k); servoYaz(k, 1500); delay(20); }
  Serial.println("Servolar: 10, 11, 12, 13 orta konumda (1500 us).");
  // dokunma
  pinMode(TOUCH_VCC, OUTPUT); digitalWrite(TOUCH_VCC, HIGH); pinMode(TOUCH_OUT, INPUT_PULLDOWN);
  // ekran
  Wire.begin(OLED_SDA, OLED_SCL, 400000);
  for (uint8_t a : {0x3C, 0x3D}) { Wire.beginTransmission(a); if (Wire.endTransmission() == 0) { oledAdr = a; break; } }
  if (oledAdr) { oledBaslat(); Serial.printf("Ekran: TAMAM (0x%02X)\n", oledAdr); } else Serial.println("Ekran: YOK");
  // hareket sensörü
  wire1(IMU_SDA, IMU_SCL);
  Wire1.beginTransmission(0x68); Wire1.write(0x75); Wire1.endTransmission(false);
  if (Wire1.requestFrom((uint8_t)0x68, (uint8_t)1) == 1) { imuKim = Wire1.read(); imuVar = true; }
  if (imuVar) { Wire1.beginTransmission(0x68); Wire1.write(0x6B); Wire1.write(0x00); Wire1.endTransmission(); }
  Serial.printf("Hareket sensoru (17/18): %s (kimlik 0x%02X)\n", imuVar ? "TAMAM" : "YOK", imuKim);
  // kenar sensörü
  wire1(TOF_SDA, TOF_SCL);
  Wire1.beginTransmission(0x29); Wire1.write(0xC0); Wire1.endTransmission(false);
  uint8_t model = 0; if (Wire1.requestFrom((uint8_t)0x29, (uint8_t)1) == 1) model = Wire1.read();
  tof.setBus(&Wire1); tof.setTimeout(100);
  if (model == 0xEE && tof.init()) { tof.startContinuous(60); tofVar = true; }
  Serial.printf("Kenar sensoru (39/40): %s (model 0x%02X, VL53L0X ise 0xEE)\n", tofVar ? "TAMAM" : "YOK", model);
  // ses
  sesBaslat();
  bip(880, 120); delay(80); bip(1320, 120);
  Serial.println("Amfi: bip bip calindi (duyduysan TAMAM).");
  Serial.println("Mikrofon: konusunca / alkislayinca seviye artmali.");
}

void loop() {
  static uint32_t tYaz = 0, tYuz = 0;
  static bool eskiDokun = false, servoKesik = false;
  if (!servoKesik && millis() > 4000) {          // servolar ortaya gittikten sonra sinyali kes: vızıldamasınlar
    for (int k = 0; k < 4; k++) { ledcDetachPin(SERVO[k]); pinMode(SERVO[k], OUTPUT); digitalWrite(SERVO[k], LOW); }
    servoKesik = true;
    Serial.println("Servo sinyalleri kesildi (vizildama durmali).");
  }
  mikOku();
  bool dokun = digitalRead(TOUCH_OUT) == HIGH;
  if (dokun && !eskiDokun) { Serial.println("Dokunma: ALGILANDI"); bip(1000, 80); }
  eskiDokun = dokun;

  if (millis() - tYuz > 60) {
    tYuz = millis();
    int dx = 0, dy = 0;
    if (imuVar && imuOku()) { dx = constrain(-ay / 1200, -10, 10); dy = constrain(ax / 1200, -8, 8); }
    if (tofVar && (millis() / 60) % 4 == 0) { wire1(TOF_SDA, TOF_SCL); int v = tof.readRangeContinuousMillimeters(); if (!tof.timeoutOccurred()) tofMm = v; }
    memset(fb, 0, sizeof(fb));
    if (dokun) { kemer(40 + dx, 30 + dy); kemer(88 + dx, 30 + dy); }
    else { daire(40 + dx, 26 + dy, 10); daire(88 + dx, 26 + dy, 10); }
    int agiz = constrain((int)(mikSeviye / 40), 2, 14);
    kutu(52, 52 - agiz / 2, 24, agiz);
    oledGoster();
  }
  if (millis() - tYaz > 500) {
    tYaz = millis();
    Serial.printf("hareket: %s ax=%6d ay=%6d az=%6d | kenar: %4d mm | mikrofon: %6.0f | dokunma: %d\n",
                  imuVar ? "ok" : "--", ax, ay, az, tofMm, mikSeviye, dokun ? 1 : 0);
  }
}
