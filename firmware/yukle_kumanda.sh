#!/usr/bin/env bash
# Kumanda köprüsünü (ESP32 WROOM 32D) Bluepad32 kart paketiyle (D:/arduino_bp32, ayrı klasör) derler ve yükler.
# Kullanım: bash yukle_kumanda.sh COM7   (köprü kartının portu; robot COM5)
set -e
CLI="$LOCALAPPDATA/Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe"
CFG="D:/arduino_bp32/arduino-cli.yaml"
F="esp32-bluepad32:esp32:esp32"
B="D:/arduino_bp32/build_kopru"
PORT="${1:?kopru kartinin portunu yaz, ornek: COM7}"
cd "$(dirname "$0")"
"$CLI" --config-file "$CFG" compile --fqbn "$F" --build-path "$B" kumanda_kopru
"$CLI" --config-file "$CFG" upload -p "$PORT" --fqbn "$F" --input-dir "$B" kumanda_kopru
