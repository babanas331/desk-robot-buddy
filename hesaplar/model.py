# Parametric layout of the desk robot (mm, grams). x: left(-)/right(+), y: back(-)/front(+), z: up from the table.
import math

PLA = 1.24e-3  # g/mm3
CHAMFER = 14.0

def shell_mass(W, D, H, t_side, t_floor, chamfer=CHAMFER):
    # extruded side profile (y,z) with a chamfer at the front-bottom edge, extruded along x (width W)
    prof_area = D*H - chamfer**2/2
    bottom = D - chamfer
    perim_parts = dict(bottom=bottom, chamfer=chamfer*math.sqrt(2), front=H-chamfer, top=D, back=H)
    perim = sum(perim_parts.values())
    area = 2*prof_area + perim*W
    vol = area*t_side + bottom*W*(t_floor - t_side)
    return vol*PLA, area

def leg_mass():
    # open frame around the ankle servo: 4 walls 1.2 mm, 18 x 34 footprint, 35 tall, 20 % openings, + 1.5 mm top plate
    walls = 2*(18+34)*35*1.2*0.8
    top = 18*34*1.5
    return (walls+top)*PLA

def foot_mass():
    # 46 x 30 x 6 plate: 0.6 mm skins top/bottom, 0.8 mm perimeter, 20 % infill inside
    skins = 2*46*30*0.6
    perim = 2*(46+30)*6*0.8
    inner = 46*30*6 - skins - perim
    return (skins+perim+0.2*inner)*PLA

def box(name, cx, cy, cz, sx, sy, sz, mass, group, label, inside=True, src="tahmin"):
    return dict(name=name, label=label, cx=cx, cy=cy, cz=cz, sx=sx, sy=sy, sz=sz, mass=mass, group=group,
                inside=inside, optional=False, src=src)

def layout_son():
    # final layout after the full check: smaller thin-wall body, feet moved back, TP4056 USB-C out the right wall,
    # touch/IMU re-placed, OLED header at the bottom, mic lowered, panel switch on the back wall, panel on posts
    W, D, H, ts, tf = 75.0, 58.8, 61.4, 1.0, 1.6
    z0 = 42.0
    BODY = dict(x0=-W/2, x1=W/2, y0=-D/2, y1=D/2, z0=z0, z1=z0+H)
    IN = dict(x0=-W/2+ts, x1=W/2-ts, y0=-D/2+ts, y1=D/2-ts, z0=z0+tf, z1=z0+H-ts)
    sm, area = shell_mass(W, D, H, ts, tf)
    P = []
    for s, side in ((-1, "sol"), (1, "sağ")):
        P.append(box(f"foot_{side}", s*21, -2, 3, 30, 46, 6, foot_mass(), "pla", f"Ayak ({side})", inside=False, src="hesap: 46x30x6, %20 dolgu"))
        P.append(box(f"leg_{side}", s*21, 0, 24.5, 18, 34, 35, leg_mass(), "pla", f"Bacak ({side})", inside=False, src="hesap: açık çerçeve 1,2 mm"))
        P.append(box(f"ankle_{side}", s*21, 0, 22.5, 12.2, 28.5, 22.8, 13.9, "servo", f"Bilek servosu MG90S ({side})", inside=False, src="üretici: 13,4 g + kol"))
        P.append(box(f"hip_{side}", s*18, -2, 52.6, 12.2, 22.8, 18, 13.9, "servo", f"Kalça servosu MG90S ({side})", src="üretici: 13,4 g + kol"))
    P.append(box("shell", 0, 0, z0+H/2, W, D, H, sm+6.0, "pla", "Gövde kabuğu ve tutucular", inside=False,
                 src=f"hesap: kabuk {sm:.1f} g + tutucular 6 g"))
    P.append(box("panel", 0, 0, z0+H+3+1.5, 66, 66, 3, 12.5, "power", "Güneş paneli (şapka, 3 mm ayaklar üstünde)", inside=False, src="tahmin 10–15 g + 4 ayak 0,5 g"))
    P.append(box("battery", 0, -24.6, 61.4, 65, 7, 35, 28.45, "power", "LiPo 950 mAh (dik, arka duvarda)", src="mağaza: 28,45 g"))
    P.append(box("perf", 0, -3, 57.0, 22, 34, 26, 6.0, "power", "Pertinaks 22×34, 22 pin, 1000 µF, fişler", src="hesap: pertinaks + 22 pin"))
    P.append(box("esp", 0, 7.5, 98.4, 69, 25.4, 4.8, 12, "brain", "ESP32-S3 kartı (pinler aşağıda)", src="tahmin 10–14 g"))
    P.append(box("esp_jump_b", 0, -3.9, 84.0, 58, 4, 24, 3, "wire", "ESP32 kabloları (J1, arka sıra)", src="hesap: kablo ~0,5 g"))
    P.append(box("esp_jump_f", 0, 18.9, 84.0, 58, 4, 24, 3, "wire", "ESP32 kabloları (J3, ön sıra)", src="hesap: kablo ~0,5 g"))
    P.append(box("oled", 0, IN["y1"]-2, 86.0, 27.3, 4, 27.8, 3, "face", "OLED ekran (yüz, pinleri altta)", src="tahmin"))
    P.append(box("speaker", IN["x0"]+2.5, 2, 63, 5, 20, 30, 5, "sound", "Hoparlör (sol yan, kulak)", src="tahmin"))
    P.append(box("amp", IN["x0"]+1.5, -17.5, 72.5, 3, 18, 19, 3, "sound", "Amfi MAX98357", src="mağaza: ≈3 g"))
    P.append(box("mic", -27, IN["y1"]-1.5, 72.0, 14, 3, 14, 1.5, "sound", "Mikrofon INMP441", src="tahmin"))
    P.append(box("tp4056", 22.5, IN["y0"]+2.5, 92.5, 28, 5, 17, 2, "power", "TP4056 şarj (USB-C sağ yandan)", src="tahmin"))
    P.append(box("boost", -22, IN["y0"]+4, 92, 26, 8, 18, 4.5, "power", "5 V modülü", src="tahmin"))
    P.append(box("sw_main", IN["x1"]-5, -16, 64, 10, 8, 13, 5, "power", "Ana anahtar (sağ yan)", src="tahmin"))
    P.append(box("sw_panel", 0, IN["y0"]+3.5, 91.5, 6, 7, 7, 0.8, "power", "Panel anahtarı (arka)", src="tahmin"))
    P.append(box("tof", 0, 22.6, 49.8, 25, 11, 11, 2, "opt", "Kenar sensörü VL53L0X (ön alt pahın arkası, 45° aşağı)", src="tahmin, kart 25x15,6"))
    P.append(box("imu", IN["x1"]-1.5, 8, 84.5, 3, 16, 21, 2.1, "opt", "Hareket sensörü MPU6050 (sağ iç duvar, ön)", src="tahmin"))
    P.append(box("touch", IN["x1"]-1, -14, 87.5, 2, 16, 29, 1.2, "opt", "Dokunma sensörü TTP223 (sağ yan, üst orta)", src="tahmin, kart 29x16"))
    P.append(box("misc", 0, 0, 75, 1, 1, 1, 15.5, "misc", "Diğer kablolar, lehim, vida, silikon", src="hesap: 18 kablo x 0,5 + lehim 1,5 + vida 3 + silikon 2"))
    # Dupont plug housings sticking into the body (collision check only, not drawn)
    PL = [("plug_oled", 0, 17.4, 74.5, 10.2, 14, 2.6), ("plug_mic_top", -27, 18.4, 77.5, 7.6, 14, 2.6),
          ("plug_mic_bot", -27, 18.4, 66.5, 7.6, 14, 2.6), ("plug_amp", -26.5, -17.5, 80.7, 14, 18, 2.6),
          ("plug_imu", 26.5, 1.3, 84.5, 14, 2.6, 20.3), ("plug_touch", 27.5, -14, 74.0, 14, 7.6, 2.6),
          ("plug_tof", 0, 22, 55, 18, 6, 6)]
    plugs = [dict(name=n, cx=a, cy=b, cz=c, sx=d, sy=e, sz=f) for n, a, b, c, d, e, f in PL]
    return dict(variant="son", BODY=BODY, IN=IN, W=W, D=D, H=H, t_side=ts, t_floor=tf, shell_area=area, parts=P, plugs=plugs)

def layout(variant):
    if variant == "son":
        return layout_son()
    if variant == "eski":
        W, D, H, ts, tf = 76.0, 60.0, 70.0, 1.6, 1.6
        oled_z, mic_z, touch_z = 96.0, 100.0, 90.0
    else:  # "yeni": thinner walls (two perimeters), face lowered, 8.6 mm less height
        W, D, H, ts, tf = 75.0, 58.8, 61.4, 1.0, 1.6
        oled_z, mic_z, touch_z = 86.0, 93.0, 87.5
    z0 = 42.0
    BODY = dict(x0=-W/2, x1=W/2, y0=-D/2, y1=D/2, z0=z0, z1=z0+H)
    IN = dict(x0=-W/2+ts, x1=W/2-ts, y0=-D/2+ts, y1=D/2-ts, z0=z0+tf, z1=z0+H-ts)
    xr = IN["x1"]  # inner right wall
    xl = IN["x0"]
    sm, area = shell_mass(W, D, H, ts, tf)
    P = []
    for s, side in ((-1, "sol"), (1, "sağ")):
        P.append(box(f"foot_{side}", s*21, 4, 3, 30, 46, 6, foot_mass(), "pla", f"Ayak ({side})", inside=False, src="hesap: 46x30x6, %20 dolgu"))
        P.append(box(f"leg_{side}", s*21, 0, 24.5, 18, 34, 35, leg_mass(), "pla", f"Bacak ({side})", inside=False, src="hesap: açık çerçeve 1,2 mm"))
        P.append(box(f"ankle_{side}", s*21, 0, 22.5, 12.2, 28.5, 22.8, 13.9, "servo", f"Bilek servosu MG90S ({side})", inside=False, src="üretici: 13,4 g + kol"))
        P.append(box(f"hip_{side}", s*18, -2, 52.6, 12.2, 22.8, 18, 13.9, "servo", f"Kalça servosu MG90S ({side})", src="üretici: 13,4 g + kol"))
    P.append(box("shell", 0, 0, z0+H/2, W, D, H, sm+6.0, "pla", "Gövde kabuğu ve tutucular", inside=False,
                 src=f"hesap: kabuk {sm:.1f} g + tutucular 6 g"))
    P.append(box("panel", 0, 0, z0+H+1.5, 66, 66, 3, 12, "power", "Güneş paneli (şapka)", inside=False, src="tahmin 10–15 g"))
    P.append(box("battery", 0, -24.6, 61.4, 65, 7, 35, 28.45, "power", "LiPo 950 mAh (dik, arka duvarda)", src="mağaza: 28,45 g"))
    P.append(box("perf", 0, -3, 57.0, 22, 34, 26, 6.0, "power", "Pertinaks, 24 pin, 1000 µF, fişler", src="hesap: 22x34 pertinaks + 24 pin"))
    P.append(box("esp", 0, 7.5, 98.4, 69, 25.4, 4.8, 12, "brain", "ESP32-S3 kartı (pinler aşağıda)", src="tahmin 10–14 g"))
    P.append(box("esp_jump_b", 0, -3.9, 84.0, 58, 4, 24, 3, "wire", "ESP32 kabloları (J1, arka sıra)", src="hesap: kablo ~0,5 g"))
    P.append(box("esp_jump_f", 0, 18.9, 84.0, 58, 4, 24, 3, "wire", "ESP32 kabloları (J3, ön sıra)", src="hesap: kablo ~0,5 g"))
    P.append(box("oled", 0, IN["y1"]-2, oled_z, 27.3, 4, 27.8, 3, "face", "OLED ekran (yüz)", src="tahmin"))
    P.append(box("speaker", xl+2.5, 2, 63, 5, 20, 30, 5, "sound", "Hoparlör (sol yan, kulak)", src="tahmin"))
    P.append(box("amp", xl+1.5, -17.5, 71.5, 3, 18, 19, 3, "sound", "Amfi MAX98357", src="mağaza: ≈3 g"))
    P.append(box("mic", -27, IN["y1"]-1.5, mic_z, 14, 3, 14, 1.5, "sound", "Mikrofon INMP441", src="tahmin"))
    P.append(box("tp4056", 20, IN["y0"]+2.5, 92, 28, 5, 17, 2, "power", "TP4056 şarj (USB-C arkadan)", src="tahmin"))
    P.append(box("boost", -22, IN["y0"]+4, 92, 26, 8, 18, 4.5, "power", "5 V modülü", src="tahmin"))
    P.append(box("sw_main", xr-5, -10, 66, 10, 8, 13, 5, "power", "Ana anahtar (sağ yan)", src="tahmin"))
    P.append(box("sw_panel", xr-3, 3, 66, 6, 7, 7, 0.8, "power", "Panel anahtarı (sağ yan)", src="tahmin"))
    P.append(box("tof", 0, 22.6, 49.8, 25, 11, 11, 2, "opt", "Kenar sensörü VL53L0X (ön alt pahın arkası, 45° aşağı)", src="tahmin, kart 25x15,6"))
    P.append(box("imu", xr-1, 0, 84, 2, 21, 16, 2.1, "opt", "Hareket sensörü MPU6050 (sağ iç duvar)", src="tahmin"))
    P.append(box("touch", xr-1, -19, touch_z, 2, 16, 29, 1.2, "opt", "Dokunma sensörü TTP223 (sağ yan, arka üst)", src="tahmin, kart 29x16"))
    P.append(box("misc", 0, 0, 75, 1, 1, 1, 15.5, "misc", "Diğer kablolar, lehim, vida, silikon", src="hesap: 18 kablo x 0,5 + lehim 1,5 + vida 3 + silikon 2"))
    return dict(variant=variant, BODY=BODY, IN=IN, W=W, D=D, H=H, t_side=ts, t_floor=tf, shell_area=area, parts=P)
