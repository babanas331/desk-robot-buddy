// Ekran (SSD1306 128x64, I2C) ve yüz çizimi.
#pragma once
#include <Wire.h>
#include "ayarlar.h"

enum Yuz { Y_NORMAL, Y_MUTLU, Y_UZGUN, Y_SASKIN, Y_KIZGIN, Y_UYKULU, Y_SEVGI, Y_DINLIYOR, Y_DUSUNUYOR, Y_UYKU, Y_HATA };

static uint8_t oledAdr = 0;
static uint8_t fb[1024];
static uint8_t oledParlak = 0xCF;

static void oledKomut(uint8_t c) { Wire.beginTransmission(oledAdr); Wire.write(0x00); Wire.write(c); Wire.endTransmission(); }
static void oledBaslat() {
  Wire.begin(OLED_SDA, OLED_SCL, 400000);
  for (uint8_t a : {0x3C, 0x3D}) { Wire.beginTransmission(a); if (Wire.endTransmission() == 0) { oledAdr = a; break; } }
  if (!oledAdr) return;
  const uint8_t k[] = {0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0x8D, 0x14, 0x20, 0x00,
                       (uint8_t)(EKRAN_TERS ? 0xA0 : 0xA1), (uint8_t)(EKRAN_TERS ? 0xC0 : 0xC8),
                       0xDA, 0x12, 0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF};
  for (uint8_t c : k) oledKomut(c);
}
static void oledParlaklik(uint8_t p) { if (!oledAdr || p == oledParlak) return; oledParlak = p; oledKomut(0x81); oledKomut(p); }
static void oledGoster() {
  if (!oledAdr) return;
  oledKomut(0x21); oledKomut(0); oledKomut(127); oledKomut(0x22); oledKomut(0); oledKomut(7);
  for (int i = 0; i < 1024; i += 32) { Wire.beginTransmission(oledAdr); Wire.write(0x40); Wire.write(fb + i, 32); Wire.endTransmission(); }
}

// ---------------- çizim
static inline void nokta(int x, int y, bool on = true) {
  if (x < 0 || x > 127 || y < 0 || y > 63) return;
  if (on) fb[x + (y >> 3) * 128] |= 1 << (y & 7); else fb[x + (y >> 3) * 128] &= ~(1 << (y & 7));
}
static void kutu(int x0, int y0, int w, int h, bool on = true) { for (int x = x0; x < x0 + w; x++) for (int y = y0; y < y0 + h; y++) nokta(x, y, on); }
static void daire(int cx, int cy, int r, bool on = true) { for (int y = -r; y <= r; y++) for (int x = -r; x <= r; x++) if (x * x + y * y <= r * r) nokta(cx + x, cy + y, on); }
static void yuvarlakKutu(int cx, int cy, int w, int h, int r) {   // merkezden, köşeleri yuvarlak dolu kutu
  if (h < 1) return;
  r = min(r, min(w, h) / 2);
  int x0 = cx - w / 2, y0 = cy - h / 2;
  for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
    int dx = 0, dy = 0;
    if (x < r) dx = r - x; else if (x >= w - r) dx = x - (w - r - 1);
    if (y < r) dy = r - y; else if (y >= h - r) dy = y - (h - r - 1);
    if (dx * dx + dy * dy <= r * r) nokta(x0 + x, y0 + y);
  }
}
static void kalinYay(int cx, int cy, int yari, int egri, int kal, bool asagi) {   // gülümseme / kaş yayı
  for (int x = -yari; x <= yari; x++) {
    int y = (egri * x * x) / (yari * yari);
    for (int t = 0; t < kal; t++) nokta(cx + x, asagi ? cy + y + t : cy - y - t);
  }
}
static void ucgenSil(int x0, int y0, int x1, int y1, int x2, int y2) {   // kaş için gözden üçgen kes
  int minx = min(x0, min(x1, x2)), maxx = max(x0, max(x1, x2)), miny = min(y0, min(y1, y2)), maxy = max(y0, max(y1, y2));
  for (int y = miny; y <= maxy; y++) for (int x = minx; x <= maxx; x++) {
    int a = (x1 - x0) * (y - y0) - (y1 - y0) * (x - x0), b = (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1), c = (x0 - x2) * (y - y2) - (y0 - y2) * (x - x2);
    if ((a >= 0 && b >= 0 && c >= 0) || (a <= 0 && b <= 0 && c <= 0)) nokta(x, y, false);
  }
}
static void kalp(int cx, int cy, int r) {
  daire(cx - r / 2 - 1, cy - r / 3, r / 2 + 1); daire(cx + r / 2 + 1, cy - r / 3, r / 2 + 1);
  for (int y = 0; y <= r; y++) { int w = r + 1 - y; for (int x = -w; x <= w; x++) nokta(cx + x, cy - r / 3 + y); }
}
// 3x5 küçük rakam/harf (sadece birkaç işaret: z, nokta)
static void zHarfi(int x, int y, int s) { for (int i = 0; i < 3 * s; i++) { nokta(x + i, y); nokta(x + i, y + 3 * s); nokta(x + 3 * s - 1 - i, y + i); } }

// ---------------- yüz durumu (beden döngüsü çizer, beyin görevi sadece değişkenleri yazar)
struct YuzDurum {
  volatile int ifade = Y_NORMAL;
  volatile uint32_t ifadeBitis = 0;       // geçici ifade bitince normale döner
  volatile float agiz = 0;                // konuşurken 0..1
  volatile int bakX = 0, bakY = 0;        // göz bebeği kayması
  volatile bool wifiYok = false;
};
static YuzDurum yuz;


// ---------------- ekrana yazı (ses kotası bitince cevap burada okunur)
// Beyin görevi yazıyı kendi tuvalinde hazırlar (yaziFb), beden döngüsü sadece kopyalar: görevler arası çakışma yok.
#include <Adafruit_GFX.h>
static uint8_t yaziFb[1024];
static volatile uint32_t yaziBitis = 0;
static String turkceCp437(const String &s) {   // UTF-8 Türkçe -> ekran yazı tipi (CP437: ç ö ü var; ğ ş ı yok, yakını)
  String o; const uint8_t *p = (const uint8_t *)s.c_str();
  while (*p) {
    uint8_t c = *p++;
    if (c < 0x80) { o += (char)c; continue; }
    uint8_t d = *p ? *p++ : 0;
    if (c == 0xC3) {
      switch (d) { case 0xA7: o += (char)0x87; break; case 0x87: o += (char)0x80; break; case 0xB6: o += (char)0x94; break; case 0x96: o += (char)0x99; break;
                   case 0xBC: o += (char)0x81; break; case 0x9C: o += (char)0x9A; break; case 0xA2: o += (char)0x83; break; default: o += '?'; }
    } else if (c == 0xC4) {
      switch (d) { case 0x9F: o += 'g'; break; case 0x9E: o += 'G'; break; case 0xB1: o += 'i'; break; case 0xB0: o += 'I'; break; default: o += '?'; }
    } else if (c == 0xC5) {
      switch (d) { case 0x9F: o += 's'; break; case 0x9E: o += 'S'; break; default: o += '?'; }
    } else { while (*p && (*p & 0xC0) == 0x80) p++; }   // başka çok baytlı karakter (emoji vb.): atla
  }
  return o;
}
static void yaziGoster(const String &metin, uint32_t sureMs, int boyut = 1) {
  static GFXcanvas1 tuval(128, 64);
  String t = turkceCp437(metin);
  boyut = constrain(boyut, 1, 4);
  const int gen = 21 / boyut, yuk = 8 * boyut, enCok = 8 / boyut;   // satır genişliği (harf), satır yüksekliği, satır sayısı
  tuval.fillScreen(0); tuval.cp437(true); tuval.setTextSize(boyut); tuval.setTextWrap(false); tuval.setTextColor(1);
  int satir = 0; String kalan = t; kalan.trim();
  while (kalan.length() && satir < enCok) {   // kelime kelime satırlara böl
    int kes = (int)kalan.length() <= gen ? kalan.length() : kalan.lastIndexOf(' ', gen);
    if (kes <= 0) kes = min(gen, (int)kalan.length());
    String s = kalan.substring(0, kes); kalan = kalan.substring(kes); kalan.trim();
    if (satir == enCok - 1 && kalan.length()) { if ((int)s.length() > gen - 2) s = s.substring(0, gen - 2); s += ".."; }
    tuval.setCursor(0, satir * yuk); tuval.print(s); satir++;
  }
  int dikey = (64 - satir * yuk) / 2;   // ortala
  uint8_t tmp[1024]; memset(tmp, 0, sizeof(tmp));
  for (int y = 0; y < 64; y++) for (int x = 0; x < 128; x++) {
    int yy = y - dikey; if (yy < 0 || yy >= 64) continue;
    if (tuval.getPixel(x, yy)) tmp[x + (y >> 3) * 128] |= 1 << (y & 7);
  }
  memcpy(yaziFb, tmp, sizeof(tmp));
  yaziBitis = millis() + sureMs;
}

static void ifadeKoy(int ifade, uint32_t sureMs = 0) { yuz.ifade = ifade; yuz.ifadeBitis = sureMs ? millis() + sureMs : 0; }

static void yuzCiz(uint32_t simdi) {
  static uint32_t kirpSonraki = 2000, kirpBas = 0, bakSonraki = 0;
  static int hedefX = 0, hedefY = 0;
  static float gx = 0, gy = 0;
  if ((int32_t)(yaziBitis - simdi) > 0) { memcpy(fb, yaziFb, sizeof(fb)); oledGoster(); return; }   // yazı gösteriliyor
  if (yuz.ifadeBitis && simdi > yuz.ifadeBitis) { yuz.ifade = Y_NORMAL; yuz.ifadeBitis = 0; }
  int ifade = yuz.ifade;

  // rastgele göz kırpma ve bakınma
  float kirp = 1.0f;
  if (simdi > kirpSonraki) { kirpBas = simdi; kirpSonraki = simdi + 2500 + random(4000); }
  if (simdi - kirpBas < 160) { float t = (simdi - kirpBas) / 160.0f; kirp = fabsf(1 - 2 * t); if (kirp < 0.1f) kirp = 0.1f; }
  if (simdi > bakSonraki) { hedefX = random(-6, 7); hedefY = random(-3, 4); bakSonraki = simdi + 1500 + random(3000); }
  float tx = hedefX + yuz.bakX, ty = hedefY + yuz.bakY;
  if (ifade == Y_DUSUNUYOR) { tx = 8; ty = -6; }
  if (ifade == Y_DINLIYOR) { tx = 0; ty = 0; }
  gx += (tx - gx) * 0.25f; gy += (ty - gy) * 0.25f;
  int ox = (int)gx, oy = (int)gy;

  memset(fb, 0, sizeof(fb));
  const int LX = 38, RX = 90, EY = 24;
  int ew = 26, eh = 28;
  if (ifade == Y_DINLIYOR || ifade == Y_SASKIN) { ew = 28; eh = 32; }
  if (ifade == Y_UYKULU) eh = 10;

  switch (ifade) {
    case Y_MUTLU:
      kalinYay(LX + ox, EY + 6 + oy, 12, 10, 4, false); kalinYay(RX + ox, EY + 6 + oy, 12, 10, 4, false);
      break;
    case Y_SEVGI:
      kalp(LX + ox, EY + 2 + oy, 11); kalp(RX + ox, EY + 2 + oy, 11);
      break;
    case Y_UYKU:
      kutu(LX - 12, EY + 6, 24, 3); kutu(RX - 12, EY + 6, 24, 3);
      { int z = (simdi / 600) % 3; zHarfi(108 + z * 2, 6 - z * 2, 2); }
      break;
    case Y_HATA:
      for (int i = -9; i <= 9; i++) for (int t = -1; t <= 1; t++) { nokta(LX + i, EY + i + t); nokta(LX + i, EY - i + t); nokta(RX + i, EY + i + t); nokta(RX + i, EY - i + t); }
      break;
    case Y_SASKIN:
      daire(LX + ox, EY + oy, 14); daire(RX + ox, EY + oy, 14);
      daire(LX + ox, EY + oy, 5, false); daire(RX + ox, EY + oy, 5, false);
      break;
    default: {
      int h = max(2, (int)(eh * kirp));
      yuvarlakKutu(LX + ox, EY + oy, ew, h, 8); yuvarlakKutu(RX + ox, EY + oy, ew, h, 8);
      int ust = EY + oy - h / 2;
      if (ifade == Y_UZGUN) {   // dış köşeler aşağı
        ucgenSil(LX + ox - 16, ust - 1, LX + ox - 16, ust + 12, LX + ox + 10, ust - 1);
        ucgenSil(RX + ox + 16, ust - 1, RX + ox + 16, ust + 12, RX + ox - 10, ust - 1);
      } else if (ifade == Y_KIZGIN) {   // iç köşeler aşağı
        ucgenSil(LX + ox + 16, ust - 1, LX + ox + 16, ust + 12, LX + ox - 10, ust - 1);
        ucgenSil(RX + ox - 16, ust - 1, RX + ox - 16, ust + 12, RX + ox + 10, ust - 1);
      }
    }
  }

  // ağız
  int my = 54;
  if (yuz.agiz > 0.03f) {
    int h = 2 + (int)(yuz.agiz * 10);
    yuvarlakKutu(64, my, 16 + (int)(yuz.agiz * 6), h, 3);
  } else if (ifade == Y_MUTLU || ifade == Y_SEVGI) {
    kalinYay(64, my - 4, 10, 6, 2, true);
  } else if (ifade == Y_UZGUN) {
    kalinYay(64, my + 3, 9, 5, 2, false);
  } else if (ifade == Y_SASKIN) {
    daire(64, my, 4); daire(64, my, 2, false);
  } else if (ifade == Y_DUSUNUYOR) {
    for (int i = 0; i < 3; i++) if ((int)((simdi / 300) % 4) > i) daire(56 + i * 8, my, 2);
  } else if (ifade != Y_UYKU && ifade != Y_HATA) {
    kutu(57, my, 14, 2);
  }
  if (yuz.wifiYok && ifade != Y_UYKU) { nokta(124, 1); nokta(125, 2); nokta(126, 3); nokta(126, 1); nokta(124, 3); }   // köşede küçük x: internet yok
  oledGoster();
}
