// Masa robotu - TEST 7: amfi sesi. DIN / BCLK / LRC kabloları karışmış olabilir diye 7, 15, 16 pinlerini
// 6 farklı sırayla dener, her birinde bip çalar. Ekranda kaçıncı denemede olduğu nokta sayısıyla görünür.
// Servolara sinyal gönderilmez (vızıldamaz). Kart ayarı: ESP32S3 Dev Module, PSRAM = OPI PSRAM, Flash 16 MB.
#include <Wire.h>
#include <driver/i2s.h>

const bool EKRAN_TERS = true;
uint8_t oledAdr = 0, fb[1024];
void oledKomut(uint8_t c) { Wire.beginTransmission(oledAdr); Wire.write(0x00); Wire.write(c); Wire.endTransmission(); }
void oledBaslat() {
  const uint8_t k[] = {0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0x8D, 0x14, 0x20, 0x00,
                       (uint8_t)(EKRAN_TERS ? 0xA0 : 0xA1), (uint8_t)(EKRAN_TERS ? 0xC0 : 0xC8),
                       0xDA, 0x12, 0x81, 0xCF, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF};
  for (uint8_t c : k) oledKomut(c);
}
void oledGoster() {
  if (!oledAdr) return;
  oledKomut(0x21); oledKomut(0); oledKomut(127); oledKomut(0x22); oledKomut(0); oledKomut(7);
  for (int i = 0; i < 1024; i += 16) { Wire.beginTransmission(oledAdr); Wire.write(0x40); Wire.write(fb + i, 16); Wire.endTransmission(); }
}
void nokta(int x, int y) { if (x >= 0 && x < 128 && y >= 0 && y < 64) fb[x + (y / 8) * 128] |= 1 << (y & 7); }
void daire(int cx, int cy, int r) { for (int y = -r; y <= r; y++) for (int x = -r; x <= r; x++) if (x * x + y * y <= r * r) nokta(cx + x, cy + y); }

const int SIRA[6][3] = {{7, 15, 16}, {7, 16, 15}, {15, 7, 16}, {15, 16, 7}, {16, 7, 15}, {16, 15, 7}};   // DIN, BCLK, LRC

void cal(int din, int bclk, int lrc) {
  i2s_config_t a = {};
  a.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_TX);
  a.sample_rate = 16000; a.bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT;
  a.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT; a.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  a.dma_buf_count = 4; a.dma_buf_len = 256; a.tx_desc_auto_clear = true;
  i2s_driver_install(I2S_NUM_1, &a, 0, NULL);
  i2s_pin_config_t p = {};
  p.mck_io_num = I2S_PIN_NO_CHANGE; p.bck_io_num = bclk; p.ws_io_num = lrc; p.data_out_num = din; p.data_in_num = I2S_PIN_NO_CHANGE;
  i2s_set_pin(I2S_NUM_1, &p);
  static int16_t b[512]; float f = 0;
  for (int k = 0; k < 40; k++) {                       // ~0,6 sn
    for (int j = 0; j < 256; j++) { int16_t v = 9000 * sinf(f); f += 6.2831853f * 700 / 16000; b[2 * j] = v; b[2 * j + 1] = v; }
    size_t w; i2s_write(I2S_NUM_1, b, sizeof(b), &w, portMAX_DELAY);
  }
  delay(100);
  i2s_driver_uninstall(I2S_NUM_1);
  for (int pin : {din, bclk, lrc}) { pinMode(pin, OUTPUT); digitalWrite(pin, LOW); }
}

void setup() {
  Serial.begin(115200);
  delay(1200);
  Wire.begin(41, 42, 400000);
  for (uint8_t a : {0x3C, 0x3D}) { Wire.beginTransmission(a); if (Wire.endTransmission() == 0) { oledAdr = a; break; } }
  if (oledAdr) oledBaslat();
  Serial.println("\n=== TEST 7: amfi, 6 kablo sirasi ===");
}

void loop() {
  for (int i = 0; i < 6; i++) {
    memset(fb, 0, sizeof(fb));
    for (int k = 0; k <= i; k++) daire(14 + k * 20, 32, 7);   // ekranda deneme numarası kadar nokta
    oledGoster();
    Serial.printf("Deneme %d: DIN=%d BCLK=%d LRC=%d\n", i + 1, SIRA[i][0], SIRA[i][1], SIRA[i][2]);
    cal(SIRA[i][0], SIRA[i][1], SIRA[i][2]);
    delay(1200);
  }
  delay(2000);
}
