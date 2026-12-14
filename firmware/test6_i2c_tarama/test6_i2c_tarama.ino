// Masa robotu - TEST 6: I2C tanı. Hat seviyeleri (bir şey hattı aşağı çekiyor mu), sadece beklenen
// adresleri iki yönde de dener, açılışta amfiden bip çalar (+ hattında elektrik var mı anlamak için).
// Kart ayarı: ESP32S3 Dev Module, PSRAM = OPI PSRAM, Flash 16 MB.
#include <Wire.h>
#include <driver/i2s.h>

void bip() {
  i2s_config_t a = {};
  a.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_TX);
  a.sample_rate = 16000; a.bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT;
  a.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT; a.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  a.dma_buf_count = 4; a.dma_buf_len = 256; a.tx_desc_auto_clear = true;
  i2s_driver_install(I2S_NUM_1, &a, 0, NULL);
  i2s_pin_config_t p = {};
  p.mck_io_num = I2S_PIN_NO_CHANGE; p.bck_io_num = 15; p.ws_io_num = 16; p.data_out_num = 7; p.data_in_num = I2S_PIN_NO_CHANGE;
  i2s_set_pin(I2S_NUM_1, &p);
  static int16_t b[512]; float f = 0;
  for (int k = 0; k < 16; k++) {
    for (int j = 0; j < 256; j++) { int16_t v = 4000 * sinf(f); f += 6.2831853f * 1000 / 16000; b[2 * j] = v; b[2 * j + 1] = v; }
    size_t w; i2s_write(I2S_NUM_1, b, sizeof(b), &w, portMAX_DELAY);
  }
}

const char *seviye(int p) { pinMode(p, INPUT_PULLUP); delay(3); return digitalRead(p) ? "yuksek (normal)" : "ASAGIDA"; }

void dene(const char *ad, int sda, int scl, const uint8_t *adr, int n) {
  for (int bus = 0; bus < 2; bus++) {
    TwoWire &w = bus ? Wire1 : Wire;
    w.end();
    w.begin(sda, scl, 100000);
    w.setTimeOut(20);
    Serial.printf("  %-14s Wire%d SDA=%2d SCL=%2d :", ad, bus, sda, scl);
    int k = 0;
    for (uint8_t a = 8; a < 120; a++) { w.beginTransmission(a); if (w.endTransmission() == 0) { Serial.printf(" 0x%02X", a); k++; } }
    Serial.println(k ? "  <- BIR SEY CEVAP VERDI" : " yok");
    w.end();
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println("\n=== TEST 6: I2C tani ===");
  bip();
  Serial.println("Amfiden 1 sn bip calindi: duyduysan + hattinda elektrik var.");
}

void loop() {
  Wire1.end();
  Serial.printf("\nHat seviyeleri: 17(hareket SDA) %s | 18(hareket SCL) %s | 39(kenar SDA) %s | 40(kenar SCL) %s\n",
                seviye(17), seviye(18), seviye(39), seviye(40));
  const uint8_t h[] = {0x68, 0x69}, k[] = {0x29};
  dene("hareket", 17, 18, h, 2);
  dene("hareket TERS", 18, 17, h, 2);
  dene("kenar", 39, 40, k, 1);
  dene("kenar TERS", 40, 39, k, 1);
  delay(3000);
}
