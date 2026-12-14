// Ses: mikrofon (I2S0), konuşma algılama + kayıt, hoparlör (I2S1), bip.
#pragma once
#include <driver/i2s.h>
#include <algorithm>
#include "ayarlar.h"
#include "ekran.h"
#include "uyanma.h"

static volatile int sesSeviye = SES_SEVIYE_VARSAYILAN;   // %
static volatile bool sesKes = false;                      // dokununca konuşmayı kes
static volatile bool konusuyor = false;
static int mikKanal = -1;                                 // hangi I2S kanalında ses var (açılışta bulunur)
static float gurultu = 300;                               // ortam gürültüsü (rms)
static volatile float mikRms = 0;

static void sesBaslat() {
  i2s_config_t m = {};
  m.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX);
  m.sample_rate = SR; m.bits_per_sample = I2S_BITS_PER_SAMPLE_32BIT;
  m.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT; m.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  m.dma_buf_count = 8; m.dma_buf_len = 320;
  i2s_driver_install(I2S_NUM_0, &m, 0, NULL);
  i2s_pin_config_t mp = {};
  mp.mck_io_num = I2S_PIN_NO_CHANGE; mp.bck_io_num = MIC_SCK; mp.ws_io_num = MIC_WS; mp.data_out_num = I2S_PIN_NO_CHANGE; mp.data_in_num = MIC_SD;
  i2s_set_pin(I2S_NUM_0, &mp);

  i2s_config_t a = {};
  a.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_TX);
  a.sample_rate = SR; a.bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT;
  a.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT; a.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  a.dma_buf_count = 8; a.dma_buf_len = 256; a.tx_desc_auto_clear = true;
  i2s_driver_install(I2S_NUM_1, &a, 0, NULL);
  i2s_pin_config_t ap = {};
  ap.mck_io_num = I2S_PIN_NO_CHANGE; ap.bck_io_num = AMP_BCLK; ap.ws_io_num = AMP_LRC; ap.data_out_num = AMP_DIN; ap.data_in_num = I2S_PIN_NO_CHANGE;
  i2s_set_pin(I2S_NUM_1, &ap);
}

// ---------------- hoparlör
static void sesCal(const int16_t *s, size_t n, int sr) {
  static int16_t b[512];
  konusuyor = true; sesKes = false;
  if (sr != SR) i2s_set_sample_rates(I2S_NUM_1, sr);
  float kat = sesSeviye / 100.0f;
  for (size_t i = 0; i < n && !sesKes; i += 256) {
    int m = min((size_t)256, n - i);
    double t = 0;
    for (int j = 0; j < m; j++) { int v = (int)(s[i + j] * kat); v = constrain(v, -32767, 32767); b[2 * j] = v; b[2 * j + 1] = v; t += (double)s[i + j] * s[i + j]; }
    yuz.agiz = min(1.0f, (float)sqrt(t / m) / 5000.0f);
    size_t w; i2s_write(I2S_NUM_1, b, m * 4, &w, portMAX_DELAY);
  }
  memset(b, 0, sizeof(b));
  for (int k = 0; k < 4; k++) { size_t w; i2s_write(I2S_NUM_1, b, sizeof(b), &w, portMAX_DELAY); }
  if (sr != SR) i2s_set_sample_rates(I2S_NUM_1, SR);
  yuz.agiz = 0; konusuyor = false;
}
static void bip(int hz, int ms, int guc = 3000) {
  static int16_t b[512];
  int n = SR * ms / 1000; float f = 0, kat = sesSeviye / 100.0f;
  for (int i = 0; i < n; i += 256) {
    int m = min(256, n - i);
    for (int j = 0; j < m; j++) { int16_t v = (int16_t)(guc * kat * sinf(f)); f += 6.2831853f * hz / SR; b[2 * j] = v; b[2 * j + 1] = v; }
    size_t w; i2s_write(I2S_NUM_1, b, m * 4, &w, portMAX_DELAY);
  }
}
static void bipMutlu() { bip(880, 90); bip(1320, 120); }
static void bipUzgun() { bip(660, 150); bip(440, 220); }

// ---------------- mikrofon
static int32_t mikHam[640];
static int mikCerceve(int16_t *out) {   // 20 ms = 320 örnek okur, 16 bit tek kanal yazar, rms döner
  size_t r = 0;
  i2s_read(I2S_NUM_0, mikHam, sizeof(mikHam), &r, 100);
  int n = r / 8;
  if (n <= 0) return -1;
  if (mikKanal < 0) {   // ilk okumalarda hangi kanalda veri var bul
    static double e[2] = {0, 0}; static int say = 0;
    for (int i = 0; i < n; i++) for (int c = 0; c < 2; c++) { double v = mikHam[2 * i + c] >> MIK_KAYDIR; e[c] += v * v; }
    if (++say >= 25) { mikKanal = e[1] > e[0] ? 1 : 0; Serial.printf("Mikrofon kanali: %d\n", mikKanal); }
  }
  int c = mikKanal < 0 ? 0 : mikKanal;
  static float dc = 0;
  double t = 0;
  for (int i = 0; i < n; i++) {
    float v = (float)(mikHam[2 * i + c] >> MIK_KAYDIR);
    dc += (v - dc) * 0.002f;
    int s = constrain((int)(v - dc), -32767, 32767);
    out[i] = s; t += (double)s * s;
  }
  for (int i = n; i < 320; i++) out[i] = 0;
  mikRms = sqrt(t / n);
  return (int)mikRms;
}
static void mikBosalt(int ms) { int16_t tmp[320]; for (int i = 0; i < ms / 20; i++) mikCerceve(tmp); }

// Konuşma gelene kadar bekler, cümle bitince kaydı bitirir. Dönen: örnek sayısı (0 = iptal / kısa).
// "En yüksek sesi dinle": kayıt, en yakındaki (en güçlü) konuşmacının seviyesini izler. O kişi susunca biter
// (arkadaki kısık konuşmalar kaydı uzatmaz). Gönderilmeden önce ana konuşmacının %30'undan kısık kısımlar kısılır.
static float esikCarpan = 1.0f;   // "bana söylenmedi" olunca bir süre yükselir, ~20 sn'de 1'e iner
static void (*uyandiCagri)() = nullptr;   // "Hey Buddy" duyulunca çağrılır (tık sesi için)
static void (*konusmaCagri)() = nullptr;  // "Hey Buddy" duyulunca ve kayıt başlayınca: internet bağlantısını önceden aç
static volatile uint32_t elleUyanZaman = 0;   // 26 Kasım: telefon sayfasındaki "Beni dinle" tuşu = "Hey Buddy" demiş gibi (3 sn geçerli)
// uyanmaGerek: true ise önce "Hey Buddy" beklenir, sonra 5 sn içinde başlayan konuşma kaydedilir.
static size_t sesKaydet(int16_t *kayit, size_t kapasite, volatile bool *izin, bool uyanmaGerek = false) {
  const int ON = ON_KAYIT_MS / 20;
  static int16_t onTampon[ON_KAYIT_MS / 20][320];
  int onYaz = 0, onSay = 0, ustuste = 0, atla = 0;
  float kat = KONUSMA_ESIK_KAT;
  int16_t cer[320];
  bool uyandi = !uyanmaGerek;
  uint32_t uyanmaZaman = 0;
  const uint32_t UYANIK_MS = 8000;   // "Hey Buddy"den sonra soruya başlamak için süre
  if (uyanmaGerek) uyanmaSifirla();
  // "Hey Buddy"den sonraki 8 sn içinde kayıt konuşma çıkmazsa tekrar dinle (kelime gerekmeden), yüz "dinliyor"da kalsın
  #define KAYIT_RED(msg) { const char *m_ = (msg); if (m_) Serial.println(m_); if (uyanmaGerek && uyandi && millis() - uyanmaZaman < UYANIK_MS) { onSay = 0; ustuste = 0; ifadeKoy(Y_DINLIYOR); continue; } return 0; }
  for (;;) {
  // 1) bekle
  while (*izin) {
    int rms = mikCerceve(cer);
    if (rms < 0) continue;
    esikCarpan = 1.0f + (esikCarpan - 1.0f) * 0.999f;
    memcpy(onTampon[onYaz], cer, sizeof(cer)); onYaz = (onYaz + 1) % ON; if (onSay < ON) onSay++;
    if (!uyandi) {   // "Hey Buddy" bekleniyor: sadece kelime algılayıcıyı besle
      if (rms < max(gurultu * KONUSMA_ESIK_KAT, KONUSMA_ESIK_EN_AZ)) gurultu += ((float)rms - gurultu) * 0.02f;
      bool duydu = uyanmaBesle(cer, 320);
      bool elle = elleUyanZaman && millis() - elleUyanZaman < 3000;
      if (duydu || elle) {   // duyuldu: tık sesi çal, sonra sorunun başlamasını bekle
        elleUyanZaman = 0;
        uyandi = true; uyanmaZaman = millis(); ustuste = 0;
        Serial.println(duydu ? "Uyanma: HEY BUDDY duyuldu" : "Uyanma: telefondan (Beni dinle)");
        ifadeKoy(Y_DINLIYOR);
        if (uyandiCagri) uyandiCagri();
        if (konusmaCagri) konusmaCagri();
        // 23 Kasım: eskiden hemen kayda geçiyordu; hoparlörün tık sesi kayıttaki en yüksek ses olunca asıl soru
        // "uzak/kısık" sayılıp 1 sn'de kesiliyordu. Şimdi 300 ms (tık + "Buddy"nin sonu) atlanır, konuşma başlayınca kayıt.
        atla = 15; onSay = 0;
        continue;
      }
      continue;
    }
    if (atla > 0) { atla--; onSay = 0; continue; }   // kendi tık sesini kayda alma
    // "Hey Buddy" dendiyse söz robota: gürültünün 2 katı konuşma sayılır (23 Kasım: oda gürültüsü ~2000 iken
    // konuşma ~6400 çıkıyordu, 3,5x eşiği hiç geçmiyordu). Kelime gerekmeyen sohbette eski seçici eşik kalır.
    kat = (uyanmaGerek && uyandi) ? 2.0f : KONUSMA_ESIK_KAT * esikCarpan;
    if (uyanmaGerek && millis() - uyanmaZaman > UYANIK_MS) {   // seslendi ama 8 sn konuşmadı: tekrar kelime bekle
      uyandi = false; uyanmaSifirla(); if (yuz.ifade == Y_DINLIYOR) ifadeKoy(Y_NORMAL); continue;
    }
    float esik = max(gurultu * kat, KONUSMA_ESIK_EN_AZ);
    if (rms > esik) { if (++ustuste >= 3) break; }
    else { ustuste = 0; gurultu += ((float)rms - gurultu) * 0.02f; }
  }
  if (!*izin) return 0;
  // 2) kaydet
  ifadeKoy(Y_DINLIYOR);
  if (konusmaCagri) konusmaCagri();
  size_t n = 0;
  for (int k = 0; k < onSay; k++) { int idx = (onYaz - onSay + k + ON) % ON; memcpy(kayit + n, onTampon[idx], sizeof(cer)); n += 320; }
  int sessiz = 0, sinir = min(kapasite, (size_t)SR * KAYIT_EN_UZUN_MS / 1000);
  float baslaEsik = max(gurultu * kat, KONUSMA_ESIK_EN_AZ);
  float e1 = 0, e2 = 0, tepe = 0, ana = baslaEsik * 1.5f;   // e: 3 çerçeveli düzgün güç, ana: yakındaki konuşmacının seviyesi
  uint32_t sonGuclu = millis();                             // ana konuşmacının en son duyulduğu an
  int konusulan = 0;                                        // şimdiye kadar konuşulan süre (ms)
  const char *neden = "en uzun sure";                       // kaydın neden bittiği (seri ekrana yazılır)
  while (*izin && n + 320 <= (size_t)sinir) {
    int rms = mikCerceve(cer);
    if (rms < 0) continue;
    memcpy(kayit + n, cer, sizeof(cer)); n += 320;
    float e = (e1 + e2 + rms) / 3.0f; e2 = e1; e1 = rms;
    tepe *= 0.995f;                                         // tepe yavaşça iner: yüksek "Hey Buddy"den sonra kısık konuşma da sayılsın
    if (e > tepe) tepe = e;
    if (e > tepe * 0.5f) ana += (e - ana) * 0.15f;
    if (e > baslaEsik) konusulan += 20;
    // Uzun soruda insan düşünürken duraklar: 1,5 sn'den fazla konuştuysa daha uzun sessizlik beklenir
    bool uzun = konusulan > 1500;
    if (e > max(baslaEsik, ana * 0.45f)) sonGuclu = millis();
    if (millis() - sonGuclu > (uzun ? 1500u : 1000u)) { neden = "konusan sustu"; break; }   // arkadaki gürültü kaydı uzatmasın
    float bitis = max(max(gurultu * 2.0f, KONUSMA_ESIK_EN_AZ * 0.7f), ana * 0.3f);   // ana konuşmacı susunca bitir
    // 23 Kasım: eskiden tek gürültülü çerçeve 3 sessiz çerçeveyi siliyordu (-60), oda gürültüsü kaydı 15 sn'ye uzatıyordu.
    // Şimdi düzgün güç (e) bakılır; sadece belirgin ses sayacı geri alır, arada kalan gürültü yarım sessizlik sayılır.
    if (e < bitis) sessiz += 20; else if (e > bitis * 1.5f) sessiz = max(0, sessiz - 40); else sessiz += 10;
    if (sessiz >= (uzun ? SESSIZLIK_UZUN_MS : SESSIZLIK_BITIS_MS)) { neden = "sessizlik"; break; }
  }
  Serial.printf("Kayit bitti (%s): %.1f sn, gurultu %.0f, konusan %.0f\n", neden, n / (float)SR, gurultu, ana);
  if (yuz.ifade == Y_DINLIYOR) ifadeKoy(Y_NORMAL);
  if (!*izin) return 0;
  size_t bos = (size_t)SR * max(0, sessiz - 200) / 1000;   // sondaki sessizliğin çoğunu at
  n = (n > bos) ? n - bos : n;
  if (n < (size_t)SR * (KAYIT_EN_KISA_MS + ON_KAYIT_MS) / 1000) KAYIT_RED(nullptr);
  // 3) çerçeve güçleri (tüm kayıt), ana seviye = en güçlü %30'luk kısmın ortalaması
  static float zarf[KAYIT_EN_UZUN_MS / 20 + 32];
  int zn = min((int)(n / 320), (int)(sizeof(zarf) / sizeof(zarf[0])));
  static float sirali[KAYIT_EN_UZUN_MS / 20 + 32];
  for (int i = 0; i < zn; i++) {
    double t = 0; const int16_t *p = kayit + i * 320;
    for (int j = 0; j < 320; j++) t += (double)p[j] * p[j];
    zarf[i] = sqrt(t / 320); sirali[i] = zarf[i];
  }
  std::sort(sirali, sirali + zn);
  float anaSeviye = 0; int k0 = zn * 7 / 10; for (int i = k0; i < zn; i++) anaSeviye += sirali[i]; anaSeviye /= max(1, zn - k0);
  int sesli = 0; for (int i = 0; i < zn; i++) if (zarf[i] > max(baslaEsik, anaSeviye * 0.3f)) sesli++;
  if (sesli < 12) KAYIT_RED("Ses: cok kisa (tikirti), gonderilmedi");   // 240 ms'den az gerçek ses
  float uzakKat = (uyanmaGerek && uyandi) ? 2.2f : 4.0f;   // seslenildiyse kısık konuşma da kabul
  if (anaSeviye < gurultu * uzakKat || anaSeviye < KONUSMA_ESIK_EN_AZ * 3.0f) {   // yakında konuşan yok: uzak/kısık ses ya da makine gürültüsü
    Serial.printf("Ses: kisik/uzak (ana %.0f, gurultu %.0f), gonderilmedi\n", anaSeviye, gurultu); KAYIT_RED(nullptr);
  }
  // 4) hece sayımı (konuşma mı, düz gürültü mü)
  int hece = 0; bool ustte = false; float vadi = gurultu, tp = 0;
  for (int i = 1; i + 1 < zn; i++) {
    float e = (zarf[i - 1] + zarf[i] + zarf[i + 1]) / 3.0f;
    if (!ustte) { if (e < vadi) vadi = e; if (e > baslaEsik && e > vadi * 2.0f) { ustte = true; tp = e; hece++; } }
    else { if (e > tp) tp = e; if (e < tp * 0.5f) { ustte = false; vadi = e; } }
  }
  float sesliSn = sesli * 0.02f;
  bool konusma = hece >= 2 || (hece == 1 && sesliSn < 0.9f);
  if (hece > 0 && sesliSn / hece > 1.2f) konusma = false;
  // 5) arkadaki kısık sesleri kıs: ana konuşmacının %30'undan zayıf çerçeveler 1/6'ya iner (yumuşak geçişle)
  int kisilan = 0; float kat = 1.0f;
  for (int i = 0; i < zn; i++) {
    float hedef = (zarf[i] < anaSeviye * 0.3f) ? 0.16f : 1.0f;
    if (hedef < 1.0f) kisilan++;
    int16_t *p = kayit + i * 320;
    for (int j = 0; j < 320; j++) { kat += (hedef - kat) * 0.01f; p[j] = (int16_t)(p[j] * kat); }
  }
  Serial.printf("Ses: %.1f sn, sesli %.2f sn, hece %d, ana seviye %.0f, kisilan %d%% -> %s\n", n / (float)SR, sesliSn, hece, anaSeviye,
                zn ? kisilan * 100 / zn : 0, konusma ? "konusma" : "gurultu, gonderilmedi");
  if (!konusma) { esikCarpan = min(esikCarpan * 1.1f, 1.8f); KAYIT_RED(nullptr); }
  return n;
  }   // for (;;)
  #undef KAYIT_RED
}
