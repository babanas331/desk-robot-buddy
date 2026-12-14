// Beden: servolar, hareket kuyruğu, yürüyüş, hareket ve kenar sensörü, dokunma.
#pragma once
#include <Wire.h>
#include <Preferences.h>
#include <VL53L0X.h>
#include "ayarlar.h"

static Preferences ayar;

// =============================== servolar
static float servoSimdi[4] = {0, 0, 0, 0};   // derece (anlamı: kalça + = ayak ucu robotun soluna, bilek + = robot sağa yatar)
static float servoTrim[4] = {0, 0, 0, 0};    // montaj düzeltmesi (derece), kalıcı
static int8_t servoYon[4] = {1, 1, 1, 1};    // OLCULECEK: kalibrasyonda ayarlanır, kalıcı
static bool servoBagli[4] = {false, false, false, false};
static volatile bool servoTut = false;       // kalibrasyon: sinyali kesme

static void servoYaz(int k, float d) {
  float sinir = (k < 2) ? KALCA_SINIR : BILEK_SINIR;
  d = constrain(d, -sinir, sinir);
  servoSimdi[k] = d;
  if (!servoBagli[k]) return;
  int us = DARBE_ORTA + (int)(servoYon[k] * (d + servoTrim[k]) * US_DERECE);
  us = constrain(us, DARBE_MIN, DARBE_MAX);
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(SERVO_PIN[k], (uint32_t)us * 16383UL / 20000UL);   // 3.x: kanal yerine pin
#else
  ledcWrite(k, (uint32_t)us * 16383UL / 20000UL);
#endif
}
static void servoBagla() {   // 20 ms arayla: 4 servo aynı anda kalkıp pil korumasını attırmasın
  for (int k = 0; k < 4; k++) if (!servoBagli[k]) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
    ledcAttach(SERVO_PIN[k], 50, 14);
#else
    ledcAttachPin(SERVO_PIN[k], k);
#endif
    servoBagli[k] = true; servoYaz(k, servoSimdi[k]); delay(SERVO_BASLATMA_ARASI_MS);
  }
}
static void servoBirak() {
  for (int k = 0; k < 4; k++) if (servoBagli[k]) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
    ledcDetach(SERVO_PIN[k]);
#else
    ledcDetachPin(SERVO_PIN[k]);
#endif
    pinMode(SERVO_PIN[k], OUTPUT); digitalWrite(SERVO_PIN[k], LOW); servoBagli[k] = false; }
}
static void servoAyarYukle() {
  for (int k = 0; k < 4; k++) {
    char a[8]; snprintf(a, 8, "t%d", k); servoTrim[k] = ayar.getFloat(a, 0);
    snprintf(a, 8, "y%d", k); servoYon[k] = ayar.getChar(a, 1);
  }
}
static void servoAyarKaydet() {
  for (int k = 0; k < 4; k++) { char a[8]; snprintf(a, 8, "t%d", k); ayar.putFloat(a, servoTrim[k]); snprintf(a, 8, "y%d", k); ayar.putChar(a, servoYon[k]); }
}

// =============================== hareket kuyruğu (min-jerk ile kareden kareye)
struct Kare { float a[4]; uint16_t ms; };
static const int KUYRUK = 128;
static Kare kuyruk[KUYRUK];
static volatile int kBas = 0, kSon = 0;
static bool kareVar = false;
static Kare aktif;
static float kareBas[4];
static uint32_t kareZaman = 0, sonHareket = 0;
static volatile bool ileriYuruyor = false;   // kenar sensörü sadece ileri giderken bakar
static portMUX_TYPE kuyrukKilit = portMUX_INITIALIZER_UNLOCKED;

static float minJerk(float s) { if (s <= 0) return 0; if (s >= 1) return 1; return s * s * s * (10 - 15 * s + 6 * s * s); }
static bool hareketVar() { return kareVar || kBas != kSon; }
static void kareEkle(float sk, float gk, float sb, float gb, int ms) {
  portENTER_CRITICAL(&kuyrukKilit);
  int n = (kSon + 1) % KUYRUK;
  if (n != kBas) { kuyruk[kSon] = {{sk, gk, sb, gb}, (uint16_t)ms}; kSon = n; }
  portEXIT_CRITICAL(&kuyrukKilit);
}
// anlamlı poz: hL, hR kalça (gövdeye göre, + = ayak ucu robotun soluna), e = yatma (+ = ağırlık sağ ayakta)
static void poz(float hL, float hR, float e, int ms) { kareEkle(hL, hR, e, e, ms); }
static void kuyrukTemizle() { portENTER_CRITICAL(&kuyrukKilit); kBas = kSon; portEXIT_CRITICAL(&kuyrukKilit); kareVar = false; ileriYuruyor = false; }

static void hareketGuncelle(uint32_t simdi) {
  if (!kareVar) {
    bool al = false;
    portENTER_CRITICAL(&kuyrukKilit);
    if (kBas != kSon) { aktif = kuyruk[kBas]; kBas = (kBas + 1) % KUYRUK; al = true; }
    portEXIT_CRITICAL(&kuyrukKilit);
    if (al) {
      servoBagla();
      for (int k = 0; k < 4; k++) kareBas[k] = servoSimdi[k];
      kareZaman = millis(); kareVar = true;
    }
  }
  if (kareVar) {
    float s = (simdi - kareZaman) / (float)max(1, (int)aktif.ms);
    float f = minJerk(s);
    for (int k = 0; k < 4; k++) servoYaz(k, kareBas[k] + (aktif.a[k] - kareBas[k]) * f);
    if (s >= 1) kareVar = false;
    sonHareket = simdi;
  } else if (!servoTut && simdi - sonHareket > SERVO_BIRAK_MS) {
    servoBirak(); ileriYuruyor = false;
  }
}

// =============================== yürüyüş ve hareketler
static volatile int aktarmaMs = AKTARMA_MS;

// yürüyüş ayarları: seri porttan değiştirilir ve kalıcı kaydedilir (varsayılanlar ayarlar.h'de)
static float yatma = YATMA, kalcaGenlik = KALCA_GENLIK;
static int aktarmaAyar = AKTARMA_MS, kalcaMs = KALCA_MS, kenarEsik = KENAR_ESIK_MM;
static float geriGenlik = 10.0f; static int geriMs = 900;   // geri yürüyüş ayrı ve temkinli
static bool kenarAcik = true;   // "kenar 0/1" ile değişir ve kalıcı kaydedilir (22 Kasım: sensör bozuk, kullanıcı isteğiyle kapalı)
static void yuruyusAyarYukle() {
  yatma = ayar.getFloat("yat", YATMA); kalcaGenlik = ayar.getFloat("gen", KALCA_GENLIK);
  aktarmaAyar = ayar.getInt("akt", AKTARMA_MS); kalcaMs = ayar.getInt("kms", KALCA_MS); kenarEsik = ayar.getInt("esik", KENAR_ESIK_MM);
  kenarAcik = ayar.getBool("kenar", true);
  geriGenlik = ayar.getFloat("ggen", 10.0f); geriMs = ayar.getInt("gms", 900);
}
static void yuruyusAyarKaydet() {
  ayar.putFloat("yat", yatma); ayar.putFloat("gen", kalcaGenlik); ayar.putInt("akt", aktarmaAyar); ayar.putInt("kms", kalcaMs); ayar.putInt("esik", kenarEsik);
  ayar.putFloat("ggen", geriGenlik); ayar.putInt("gms", geriMs);
}

static void ileriGeri(int adim, int yon) {   // yon +1 ileri, -1 geri
  adim = constrain(adim, 1, EN_COK_ADIM);
  int T = aktarmaMs, K = kalcaMs; float H = kalcaGenlik;
  if (yon < 0) { H = geriGenlik; T = max(T, geriMs); K = max(K, geriMs); }   // ağırlık arkada: geri adımlar küçük ve yavaş (18°/700 ms'de arkaya düştü)
  poz(0, 0, yatma, T);                       // sağ ayağa yaslan (sol ayak havada)
  for (int i = 0; i <= adim; i++) {
    int taraf = (i % 2 == 0) ? 1 : -1;       // 1: sağ ayak yerde
    // kalça + = bacak gövdeye göre sola döner; destek ayağı yerde kalınca gövde sağa döner, havadaki taraf öne gelir.
    // (22 Kasım: işaret eksiyken robot geri yürüyordu)
    float h = (i == adim) ? 0 : taraf * H * yon;
    poz(h, h, taraf * yatma, K);            // destek ayağı üstünde gövde döner, havadaki ayak öne gelir
    if (i < adim) poz(h, h, -taraf * yatma, 2 * T);   // öbür ayağa geç
  }
  poz(0, 0, 0, T);
}
static void don(int adim, int yon) {   // yon +1 sola, -1 sağa
  adim = constrain(adim, 1, EN_COK_ADIM);
  int T = aktarmaMs; float H = kalcaGenlik;
  for (int i = 0; i < adim; i++) {
    if (yon > 0) { poz(0, 0, yatma, T); poz(0, -H, yatma, kalcaMs); poz(0, -H, -yatma, 2 * T); poz(0, 0, -yatma, kalcaMs); }
    else { poz(0, 0, -yatma, T); poz(H, 0, -yatma, kalcaMs); poz(H, 0, yatma, 2 * T); poz(0, 0, yatma, kalcaMs); }
  }
  poz(0, 0, 0, T);
}
static void dans(int tekrar) {
  tekrar = constrain(tekrar, 1, EN_COK_ADIM);
  int T = AKTARMA_HIZLI_MS;
  poz(0, 0, yatma * 0.7f, T);
  for (int i = 0; i < tekrar; i++) {
    poz(15, 15, yatma * 0.7f, T); poz(-15, -15, -yatma * 0.7f, 2 * T);   // sağa sola yaslanırken kalçalar dönsün
  }
  poz(0, 0, yatma * 0.7f, T); poz(0, 0, 0, T);
}
static void selam() {   // sağa yaslan, havadaki sol ayağı salla
  int T = aktarmaMs;
  poz(0, 0, yatma, T);
  for (int i = 0; i < 3; i++) { poz(20, 0, yatma, 200); poz(-10, 0, yatma, 200); }
  poz(0, 0, yatma, 200); poz(0, 0, 0, T);
}
static void ortaya() { poz(0, 0, 0, aktarmaMs); }

// =============================== hareket sensörü (Wire1, 17/18) ve kenar sensörü (Wire1, 39/40)
static int wire1Pin = -1;
static void wire1(int sda, int scl) { if (wire1Pin == sda) return; Wire1.end(); Wire1.begin(sda, scl, 400000); Wire1.setTimeOut(10); wire1Pin = sda; }

static bool imuVar = false;
static float g0[3] = {0, 0, 1};               // dik dururken yerçekimi yönü (açılışta ölçülür)
static volatile float egim = 0;               // dik duruştan sapma (derece)
static volatile float egimX = 0, egimY = 0;   // yüzdeki göz kayması için

static bool imuHam(float g[3]) {
  wire1(IMU_SDA, IMU_SCL);
  Wire1.beginTransmission(0x68); Wire1.write(0x3B);
  if (Wire1.endTransmission(false) != 0) return false;
  if (Wire1.requestFrom((uint8_t)0x68, (uint8_t)6) != 6) return false;
  int16_t a[3]; for (int i = 0; i < 3; i++) a[i] = (Wire1.read() << 8) | Wire1.read();
  float n = sqrtf((float)a[0] * a[0] + (float)a[1] * a[1] + (float)a[2] * a[2]);
  if (n < 1000) return false;
  for (int i = 0; i < 3; i++) g[i] = a[i] / n;
  return true;
}
static void imuBaslat() {
  wire1(IMU_SDA, IMU_SCL);
  Wire1.beginTransmission(0x68); Wire1.write(0x75); Wire1.endTransmission(false);
  uint8_t kim = 0; if (Wire1.requestFrom((uint8_t)0x68, (uint8_t)1) == 1) { kim = Wire1.read(); imuVar = true; }   // 0x68 asıl, 0x70 klon: ikisi de olur
  if (!imuVar) { Serial.println("Hareket sensoru: YOK"); return; }
  Wire1.beginTransmission(0x68); Wire1.write(0x6B); Wire1.write(0x00); Wire1.endTransmission();   // uyandır
  Wire1.beginTransmission(0x68); Wire1.write(0x1A); Wire1.write(0x04); Wire1.endTransmission();   // 20 Hz süzgeç
  delay(50);
  float t[3] = {0, 0, 0}, g[3]; int n = 0;
  for (int i = 0; i < 20; i++) { if (imuHam(g)) { for (int j = 0; j < 3; j++) t[j] += g[j]; n++; } delay(10); }
  if (n) { float m = sqrtf(t[0] * t[0] + t[1] * t[1] + t[2] * t[2]); for (int j = 0; j < 3; j++) g0[j] = t[j] / m; }
  Serial.printf("Hareket sensoru: TAMAM (kimlik 0x%02X)\n", kim);
}
static void imuOku() {
  float g[3];
  if (!imuVar || !imuHam(g)) return;
  float d = g[0] * g0[0] + g[1] * g0[1] + g[2] * g0[2];
  egim = acosf(constrain(d, -1.0f, 1.0f)) * 57.2958f;
  egimX = g[1] - g0[1]; egimY = g[0] - g0[0];
}

static VL53L0X tof;
static bool tofVar = false, tofAcik = false;
static volatile int kenarMm = -1;
static volatile int tofDurum = -1;
static uint32_t kenarZaman = 0;
static void tofBaslat() {
  wire1(TOF_SDA, TOF_SCL);
  Wire1.beginTransmission(0x29); Wire1.write(0xC0); Wire1.endTransmission(false);
  uint8_t model = 0; if (Wire1.requestFrom((uint8_t)0x29, (uint8_t)1) == 1) model = Wire1.read();
  tof.setBus(&Wire1); tof.setTimeout(60);
  tofVar = (model == 0xEE) && tof.init();
  if (tofVar) {   // uzun menzil ayarı: koyu kumaşta, yan açıdan gelen zayıf yansımayı da kabul et (22 Kasım: varsayılan ayarda hep 8190)
    tof.setSignalRateLimit(0.1f);
    tof.setVcselPulsePeriod(VL53L0X::VcselPeriodPreRange, 18);
    tof.setVcselPulsePeriod(VL53L0X::VcselPeriodFinalRange, 14);
    tof.setMeasurementTimingBudget(50000);
  }
  Serial.printf("Kenar sensoru: %s\n", tofVar ? "TAMAM" : "YOK (yurumeye izin yok)");
}
static void tofAc(bool ac) {
  if (!tofVar || ac == tofAcik) return;
  wire1(TOF_SDA, TOF_SCL);
  if (ac) { tof.startContinuous(0); kenarZaman = millis() + 250; kenarMm = -1; } else tof.stopContinuous();   // ilk ölçüm + servo bağlama için 250 ms pay
  tofAcik = ac;
}
static void tofOku() {   // beklemeden: ölçüm hazırsa al
  if (!tofAcik) return;
  wire1(TOF_SDA, TOF_SCL);
  Wire1.beginTransmission(0x29); Wire1.write(0x13);
  if (Wire1.endTransmission(false) != 0 || Wire1.requestFrom((uint8_t)0x29, (uint8_t)1) != 1) return;
  if ((Wire1.read() & 0x07) == 0) return;
  Wire1.beginTransmission(0x29); Wire1.write(0x14);   // RESULT_RANGE_STATUS: bit 3-6 = durum (11 geçerli, 1-3 lazer arızası, 6-8 hedef yok/zayıf)
  if (Wire1.endTransmission(false) == 0 && Wire1.requestFrom((uint8_t)0x29, (uint8_t)1) == 1) tofDurum = (Wire1.read() >> 3) & 0x0F;
  Wire1.beginTransmission(0x29); Wire1.write(0x14 + 10);
  if (Wire1.endTransmission(false) != 0 || Wire1.requestFrom((uint8_t)0x29, (uint8_t)2) != 2) return;
  int mm = (Wire1.read() << 8) | Wire1.read();
  Wire1.beginTransmission(0x29); Wire1.write(0x0B); Wire1.write(0x01); Wire1.endTransmission();
  kenarMm = mm; kenarZaman = millis();
}

// =============================== dokunma
static void dokunmaBaslat() {
  pinMode(TOUCH_OUT, INPUT_PULLDOWN);
  pinMode(TOUCH_VCC, OUTPUT); digitalWrite(TOUCH_VCC, HIGH);   // sensör 500 ms kendini ayarlar: o an dokunulmamalı
}
static bool dokunuluyor() { return digitalRead(TOUCH_OUT) == HIGH; }
