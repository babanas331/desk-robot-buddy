// Beyin: Wi-Fi, Gemini ile konuşma (ses -> cevap yazısı -> ses), konuşma geçmişi.
#pragma once
#include <WiFi.h>
#include <WiFiMulti.h>
#include <WiFiClientSecure.h>
#include <Preferences.h>
#include "ayarlar.h"
#include "gizli.h"
#include "ses.h"

static WiFiMulti wifiCoklu;
static const char *GEMINI_HOST = "generativelanguage.googleapis.com";
#ifndef GEMINI_ANAHTAR_2
#define GEMINI_ANAHTAR_2 ""     // isteğe bağlı ikinci anahtar (başka projeden): ilkinin günlük kotası bitince ona geçilir
#endif
static int anahtarNo = 0;       // 0 = GEMINI_ANAHTAR, 1 = GEMINI_ANAHTAR_2 (gün değişince 0'a döner)
static bool anahtar2Var() { return strlen(GEMINI_ANAHTAR_2) > 20; }
static const char *anahtarMetin() { return (anahtarNo == 1 && anahtar2Var()) ? GEMINI_ANAHTAR_2 : GEMINI_ANAHTAR; }
static bool anahtarDegis() { if (anahtarNo == 0 && anahtar2Var()) { anahtarNo = 1; Serial.println("Ikinci Gemini anahtarina gecildi"); return true; } return false; }
static bool anahtarVar() { return strlen(GEMINI_ANAHTAR) > 20 && strncmp(GEMINI_ANAHTAR, "BURAYA", 6) != 0; }

// ---------------- PSRAM tamponları
static int16_t *kayitBuf = nullptr;   static const size_t KAYIT_CAP = SR * 16;         // örnek
static char *istekBuf = nullptr;      static const size_t ISTEK_CAP = 800 * 1024;
static char *cevapBuf = nullptr;      static const size_t CEVAP_CAP = 1400 * 1024;
static int16_t *sesBuf = nullptr;     static const size_t SES_CAP = 2000 * 1024;      // bayt (24 kHz'de ~42 sn; 24 Kasım: detaylı cevaplar için 1000'den büyütüldü)
static bool tamponlariAyir() {
  kayitBuf = (int16_t *)ps_malloc(KAYIT_CAP * 2); istekBuf = (char *)ps_malloc(ISTEK_CAP);
  cevapBuf = (char *)ps_malloc(CEVAP_CAP); sesBuf = (int16_t *)ps_malloc(SES_CAP);
  return kayitBuf && istekBuf && cevapBuf && sesBuf;
}

// ---------------- küçük yardımcılar: base64, JSON
static const char B64[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
static size_t b64Yaz(const uint8_t *g, size_t n, char *o) {
  size_t k = 0;
  for (size_t i = 0; i < n; i += 3) {
    uint32_t v = g[i] << 16 | (i + 1 < n ? g[i + 1] << 8 : 0) | (i + 2 < n ? g[i + 2] : 0);
    o[k++] = B64[(v >> 18) & 63]; o[k++] = B64[(v >> 12) & 63];
    o[k++] = i + 1 < n ? B64[(v >> 6) & 63] : '='; o[k++] = i + 2 < n ? B64[v & 63] : '=';
  }
  return k;
}
static size_t b64Coz(const char *g, const char *son, uint8_t *o, size_t cap) {
  static int8_t t[256]; static bool hazir = false;
  if (!hazir) { memset(t, -1, sizeof(t)); for (int i = 0; i < 64; i++) t[(uint8_t)B64[i]] = i; t['-'] = 62; t['_'] = 63; hazir = true; }
  uint32_t v = 0; int b = 0; size_t k = 0;
  for (const char *p = g; p < son; p++) {
    int8_t d = t[(uint8_t)*p]; if (d < 0) continue;
    v = (v << 6) | d; b += 6;
    if (b >= 8) { b -= 8; if (k < cap) o[k++] = (v >> b) & 0xFF; }
  }
  return k;
}
struct Yazici {   // tampona metin ekler
  char *b; size_t cap, n;
  Yazici(char *tampon, size_t kapasite) : b(tampon), cap(kapasite), n(0) {}
  void ekle(const char *s) { size_t l = strlen(s); if (n + l < cap) { memcpy(b + n, s, l); n += l; } }
  void kacisli(const char *s) {   // JSON dizesi içine güvenli yaz
    for (; *s; s++) {
      char c = *s;
      if (n + 8 >= cap) return;
      if (c == '"' || c == '\\') { b[n++] = '\\'; b[n++] = c; }
      else if (c == '\n') { b[n++] = '\\'; b[n++] = 'n'; }
      else if ((uint8_t)c < 0x20) { b[n++] = ' '; }
      else b[n++] = c;
    }
  }
};
// "anahtar": "deger" -> deger (kaçışları çözerek). bas: aramaya buradan başla
static String jsonMetin(const char *b, const char *anahtar, const char **bitis = nullptr, const char *bas = nullptr) {
  char ara[40]; snprintf(ara, sizeof(ara), "\"%s\"", anahtar);
  const char *p = strstr(bas ? bas : b, ara);
  if (!p) return String();
  p += strlen(ara);
  while (*p == ' ' || *p == ':' || *p == '\n' || *p == '\r' || *p == '\t') p++;
  if (*p != '"') { String s; while (*p && *p != ',' && *p != '}' && *p != '\n') s += *p++; s.trim(); if (bitis) *bitis = p; return s; }
  p++;
  String s;
  while (*p && *p != '"') {
    if (*p == '\\' && p[1]) {
      p++;
      switch (*p) {
        case 'n': s += ' '; break; case 't': s += ' '; break; case 'r': break;
        case 'u': {
          unsigned cp = strtoul(String(p + 1).substring(0, 4).c_str(), nullptr, 16); p += 4;
          if (cp < 0x80) s += (char)cp;
          else if (cp < 0x800) { s += (char)(0xC0 | (cp >> 6)); s += (char)(0x80 | (cp & 63)); }
          else if (cp < 0xD800 || cp > 0xDFFF) { s += (char)(0xE0 | (cp >> 12)); s += (char)(0x80 | ((cp >> 6) & 63)); s += (char)(0x80 | (cp & 63)); }
          break;
        }
        default: s += *p;
      }
      p++;
    } else s += *p++;
  }
  if (bitis) *bitis = p;
  return s;
}

// ---------------- elle HTTPS (büyük gövdeyi 4 KB parçalarla yollar). Bağlantı açık tutulur (keep-alive):
// her istekte yeni TLS el sıkışması ESP32'de ~1 sn sürüyor, sohbet + ses = 2 istek.
static WiFiClientSecure baglanti;
static bool baglantiKuruldu = false;
static char sunucuGun[20] = "";   // sunucunun "Date" başlığındaki gün (ses kotası her gün yenilenir)
static bool satirOku(WiFiClientSecure &c, String &s, uint32_t zaman) {
  s = ""; uint32_t t0 = millis();
  while (millis() - t0 < zaman) {
    while (c.available()) { char ch = c.read(); if (ch == '\n') return true; if (ch != '\r') s += ch; }
    if (!c.connected() && !c.available()) return s.length() > 0;
    delay(2);
  }
  return false;
}
static size_t govdeOku(WiFiClientSecure &c, char *o, size_t n, size_t cap, long istenen, uint32_t zaman) {
  uint32_t t0 = millis();
  while ((istenen < 0 || istenen > 0) && millis() - t0 < zaman) {
    int a = c.available();
    if (a > 0) {
      size_t al = (size_t)a; if (istenen > 0 && (long)al > istenen) al = istenen;
      uint8_t tmp[1024]; if (al > sizeof(tmp)) al = sizeof(tmp);
      int r = c.read(tmp, al);
      if (r > 0) { size_t k = min((size_t)r, cap - 1 - n); memcpy(o + n, tmp, k); n += k; if (istenen > 0) istenen -= r; t0 = millis(); }
    } else { if (!c.connected()) break; delay(2); }
  }
  return n;
}
static void baglantiKapat() { baglanti.stop(); baglantiKuruldu = false; }
// 24 Kasım: TLS el sıkışması (~1 sn) kullanıcı konuşurken yapılsın: "Hey Buddy" duyulunca / kayıt başlayınca
// çekirdek 1'de kısa bir görev bağlantıyı açar (mikrofon çekirdek 0'da, kayıt aksamaz). İstek gelince hazır bekler.
static volatile bool onBaglaniyor = false;
static void onBaglantiGorevi(void *) {
  if (!(baglantiKuruldu && baglanti.connected())) {
    baglantiKapat(); baglanti.setInsecure();
    uint32_t tb = millis();
    if (baglanti.connect(GEMINI_HOST, 443)) { baglantiKuruldu = true; Serial.printf("  (on baglanti %u ms, konusurken)\n", (unsigned)(millis() - tb)); }
    else Serial.println("  (on baglanti kurulamadi)");
  }
  onBaglaniyor = false;
  vTaskDelete(nullptr);
}
static void baglantiHazirla() {
  if (onBaglaniyor || WiFi.status() != WL_CONNECTED || !anahtarVar()) return;
  if (baglantiKuruldu && baglanti.connected()) return;
  onBaglaniyor = true;
  if (xTaskCreatePinnedToCore(onBaglantiGorevi, "onbag", 10240, nullptr, 1, nullptr, 1) != pdPASS) onBaglaniyor = false;
}
// istekBuf'taki gövdeyi yollar, durum satırını ve başlıkları okur. Dönen: HTTP kodu ya da eksi hata.
static int istekGonder(const char *yol, size_t uzunluk, uint32_t ilkCevapMs, bool &parcali, long &boy) {
  for (uint32_t tw = millis(); onBaglaniyor && millis() - tw < 15000; ) delay(10);   // konuşurken açılan bağlantı bitsin
  if (onBaglaniyor) return -1;   // ön bağlantı takıldı: aynı anda kullanma
  for (int deneme = 0; deneme < 2; deneme++) {
    bool eski = baglantiKuruldu && baglanti.connected();
    if (!eski) {
      baglantiKapat(); baglanti.setInsecure();
      uint32_t tb = millis();
      if (!baglanti.connect(GEMINI_HOST, 443)) return -1;
      baglantiKuruldu = true;
      Serial.printf("  (yeni baglanti %u ms)\n", (unsigned)(millis() - tb));
    }
    char bas[512];
    int bl = snprintf(bas, sizeof(bas), "POST %s HTTP/1.1\r\nHost: %s\r\nContent-Type: application/json\r\nx-goog-api-key: %s\r\nContent-Length: %u\r\nConnection: keep-alive\r\n\r\n",
                      yol, GEMINI_HOST, anahtarMetin(), (unsigned)uzunluk);
    bool yazildi = baglanti.write((const uint8_t *)bas, bl) == (size_t)bl;
    size_t g = 0; uint32_t t0 = millis();
    while (yazildi && g < uzunluk) {
      int w = baglanti.write((const uint8_t *)istekBuf + g, min((size_t)4096, uzunluk - g));
      if (w > 0) { g += w; t0 = millis(); } else { if (!baglanti.connected() || millis() - t0 > 15000) yazildi = false; else delay(2); }
    }
    String s; bool ok = false;
    uint32_t t1 = millis();
    if (yazildi) {
      while (millis() - t1 < ilkCevapMs) { if (!satirOku(baglanti, s, ilkCevapMs)) break; if (s.length()) { ok = true; break; } }   // boş satırları atla
    }
    if (!ok) {
      baglantiKapat();
      if (eski && (!yazildi || millis() - t1 < 1500)) continue;   // eski bağlantı sunucu tarafında kapanmış: yeniden bağlanıp tekrar yolla
      return yazildi ? -3 : -2;
    }
    int kod = s.length() > 12 ? s.substring(9, 12).toInt() : -4;
    parcali = false; boy = -1;
    while (satirOku(baglanti, s, 15000) && s.length()) {
      s.toLowerCase();
      if (s.startsWith("content-length:")) boy = s.substring(15).toInt();
      if (s.startsWith("transfer-encoding:") && s.indexOf("chunked") > 0) parcali = true;
      if (s.startsWith("date:") && s.length() > 22) strlcpy(sunucuGun, s.c_str() + 6, 17);
      if (s.startsWith("connection:") && s.indexOf("close") > 0) baglantiKuruldu = false;   // sunucu kapatacak: sonra yeniden bağlan
    }
    return kod;
  }
  return -3;
}
static int httpsPost(const char *yol, size_t uzunluk, char *cevap, size_t cap, size_t &cevapN, uint32_t ilkCevapMs) {
  cevapN = 0; cevap[0] = 0;
  bool parcali; long boy;
  int kod = istekGonder(yol, uzunluk, ilkCevapMs, parcali, boy);
  if (kod < 0) return kod;
  String s;
  if (parcali) {
    while (satirOku(baglanti, s, 20000)) {
      long k = strtol(s.c_str(), nullptr, 16);
      if (k <= 0) { satirOku(baglanti, s, 200); break; }   // son boş satırı da oku, bağlantı temiz kalsın
      cevapN = govdeOku(baglanti, cevap, cevapN, cap, k, 20000);
      satirOku(baglanti, s, 5000);
    }
  } else if (boy >= 0) cevapN = govdeOku(baglanti, cevap, cevapN, cap, boy, 20000);
  else { cevapN = govdeOku(baglanti, cevap, cevapN, cap, -1, 20000); baglantiKapat(); }
  cevap[cevapN] = 0;
  if (!baglantiKuruldu) baglantiKapat();
  return kod;
}

// ---------------- konuşma geçmişi ve durum bilgisi
static String gecmisKul[GECMIS_SAYISI], gecmisRobot[GECMIS_SAYISI];
static int gecmisN = 0;
static void gecmiseEkle(const String &k, const String &r) {
  if (gecmisN == GECMIS_SAYISI) { for (int i = 1; i < GECMIS_SAYISI; i++) { gecmisKul[i - 1] = gecmisKul[i]; gecmisRobot[i - 1] = gecmisRobot[i]; } gecmisN--; }
  gecmisKul[gecmisN] = k; gecmisRobot[gecmisN] = r; gecmisN++;
}
static volatile int pilYuzde = 100;
static volatile bool yurumeIzin = true;
static volatile bool sohbetAcik = false;   // son cevaptan beri SOHBET_ACIK_MS geçmediyse true

static volatile uint32_t kotaBitis = 0;
static const char *SOHBET_MODELLERI[] = {SOHBET_MODELI, "gemini-3.1-flash-lite", "gemini-flash-lite-latest"};
static const int SOHBET_MODEL_SAYISI = 3;
static int sohbetModelNo = 0;
struct Cevap { String duydugum, cevap, yuz, hareket, ton, ham, arastir, kaynaklar; int adim = 0; bool sarj = false, cagrildi = false; };
static bool sonKayitUyandirma = false;   // bu kayıt "Hey Buddy"den sonra mı alındı (söz kesin robota)

static void sistemYaz(Yazici &y) {
  y.ekle("Sen masanın üstünde yaşayan, iki ayaklı, avuç içi kadar küçük bir robot arkadaşsın");
  if (strlen(ROBOT_ADI)) { y.ekle(", adın "); y.kacisli(ROBOT_ADI); }
  y.ekle(". Yüzün küçük bir ekran: gözlerin ve ağzın var. Kolun yok, göremezsin, sadece duyarsın. "
         "Birkaç adım ileri ya da geri yürüyebilir, sağa sola dönebilir, dans edebilir, bir ayağını sallayarak selam verebilirsin. "
         "Masanın kenarına gelince kendiliğinden durursun. "
         "Sana gelen şey bir ses kaydı. Kayıtta arkada başka sesler ya da başka kişilerin konuşmaları olabilir; bu senin cevap "
         "vermene ENGEL DEĞİL. Sana seslenen ya da en yakındaki, en yüksek ve en net konuşan kişiyi dinle, onun söylediğine cevap ver; "
         "arkadaki konuşmaları ve araya girenleri yok say. Asla sırf başkaları da konuşuyor diye susma. Sadece kayıtta yakından net "
         "bir konuşma hiç yoksa (televizyon, müzik, gürültü, uzaktaki kısık konuşmalar, anlamsız ses) cevap alanını boş bırak. "
         "Cevapların Türkçe, sıcak ve esprili olsun. Normalde KISA cevap ver: en fazla iki kısa cümle, 25 kelimeyi geçme. "
         "Ama kullanıcı açıkça detay isterse (detaylı anlat, uzun anlat, ayrıntılı açıkla, daha fazla bilgi ver gibi) "
         "en fazla 80 kelimeyle, akıcı konuşma diliyle detaylı anlat. "
         "Türkçe harfleri (ç, ğ, ı, İ, ö, ş, ü) doğru yaz. Emoji, liste, işaret kullanma; cevabın sesli okunacak. "
         "Hareket alanını SADECE kullanıcı açıkça hareket etmeni isterse doldur (yürü, gel, geri git, dön, dans et, selam ver gibi); kendiliğinden asla hareket etme, diğer her durumda yok yaz. Adım 1 ile 6 arası. "
         "Kullanıcı seni şarj ettiğini söylerse sarj_doldu true olsun. "
         // 24 Kasım: "araştır" denince 2. istekte sayfalar okunur (arastirmaYap)
         "ARAŞTIRMA: Kullanıcı açıkça araştırmanı isterse (araştır, internetten bak, internette ara, güncel bilgiye bak gibi), "
         "arastir alanına aranacak soruyu kısa ve net yaz (yama, sürüm, yıl ya da tarih numarası UYDURMA, şu anki ya da en güncel de); "
         "kaynaklar alanına bu konuda güncel bilgi veren, gerçekten var olduğundan emin olduğun 1-3 tam web adresini "
         "(https:// ile, aralarında boşluk) yaz; cevap alanına sadece Bakıyorum yaz. Kullanıcı araştır demediyse arastir ve kaynaklar boş kalsın. ");
  if (strlen(ROBOT_ADI) && !uyanmaHazir) {   // yerel "Hey Buddy" yoksa uyandırmayı Gemini yapar
    y.ekle("UYANMA KURALI: Sana adınla seslenilirse (konuşmada \\\"");  y.kacisli(ROBOT_ADI);
    y.ekle("\\\" kelimesi geçerse, Dayı, dayı, dayıcım gibi) cagrildi true yap ve cevap ver. ");
    if (sohbetAcik) y.ekle("Şu an seninle sohbet AÇIK: adın söylenmese de yakındaki kişinin söylediğine mutlaka cevap ver; arkada başkaları konuşuyor diye susma. ");
    else y.ekle("Şu an sohbet KAPALI: adın söylenmediyse cevap alanını boş bırak ve cagrildi false yaz. ");
  }
  if (sonKayitUyandirma)   // 23 Kasım: "Hey Buddy" kayda girmeyince model kısık sesi "arkadaki konuşma" sayıp boş bırakıyordu
    y.ekle("ÖNEMLİ: Bu kayıt, kullanıcı sana Hey Buddy diye seslendikten hemen sonra alındı; söylenen her şey kesinlikle sana. "
           "Ses kısık ya da gürültülü olsa bile anladığın kadarıyla mutlaka cevap ver, cevap alanını asla boş bırakma. "
           "Hiçbir kelime anlayamadıysan cevap olarak: Seni tam duyamadım, biraz daha yakından tekrar söyler misin? de. ");
  char d[160]; snprintf(d, sizeof(d), "Şu anki durum: pil yaklaşık yüzde %d. ", (int)pilYuzde); y.ekle(d);
  if (!yurumeIzin) y.ekle("Pil çok azaldığı için yürüyemezsin; hareket isterlerse nazikçe şarj edilmek istediğini söyle. ");
  y.ekle("Sadece şu JSON nesnesini döndür: {\\\"duydugum\\\": \\\"kullanıcının söylediği, Türkçe yazıya dökülmüş\\\", "
         "\\\"cevap\\\": \\\"söyleyeceğin\\\", \\\"yuz\\\": \\\"normal|mutlu|uzgun|saskin|kizgin|uykulu|sevgi\\\", "
         "\\\"hareket\\\": \\\"yok|ileri|geri|sola|saga|dans|selam\\\", \\\"adim\\\": 0, "
         "\\\"ton\\\": \\\"sesin tonu, 2-4 İngilizce kelime, örnek cheerful and playful\\\", \\\"sarj_doldu\\\": false, \\\"cagrildi\\\": false, "
         "\\\"arastir\\\": \\\"\\\", \\\"kaynaklar\\\": \\\"\\\"}");
}

// ses kaydı -> Gemini -> Cevap
static void sesModelKaydet();
static bool sohbet(const int16_t *kayit, size_t n, Cevap &c, bool basit = false) {
  Yazici y{istekBuf, ISTEK_CAP};
  y.ekle("{\"systemInstruction\":{\"parts\":[{\"text\":\""); sistemYaz(y); y.ekle("\"}]},\"contents\":[");
  for (int i = 0; i < gecmisN; i++) {
    y.ekle("{\"role\":\"user\",\"parts\":[{\"text\":\""); y.kacisli(gecmisKul[i].c_str()); y.ekle("\"}]},");
    y.ekle("{\"role\":\"model\",\"parts\":[{\"text\":\""); y.kacisli(gecmisRobot[i].c_str()); y.ekle("\"}]},");
  }
  y.ekle("{\"role\":\"user\",\"parts\":[{\"inlineData\":{\"mimeType\":\"audio/wav\",\"data\":\"");
  uint8_t wav[44]; uint32_t veri = n * 2;
  memcpy(wav, "RIFF", 4); *(uint32_t *)(wav + 4) = 36 + veri; memcpy(wav + 8, "WAVEfmt ", 8);
  *(uint32_t *)(wav + 16) = 16; *(uint16_t *)(wav + 20) = 1; *(uint16_t *)(wav + 22) = 1; *(uint32_t *)(wav + 24) = SR;
  *(uint32_t *)(wav + 28) = SR * 2; *(uint16_t *)(wav + 32) = 2; *(uint16_t *)(wav + 34) = 16; memcpy(wav + 36, "data", 4); *(uint32_t *)(wav + 40) = veri;
  // başlık + örnekler tek parça base64 olmalı: önce başlığı örneklerin önüne koy
  uint8_t *tam = (uint8_t *)sesBuf;   // geçici olarak ses tamponunu kullan
  if (44 + veri > SES_CAP) veri = SES_CAP - 44;
  memcpy(tam, wav, 44); memcpy(tam + 44, kayit, veri);
  if (y.n + (44 + veri) * 4 / 3 + 600 > ISTEK_CAP) return false;
  y.n += b64Yaz(tam, 44 + veri, y.b + y.n);
  y.ekle("\"}}]}],\"generationConfig\":{");
  if (!basit) y.ekle("\"responseMimeType\":\"application/json\",\"temperature\":0.9,");
  // 23 Kasım: thinkingConfig denendi, bu modeller 400 verdi (her soruda 2 sn kayıp) -> gönderilmiyor. Cevap yeri büyük kalsın.
  y.ekle("\"maxOutputTokens\":1500}}");
  // ilk cevap için bekleme (ses yollandıktan sonra). 24 Kasım: normal cevaplar 1-4 sn'de geliyor; eskiden 8 sn + soru
  // başına 0,8 sn bekleniyordu, Google yavaşken 12-17 sn kayıp. Şimdi 2 sn soru ~5,6 sn, 8 sn soru ~7,4 sn; son model daha uzun.
  uint32_t bekle = 5000 + (uint32_t)(n * 1000ULL / SR) * 300 / 1000;
  size_t cn; int kod = -1;
  for (int deneme = 0; deneme < 4; deneme++) {   // Google yoğunsa (503) ya da geç kalırsa sıradaki modele geç
    if (deneme == 3) {   // üç model de yoğundu: 2 sn bekleyip bir kez daha (23 Kasım: "high demand" 503'leri)
      if (kod != 503) break;
      Serial.println("Uc model de yogun: 2 sn sonra tekrar"); vTaskDelay(pdMS_TO_TICKS(2000));
    }
    const char *model = SOHBET_MODELLERI[sohbetModelNo];
    char yol[128]; snprintf(yol, sizeof(yol), "/v1beta/models/%s:generateContent", model);
    uint32_t t0 = millis();
    kod = httpsPost(yol, y.n, cevapBuf, CEVAP_CAP, cn, deneme < 2 ? bekle : bekle + 10000);
    Serial.printf("Sohbet: %s kod %d, %u ms, istek %u B, cevap %u B\n", model, kod, (unsigned)(millis() - t0), (unsigned)y.n, (unsigned)cn);
    if (kod == 200 || kod == 400) break;
    sohbetModelNo = (sohbetModelNo + 1) % SOHBET_MODEL_SAYISI;   // 429 (kota), 503 (yoğun), zaman aşımı: sıradaki modelin kendi kotası var
  }
  if (kod == 400 && !basit) { Serial.printf("400: %.200s\n", cevapBuf); return sohbet(kayit, n, c, true); }
  if (kod == 429 && anahtarDegis()) { sesModelKaydet(); return sohbet(kayit, n, c, basit); }   // ilk anahtarın kotası doldu: ikinciyle bir kez daha
  if (kod == 429) {   // üç modelin de kotası doldu: kısa bekle (en fazla 90 sn), robot uzun süre sağır kalmasın
    String r = jsonMetin(cevapBuf, "retryDelay"); long sn = r.toInt(); if (sn <= 0) sn = 30; if (sn > 90) sn = 90;
    kotaBitis = millis() + sn * 1000UL; Serial.printf("Sohbet kotasi doldu: %ld sn bekleniyor.\n", sn);
  }
  if (kod != 200) { Serial.printf("Hata cevabi: %.400s\n", cevapBuf); return false; }
  // modelin yazdığı metin: "text" alanlarından "cevap" içereni al
  const char *p = strstr(cevapBuf, "\"candidates\""); if (!p) p = cevapBuf;
  String metin;
  for (int i = 0; i < 4; i++) { const char *son; String t = jsonMetin(cevapBuf, "text", &son, p); if (!t.length()) break; metin = t; if (t.indexOf("cevap") >= 0) break; p = son; }
  String bitis = jsonMetin(cevapBuf, "finishReason");
  if (bitis.length() && bitis != "STOP") Serial.printf("Uyari: cevap yarim kaldi (%s)\n", bitis.c_str());
  if (!metin.length()) { Serial.printf("Metin yok: %.300s\n", cevapBuf); return false; }
  c.ham = metin;
  c.duydugum = jsonMetin(metin.c_str(), "duydugum"); c.cevap = jsonMetin(metin.c_str(), "cevap");
  c.yuz = jsonMetin(metin.c_str(), "yuz"); c.hareket = jsonMetin(metin.c_str(), "hareket"); c.ton = jsonMetin(metin.c_str(), "ton");
  c.adim = jsonMetin(metin.c_str(), "adim").toInt(); c.sarj = jsonMetin(metin.c_str(), "sarj_doldu") == "true";
  c.cagrildi = jsonMetin(metin.c_str(), "cagrildi") == "true";
  c.arastir = jsonMetin(metin.c_str(), "arastir"); c.arastir.trim();
  c.kaynaklar = jsonMetin(metin.c_str(), "kaynaklar"); c.kaynaklar.trim();
  c.cevap.trim();
  Serial.printf("Duydugum: %s\nCevap: %s | yuz %s | hareket %s x%d | ton %s\n", c.duydugum.c_str(), c.cevap.c_str(), c.yuz.c_str(), c.hareket.c_str(), c.adim, c.ton.c_str());
  return true;
}

// ---------------- "araştır": sayfaları okuyup cevap ver
// 24 Kasım: Google arama (google_search) ücretsiz anahtarda kapalı (her denemede 429). Ücretsiz çalışan "url_context" aracıyla
// modelin seçtiği 1-3 sayfa + DuckDuckGo arama sonuç sayfası okunur. Bilgisayarda denendi: 2-4,5 sn, cevap düz yazı.
static String urlKodla(const String &s) {
  String o; char h[4];
  for (size_t i = 0; i < s.length(); i++) {
    uint8_t ch = (uint8_t)s[i];
    if (isalnum(ch) || ch == '-' || ch == '_' || ch == '.') o += (char)ch;
    else if (ch == ' ') o += '+';
    else { snprintf(h, sizeof(h), "%%%02X", ch); o += h; }
  }
  return o;
}
static bool arastirmaYap(Cevap &c) {
  Yazici y{istekBuf, ISTEK_CAP};
  y.ekle("{\"contents\":[{\"role\":\"user\",\"parts\":[{\"text\":\"Şu sayfaları oku: ");
  String k = c.kaynaklar + " "; int say = 0, bas = 0;
  while (say < 3) {   // sadece https:// ile başlayan en fazla 3 adres
    int bos = k.indexOf(' ', bas); if (bos < 0) break;
    String a = k.substring(bas, bos); bas = bos + 1; a.trim();
    if (a.startsWith("https://") && a.length() < 200) { y.kacisli(a.c_str()); y.ekle(" "); say++; }
  }
  String ara = "https://html.duckduckgo.com/html/?q=" + urlKodla(c.arastir);
  y.kacisli(ara.c_str());
  y.ekle("\\nSoru: "); y.kacisli(c.arastir.c_str());
  y.ekle("\\nBu sayfalarda yazan güncel bilgilere dayanarak cevap ver; soruda geçen yama ya da tarih numarasına takılma, "
         "sayfalardaki en güncel bilgiyi söyle. Cevabın Türkçe, sıcak ve esprili olsun, sesli okunacak; en fazla 80 kelime; "
         "liste, emoji, işaret, web adresi kullanma. Sayfalarda cevap yoksa bulamadığını kısaca söyle.\"}]}],"
         "\"tools\":[{\"url_context\":{}}],\"generationConfig\":{\"maxOutputTokens\":1500}}");
  size_t cn; int kod = -1;
  for (int deneme = 0; deneme < SOHBET_MODEL_SAYISI; deneme++) {   // yoğun (503) / kota / hata: sıradaki model
    const char *model = SOHBET_MODELLERI[sohbetModelNo];
    char yol[128]; snprintf(yol, sizeof(yol), "/v1beta/models/%s:generateContent", model);
    uint32_t t0 = millis();
    kod = httpsPost(yol, y.n, cevapBuf, CEVAP_CAP, cn, 15000);
    Serial.printf("Arastirma: %s kod %d, %u ms, %d kaynak + arama\n", model, kod, (unsigned)(millis() - t0), say);
    if (kod == 200) break;
    if (kod > 0) Serial.printf("Hata cevabi: %.300s\n", cevapBuf);
    sohbetModelNo = (sohbetModelNo + 1) % SOHBET_MODEL_SAYISI;
  }
  if (kod != 200) return false;
  const char *p = strstr(cevapBuf, "\"candidates\""); if (!p) p = cevapBuf;
  String metin;
  for (int i = 0; i < 4; i++) { const char *son; String t = jsonMetin(cevapBuf, "text", &son, p); if (!t.length()) break; metin += t; p = son; }
  metin.replace("\n", " "); metin.replace("*", ""); metin.trim();
  if (!metin.length()) { Serial.printf("Arastirma: metin yok: %.300s\n", cevapBuf); return false; }
  c.cevap = metin;
  String h = metin; h.replace("\"", "'");
  c.ham = "{\"cevap\": \"" + h + "\"}";   // geçmişe "Bakıyorum" değil asıl cevap girsin
  Serial.printf("Arastirma cevabi: %s\n", metin.c_str());
  return true;
}

// yazı -> Gemini ses -> hoparlör. AKIŞ: ses parçaları geldikçe çalar (ilk ses ~1 sn).
// Ücretsiz katmanda her ses modeli günde 10 istek veriyor (21 Kasım ölçüm): kota biterse sıradaki modele geçer.
static const char *SES_MODELLERI[] = {SES_MODELI, "gemini-3.8-flash-tts", "gemini-2.5-flash-preview-tts", "gemini-3.1-flash-tts-preview"};
static const int SES_MODEL_SAYISI = sizeof(SES_MODELLERI) / sizeof(SES_MODELLERI[0]);
static int sesModelNo = 0;
static Preferences *beyinAyar = nullptr;
static uint8_t sesBitenler = 0;   // bit k = SES_MODELLERI[k]'in bugünkü kotası bitti (aynı gün içinde tekrar denenmez)
static bool sesHepsiBitti() { return sesBitenler == (1 << SES_MODEL_SAYISI) - 1; }
static void sesModelKaydet() { if (beyinAyar) { beyinAyar->putInt("sesm", sesModelNo); beyinAyar->putUChar("sesb", sesBitenler); beyinAyar->putString("sesg", sunucuGun); beyinAyar->putInt("ank", anahtarNo); } }
static void sesModelYukle(Preferences &p) {   // aynı gün içindeysek kotası biten modelleri atla
  beyinAyar = &p; sesModelNo = p.getInt("sesm", 0) % SES_MODEL_SAYISI; sesBitenler = p.getUChar("sesb", 0); anahtarNo = (p.getInt("ank", 0) == 1 && anahtar2Var()) ? 1 : 0;
}
static void sesGunKontrol() {   // sunucu günü değiştiyse (kota yenilendi) en ucuz modelden yeniden başla
  if (!beyinAyar || !sunucuGun[0]) return;
  String g = beyinAyar->getString("sesg", "");
  if (g == sunucuGun) return;
  if (g.length() && (sesModelNo != 0 || sesBitenler || anahtarNo)) { sesModelNo = 0; sesBitenler = 0; anahtarNo = 0; Serial.println("Yeni gun: ses kotalari yenilendi"); }
  sesModelKaydet();
}

static const size_t SES_ORNEK_CAP = SES_CAP / 2;
static size_t akisYaz = 0, akisOku = 0;
static int akisHiz = 24000;
static bool akisBasladi = false;
static size_t satirN = 0;   // satır tamponu = istekBuf (istek gittikten sonra boş)

static void akisSatir(char *s, size_t n) {   // "data: {...inlineData...}" satırından sesi çöz
  if (n < 6 || strncmp(s, "data:", 5) != 0) return;
  s[n] = 0;
  const char *p = strstr(s, "\"inlineData\""); if (!p) p = strstr(s, "\"inline_data\""); if (!p) return;
  if (!akisBasladi) { const char *r = strstr(p, "rate="); if (r) { int h = atoi(r + 5); if (h >= 8000 && h <= 48000) akisHiz = h; } }
  const char *d = strstr(p, "\"data\""); if (!d) return;
  d = strchr(d + 6, '"'); if (!d) return; d++;
  const char *e = strchr(d, '"'); if (!e) return;
  size_t bayt = b64Coz(d, e, (uint8_t *)(sesBuf + akisYaz), (SES_ORNEK_CAP - akisYaz) * 2);
  akisYaz += bayt / 2;
}
static void satirBesle(const uint8_t *p, size_t n) {
  for (size_t i = 0; i < n; i++) {
    char c = p[i];
    if (c == '\n') { if (satirN && istekBuf[satirN - 1] == '\r') satirN--; akisSatir(istekBuf, satirN); satirN = 0; }
    else if (satirN < ISTEK_CAP - 2) istekBuf[satirN++] = c;
  }
}
struct ParcaCoz { bool parcali; int durum = 0; long kalan = 0; char boy[16]; int boyN = 0; bool bitti = false; };   // HTTP "chunked" çözücü
static void govdeBesle(ParcaCoz &g, const uint8_t *p, size_t n) {
  if (!g.parcali) { satirBesle(p, n); return; }
  for (size_t i = 0; i < n && !g.bitti; i++) {
    char c = p[i];
    if (g.durum == 0) {
      if (c == '\n') { g.boy[g.boyN] = 0; g.kalan = strtol(g.boy, nullptr, 16); g.boyN = 0; if (g.kalan <= 0) g.bitti = true; else g.durum = 1; }
      else if (c != '\r' && g.boyN < 15) g.boy[g.boyN++] = c;
    } else if (g.durum == 1) {
      size_t m = min((size_t)g.kalan, n - i);
      satirBesle(p + i, m); i += m - 1; g.kalan -= m;
      if (g.kalan == 0) g.durum = 2;
    } else if (c == '\n') g.durum = 0;
  }
}
static bool akisCalAdim() {
  if (!akisBasladi || akisOku >= akisYaz) return false;
  static int16_t st[512];
  int m = min((size_t)256, akisYaz - akisOku);
  float kat = sesSeviye / 100.0f; double t = 0;
  for (int j = 0; j < m; j++) { int16_t v0 = sesBuf[akisOku + j]; int v = constrain((int)(v0 * kat), -32767, 32767); st[2 * j] = v; st[2 * j + 1] = v; t += (double)v0 * v0; }
  size_t w = 0; i2s_write(I2S_NUM_1, st, m * 4, &w, 0);
  if (!w) return false;
  akisOku += w / 4;
  yuz.agiz = min(1.0f, (float)sqrt(t / m) / 5000.0f);
  return true;
}
static int httpsAkis(const char *yol, size_t uzunluk) {
  bool parcali; long boy;
  int kod = istekGonder(yol, uzunluk, 15000, parcali, boy);
  if (kod < 0) return kod;
  WiFiClientSecure &c = baglanti;
  if (kod != 200) {   // hata: gövdeyi yazdırmak için topla
    size_t n = govdeOku(c, cevapBuf, 0, 4096, parcali ? -1 : boy, 3000); cevapBuf[n] = 0;
    baglantiKapat(); return kod;
  }
  akisYaz = akisOku = 0; akisBasladi = false; akisHiz = 24000; satirN = 0;
  ParcaCoz pc; pc.parcali = parcali;
  konusuyor = true; sesKes = false;
  static uint8_t tmp[2048];
  uint32_t sonVeri = millis(), ilk = 0, bas0 = millis();
  bool bitti = false;
  while (!sesKes) {
    bool is = false;
    if (!bitti) {
      int a = c.available();
      if (a > 0) { int r = c.read(tmp, min(a, (int)sizeof(tmp))); if (r > 0) { govdeBesle(pc, tmp, r); sonVeri = millis(); is = true; } }
      else if (!c.connected()) bitti = true;
      if (pc.bitti || millis() - sonVeri > 15000) bitti = true;
    }
    if (!akisBasladi && akisYaz > 0 && (akisYaz >= (size_t)akisHiz * 3 / 10 || bitti)) {   // 0,3 sn birikince başla
      akisBasladi = true; ilk = millis() - bas0;
      i2s_set_sample_rates(I2S_NUM_1, (int)(akisHiz * SES_INCELT));
    }
    if (akisCalAdim()) is = true;
    if (bitti && akisOku >= akisYaz) break;
    if (!is) delay(1);
  }
  if (!pc.bitti || sesKes || !baglantiKuruldu) baglantiKapat();   // yarım kaldıysa bağlantıyı temizle
  static int16_t sifir[512] = {0};
  for (int k = 0; k < 4; k++) { size_t w; i2s_write(I2S_NUM_1, sifir, sizeof(sifir), &w, portMAX_DELAY); }
  if (akisBasladi) i2s_set_sample_rates(I2S_NUM_1, SR);
  yuz.agiz = 0; konusuyor = false;
  Serial.printf("Ses akisi: ilk ses %u ms, %.1f sn ses, %d Hz\n", (unsigned)ilk, akisYaz / (float)akisHiz, akisHiz);
  return akisYaz > 0 ? 200 : -5;
}
// ---- Bilgisayardaki ücretsiz ses sunucusu (26 Kasım 2026): masaüstündeki "Robot Ses Sunucusu" açıksa ses oradan gelir.
// Bulunamazsa / bağlanamazsa / ses gelmezse hiçbir şey bozulmaz: seslendir() eskisi gibi Gemini sesine geçer.
static volatile bool pcVar = false;
static IPAddress pcIp;
static uint16_t pcPort = 8765;
static volatile uint32_t pcSonArama = 0;
static uint32_t pcSusKadar = 0;   // sunucu var ama ses üretemiyorsa 60 sn Gemini kullan
static void pcBul() {   // wifi görevinden çağrılır: yerel ağa "ROBOT-SES?" yayını, sunucu "ROBOT-SES <port>" der
  pcSonArama = millis();
  if (WiFi.status() != WL_CONNECTED) { pcVar = false; return; }
  WiFiUDP u;
  if (!u.begin(0)) return;
  u.beginPacket(WiFi.broadcastIP(), 8766); u.print("ROBOT-SES?"); u.endPacket();
  uint32_t t0 = millis();
  while (millis() - t0 < 500) {
    if (u.parsePacket() > 0) {
      char b[32]; int r = u.read(b, sizeof(b) - 1); if (r < 0) r = 0; b[r] = 0;
      int p = (strncmp(b, "ROBOT-SES ", 10) == 0) ? atoi(b + 10) : 0;
      if (p > 0 && p < 65536) { IPAddress ip = u.remoteIP(); if (!pcVar || ip != pcIp) Serial.printf("PC ses sunucusu bulundu: %s:%d\n", ip.toString().c_str(), p); pcIp = ip; pcPort = p; pcVar = true; break; }
    }
    delay(10);
  }
  u.stop();
}
static bool pcSesCal(const String &metin) {   // true = ses çalındı (Gemini'ye gerek yok)
  if (!pcVar || !sesBuf) return false;
  WiFiClient c;
  if (!c.connect(pcIp, pcPort, 1500)) { Serial.println("PC ses: sunucu yok, Gemini sesine donuluyor"); pcVar = false; pcSonArama = 0; return false; }
  c.setNoDelay(true);
  c.print("GET /ses?t="); c.print(urlKodla(metin)); c.print(" HTTP/1.0\r\nHost: robot\r\nConnection: close\r\n\r\n");
  // durum satırı + başlıklar
  uint32_t t0 = millis(); int kod = 0; bool ilkSatir = true, basBitti = false; String s;
  while (!basBitti && millis() - t0 < 7000) {
    if (c.available()) {
      char ch = c.read();
      if (ch == '\n') { s.trim(); if (ilkSatir) { int sp = s.indexOf(' '); kod = sp > 0 ? s.substring(sp + 1).toInt() : 0; ilkSatir = false; } else if (s.length() == 0) basBitti = true; s = ""; }
      else if (s.length() < 120) s += ch;
    } else if (!c.connected()) break;
    else delay(2);
  }
  if (!basBitti || kod != 200) { Serial.printf("PC ses: cevap yok/hata (kod %d), Gemini sesine donuluyor\n", kod); c.stop(); pcSusKadar = millis() + 60000UL; return false; }
  akisYaz = akisOku = 0; akisBasladi = false; akisHiz = 24000;
  konusuyor = true; sesKes = false;
  static uint8_t tmp[2048];
  size_t bayt = 0; uint32_t sonVeri = millis(), ilk = 0, bas0 = millis();
  bool bitti = false;
  while (!sesKes) {
    bool is = false;
    if (!bitti) {
      int a = c.available();
      if (a > 0) {
        int r = c.read(tmp, min(a, (int)sizeof(tmp)));
        if (r > 0) { size_t yer = min((size_t)r, SES_CAP - bayt); memcpy((uint8_t *)sesBuf + bayt, tmp, yer); bayt += yer; akisYaz = bayt / 2; sonVeri = millis(); is = true; if (yer < (size_t)r) bitti = true; }
      } else if (!c.connected()) bitti = true;
      if (millis() - sonVeri > 8000) bitti = true;
    }
    if (!akisBasladi && akisYaz > 0 && (akisYaz >= (size_t)akisHiz * 3 / 10 || bitti)) {
      akisBasladi = true; ilk = millis() - bas0;
      i2s_set_sample_rates(I2S_NUM_1, (int)(akisHiz * SES_INCELT));
    }
    if (akisCalAdim()) is = true;
    if (bitti && akisOku >= akisYaz) break;
    if (!is) delay(1);
  }
  c.stop();
  static int16_t sifir[512] = {0};
  for (int k = 0; k < 4; k++) { size_t w; i2s_write(I2S_NUM_1, sifir, sizeof(sifir), &w, portMAX_DELAY); }
  if (akisBasladi) i2s_set_sample_rates(I2S_NUM_1, SR);
  yuz.agiz = 0; konusuyor = false;
  Serial.printf("PC ses: ilk ses %u ms, %.1f sn ses\n", (unsigned)ilk, akisYaz / (float)akisHiz);
  return akisYaz > 0 || sesKes;   // kullanıcı kestiyse Gemini baştan okumasın
}
static bool tarzKabul = true;   // speech_metadata reddedilirse kapanır
static bool seslendir(const String &metin, const String &ton) {
  if (pcVar && (int32_t)(millis() - pcSusKadar) >= 0 && pcSesCal(metin)) return true;   // bilgisayar sunucusu açıksa oradan; olmazsa aşağıda Gemini
  sesGunKontrol();
  for (int deneme = 0; deneme < 2 * SES_MODEL_SAYISI + 1; deneme++) {
    if (sesHepsiBitti() && anahtarDegis()) { sesBitenler = 0; sesModelNo = 0; sesModelKaydet(); }
    if (sesHepsiBitti()) { Serial.println("Ses: bugunku ucretsiz ses kotasi bitti, cevap ekrana yaziliyor"); return false; }
    for (int k = 0; k < SES_MODEL_SAYISI && (sesBitenler & (1 << sesModelNo)); k++) sesModelNo = (sesModelNo + 1) % SES_MODEL_SAYISI;
    const char *model = SES_MODELLERI[sesModelNo];
    Yazici y{istekBuf, ISTEK_CAP};
    y.ekle("{\"contents\":[{\"role\":\"user\",\"parts\":[{\"text\":\""); y.kacisli(metin.c_str()); y.ekle("\"");
    if (tarzKabul && strstr(model, "3.8")) { y.ekle(",\"speech_metadata\":{\"style\":\"" SES_TARZI); if (ton.length()) { y.ekle(", "); y.kacisli(ton.c_str()); } y.ekle("\"}"); }
    y.ekle("}]}],\"generationConfig\":{\"responseModalities\":[\"AUDIO\"],\"speechConfig\":{\"voiceConfig\":{\"voice\":\"" SES_KARAKTERI "\"}}}}");
    char yol[160]; snprintf(yol, sizeof(yol), "/v1beta/models/%s:streamGenerateContent?alt=sse", model);
    uint32_t t0 = millis();
    int kod = httpsAkis(yol, y.n);
    Serial.printf("Ses: %s kod %d, %u ms\n", model, kod, (unsigned)(millis() - t0));
    if (kod == 200) { sesGunKontrol(); return true; }
    if (kod > 0) Serial.printf("Hata cevabi: %.200s\n", cevapBuf);
    if (kod == 400 && tarzKabul && strstr(model, "3.8")) { tarzKabul = false; continue; }   // 3.8'de bile reddedilirse tarzsız dene
    if (kod == 429 && strstr(cevapBuf, "PerDay")) sesBitenler |= 1 << sesModelNo;   // günlük kota: bugün bir daha deneme
    if (kod == 429 || kod == 404 || kod == 400 || kod == 403) { sesModelNo = (sesModelNo + 1) % SES_MODEL_SAYISI; sesModelKaydet(); continue; }
    return false;
  }
  return false;
}

static void agEkle(const char *ad, const char *sifre) {
  if (!strlen(ad)) return;
  wifiCoklu.addAP(ad, sifre);
  // iPhone hotspot adlarında kesme işareti çoğu zaman ’ (eğik) olur, klavyeden ' yazılır: ikisini de dene
  String s = ad;
  if (s.indexOf('\'') >= 0) { s.replace("'", "\xE2\x80\x99"); wifiCoklu.addAP(s.c_str(), sifre); }
  else if (s.indexOf("\xE2\x80\x99") >= 0) { s.replace("\xE2\x80\x99", "'"); wifiCoklu.addAP(s.c_str(), sifre); }
}
static void wifiBaslat() {
  WiFi.mode(WIFI_STA);
  agEkle(WIFI_AD_1, WIFI_SIFRE_1);
  agEkle(WIFI_AD_2, WIFI_SIFRE_2);
}
static bool wifiBagli() { return WiFi.status() == WL_CONNECTED; }
static String agNormal(String s) { s.replace("\xE2\x80\x99", "'"); s.replace("\xE2\x80\x98", "'"); s.trim(); s.toLowerCase(); return s; }
static bool agUyar(const String &gorulen, const char *ad) {   // aynı ad ya da "_2.4GHz" gibi ekli hali
  if (!strlen(ad)) return false;
  String a = agNormal(gorulen), b = agNormal(ad);
  return a == b || a.startsWith(b);
}
// Ağları tarar, kayıtlı ağlardan en güçlü görüneni seçip bağlanır. Bulamazsa benzer adlı ağları yazar (başkalarını yazmaz).
static bool agaBaglan(const String &ssid, int rssi, const char *sifre) {
  Serial.printf("Wi-Fi: %s (%d dBm) baglaniliyor...\n", ssid.c_str(), rssi);
  WiFi.begin(ssid.c_str(), sifre);
  for (int i = 0; i < 60 && WiFi.status() != WL_CONNECTED; i++) delay(250);
  if (WiFi.status() == WL_CONNECTED) { Serial.printf("Wi-Fi: baglandi (%s)\n", ssid.c_str()); return true; }
  Serial.printf("Wi-Fi: baglanamadi (durum %d). Sifre yanlis olabilir.\n", (int)WiFi.status());
  WiFi.disconnect();
  return false;
}
// 24 Kasım: sıra kullanıcının isteğiyle sabit: önce 1. ağ (telefon hotspot'u), görünmüyorsa ya da bağlanamazsa 2. ağ (ev Wi-Fi'si).
// (Eskiden ikisinden sinyali güçlü olan seçiliyordu.)
static bool wifiBaglan() {
  int n = WiFi.scanNetworks();
  const char *adlar[2] = {WIFI_AD_1, WIFI_AD_2}, *sifreler[2] = {WIFI_SIFRE_1, WIFI_SIFRE_2};
  int enI[2] = {-1, -1}, enR[2] = {-1000, -1000};
  for (int i = 0; i < n; i++)
    for (int k = 0; k < 2; k++)
      if (agUyar(WiFi.SSID(i), adlar[k]) && WiFi.RSSI(i) > enR[k]) { enI[k] = i; enR[k] = WiFi.RSSI(i); }
  if (enI[0] < 0 && enI[1] < 0) {
    Serial.printf("Wi-Fi: kayitli aglar gorunmuyor (%d ag var). Benzer adlar:", n);
    for (int i = 0; i < n; i++) {
      String a = agNormal(WiFi.SSID(i));
      for (const char *ad : {WIFI_AD_1, WIFI_AD_2}) {
        String b = agNormal(ad); if (b.length() < 5) continue;
        if (a.indexOf(b.substring(0, 5)) >= 0 || a.indexOf(b.substring(b.length() - 5)) >= 0) { Serial.printf(" [%s %d dBm]", WiFi.SSID(i).c_str(), WiFi.RSSI(i)); break; }
      }
    }
    Serial.println();
    WiFi.scanDelete();
    return false;
  }
  String ssid[2];
  for (int k = 0; k < 2; k++) if (enI[k] >= 0) ssid[k] = WiFi.SSID(enI[k]);
  WiFi.scanDelete();
  for (int k = 0; k < 2; k++) if (enI[k] >= 0 && agaBaglan(ssid[k], enR[k], sifreler[k])) return true;
  return false;
}
