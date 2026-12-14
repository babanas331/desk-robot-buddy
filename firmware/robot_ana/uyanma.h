// Uyandırma kelimesi: "Hey Buddy" (Espressif WakeNet10, robotun içinde, internetsiz çalışır).
// Model, kartın "model" bölümüne ayrıca yüklenen srmodels.bin'den okunur (wn10_en_heybuddy).
// Sadece yeni çekirdekte (Arduino-ESP32 3.x, esp-sr kütüphanesi ile) derlenir; eskide UYANMA_VAR 0 olur.
#pragma once
#include "ayarlar.h"

#if __has_include("esp_wn_iface.h") && __has_include("model_path.h")
#include "esp_wn_iface.h"
#include "esp_wn_models.h"
#include "model_path.h"
#define UYANMA_VAR 1

static const esp_wn_iface_t *wn = nullptr;
static model_iface_data_t *wnVeri = nullptr;
static int wnParca = 0;          // WakeNet'in istediği örnek sayısı (genelde 512 = 32 ms)
static int16_t *wnTampon = nullptr;
static int wnN = 0;
static bool uyanmaHazir = false;

static bool uyanmaBaslat() {
  srmodel_list_t *modeller = esp_srmodel_init("model");
  if (!modeller) { Serial.println("Uyanma: 'model' bolumu bulunamadi (srmodels.bin yuklenmemis)"); return false; }
  char *ad = esp_srmodel_filter(modeller, ESP_WN_PREFIX, NULL);
  if (!ad) { Serial.println("Uyanma: wakenet modeli yok"); return false; }
  wn = (const esp_wn_iface_t *)esp_wn_handle_from_name(ad);
  if (!wn) { Serial.printf("Uyanma: %s acilamadi\n", ad); return false; }
  wnVeri = wn->create(ad, DET_MODE_95);
  if (!wnVeri) { Serial.println("Uyanma: model olusturulamadi"); return false; }
  wnParca = wn->get_samp_chunksize(wnVeri);
  wnTampon = (int16_t *)malloc((wnParca + 320) * sizeof(int16_t));
  uyanmaHazir = wnTampon != nullptr;
  Serial.printf("Uyanma: %s hazir, kelime '%s', parca %d ornek\n", ad, esp_wn_wakeword_from_name(ad), wnParca);
  return uyanmaHazir;
}

// 16 bit tek kanal örnekleri besler; kelime duyulunca true döner.
static bool uyanmaBesle(const int16_t *s, int n) {
  if (!uyanmaHazir) return false;
  bool duydu = false;
  int i = 0;
  while (i < n) {
    int al = min(n - i, wnParca - wnN);
    memcpy(wnTampon + wnN, s + i, al * sizeof(int16_t));
    wnN += al; i += al;
    if (wnN == wnParca) {
      wnN = 0;
      if (wn->detect(wnVeri, wnTampon) > 0) duydu = true;
    }
  }
  return duydu;
}
static void uyanmaSifirla() { wnN = 0; if (uyanmaHazir && wn->clean) wn->clean(wnVeri); }

#else
#define UYANMA_VAR 0
static bool uyanmaBaslat() { return false; }
static bool uyanmaBesle(const int16_t *, int) { return false; }
static void uyanmaSifirla() {}
static bool uyanmaHazir = false;
#endif
