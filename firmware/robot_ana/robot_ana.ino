// Masa robotu: ANA YAZILIM (1. sürüm, 21 Kasım 2026)
// Kart ayarı: ESP32S3 Dev Module, PSRAM = OPI PSRAM, Flash 16 MB. Kütüphane: Pololu VL53L0X.
// Önce gizli.h dosyasını SEN doldur (Wi-Fi + Gemini anahtarı). Anahtarı kimseye gönderme.
//
// Ne yapar:
//  - Sürekli dinler; konuşma algılayınca kaydı Gemini'ye yollar, cevabı Türkçe seslendirir, yüz ifadesi değiştirir.
//  - "Yürü, dans et, selam ver, sola dön" gibi isteklerde birkaç adımlık hareket yapar (her hareket kendiliğinden biter).
//  - Masa kenarını görünce durup bir adım geri atar; düşerse servoları bırakır; dokununca her şey durur.
//  - 3 saniye dokunup tutunca uyur (dinlemez), tekrar 3 saniye tutunca uyanır.
//  - İnternet ya da anahtar yoksa sadece yüzünü gösterir, sese şaşırır.
// Seri port (115200) komutları için "yardim" yaz.

#include "ayarlar.h"
#include "ekran.h"
#include "beden.h"
#include "ses.h"
#include "beyin.h"
#include "telefon.h"

static SemaphoreHandle_t hoparlorKilit;
static volatile bool dinlemeIzin = false, uyku = false, dustu = false;
static volatile uint32_t sonEtkinlik = 0;
static volatile int hareketIstek = 0, hareketAdim = 0;   // beyin -> beden
enum { H_YOK, H_ILERI, H_GERI, H_SOLA, H_SAGA, H_DANS, H_SELAM, H_ORTA };
static float harcananMah = 0;
static volatile bool pilUyar = false;
static uint32_t sonCevapZaman = 0;   // 0: açılışta sohbet kapalı
static char soyleMetin[240];                              // seri porttan "soyle ..." testi
static volatile bool soyleVar = false;

static int yuzKodu(const String &s) {
  if (s == "mutlu") return Y_MUTLU; if (s == "uzgun") return Y_UZGUN; if (s == "saskin") return Y_SASKIN;
  if (s == "kizgin") return Y_KIZGIN; if (s == "uykulu") return Y_UYKULU; if (s == "sevgi") return Y_SEVGI;
  return Y_NORMAL;
}
static int hareketKodu(const String &s) {
  if (s == "ileri") return H_ILERI; if (s == "geri") return H_GERI; if (s == "sola") return H_SOLA;
  if (s == "saga") return H_SAGA; if (s == "dans") return H_DANS; if (s == "selam") return H_SELAM;
  return H_YOK;
}
// Kullanıcının sözünde hareket isteği var mı? (Gemini bazen sorulmadan "selam" seçiyor)
static bool hareketIstendi(String s) {
  s.toLowerCase();
  const char *k[] = {"yürü", "yuru", "gel", "git", "dön", "don", "dans", "selam ver", "selamla", "el salla", "ayağını salla",
                     "ileri", "geri", "sağa", "saga", "sola", "hareket", "oyna", "adım", "adim", "walk", "dance"};
  for (const char *w : k) if (s.indexOf(w) >= 0) return true;
  return false;
}
static bool hoparlorAl(uint32_t ms) { return xSemaphoreTake(hoparlorKilit, pdMS_TO_TICKS(ms)) == pdTRUE; }
static void hoparlorBirak() { xSemaphoreGive(hoparlorKilit); }

// =============================== BEYİN görevi (çekirdek 0): dinle -> düşün -> konuş
// Wi-Fi ayrı görevde: beyin "Hey Buddy" beklerken (dakikalarca) de bağlantı kurulur/yenilenir.
// ---- telefon sayfası (telefon.h): komutlar burada işlenir. Çekirdek 0'da çalışır; hareket isteği loop()'a (çekirdek 1) bırakılır.
static volatile bool durIstek = false;
static String telefonKomut(const String &c) {
  if (uyku && c != "dur") return "Uyuyorum, dokunarak uyandır";
  if (c == "dur") { hareketIstek = 0; durIstek = true; return "ok"; }
  if (c == "sesart" || c == "seseks") {
    sesSeviye = constrain((int)sesSeviye + (c == "sesart" ? 10 : -10), 0, 100); ayar.putInt("ses", sesSeviye);
    if (hoparlorAl(50)) { bip(1200, 50, 1500); hoparlorBirak(); }
    return "Ses %" + String((int)sesSeviye);
  }
  if (c == "dinle") { elleUyanZaman = millis() | 1; ifadeKoy(Y_DINLIYOR, 3000); return "Dinliyorum"; }
  int h = hareketKodu(c);
  if (h == H_YOK) return "Bilinmeyen komut";
  if (!yurumeIzin) return "Pilim az, yürüyemem";
  if (dustu) return "Düştüm, beni kaldır";
  if (h == H_ILERI && !tofVar) return "Kenar sensörü yok, ileri yürüyemem";
  if (hareketVar() || hareketIstek) return "ok";   // önceki hareket sürüyor: basılı tutulunca tekrar gelen istekleri yut
  hareketAdim = (h == H_DANS) ? 2 : 3;   // yürüme: basılı tutunca istek tekrarlanır, bırakınca en fazla 1 adım daha
  hareketIstek = h; sonEtkinlik = millis();
  return "ok";
}
static void telefonKur() {
  telefonSunucu.on("/", HTTP_GET, []() { telefonSon = millis(); telefonSunucu.send_P(200, "text/html; charset=utf-8", TELEFON_SAYFASI); });
  telefonSunucu.on("/k", HTTP_GET, []() {
    if (!telefonYetkili()) return;
    telefonSon = millis();
    telefonSunucu.send(200, "text/plain; charset=utf-8", telefonKomut(telefonSunucu.arg("c")));
  });
  telefonSunucu.on("/s", HTTP_GET, []() {
    if (!telefonYetkili()) return;
    telefonSon = millis();
    String t = telefonSunucu.arg("t"); t.trim();
    const char *cvp = "ok";
    if (!t.length()) cvp = "Yazı boş";
    else if (yuz.wifiYok) cvp = "İnternet yok, söyleyemem";
    else if (soyleVar) cvp = "Şu an bir şey söylüyor";
    else { strlcpy(soyleMetin, t.c_str(), sizeof(soyleMetin)); soyleVar = true; }
    telefonSunucu.send(200, "text/plain; charset=utf-8", cvp);
  });
  telefonSunucu.on("/d", HTTP_GET, []() {
    if (!telefonYetkili()) return;
    telefonSon = millis();
    char b[96]; snprintf(b, sizeof(b), "{\"pil\":%d,\"ses\":%d,\"hareket\":%d,\"uyku\":%d}", (int)pilYuzde, (int)sesSeviye, hareketVar() ? 1 : 0, uyku ? 1 : 0);
    telefonSunucu.send(200, "application/json", b);
  });
  telefonSunucu.onNotFound([]() { telefonSunucu.send(404, "text/plain", "yok"); });
}

static void wifiGorevi(void *) {
  wifiBaslat();
  for (;;) {
    if ((strlen(WIFI_AD_1) || strlen(WIFI_AD_2)) && !wifiBagli()) wifiBaglan();
    yuz.wifiYok = !(wifiBagli() && anahtarVar());
    if (wifiBagli()) {
      if (!telefonBasladi) {   // ilk bağlantıdan sonra: telefon sayfası + robot.local adı
        telefonKur(); telefonSunucu.begin(); MDNS.begin("robot"); MDNS.addService("http", "tcp", 80);
        telefonBasladi = true;
      }
      static String gosterilenIp = ""; static uint32_t ipKontrol = 0;
      String ip = (millis() - ipKontrol > 2000) ? (ipKontrol = millis(), WiFi.localIP().toString()) : gosterilenIp;   // 2 sn'de bir bak
      if (ip != gosterilenIp) {   // adres değiştiyse (hotspot <-> ev) ekranda 10 sn göster
        gosterilenIp = ip;
        Serial.printf("Telefon sayfasi: http://%s  (ya da http://robot.local)%s\n", ip.c_str(), strlen(KUMANDA_PIN) ? "  [sifreli]" : "");
        yaziGoster("Telefon: " + ip, 10000);
      }
      telefonSunucu.handleClient();
      if (!konusuyor && !soyleVar && (pcSonArama == 0 || millis() - pcSonArama > (pcVar ? 120000UL : 20000UL))) pcBul();   // bilgisayardaki ses sunucusunu ara/doğrula
      // Telefon sayfası açıkken Wi-Fi uyanık kalır (komut hemen gelsin); 15 sn istek gelmezse tekrar uyur (pil tasarrufu)
      bool aktif = telefonSon && millis() - telefonSon < 15000;
      if (aktif && telefonUykuAcik) { WiFi.setSleep(false); telefonUykuAcik = false; }
      if (!aktif && !telefonUykuAcik) { WiFi.setSleep(true); telefonUykuAcik = true; }
      vTaskDelay(pdMS_TO_TICKS(5));
    } else vTaskDelay(pdMS_TO_TICKS(6000));
  }
}

static void beyinGorevi(void *) {
  bool selamVerildi = false;
  for (;;) {
    yuz.wifiYok = !(wifiBagli() && anahtarVar());

    if (soyleVar) {   // telefondan "Söylet" ya da seri port "soyle"
      String m = soyleMetin; soyleVar = false;   // internet yoksa söylenmeden bırakılır (bayrak takılı kalıp dinlemeyi kapatmasın)
      if (!yuz.wifiYok && hoparlorAl(5000)) { seslendir(m, "speaking Turkish with a natural native Turkish accent and clear pronunciation"); hoparlorBirak(); mikBosalt(250); }   // kendi sesini dinlemesin
    }
    if (pilUyar) {
      pilUyar = false; ifadeKoy(Y_UYKULU, 4000);
      if (hoparlorAl(5000)) { if (yuz.wifiYok || !seslendir("Pilim azalıyor, beni biraz şarj eder misin?", "sleepy and gentle")) bipUzgun(); hoparlorBirak(); }
    }
    if (!selamVerildi && !yuz.wifiYok) {   // internete bağlanınca: sesle değil bip ile (ücretsiz ses kotası günde az)
      selamVerildi = true;
      if (hoparlorAl(5000)) { ifadeKoy(Y_MUTLU, 1500); bip(1320, 80); bip(1760, 120); hoparlorBirak(); }
    }
    if ((int32_t)(kotaBitis - millis()) > 0) { ifadeKoy(Y_UYKULU); mikBosalt(200); continue; }   // kota bekleniyor

    if (!dinlemeIzin) { mikBosalt(60); continue; }
    sohbetAcik = sonCevapZaman && millis() - sonCevapZaman < SOHBET_ACIK_MS;
    bool uyandirildi = uyanmaHazir && !sohbetAcik;   // "Hey Buddy" ile başladıysa söz kesin robota
    size_t n = sesKaydet(kayitBuf, KAYIT_CAP, &dinlemeIzin, uyandirildi);
    if (!n) continue;
    sonEtkinlik = millis();
    Serial.printf("Ses kaydi: %.1f sn\n", n / (float)SR);
    if (yuz.wifiYok) { ifadeKoy(Y_SASKIN, 1200); if (hoparlorAl(500)) { bip(330, 120, 1500); hoparlorBirak(); } continue; }   // internet yok: alçak "bıp"
    sohbetAcik = sonCevapZaman && millis() - sonCevapZaman < SOHBET_ACIK_MS;
    if (sohbetAcik && hoparlorAl(200)) { bip(1500, 40, 1200); hoparlorBirak(); }   // sohbet açıkken "duydum" tıkı

    ifadeKoy(Y_DUSUNUYOR);
    sonKayitUyandirma = uyandirildi;
    Cevap c;
    if (!sohbet(kayitBuf, n, c)) { ifadeKoy(Y_UZGUN, 2500); if (hoparlorAl(2000)) { bipUzgun(); hoparlorBirak(); } continue; }
    if (c.sarj) { harcananMah = 0; ayar.putFloat("mah", 0); Serial.println("Pil sayaci sifirlandi (sarj edildi)."); }
    if (c.arastir.length()) {   // 24 Kasım: "araştır" dendi: sayfaları okuyup asıl cevabı al (düşünen yüz kalır)
      Serial.printf("Arastir: %s | kaynaklar: %s\n", c.arastir.c_str(), c.kaynaklar.c_str());
      ifadeKoy(Y_DUSUNUYOR);
      if (!arastirmaYap(c)) c.cevap = "İnternette bakamadım, birazdan tekrar sorar mısın?";
    }
    if (!c.cevap.length() && uyandirildi) {   // "Hey Buddy" dendi ama cevap boş: susma, anlamadığını göster
      // (sohbet açıkken boş cevap normal: arkadaki sesler. Orada bip yapınca döngüye giriyordu, 23 Kasım)
      Serial.println("Bos cevap geldi (robota soylenmisti): anlamadim yuzu");
      ifadeKoy(Y_SASKIN, 2500); if (hoparlorAl(2000)) { bip(900, 80, 1500); bip(700, 120, 1500); hoparlorBirak(); }
      sonCevapZaman = millis();   // sohbet açık kalsın: "Hey Buddy" demeden tekrar sorabilsin
      continue;
    }
    if (!c.cevap.length()) { ifadeKoy(Y_NORMAL); continue; }   // bana söylenmedi: sessiz kal
    // (24 Kasım: eskiden burada eşik 20 sn yükseliyordu; model yanılınca kullanıcının tekrarını da duymuyordu, kullanıcı kapattırdı)
    if (strlen(ROBOT_ADI) && !uyanmaHazir && !sohbetAcik && !c.cagrildi) { ifadeKoy(Y_NORMAL); continue; }   // adı söylenmedi: sessiz kal
    if (c.cagrildi && !sohbetAcik) { ifadeKoy(Y_SASKIN, 400); }
    gecmiseEkle(c.duydugum, c.ham);
    int ifade = yuzKodu(c.yuz);
    ifadeKoy(ifade);
    if (hoparlorAl(5000)) {
      if (!seslendir(c.cevap, c.ton)) {   // ses yoksa (kota bitti / hata): cevabı ekrana yaz, okunacak kadar beklet
        bip(1200, 60, 2000); bip(1500, 60, 2000);
        hoparlorBirak();
        // 24 Kasım: detaylı cevaplar ekrana (8 satır x 21 harf) sığmaz: ~130 harflik sayfalar halinde göster
        String kalan = c.cevap; kalan.trim();
        while (kalan.length()) {
          int kes = (int)kalan.length() <= 130 ? (int)kalan.length() : kalan.lastIndexOf(' ', 130);
          if (kes <= 0) kes = min(130, (int)kalan.length());
          String sayfa = kalan.substring(0, kes); kalan = kalan.substring(kes); kalan.trim();
          uint32_t sure = 2500 + 70 * sayfa.length();
          yaziGoster(sayfa, sure);
          vTaskDelay(pdMS_TO_TICKS(sure));
        }
      } else hoparlorBirak();
    }
    ifadeKoy(ifade, 2500);
    mikBosalt(250);   // kendi sesinin yankısını dinleme
    sonCevapZaman = millis();   // sohbet 20 sn açık kalır
    int h = hareketKodu(c.hareket);
    if (h != H_YOK && !hareketIstendi(c.duydugum)) {   // model kendiliğinden hareket seçtiyse yapma (ör. "nasılsın" -> selam)
      Serial.printf("Hareket '%s' istenmemis, yapilmadi\n", c.hareket.c_str()); h = H_YOK;
    }
    if (h != H_YOK) { { int a0 = c.adim > 0 ? c.adim : 3; if (h == H_ILERI || h == H_GERI || h == H_SOLA || h == H_SAGA) a0 = c.adim > 0 ? a0 * 2 : 7; hareketAdim = a0; } hareketIstek = h; vTaskDelay(pdMS_TO_TICKS(200)); }
  }
}

// =============================== BEDEN (çekirdek 1, loop)
static void hareketBaslat(int h, int adim) {
  float oran = harcananMah / PIL_MAH;
  aktarmaMs = oran > 0.6f ? max(AKTARMA_YAVAS_MS, aktarmaAyar + 100) : aktarmaAyar;
  if (!yurumeIzin && h != H_ORTA) { Serial.println("Pil az: hareket yok."); ifadeKoy(Y_UYKULU, 2000); return; }
  if (dustu) { Serial.println("Robot dusmus: once dik koy."); return; }
  if (h == H_ILERI && !tofVar) { Serial.println("Kenar sensoru yok: ileri yurume kapali."); ifadeKoy(Y_UZGUN, 2000); return; }
  sonEtkinlik = millis();
  switch (h) {
    case H_ILERI: ileriYuruyor = true; tofAc(true); ileriGeri(adim, 1); break;
    case H_GERI: ileriGeri(adim, -1); break;
    case H_SOLA: don(adim, 1); break;
    case H_SAGA: don(adim, -1); break;
    case H_DANS: dans(adim); break;
    case H_SELAM: selam(); break;
    case H_ORTA: ortaya(); break;
  }
  Serial.printf("Hareket %d x%d basladi\n", h, adim);
}

static void guvenlik(uint32_t t) {
  // masa kenarı: sadece ileri yürürken
  if (kenarAcik && ileriYuruyor && hareketVar() && tofAcik) {
    bool kenar = (kenarMm > kenarEsik) || ((int32_t)(millis() - kenarZaman) > KENAR_ZAMAN_ASIMI_MS);
    if (kenar) {
      Serial.printf("KENAR! (%d mm) dur, bir adim geri\n", kenarMm);
      kuyrukTemizle(); tofAc(false); ortaya(); ileriGeri(1, -1);
      ifadeKoy(Y_SASKIN, 2500);
    }
  }
  // düşme
  if (imuVar) {
    float beklenen = fabsf((servoSimdi[SOL_BILEK] + servoSimdi[SAG_BILEK]) / 2);
    if (hareketVar() && egim > beklenen + DUSME_PAYI) {
      Serial.printf("DUSUYOR! egim %.0f, beklenen %.0f: servolar birakildi\n", (float)egim, beklenen);
      kuyrukTemizle(); servoBirak(); dustu = true; ifadeKoy(Y_SASKIN);
    }
    static uint32_t dikZaman = 0;
    if (!hareketVar() && egim > DURUSTA_DUSME) { if (!dustu) { dustu = true; ifadeKoy(Y_SASKIN); } dikZaman = t; }
    if (dustu && egim < 10) { if (t - dikZaman > 2000) { dustu = false; ifadeKoy(Y_MUTLU, 1500); } } else if (dustu) dikZaman = t;
  }
}

// Dokunma süzgeci (23 Kasım: sensör kendi kendine sık tetiklenip sürekli "bip bip" yaptı):
// 80 ms kesintisiz HIGH = dokunma; 10 sn'de 6+ dokunma = gürültü, sensör 60 sn yok sayılır.
static bool dokunmaSuzgec(uint32_t t) {
  static bool durum = false;
  static uint32_t degisim = 0, sayacBas = 0, susBitis = 0;
  static int sayac = 0;
  bool ham = dokunuluyor();
  if (ham == durum) degisim = 0;
  else {
    if (!degisim) degisim = t;
    if (t - degisim >= (ham ? 80u : 40u)) {
      durum = ham; degisim = 0;
      if (durum) {
        if (t - sayacBas > 10000) { sayacBas = t; sayac = 0; }
        if (++sayac >= 6) { susBitis = t + 60000; sayac = 0; Serial.println("Dokunma sensoru cok sik tetikleniyor: 60 sn yok sayiliyor"); }
      }
    }
  }
  if ((int32_t)(susBitis - t) > 0) return false;
  return durum;
}

static void dokunmaIsle(uint32_t t) {
  static bool eski = false, uzunYapildi = false, hazir = false;
  static uint32_t bas = 0, dusukBas = 0, sonBip = 0;
  bool d = dokunmaSuzgec(t);
  // sensör takılı değilse ya da sürekli HIGH kalıyorsa dokunma sayma: önce 1 sn LOW görmeli, 10 sn'den uzun basış = arıza
  if (!hazir) { if (d) dusukBas = t; else if (t - dusukBas > 1000) { hazir = true; eski = false; } return; }
  if (d && eski && t - bas > 10000) {
    hazir = false; dusukBas = t;
    if (uzunYapildi) { uyku = !uyku; ifadeKoy(uyku ? Y_UYKU : Y_NORMAL); }
    Serial.println("Dokunma sensoru 10 sn'den uzun basili: ariza sayildi, birakilana kadar yok sayiliyor.");
    return;
  }
  if (d && !eski) {
    bas = t; uzunYapildi = false; sonEtkinlik = t;
    Serial.println("Dokunma");
    if (hareketVar()) { kuyrukTemizle(); tofAc(false); ortaya(); ifadeKoy(Y_SASKIN, 1500); Serial.println("Dokunma: DUR"); }
    else if (konusuyor) { sesKes = true; }
    else if (!uyku) { ifadeKoy(Y_SEVGI, 2000); if (t - sonBip > 4000 && hoparlorAl(0)) { sonBip = t; bip(1200, 60, 2000); bip(1600, 80, 2000); hoparlorBirak(); } }
  }
  if (d && !uzunYapildi && t - bas > 3000) {
    uzunYapildi = true; uyku = !uyku;
    if (uyku) { ifadeKoy(Y_UYKU); Serial.println("Uyku: dinleme kapali"); }
    else { ifadeKoy(Y_MUTLU, 2000); sonEtkinlik = t; Serial.println("Uyandi"); }
  }
  eski = d;
}

static void pilSay(uint32_t t) {
  static uint32_t son = 0, kayit = 0;
  static bool uyarildi = false;
  if (t - son < 1000) return;
  float sn = (t - son) / 1000.0f; son = t;
  float akim = hareketVar() ? AKIM_YURUME : (konusuyor ? AKIM_KONUSMA : AKIM_BEKLEME);
  harcananMah += akim * sn / 3600.0f;
  float oran = harcananMah / PIL_MAH;
  pilYuzde = constrain((int)(100 * (1 - oran)), 0, 100);
  yurumeIzin = oran < PIL_YURUME_YOK;
  if (oran > PIL_UYARI && !uyarildi) { uyarildi = true; pilUyar = true; }
  if (oran < PIL_UYARI) uyarildi = false;
  if (t - kayit > 60000) { kayit = t; ayar.putFloat("mah", harcananMah); }
}

// Arıza testi ("tara" ya da "tara 14"): servo sinyalini sırayla boştaki pinlerden elle üretir (LEDC kullanmadan),
// o an denenen pini ekranda büyük yazar. Hangi pinde ayak oynarsa kablo o pine takılıdır.
static void pinTara(const String &a) {
  const int liste[] = {13, 14, 21, 47, 48, 38, 1, 2, 3, 46, 45, 0};
  int tek = a.length() ? a.toInt() : -1;
  kuyrukTemizle(); servoTut = true; servoBirak();
  for (int p : liste) {
    if (tek >= 0 && p != tek) continue;
    Serial.printf("PIN %d deneniyor\n", p);
    yaziGoster("PIN " + String(p), 4500, 3); yuzCiz(millis());
    pinMode(p, OUTPUT); digitalWrite(p, LOW);
    delay(800);
    uint32_t bas = millis();
    while (millis() - bas < 3000) {   // saniyede bir git-gel, ±25°
      float f = sinf((millis() - bas) * 2 * PI / 1000.0f);
      int us = DARBE_ORTA + (int)(f * 25 * US_DERECE);
      digitalWrite(p, HIGH); delayMicroseconds(us); digitalWrite(p, LOW);
      delay(18);
    }
    bool servoPini = false; for (int k = 0; k < 4; k++) if (SERVO_PIN[k] == p) servoPini = true;
    if (servoPini) digitalWrite(p, LOW); else pinMode(p, INPUT);
    delay(500);
  }
  yaziBitis = millis(); servoTut = false;
  Serial.println("Tarama bitti.");
}

// Hangi numara hangi motor? ("motor"): 0..3 sırayla, ekranda "MOTOR n" yazarken ±20° oynatır.
static void motorTest() {
  kuyrukTemizle(); servoTut = true;
  for (int k = 0; k < 4; k++) servoSimdi[k] = 0;
  servoBagla();
  for (int k = 0; k < 4; k++) {
    Serial.printf("MOTOR %d (pin %d) oynuyor\n", k, SERVO_PIN[k]);
    yaziGoster("MOTOR " + String(k), 5000, 3); yuzCiz(millis());
    delay(800);
    uint32_t bas = millis();
    while (millis() - bas < 3600) { servoYaz(k, 20 * sinf((millis() - bas) * 2 * PI / 1200.0f)); delay(20); }
    servoYaz(k, 0); delay(800);
  }
  yaziBitis = millis(); servoTut = false;
  Serial.println("Motor testi bitti.");
}

static uint32_t tofIzleBitis = 0;   // "tof <sn>": kenar sensörünü canlı yazdır (eşik ayarı için)

static void seriKomut() {
  static String s;
  while (Serial.available()) {
    char c = Serial.read();
    if (c != '\n' && c != '\r') { s += c; continue; }
    s.trim(); if (!s.length()) continue;
    String k = s, a = ""; int bos = s.indexOf(' ');
    if (bos > 0) { k = s.substring(0, bos); a = s.substring(bos + 1); a.trim(); }
    s = "";
    int n1 = a.toInt(); float n2 = 0; int b2 = a.indexOf(' '); if (b2 > 0) n2 = a.substring(b2 + 1).toFloat();
    if (k == "yardim") {
      Serial.println("orta | bitti | aci <servo 0-3> <derece> | trim <servo> <derece> | yon <servo> | ileri/geri/sola/saga/dans <n> | selam | dur");
      Serial.println("durum | ses <0-100> | soyle <metin> | sifirla (pil sayaci) | uyku | tara [pin] | motor | tof <sn>");
      Serial.println("yatma <derece> | genlik <derece> | aktarma <ms> | kalcams <ms> | gerigenlik <derece> | gerims <ms> | esik <mm> | kenar <0/1>   (servo: 0 sol kalca, 1 sag kalca, 2 sol bilek, 3 sag bilek)");
    } else if (k == "orta") { kuyrukTemizle(); servoTut = true; for (int i = 0; i < 4; i++) servoSimdi[i] = 0; servoBagla(); for (int i = 0; i < 4; i++) servoYaz(i, 0); Serial.println("Servolar ortada ve tutuluyor. Kollari tak, sonra 'bitti' yaz."); }
    else if (k == "bitti") { servoTut = false; Serial.println("Tamam."); }
    else if (k == "aci") { servoTut = true; servoBagla(); servoYaz(constrain(n1, 0, 3), n2); Serial.printf("servo %d -> %.1f\n", n1, n2); }
    else if (k == "trim") { int i = constrain(n1, 0, 3); servoTrim[i] = n2; servoAyarKaydet(); servoYaz(i, servoSimdi[i]); Serial.printf("trim %d = %.1f (kaydedildi)\n", i, n2); }
    else if (k == "yon") { int i = constrain(n1, 0, 3); servoYon[i] = -servoYon[i]; servoAyarKaydet(); Serial.printf("yon %d = %d (kaydedildi)\n", i, servoYon[i]); }
    else if (k == "ileri") hareketIstek = H_ILERI, hareketAdim = max(1, n1);
    else if (k == "geri") hareketIstek = H_GERI, hareketAdim = max(1, n1);
    else if (k == "sola") hareketIstek = H_SOLA, hareketAdim = max(1, n1);
    else if (k == "saga") hareketIstek = H_SAGA, hareketAdim = max(1, n1);
    else if (k == "dans") hareketIstek = H_DANS, hareketAdim = max(1, n1);
    else if (k == "selam") hareketIstek = H_SELAM, hareketAdim = 1;
    else if (k == "dur") { kuyrukTemizle(); tofAc(false); ortaya(); Serial.println("Durdu."); }
    else if (k == "ses") { sesSeviye = constrain(n1, 0, 100); ayar.putInt("ses", sesSeviye); Serial.printf("ses %d\n", (int)sesSeviye); }
    else if (k == "soyle") { if (!soyleVar) { strlcpy(soyleMetin, a.c_str(), sizeof(soyleMetin)); soyleVar = true; } }
    else if (k == "sifirla") { harcananMah = 0; ayar.putFloat("mah", 0); Serial.println("Pil sayaci sifirlandi."); }
    else if (k == "tara") pinTara(a);
    else if (k == "motor") motorTest();
    else if (k == "yatma") { yatma = constrain(a.toFloat(), 5.0f, 30.0f); yuruyusAyarKaydet(); Serial.printf("yatma %.1f (kaydedildi)\n", yatma); }
    else if (k == "genlik") { kalcaGenlik = constrain(a.toFloat(), 5.0f, 30.0f); yuruyusAyarKaydet(); Serial.printf("genlik %.1f (kaydedildi)\n", kalcaGenlik); }
    else if (k == "aktarma") { aktarmaAyar = constrain(n1, 200, 1500); aktarmaMs = aktarmaAyar; yuruyusAyarKaydet(); Serial.printf("aktarma %d ms (kaydedildi)\n", aktarmaAyar); }
    else if (k == "kalcams") { kalcaMs = constrain(n1, 200, 1500); yuruyusAyarKaydet(); Serial.printf("kalcams %d ms (kaydedildi)\n", kalcaMs); }
    else if (k == "gerigenlik") { geriGenlik = constrain(a.toFloat(), 5.0f, 30.0f); yuruyusAyarKaydet(); Serial.printf("geri genlik %.1f (kaydedildi)\n", geriGenlik); }
    else if (k == "gerims") { geriMs = constrain(n1, 200, 1500); yuruyusAyarKaydet(); Serial.printf("geri hiz %d ms (kaydedildi)\n", geriMs); }
    else if (k == "esik") { kenarEsik = constrain(n1, 60, 400); yuruyusAyarKaydet(); Serial.printf("kenar esigi %d mm (kaydedildi)\n", kenarEsik); }
    else if (k == "kenar") { kenarAcik = n1 != 0; ayar.putBool("kenar", kenarAcik); Serial.printf("kenar korumasi %s (kaydedildi)\n", kenarAcik ? "ACIK" : "KAPALI"); }
    else if (k == "tof") { tofIzleBitis = millis() + 1000UL * constrain(n1 > 0 ? n1 : 10, 1, 60); tofAc(true); }
    else if (k == "uyku") { uyku = !uyku; ifadeKoy(uyku ? Y_UYKU : Y_MUTLU, uyku ? 0 : 1500); }
    else if (k == "durum") {
      Serial.printf("egim %.1f | kenar %d mm (sensor %s) | mikrofon %.0f gurultu %.0f kanal %d | wifi %s | anahtar %s | pil %%%d (%.0f mAh) | dustu %d uyku %d\n",
                    (float)egim, (int)kenarMm, tofVar ? "var" : "yok", (float)mikRms, gurultu, mikKanal, wifiBagli() ? WiFi.SSID().c_str() : "yok",
                    anahtarVar() ? "var" : "YOK", (int)pilYuzde, harcananMah, (int)dustu, (int)uyku);
      Serial.printf("servo aci %.0f %.0f %.0f %.0f | trim %.0f %.0f %.0f %.0f | yon %d %d %d %d\n", servoSimdi[0], servoSimdi[1], servoSimdi[2], servoSimdi[3],
                    servoTrim[0], servoTrim[1], servoTrim[2], servoTrim[3], servoYon[0], servoYon[1], servoYon[2], servoYon[3]);
      Serial.printf("yuruyus: yatma %.1f | genlik %.1f | aktarma %d ms | kalcams %d | geri %.1f/%d ms | kenar esigi %d mm (%s)\n",
                    yatma, kalcaGenlik, aktarmaAyar, kalcaMs, geriGenlik, geriMs, kenarEsik, kenarAcik ? "acik" : "KAPALI");
    } else Serial.println("Bilinmeyen komut. 'yardim' yaz.");
  }
}

void setup() {
  Serial.begin(115200);
  uint32_t t0 = millis();
  dokunmaBaslat();                          // 500 ms kendini ayarlar: o sırada dokunma
  for (int k = 0; k < 4; k++) {
#if ESP_ARDUINO_VERSION_MAJOR < 3
    ledcSetup(k, 50, 14);
#endif
    pinMode(SERVO_PIN[k], OUTPUT); digitalWrite(SERVO_PIN[k], LOW);
  }
  ayar.begin("robot", false);
  servoAyarYukle();
  yuruyusAyarYukle(); aktarmaMs = aktarmaAyar;
  sesModelYukle(ayar);
  harcananMah = ayar.getFloat("mah", 0);
  sesSeviye = ayar.getInt("ses", SES_SEVIYE_VARSAYILAN);
  oledBaslat(); ifadeKoy(Y_UYKULU); yuzCiz(millis());
  delay(400);
  Serial.println("\n=== Masa robotu ana yazilim ===");
  Serial.printf("Ekran: %s\n", oledAdr ? "TAMAM" : "YOK");
  imuBaslat();
  tofBaslat();
  sesBaslat();
  if (!tamponlariAyir()) Serial.println("PSRAM YOK! Kart ayarinda PSRAM = OPI PSRAM sec.");
  hoparlorKilit = xSemaphoreCreateMutex();
  if (uyanmaBaslat()) Serial.println("Uyandirma kelimesi: 'Hey Buddy' (robotun icinde)");
  else Serial.println("Yerel uyandirma yok: uyandirmayi Gemini yapar (adi: " ROBOT_ADI ")");
  uyandiCagri = []() { if (hoparlorAl(100)) { bip(1800, 40, 1500); hoparlorBirak(); } };
  konusmaCagri = baglantiHazirla;   // sen konuşurken Google bağlantısı açılsın (~1 sn kazanç)
  while (millis() - t0 < 600) delay(10);
  bipMutlu(); ifadeKoy(Y_MUTLU, 2000);
  Serial.printf("Pil sayaci: %.0f mAh harcanmis. Anahtar: %s. 'yardim' yaz.\n", harcananMah, anahtarVar() ? "var" : "YOK (sadece yuz)");
  sonEtkinlik = millis();
  xTaskCreatePinnedToCore(wifiGorevi, "wifi", 12288, nullptr, 1, nullptr, 0);
  xTaskCreatePinnedToCore(beyinGorevi, "beyin", 20480, nullptr, 1, nullptr, 0);
}

void loop() {
  uint32_t t = millis();
  static uint32_t t20 = 0, tYuz = 0, tImu = 0;
  static bool tik = false;
  dokunmaIsle(t);
  if (durIstek) { durIstek = false; kuyrukTemizle(); tofAc(false); ortaya(); Serial.println("Telefon: dur"); }
  if (hareketIstek) { int h = hareketIstek, a = hareketAdim; hareketIstek = 0; hareketBaslat(h, a); }
  if (t - t20 >= 20) {
    t20 = t;
    hareketGuncelle(t);
    if (hareketVar()) { tik = !tik; if (tik || !tofAcik) imuOku(); else tofOku(); }
    else if (t - tImu > 100) { tImu = t; imuOku(); if (tofAcik && t - sonHareket > 1000 && (int32_t)(tofIzleBitis - t) <= 0) tofAc(false); }
    if ((int32_t)(tofIzleBitis - t) > 0) {
      static uint32_t tYaz = 0;
      if (!tofAcik) tofAc(true);
      tofOku();
      if (t - tYaz >= 200) { tYaz = t; Serial.printf("tof %d mm durum %d\n", (int)kenarMm, (int)tofDurum); }
    }
    guvenlik(t);
  }
  dinlemeIzin = !uyku && !hareketVar() && !servoTut && !dustu && !soyleVar;   // soyleVar: bekleme döngüsünden çıkıp söylesin
  if (t - tYuz >= 50) {
    tYuz = t;
    yuz.bakX = constrain((int)(egimX * 40), -8, 8); yuz.bakY = constrain((int)(egimY * 30), -5, 5);
    uint32_t bos = t - sonEtkinlik;
    if (!uyku && bos > UYKU_MS && yuz.ifade == Y_NORMAL) ifadeKoy(Y_UYKU);
    if (!uyku && bos < 1000 && yuz.ifade == Y_UYKU) ifadeKoy(Y_NORMAL);
    oledParlaklik(bos > KARART_MS || uyku ? 0x08 : 0xCF);
    yuzCiz(t);
  }
  pilSay(t);
  seriKomut();
  delay(1);
}
