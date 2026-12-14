# Buddy: a two-legged talking desk robot

**English** | [Türkçe](README.tr.md)

<p align="center">
<img src="docs/robot-front.jpg" height="300"> <img src="docs/robot-sleep.jpg" height="300"> <img src="docs/robot-top.jpg" height="300">
</p>
<p align="center"><i>The real, printed robot: awake, asleep, and the solar panel on top.</i></p>

<p align="center"><b>A ~230 g, 3D-printed robot friend you can talk to, for about the price of a video game.</b></p>

## Why this project is interesting

- 🗣️ **Real conversation on a $10 chip.** An ESP32-S3 handles the wake word on the device and streams audio straight to Gemini. There is no Raspberry Pi and no phone app.
- 🇹🇷🇬🇧 **Bilingual.** Talk in Turkish or English, or ask "what does this mean in English?". It was built as a desk English-practice buddy.
- 🦿 **Engineered, not guessed.** Every body revision is checked in Python: collisions, centre of mass, tipping angles, and servo torque margins from the MG90S torque–speed curve.
- 🧩 **Fully documented**: bill of materials with exact modules, pin maps, perfboard layouts, power wiring, print files and a step-by-step 3D assembly guide.
- 🎮 **Three ways to control it**: voice, any phone browser on the same Wi-Fi, or a PS4 controller through an ESP-NOW bridge.

Buddy is a small biped robot (Otto-style, about 230 g) that stands on a desk. You talk to it in Turkish or English, and it answers with a voice and a face on an OLED screen. It can also be driven from a phone browser or a PS4 controller. The brain is an ESP32-S3. Speech understanding and the voice come from the Google Gemini API. The body is 3D printed in PLA.

> Code comments and most file names are in Turkish. This README explains everything in English.

## Hardware (bill of materials)

| Part | Exact module used | Role |
|---|---|---|
| Main board | **ESP32-S3-DevKitC-1 clone, N16R8** (16 MB flash, 8 MB octal PSRAM, CH343 USB-UART) | Runs everything |
| Microphone | **INMP441** I2S MEMS microphone | Listening, wake word |
| Amplifier | **MAX98357A** I2S class-D amplifier (3 W max, gain pin floating) | Speech output |
| Speaker | 50 mm, 8 Ω, 0.5 W round speaker | Voice |
| Face | **0.96" SSD1306** 128×64 I2C OLED (address 0x3C) | Eyes, mouth, text when TTS quota is used up |
| Servos | 4 × **TowerPro MG90S** metal-gear micro servo (2 hips + 2 ankles) | Walking |
| Distance sensor | **VL53L0X** ToF board ("VL53LXX-V2", I2C) | Table-edge detection |
| IMU | **MPU6050** board (the chip on the clone answers WHO_AM_I = 0x70, MPU6500-compatible) | Tilt / fall detection |
| Touch | **TTP223** capacitive touch pad, glued inside the wall, senses through 2 mm PLA | Pet / wake |
| Battery | 1S **LiPo 3.7 V ~1000 mAh** with JST plug | Power |
| Charger | **TP4056** USB-C module with protection | Charging (use a USB-A to USB-C cable; it ignores C-to-C fast chargers) |
| 5 V supply | small 5 V boost module | Feeds the ESP32 5 V pin |
| Main switch | **IC139 / MTS-1xx** mini toggle switch | On / off |
| Bulk capacitor | 1000 µF 10 V electrolytic on the servo rail | Absorbs servo current spikes |
| Wiring | perfboard with GND / + / signal rails, Dupont jumpers | Distribution |
| Controller bridge (optional) | **ESP32-WROOM-32D** dev board + **Sony DualShock 4** | PS4 controller to robot via ESP-NOW |

The ESP32-S3 has no Classic Bluetooth, so the PS4 controller connects to a separate ESP32-WROOM board (`firmware/kumanda_kopru`), which relays stick and button packets to the robot over **ESP-NOW**.

## How it works

1. **Wake word**: "Hey Buddy" is detected on the device with Espressif **ESP-SR WakeNet** (`wn10_en_heybuddy`). The model is packed into `srmodels.bin` and flashed to a separate `model` partition (`PartitionScheme=esp_sr_16`).
2. **Listening**: after the wake word, the INMP441 records with 300 ms of pre-roll. Recording stops when the nearest speaker is silent for 0.9 s. Clips quieter than 4× the noise floor (TV, 3D printer) are dropped.
3. **Understanding**: the WAV goes straight to **Gemini Flash-Lite** (audio in, JSON out) over a hand-written HTTPS client, because `HTTPClient` fails on large bodies. The JSON holds the reply text, the language, a face expression and optional movement.
4. **Speaking**: if the PC voice server (below) is running on the LAN, it speaks the reply. Otherwise the reply goes to **Gemini TTS** in streaming mode (`streamGenerateContent?alt=sse`, 16-bit PCM at 24 kHz). It plays through the MAX98357A while the OLED mouth follows the volume. The free tier allows only about 10 TTS requests per day per model, so the firmware rotates through four TTS models and remembers which are exhausted that day in NVS. When all are used up, the answer is shown as text on the OLED.
5. **Moving**: four servos run a tilt-and-swing biped gait (min-jerk tilt so the centre of mass is over the ankle, then swing the other leg). The edge sensor and IMU stop the gait near a table edge or when the robot tips.
6. **Control**: the robot serves a small web page on the LAN (`telefon.h`, optional PIN). Any phone on the same network can drive it, with no app needed. The PS4 bridge gives joystick control.

## Gallery

| 3D render (front) | 3D render (inside) |
|---|---|
| ![front](govde/resim/on.png) | ![inside](govde/resim/ic.png) |

| Exterior views | Labelled parts |
|---|---|
| ![views](govde/resim/_dis_hepsi_v7.png) | ![parts](govde/resim/parcalar_etiketli.png) |

| ESP32-S3 pin map | Power wiring |
|---|---|
| ![pins](hesaplar/esp_pin_haritasi_v3.png) | ![power](hesaplar/guc_kablolari.png) |

## Mechanical design

- The body is designed in Python with **manifold3d** (`govde/govde_cad.py`): an open box of 85 × 64.8 × 79.4 mm with 1.0 mm walls and a 14 mm 45° chamfer at the front-bottom edge, a lid with a skirt, legs, feet and panel spacers.
- `govde/kontrol.py` checks every revision: part collisions, total mass and centre of mass, tipping angles, and a walking simulation using the MG90S torque–speed curve. The current version weighs about 233 g with the CoM 70 mm high. The ankle torque margin is about 2.1× for a 0.4 s weight shift.
- The servo horn pockets were tuned with printed test coupons (`kol_deneme.py`). A physical fit beat photo measurements.
- The parts were printed on an **Anycubic Kobra X** with Anycubic Slicer Next, 0.20 mm Standard profile, PLA. Sliced plates are in `govde/*.3mf`. Print and assembly notes are in `govde/BASKI-VE-MONTAJ.md`, with an interactive 3D step-by-step guide in `govde/montaj-rehberi.html`.

## Software

- **Arduino-ESP32 core 3.3.x** for the main firmware (needed for ESP-SR). Older bench tests (`test1`–`test7`) use core 2.0.17.
- Libraries: **Pololu VL53L0X**, **Adafruit GFX** + **Adafruit BusIO** (`GFXcanvas1` for text), ESP-SR, ESP-NOW, a hand-written SSD1306 driver, and **Bluepad32** on the bridge board.
- `robot_ayarlar.h` / `firmware/robot_ana/ayarlar.h`: pins, gait timings, safety limits and calibration (servo directions are saved in NVS).
- `hesaplar/`: physics and layout calculations, pin maps, perfboard drawings, wiring diagrams.
- `ses-sunucusu/`: optional **PC voice server**. It turns reply text into free Turkish speech with **Microsoft edge-tts** (`tr-TR-AhmetNeural`) and streams raw PCM to the robot. The robot finds it with a UDP broadcast on port 8766, and it accepts only private-LAN addresses. If the PC is off, the robot falls back to Gemini TTS, so this server also works around the daily TTS quota.
- `ses_ornekleri/`: sample Gemini voices (Achird, Puck, Sadachbia) at normal and higher pitch.

## Build

1. Copy `firmware/robot_ana/gizli.ornek.h` to `gizli.h` and fill in your Wi-Fi details and Gemini API key. `gizli.h` is in `.gitignore`, so never commit it.
2. Build and upload with `firmware/yukle_robot_ana.sh <PORT>`. It uses `arduino-cli` with FQBN `esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,PartitionScheme=esp_sr_16` and writes `srmodels.bin` too. Adjust the paths at the top of the script to your setup.
3. Serial commands (115200 baud) such as `motor`, `orta` (centre servos), `tara` and `sifirla` help with calibration.

## Status

The electronics are verified on the bench. The wake word, conversation and voice work. Leg calibration and the first walking tests are in progress.

## License

MIT, see [LICENSE](LICENSE). The ESP-SR model belongs to Espressif and is used under its license.
