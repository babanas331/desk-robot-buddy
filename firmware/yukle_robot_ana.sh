#!/usr/bin/env bash
# robot_ana'yı YENİ çekirdekle (Arduino-ESP32 3.3.13, D:/arduino3 ayrı klasörde) derler ve yükler.
# "Hey Buddy" modeli (srmodels.bin) "model" bölümüne (0xC10000) birlikte yazılır.
# Eski testler (test1..test7) hâlâ eski 2.0.17 çekirdekle derlenir; diğer projeler etkilenmez.
set -e
CLI="$LOCALAPPDATA/Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe"
CFG="D:/arduino3/arduino-cli.yaml"
F="esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,PartitionScheme=esp_sr_16"
B="D:/arduino3/build_robot"
PORT="${1:-COM5}"
cd "$(dirname "$0")"
"$CLI" --config-file "$CFG" compile --fqbn "$F" --library "D:/Belgeler/Arduino/libraries/VL53L0X" --library "D:/Belgeler/Arduino/libraries/Adafruit_GFX_Library" --library "D:/Belgeler/Arduino/libraries/Adafruit_BusIO" --build-path "$B" robot_ana
cp D:/arduino3/sr_paket/srmodels.bin "$B/srmodels.bin"   # wn10_en_heybuddy (esp-sr/model/pack_model.py ile paketlendi)
"$CLI" --config-file "$CFG" upload -p "$PORT" --fqbn "$F" --input-dir "$B" robot_ana
