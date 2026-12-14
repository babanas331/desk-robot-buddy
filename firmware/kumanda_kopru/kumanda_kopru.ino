// Kumanda köprüsü (masada duran ESP32 WROOM 32D, USB'den beslenir)
// PS4 kolu --(klasik Bluetooth, Bluepad32)--> bu kart --(ESP-NOW)--> masa robotu (ESP32-S3)
// Robotun kartı klasik Bluetooth desteklemediği için PS4 kolu doğrudan robota bağlanamıyor (24 Kasım 2026).
//
// Eşleştirme: köprü açıkken PS4 kolunda SHARE + PS tuşlarına birlikte 3-4 sn bas (ışık hızlı yanıp söner).
// Bir kez eşleşince sonra sadece PS tuşu yeter.
// Robotun kanalı: robot ev Wi-Fi'sine / hotspot'a bağlı olduğu kanalda dinler. Köprü 1..13 kanalları tek tek dener,
// robottan cevap gelen kanalda kalır. Cevap kesilirse tekrar arar.
// Kolun ışığı: kırmızı yanıp sönüyor = robot aranıyor, yeşil = robota bağlı. Kartın mavi ışığı aynı şeyi gösterir.
//
// Derleme: D:/arduino_bp32/arduino-cli.yaml, kart esp32-bluepad32:esp32:esp32 (bkz. yukle_kumanda.sh)

#include <Bluepad32.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>

// ---- robotla ortak paketler (robot_ana/kumanda.h ile AYNI tutulmalı)
struct __attribute__((packed)) KolPaket {
  uint32_t sihir;      // KOL_SIHIR
  uint8_t sira;
  int8_t lx, ly, rx, ry;   // -127..127, ly < 0 = çubuk ileri
  uint16_t dugme;      // K_* bitleri
};
struct __attribute__((packed)) RobotCevap {
  uint32_t sihir;      // ROBOT_SIHIR
  int8_t pil;          // %
  uint8_t durum;       // bit0 = hareket ediyor
};
const uint32_t KOL_SIHIR = 0x314C4F4B;     // "KOL1"
const uint32_t ROBOT_SIHIR = 0x31424F52;   // "ROB1"
enum : uint16_t {
  K_CARPI = 1 << 0, K_DAIRE = 1 << 1, K_KARE = 1 << 2, K_UCGEN = 1 << 3,
  K_L1 = 1 << 4, K_R1 = 1 << 5, K_L2 = 1 << 6, K_R2 = 1 << 7,
  K_YUKARI = 1 << 8, K_ASAGI = 1 << 9, K_SAG = 1 << 10, K_SOL = 1 << 11,
  K_OPTIONS = 1 << 12, K_SHARE = 1 << 13, K_KOLYOK = 1 << 15
};

static const uint8_t YAYIN[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
static const int LED = 2;
static ControllerPtr kol = nullptr;
static volatile uint32_t sonCevap = 0;
static volatile int8_t robotPil = -1;
static int kanal = 1;
static uint32_t kanalBas = 0;
static bool robotBagli = false;
static uint8_t sira = 0;

static void kolBaglandi(ControllerPtr c) {
  if (kol) return;   // tek kol
  kol = c;
  Serial.printf("Kol baglandi: %s\n", c->getModelName().c_str());
  c->setColorLED(255, 0, 0);
}
static void kolGitti(ControllerPtr c) {
  if (c == kol) { kol = nullptr; Serial.println("Kol ayrildi"); }
}
static void cevapGeldi(const uint8_t *mac, const uint8_t *d, int n) {
  if (n != (int)sizeof(RobotCevap)) return;
  const RobotCevap *r = (const RobotCevap *)d;
  if (r->sihir != ROBOT_SIHIR) return;
  robotPil = r->pil; sonCevap = millis();
}
static int8_t ekseni(int32_t v) { v /= 4; return (int8_t)constrain(v, -127, 127); }

void setup() {
  Serial.begin(115200);
  pinMode(LED, OUTPUT);
  WiFi.mode(WIFI_STA); WiFi.disconnect();
  esp_wifi_set_channel(kanal, WIFI_SECOND_CHAN_NONE);
  if (esp_now_init() != ESP_OK) Serial.println("ESP-NOW baslamadi!");
  esp_now_register_recv_cb(cevapGeldi);
  esp_now_peer_info_t p = {}; memcpy(p.peer_addr, YAYIN, 6); p.channel = 0; p.ifidx = WIFI_IF_STA; p.encrypt = false;
  esp_now_add_peer(&p);
  BP32.setup(&kolBaglandi, &kolGitti);
  BP32.enableVirtualDevice(false);
  Serial.printf("Kumanda koprusu hazir. Wi-Fi MAC %s\n", WiFi.macAddress().c_str());
  Serial.println("PS4 kolunda SHARE + PS'e birlikte bas (eslestirme).");
  kanalBas = millis();
}

void loop() {
  BP32.update();
  uint32_t t = millis();

  // robotu bulma: 1,2 sn cevap yoksa sonraki kanal
  bool cevapVar = sonCevap && t - sonCevap < 6000;   // 26 Kasım: robot Wi-Fi ararken 1-3 sn cevap veremiyor; 1,5 sn çok kısaydı (ışık sürekli kırmızı/yeşil oluyordu)
  if (cevapVar != robotBagli) {
    robotBagli = cevapVar;
    Serial.printf(robotBagli ? "Robot bulundu (kanal %d, pil %%%d)\n" : "Robot kayboldu, araniyor\n", kanal, (int)robotPil);
    if (kol) { if (robotBagli) { kol->setColorLED(0, 255, 0); kol->playDualRumble(0, 150, 0x80, 0x40); } else kol->setColorLED(255, 0, 0); }
    kanalBas = t;
  }
  if (!robotBagli && t - kanalBas > 1500) {
    kanal = kanal % 13 + 1; kanalBas = t;
    esp_wifi_set_channel(kanal, WIFI_SECOND_CHAN_NONE);
  }

  // paket: kol bağlıyken 20 Hz, değilse 4 Hz (robot cevap versin, kanal bulunsun)
  static uint32_t sonGonder = 0;
  bool kolVar = kol && kol->isConnected();
  if (t - sonGonder >= (kolVar ? 50u : 250u)) {
    sonGonder = t;
    KolPaket k = {}; k.sihir = KOL_SIHIR; k.sira = sira++;
    if (kolVar) {
      k.lx = ekseni(kol->axisX()); k.ly = ekseni(kol->axisY()); k.rx = ekseni(kol->axisRX()); k.ry = ekseni(kol->axisRY());
      uint16_t b = 0; uint8_t dp = kol->dpad();
      if (kol->a()) b |= K_CARPI; if (kol->b()) b |= K_DAIRE; if (kol->x()) b |= K_KARE; if (kol->y()) b |= K_UCGEN;
      if (kol->l1()) b |= K_L1; if (kol->r1()) b |= K_R1; if (kol->l2()) b |= K_L2; if (kol->r2()) b |= K_R2;
      if (dp & DPAD_UP) b |= K_YUKARI; if (dp & DPAD_DOWN) b |= K_ASAGI; if (dp & DPAD_RIGHT) b |= K_SAG; if (dp & DPAD_LEFT) b |= K_SOL;
      if (kol->miscStart()) b |= K_OPTIONS; if (kol->miscSelect()) b |= K_SHARE;
      k.dugme = b;
      static uint16_t oncekiB = 0;
      if (b != oncekiB) { Serial.printf("dugme 0x%04X  sol cubuk %d,%d\n", b, k.lx, k.ly); oncekiB = b; }
    } else k.dugme = K_KOLYOK;
    esp_now_send(YAYIN, (const uint8_t *)&k, sizeof(k));
  }

  // kartın ışığı: robota bağlı = sürekli, aranıyor = yanıp söner
  digitalWrite(LED, robotBagli ? HIGH : ((t / 250) & 1));
  if (kolVar && !robotBagli) { static uint32_t tl = 0; if (t - tl > 500) { tl = t; static bool ac = false; ac = !ac; kol->setColorLED(ac ? 255 : 30, 0, 0); } }
  delay(5);
}
