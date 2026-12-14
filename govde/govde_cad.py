# -*- coding: utf-8 -*-
"""Masa robotu: 3B yazıcıda basılacak dış parçalar.

Parçalar: gövde, kapak, sağ/sol bacak, sağ/sol ayak, 4 panel ayağı, deneme parçası.
Birim mm. Dünya ekseni: x sağ, y ön, z yukarı, z = 0 masa. Sağ taraf çizilir, sol taraf x'e göre aynalanır.

Ölçü kaynakları (19 Kasım 2026'da tekrar kontrol edildi):
- MG90S: TowerPro çizimi 22,5 x 12 gövde, kulak ucu ucu 32,5, alttan kulağa 21; mağazalar 23 x 12(,2) x 29.
  Kulak kalınlığı, mil konumu, kol ölçüsü üreticiye göre değişiyor -> yuvalar boşluklu, kol yuvaları uçları açık.
- ESP32-S3-DevKitC-1 (Robiz): ~63,5 x 28, iki USB-C. Espressif/ESPboards başka boy veriyor (62,7-70) -> çentik geniş.
- OLED (Robotistan): 27 x 27 x 4,1, pin sırası GND VCC SCL SDA.
- Pil (Robotistan): 65 x 35 x 7, 28,45 g, kablo 7,6 cm. TP4056 Type-C (Robiz): ~28 x 17 x 4.
- 5 V modülü (Robotistan): 26 x 18 (USB hariç). Hoparlör (Robiz): 20 x 30 x 4. INMP441 (Robiz): ~14 mm yuvarlak.
- Güneş paneli: başlık 60 x 60, açıklama 66 x 66 -> panel ayakları ikisine de uyuyor.
"""
import json, math, os
import numpy as np
import manifold3d as mf
import trimesh

M = mf.Manifold
CS = mf.CrossSection
HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.join(HERE, "stl")
SEG = 64

# ------------------------------------------------------------------ MG90S modeli (nominal + belirsizlik)
SV = dict(L=22.8, W=12.2, SH=5.9, TAB=32.5, TABT=2.5, HOLE=27.8, BOT=21.0, TOP=2.0, BOSS_R=5.9)
UCEN = SV["L"]/2 - SV["SH"]          # gövde merkezi milden 5,5 mm
UC = 0.5                             # mil konumu / kulak ucu belirsizliği
CL = 0.3                             # gövde çevresinde boşluk (her yan)
D_NOM, D_MIN, D_MAX = 9.0, 6.5, 12.0 # kulağın mil tarafı yüzü -> kolun dış yüzü

# ------------------------------------------------------------------ yerleşim
W, D, H = 85.0, 64.8, 79.4          # 21 Kasım: kablolar sığsın diye büyütüldü (eski 75 x 58,8 x 61,4)
TS, TF, CH = 1.0, 1.6, 14.0
HX, HY = 19.4, -6.0                  # kalça milleri (±HX, HY)
AXX, AXZ = 21.0, 15.5                # bilek ekseni (±AXX, z)
YT = 10.8                            # bilek servosu kulak yüzü (y)
PAD = 2.0                            # kalça kulak altlığı
PLATE_BOT = AXZ + UCEN + SV["TAB"]/2 + UC + 0.5     # bacak üst plakasının altı (38,25)
HORN_PLANE = PLATE_BOT + 1.2                        # kalça kolunun dış yüzü (39,45)
LEG_TOP = HORN_PLANE + 1.8                          # 41,25
Z_HTAB = HORN_PLANE + D_NOM                         # kalça servosu kulak yüzü (48,45)
Z0 = Z_HTAB - PAD - TF                              # gövde altı (44,85)
ZF = Z0 + TF                                        # iç taban (46,45)
ZT = Z0 + H                                         # duvar üstü = kapak altı (106,25)
X1, Y1 = W/2, D/2
XI, YI = X1 - TS, Y1 - TS
DX = XI - 36.5                       # sağ/sol duvara yaslı parçaların eski yerinden kayması
FACE_DZ = 6.0                        # ekran ve mikrofon yüzün ortasına gelsin diye yukarı
FOOT = dict(x0=6.0, x1=36.0, y0=-25.0, y1=21.0)     # sağ ayak (nominal kol mesafesinde)
SOLE = 1.8                                          # bacak altında ayak tabanı kalınlığı
R_LEG = 12.6                                        # bacağın eksen altındaki kısmı bu yarıçapın içinde kalır

def chamfer_in_z(y):   # pahın iç yüzeyi
    return Z0 + (y - (Y1 - CH)) + math.sqrt(2)*TS

# ------------------------------------------------------------------ yardımcılar
def ccw(pts):
    a = sum(pts[i][0]*pts[(i+1) % len(pts)][1] - pts[(i+1) % len(pts)][0]*pts[i][1] for i in range(len(pts)))
    return pts if a > 0 else pts[::-1]

def box(x0, x1, y0, y1, z0, z1):
    return M.cube([x1-x0, y1-y0, z1-z0]).translate([x0, y0, z0])

def cyl_z(cx, cy, z0, z1, r, n=SEG):
    return M.cylinder(z1-z0, r, r, n).translate([cx, cy, z0])

def cyl_y(cx, cz, y0, y1, r, n=SEG):
    return M.cylinder(y1-y0, r, r, n).rotate([-90, 0, 0]).translate([cx, y0, cz])

def cyl_x(cy, cz, x0, x1, r, n=SEG):
    return M.cylinder(x1-x0, r, r, n).rotate([0, 90, 0]).translate([x0, cy, cz])

def ext_xy(pts, z0, z1):          # çokgen (x,y), z boyunca
    return M.extrude(CS([ccw(pts)]), z1-z0).translate([0, 0, z0])

def ext_yz(pts, x0, x1):          # çokgen (y,z), x boyunca
    return M.extrude(CS([ccw(pts)]), x1-x0).transform([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]])

def ext_xz(pts, y0, y1):          # çokgen (x,z), y boyunca
    return M.extrude(CS([ccw(pts)]), y1-y0).transform([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0]])

def circle_pts(cx, cy, r, n=SEG, a0=0.0, a1=2*math.pi):
    return [(cx + r*math.cos(a0 + (a1-a0)*i/n), cy + r*math.sin(a0 + (a1-a0)*i/n)) for i in range(n)]

def rrect(x0, x1, y0, y1, r, n=12):
    r = min(r, (x1-x0)/2 - 1e-3, (y1-y0)/2 - 1e-3)
    pts = []
    for cx, cy, a in ((x1-r, y1-r, 0), (x0+r, y1-r, 90), (x0+r, y0+r, 180), (x1-r, y0+r, 270)):
        for i in range(n+1):
            t = math.radians(a + 90*i/n); pts.append((cx + r*math.cos(t), cy + r*math.sin(t)))
    return pts

def union(parts):
    parts = [p for p in parts if p is not None]
    return M.batch_boolean(parts, mf.OpType.Add) if len(parts) > 1 else parts[0]

def mirror_x(m):
    return m.mirror([1, 0, 0])

# 21 Kasım: kolun gerçek ölçüsü (fotoğraftan, 1 TL ile): boy 36,5, göbek yanı ~6,4 genişlik, uçta ~4,1 (doğrusal daralıyor),
# göbek halkası ~7,5. Eski yuva göbek yanında dardı (6,2) -> kol oturmuyordu. Vida başı 4,5 mm -> eski 5 mm delikten zor geçiyordu.
HORN_W0, HORN_K, HORN_CL = 7.1, 0.18, 0.3   # kol genişliği = W0 - K*mesafe ; yuva her yandan CL boşluklu
HUB_R = 3.8 + 0.15                          # göbek dairesi: v1 (Ø7,6) + KOL_EK
SCREW_R = 3.25                              # (eski) vida başı deliği: baş içinden geçip bacağı tutmadı, kullanılmıyor
# 21 Kasım gece: vida başı (4,5 mm) tabanı sıkıştırmalı -> sadece gövdesi geçsin. Vida 6,5 mm: taban 0,9 + kol ~1,3 + milde 3+ mm.
SCREW_SHANK_R = 1.3                         # vida gövdesi deliği (Ø2,6)
SCREW_HEAD_R, SCREW_CB = 3.0, 0.3           # alttan Ø6, 0,3 mm havşa: başın oturduğu taban 0,9 mm kalır
DRIVER_R = 3.5                              # alt çubukta tornavida deliği (Ø7), bilek motoru takılmadan önce kullanılır
# 22 Kasım: v3'teki (ölçüme göre çizilen) yuvaya kol oturmadı. Kullanıcı ilk bacağın (v1) yuvasını ısıtıp biraz
# genişletince tam oturdu -> v1 şekli (göbek yanı 6,2, 16 mm'de 4,6, göbek Ø7,6) + her yanda KOL_EK.
KOL_EK = 0.15
def horn_hw(u):
    u = abs(u)
    if u <= 3.8: w = 3.1
    elif u >= 16.0: w = 2.3
    else: w = 3.1 + (2.3 - 3.1) * (u - 3.8) / (16.0 - 3.8)
    return w + KOL_EK

def horn_slot(length_neg, length_pos, n=24, extra=0.0):
    """Çift kol yuvası (2B, eksen boyunca +u yönü): göbek dairesi + uçlara doğru daralan kanal (uçlar açık)."""
    us = np.linspace(-length_neg, length_pos, n*2)
    top = [(u, horn_hw(u) + extra) for u in us]
    bot = [(u, -horn_hw(u) - extra) for u in us[::-1]]
    slot = CS([ccw(top + bot)])
    hub = CS([ccw(circle_pts(0, 0, HUB_R + extra))])
    return slot + hub

# ------------------------------------------------------------------ servo modeli (çakışma kontrolü için)
def servo_local(d=D_NOM, horn="none", horn_dir=0.0):
    """MG90S, yerel eksen: u = gövde boyu (uzak uç +), w = en, s = mil yönü. s = 0 kulağın mil tarafı yüzü."""
    L, Wd, SH = SV["L"], SV["W"], SV["SH"]
    case = box(-SH, L-SH, -Wd/2, Wd/2, -SV["BOT"], SV["TOP"])
    tabs = box(UCEN - SV["TAB"]/2, UCEN + SV["TAB"]/2, -Wd/2, Wd/2, -SV["TABT"], 0)
    boss = M.cylinder(d - 4.4 - SV["TOP"], SV["BOSS_R"], SV["BOSS_R"], SEG).translate([0, 0, SV["TOP"]])
    hub = M.cylinder(4.2, 3.5, 3.5, SEG).translate([0, 0, d - 4.2])
    parts = [case, tabs, boss, hub]
    if horn == "double":
        parts.append(box(-17, 17, -2.6, 2.6, d - 1.5, d).rotate([0, 0, horn_dir]))
    elif horn == "single":
        parts.append(box(0, 19, -2.6, 2.6, d - 1.5, d).rotate([0, 0, horn_dir]))
    return union(parts)

def place(m_local, origin, u, w, s):
    """Yerel (u,w,s) -> dünya. u, w, s birim vektörler (sağ el)."""
    R = np.array([u, w, s], dtype=float).T
    T = np.hstack([R, np.array(origin, dtype=float).reshape(3, 1)])
    return m_local.transform(T.tolist())

def hip_servo(side=1, d=D_NOM):
    # ters takılı (mil aşağı), uzak uç öne: u -> +y, w -> x, s -> -z ; kulak yüzü Z_HTAB'de, kol x boyunca
    m = place(servo_local(d, "double", 90.0), (HX, HY, Z_HTAB), (0, 1, 0), (1, 0, 0), (0, 0, -1))
    return m if side > 0 else mirror_x(m)

def ankle_servo(side=1, d=D_NOM):
    # bacakta: u -> +z (uzak uç yukarı), w -> x, s -> +y (mil öne); tek kol yukarı
    m = place(servo_local(d, "single", 0.0), (AXX, YT, AXZ), (0, 0, 1), (1, 0, 0), (0, 1, 0))
    return m if side > 0 else mirror_x(m)

# ------------------------------------------------------------------ GÖVDE
def govde():
    out_pf = [(-Y1, Z0), (Y1 - CH, Z0), (Y1, Z0 + CH), (Y1, ZT), (-Y1, ZT)]
    yc0 = (Y1 - CH) + TF - math.sqrt(2)*TS
    zc1 = Z0 + (YI - (Y1 - CH)) + math.sqrt(2)*TS
    in_pf = [(-YI, ZF), (yc0, ZF), (YI, zc1), (YI, ZT + 1), (-YI, ZT + 1)]
    shell = ext_yz(out_pf, -X1, X1) - ext_yz(in_pf, -XI, XI)

    add, cut = [], []
    for s in (1, -1):
        def X(a, b):   # sağdaki x aralığını tarafa göre çevir
            return (a, b) if s > 0 else (-b, -a)
        # --- kalça servosu: taban deliği, kulak altlıkları, vida kılavuzları
        hx0, hx1 = X(HX - SV["W"]/2 - CL, HX + SV["W"]/2 + CL)
        hy0 = HY - SV["SH"] - UC - CL
        hy1 = HY + SV["L"] - SV["SH"] + UC + CL
        ty0 = HY + UCEN - SV["TAB"]/2 - UC - CL
        ty1 = HY + UCEN + SV["TAB"]/2 + UC + CL
        cut.append(box(hx0, hx1, hy0, hy1, Z0 - 1, ZF + 0.01))
        add.append(box(hx0, hx1, ty0, hy0, ZF - 0.01, ZF + PAD))
        add.append(box(hx0, hx1, hy1, ty1, ZF - 0.01, ZF + PAD))
        for yy in (HY + UCEN - SV["HOLE"]/2, HY + UCEN + SV["HOLE"]/2):
            cut.append(ext_xy(rrect(s*HX - 0.8, s*HX + 0.8, yy - 1.4, yy + 1.4, 0.8), Z0 - 1, ZF + PAD + 1))
        # --- bilek servosu kablosu için taban yarığı
        cx0, cx1 = X(27.0, 33.0)
        cut.append(ext_xy(rrect(cx0, cx1, -8.0, 6.0, 1.5), Z0 - 1, ZF + 0.5))
        # --- pil tutucu: yan dolgu + ön dudak (12 mm yüksek)
        a0, a1 = X(33.0, XI + 0.01); add.append(box(a0, a1, -YI - 0.01, -YI + 7.8, ZF - 0.01, ZF + 12))
        a0, a1 = X(28.0, XI + 0.01); add.append(box(a0, a1, -YI + 7.8, -YI + 9.0, ZF - 0.01, ZF + 12))

    # --- TP4056 (arka sağ, kart arka duvara paralel, 3,5 mm hava boşluğu, USB-C sağ duvardan)
    TPZ = 87.0
    for x0 in (10.0 + DX, 30.0 + DX):
        add.append(box(x0, x0 + 1.2, -YI - 0.01, -YI + 3.5, TPZ, ZT - 2.5))
    for x0 in (9.0 + DX, 29.0 + DX):   # kartın alt kenarı için 45° takoz
        add.append(ext_yz([(-YI - 0.01, TPZ - 5.0), (-YI - 0.01, TPZ), (-YI + 5.0, TPZ)], x0, x0 + 4.0))
    tp_usb = (-YI + 3.5 + 1.2 + 1.6, TPZ + 8.5)       # (y, z) = (-22,1, 95,5)
    cut.append(ext_yz(rrect(tp_usb[0] - 6.25, tp_usb[0] + 6.25, tp_usb[1] - 3.5, tp_usb[1] + 3.5, 2.0), XI - 0.5, X1 + 0.5))
    for zc in (90.0, 93.5, 97.0, 100.5):  # arka duvar havalandırma
        cut.append(ext_xz(rrect(13.0 + DX, 28.0 + DX, zc - 0.9, zc + 0.9, 0.9), -Y1 - 0.5, -YI + 0.5))
    # --- 5 V modülü (arka sol) için 45° takoz ray
    add.append(ext_yz([(-YI - 0.01, 82.0), (-YI - 0.01, 86.0), (-YI + 4.0, 86.0)], -12.0, -5.0))   # amfi fişine değmesin diye kısa
    # --- panel anahtarı (arka, x=4): mil deliği + üst/alt tutucu
    SWX, SWZ = 4.0, 95.0
    cut.append(cyl_y(SWX, SWZ, -Y1 - 0.5, -YI + 0.5, 2.2))
    add.append(ext_yz([(-YI - 0.01, SWZ - 3.8 - 5.0), (-YI - 0.01, SWZ - 3.8), (-YI + 3.0, SWZ - 3.8), (-YI + 3.0, SWZ - 3.8 - 2.0)], SWX - 4.0, SWX + 4.0))
    add.append(box(SWX - 4.0, SWX + 4.0, -YI - 0.01, -YI + 3.0, SWZ + 3.8, SWZ + 5.8))
    # --- ana anahtar (sağ duvar)
    MSY, MSZ = -15.0, 66.85
    cut.append(cyl_x(MSY, MSZ, XI - 0.5, X1 + 0.5, 3.2))
    # --- dokunma işareti (sağ dış yüz, 0,4 mm oyuk halka)
    TCY, TCZ = 6.5, 66.0
    ring = CS([ccw(circle_pts(TCY, TCZ, 7.0))]) - CS([ccw(circle_pts(TCY, TCZ, 6.0))])
    cut.append(M.extrude(ring, 1.0).transform([[0, 0, 1, X1 - 0.4], [1, 0, 0, 0], [0, 1, 0, 0]]))
    cut.append(cyl_x(TCY, TCZ, X1 - 0.4, X1 + 0.6, 1.2))
    # --- ESP32 USB çentiği (sağ duvar üstü, iki USB-C'yi de açar)
    ESPN = (-8.5, 23.5, ZT - 8.5)
    cut.append(box(XI - 0.5, X1 + 0.5, ESPN[0], ESPN[1], ESPN[2], ZT + 1))
    # --- ön: ekran penceresi + ray, mikrofon deliği + halka
    OLZ = 88.85 + FACE_DZ
    cut.append(ext_xz(rrect(-12.5, 12.5, OLZ - 7.5, OLZ + 7.5, 2.0), YI - 0.5, Y1 + 0.5))
    for x0 in (13.8, -15.0):
        add.append(box(x0, x0 + 1.2, YI - 2.5, YI + 0.01, 74.0 + FACE_DZ, 103.0 + FACE_DZ))
    MIX, MIZ = -27.0, 74.85 + FACE_DZ
    cut.append(cyl_y(MIX, MIZ, YI - 0.5, Y1 + 0.5, 1.5))
    for ac in (45, 135, 225, 315):
        a0, a1 = math.radians(ac - 25), math.radians(ac + 25)
        outer = circle_pts(MIX, MIZ, 8.5, 16, a0, a1) + [(MIX + 8.5*math.cos(a1), MIZ + 8.5*math.sin(a1))]
        inner = circle_pts(MIX, MIZ, 7.3, 16, a1, a0) + [(MIX + 7.3*math.cos(a0), MIZ + 7.3*math.sin(a0))]
        add.append(ext_xz(outer + inner, YI - 2.0, YI + 0.01))
    # --- sol: hoparlör ızgarası + yan raylar + alt takoz
    SPY, SPZ = 3.0, 65.85
    holes = []
    for i in range(-5, 6):
        for j in range(-5, 6):
            yy = SPY + i*3.0 + (1.5 if j % 2 else 0.0); zz = SPZ + j*2.6
            if abs(yy - SPY) <= 7.0 and abs(zz - SPZ) <= 12.0:
                holes.append(cyl_x(yy, zz, -X1 - 0.5, -XI + 0.5, 0.8, 16))
    cut.append(union(holes))
    for y0 in (SPY - 10.0 - 0.3 - 1.2, SPY + 10.0 + 0.3):
        add.append(box(-XI - 0.01, -XI + 3.0, y0, y0 + 1.2, SPZ - 13.0, SPZ + 14.0))
    add.append(ext_xz([(-XI - 0.01, SPZ - 15.3 - 3.5), (-XI - 0.01, SPZ - 15.3), (-XI + 3.5, SPZ - 15.3)], SPY - 10.0, SPY + 10.0))
    # --- ön alt pah: kenar sensörü penceresi + 2 ray (kart pahın 2 mm içinde)
    sl = CH*math.sqrt(2)                      # pah eğik boyu
    mid = 0.5 + 0.75/sl                        # pencere eğik boyun ortasından 0,75 mm yukarıda
    wy, wz = Y1 - CH + CH*mid, Z0 + CH*mid     # dış yüzeyde merkez
    win = box(-7.0, 7.0, -4.5, 4.5, -3.0, 3.0).rotate([45, 0, 0]).translate([0, wy, wz])
    cut.append(win)
    for x0 in (10.5, -12.0):
        rail = box(x0, x0 + 1.5, -sl/2 + 1.5, sl/2 - 1.5, 0, 2.0)   # yerel: y eğim boyunca, z normal (içe)
        # yerel çerçeve: eğim yönü (0, 1/√2, 1/√2), iç normal (0, -1/√2, 1/√2)
        c = 1/math.sqrt(2)
        T = [[1, 0, 0, 0], [0, c, -c, 0], [0, c, c, 0]]
        base = (0, (Y1 - CH + Y1)/2 - c*TS, (Z0 + Z0 + CH)/2 + c*TS)   # iç yüzey ortası
        add.append(rail.transform(T).translate(list(base)))
    body = union([shell] + add) - union(cut)
    return body, dict(TPZ=TPZ, tp_usb=tp_usb, SW=(SWX, SWZ), MS=(MSY, MSZ), TC=(TCY, TCZ), ESPN=ESPN, OLZ=OLZ,
                      MI=(MIX, MIZ), SP=(SPY, SPZ), WIN=(wy, wz))

# ------------------------------------------------------------------ KAPAK
SPACER_XY = [(26.0, 23.0), (-26.0, 23.0), (26.0, -23.0), (-26.0, -23.0)]
def kapak():
    g = 0.15
    ox, oy = X1 + g + 1.0, Y1 + g + 1.0
    plate = box(-ox, ox, -oy, oy, ZT, ZT + 1.2)
    skirt = box(-ox, ox, -oy, oy, ZT - 4.0, ZT) - box(-(X1 + g), X1 + g, -(Y1 + g), Y1 + g, ZT - 5, ZT + 0.01)
    lid = plate + skirt
    cut = [box(X1 - 0.2, ox + 1, -8.5, 23.5, ZT - 5, ZT + 2)]          # ESP USB çentiği
    for (x, y) in SPACER_XY: cut.append(cyl_z(x, y, ZT - 1, ZT + 2, 1.6, 24))
    cut.append(cyl_z(0.0, -20.0, ZT - 1, ZT + 2, 2.3, 32))            # panel kablosu
    for yc in (-24.0 - (YI - 28.4), -20.5 - (YI - 28.4), -17.0 - (YI - 28.4)):                                  # TP4056 üstü havalandırma
        cut.append(ext_xy(rrect(8.0 + DX, 22.0 + DX, yc - 0.9, yc + 0.9, 0.9), ZT - 1, ZT + 2))
    return lid - union(cut)

def panel_ayagi():
    return cyl_z(0, 0, 0, 3.0, 3.0, 32) + cyl_z(0, 0, 3.0 - 0.01, 3.0 + 1.1, 1.45, 24)

# ------------------------------------------------------------------ BACAK (sağ)
def bacak():
    yb, yf = YT - SV["BOT"] - 0.5, YT + 1.5          # yan duvar y aralığı (-10,7 .. 12,3)
    xi0, xi1 = AXX - SV["W"]/2 - CL, AXX + SV["W"]/2 + CL   # 14,6 .. 27,4
    zwb = AXZ - math.sqrt(R_LEG**2 - (xi1 + 1.2 - AXX)**2)  # duvar alt sınırı (yarıçap kuralı)
    walls = box(xi0 - 1.2, xi0, yb, yf, zwb, PLATE_BOT + 1.0) + box(xi1, xi1 + 1.2, yb, yf, zwb, PLATE_BOT + 1.0)
    near = AXZ - SV["SH"] - UC - 0.2                  # gövde alt ucu - boşluk
    bar = box(xi0 - 1.2, xi1 + 1.2, yb, YT - SV["TABT"] - 0.2, near - 1.5, near)
    far = AXZ + (SV["L"] - SV["SH"]) + UC + 0.3       # gövde üst ucu + boşluk
    post = box(xi0 - 1.2, xi1 + 1.2, YT - SV["TABT"] - 3.0, YT - SV["TABT"], far, PLATE_BOT + 1.0)
    # üst plaka: (duvar alanı + kalça kolu kolu) ∩ r 18,5 daire
    rect = CS([ccw([(xi0 - 1.6, yb - 0.4), (xi1 + 1.6, yb - 0.4), (xi1 + 1.6, yf + 0.4), (xi0 - 1.6, yf + 0.4)])])
    barc = CS([ccw([(HX - 13.0, HY - 4.8), (HX + 17.0, HY - 4.8), (HX + 17.0, HY + 4.8), (HX - 13.0, HY + 4.8)])])
    circ = CS([ccw(circle_pts(HX, HY, 18.5, 96))])
    top2d = (rect + barc) ^ circ
    plate = M.extrude(top2d, LEG_TOP - PLATE_BOT).translate([0, 0, PLATE_BOT])
    leg = union([walls, bar, post, plate])
    cut = []
    slot = horn_slot(22, 22).translate([HX, HY])
    cut.append(M.extrude(slot, 2.0).translate([0, 0, HORN_PLANE]))
    cut.append(M.extrude(horn_slot(22, 22, extra=0.15), 1.0).translate([HX, HY, LEG_TOP - 0.3]))  # tablaya gelen yüz: kol kolay girsin diye ağızda küçük pay
    cut.append(cyl_z(HX, HY, PLATE_BOT - 1, HORN_PLANE + 0.2, SCREW_SHANK_R, 32))          # vida gövdesi
    cut.append(cyl_z(HX, HY, PLATE_BOT - 1, PLATE_BOT + SCREW_CB, SCREW_HEAD_R, 40))       # vida başı oturağı
    cut.append(cyl_z(HX, HY, near - 3, near + 0.5, DRIVER_R, 40))                          # alt çubukta tornavida deliği
    cut.append(ext_xy(rrect(18.5, 31.0, 0.5, 4.5, 1.2), PLATE_BOT - 1, LEG_TOP + 1))  # bilek kablosu: dış yana açık yarık (21 Kasım), kablo yandan yatay girer, bantlanır
    zh = AXZ + UCEN + SV["HOLE"]/2                    # üst kulak vida deliği (kılavuz)
    cut.append(union([cyl_y(AXX, zh + dz, YT - SV["TABT"] - 4, YT, 0.8, 16) for dz in (-0.6, 0, 0.6)]) +
               box(AXX - 0.8, AXX + 0.8, YT - SV["TABT"] - 4, YT, zh - 0.6, zh + 0.6))
    return leg - union(cut)

# ------------------------------------------------------------------ AYAK (sağ)
FIN_T = 3.0
def ayak():
    f = FOOT
    sole = ext_xy(rrect(f["x0"], f["x1"], f["y0"], f["y1"], 4.0), 0, SOLE)
    rim = ext_xy(rrect(f["x0"], f["x1"], f["y0"], f["y1"], 4.0), 0, 4.0) - \
        ext_xy(rrect(f["x0"] + 1.2, f["x1"] - 1.2, f["y0"] + 1.2, f["y1"] - 1.2, 2.8), -1, 5)
    yfb = f["y1"] - FIN_T                              # kanat arka yüzü (servo tarafı)
    fin2d = CS.hull(CS([ccw([(AXX - 10, 0), (AXX + 10, 0), (AXX + 10, 3), (AXX - 10, 3)])]) +
                    CS([ccw(circle_pts(AXX, AXZ + 17 - 5.5, 5.5))]))
    fin = M.extrude(fin2d, FIN_T).transform([[1, 0, 0, 0], [0, 0, -1, f["y1"]], [0, 1, 0, 0]])
    foot = union([sole, rim, fin])
    # kol yuvası: arka yüzde 1,8 derin, göbek + yukarı açık kanal
    vs = np.linspace(0, 30, 40)
    slot = CS([ccw([(AXX + horn_hw(v), AXZ + v) for v in vs] + [(AXX - horn_hw(v), AXZ + v) for v in vs[::-1]])]) +         CS([ccw(circle_pts(AXX, AXZ, HUB_R))])
    pocket = M.extrude(slot, 1.8 + 0.1).transform([[1, 0, 0, 0], [0, 0, -1, yfb + 1.8], [0, 1, 0, 0]])
    screw = cyl_y(AXX, AXZ, yfb + 1.7, f["y1"] + 0.5, SCREW_SHANK_R, 32) + \
        cyl_y(AXX, AXZ, f["y1"] - SCREW_CB, f["y1"] + 0.5, SCREW_HEAD_R, 40)   # öndeki yüzden: baş kanadı sıkıştırır
    return foot - pocket - screw

# ------------------------------------------------------------------ DENEME PARÇASI (önce bunu bas, parçalar gelince dene)
def deneme():
    """Küçük plaka: kalça servosu yuvası + kulak altlıkları + vida kılavuzu, çift ve tek kol yuvası,
    ana anahtar deliği, USB-C delikleri, panel anahtarı deliği, mikrofon halkası, ekran penceresi."""
    base = box(0, 70, 0, 46, 0, 1.6)
    parts = [base]
    cut = []
    # servo yuvası (gövdedekinin aynısı), u -> +y
    hx0, hx1 = 10 - SV["W"]/2 - CL, 10 + SV["W"]/2 + CL
    sy = 12.0
    hy0, hy1 = sy - SV["SH"] - UC - CL, sy + SV["L"] - SV["SH"] + UC + CL
    ty0, ty1 = sy + UCEN - SV["TAB"]/2 - UC - CL, sy + UCEN + SV["TAB"]/2 + UC + CL
    parts += [box(hx0, hx1, ty0, hy0, 1.59, 1.6 + PAD), box(hx0, hx1, hy1, ty1, 1.59, 1.6 + PAD)]
    cut.append(box(hx0, hx1, hy0, hy1, -1, 5))
    for yy in (sy + UCEN - SV["HOLE"]/2, sy + UCEN + SV["HOLE"]/2):
        cut.append(ext_xy(rrect(9.2, 10.8, yy - 1.4, yy + 1.4, 0.8), -1, 5))
    # kol yuvaları (bacaktaki ile aynı, 1,8 derin): çift kol x boyunca ve tek kol
    parts.append(box(20, 68, 2, 12, 1.59, 3.0 + 1.2))
    cut.append(M.extrude(horn_slot(22, 22), 2.0).translate([44, 7, 2.4]))
    cut.append(cyl_z(44, 7, -1, 3, SCREW_SHANK_R, 32))
    # duvar parçası (dik): anahtar deliği, iki USB-C deliği, panel anahtarı deliği
    wall = box(20, 68, 40, 41.0, 0, 16)
    parts.append(wall)
    cut.append(cyl_y(26, 8, 39, 42, 3.2))
    cut.append(ext_xz(rrect(32, 44.5, 4.5, 11.5, 2.0), 39, 42))
    cut.append(cyl_y(50, 8, 39, 42, 2.2))
    cut.append(ext_xz(rrect(55, 66, 4, 12, 1.5), 39, 42))    # ESP USB-C için örnek pencere
    # mikrofon halkası + deliği (yatay)
    for ac in (45, 135, 225, 315):
        a0, a1 = math.radians(ac - 25), math.radians(ac + 25)
        outer = circle_pts(30, 26, 8.5, 16, a0, a1) + [(30 + 8.5*math.cos(a1), 26 + 8.5*math.sin(a1))]
        inner = circle_pts(30, 26, 7.3, 16, a1, a0) + [(30 + 7.3*math.cos(a0), 26 + 7.3*math.sin(a0))]
        parts.append(ext_xy(outer + inner, 1.59, 3.6))
    cut.append(cyl_z(30, 26, -1, 3, 1.5, 24))
    # ekran penceresi (25 x 15) + raylar (27,6 arası)
    cut.append(ext_xy(rrect(42.5, 67.5, 18.5, 33.5, 2.0), -1, 3))
    for x0 in (41.2, 68.8):
        parts.append(box(x0 - 1.2 if x0 < 50 else x0, x0 if x0 < 50 else x0 + 1.2, 14.0, 38.0, 1.59, 4.1))
    return union(parts) - union(cut)

# ------------------------------------------------------------------ dışa aktar
def to_trimesh(m):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    f = np.asarray(mesh.tri_verts)
    return trimesh.Trimesh(vertices=v, faces=f, process=True)

def on_bed(m):
    bb = m.bounding_box()
    return m.translate([-(bb[0] + bb[3])/2, -(bb[1] + bb[4])/2, -bb[2]])

def build():
    body, info = govde()
    lid = kapak()
    legR = bacak(); legL = mirror_x(legR)
    footR = ayak(); footL = mirror_x(footR)
    world = dict(govde=body, kapak=lid, bacak_sag=legR, bacak_sol=legL, ayak_sag=footR, ayak_sol=footL)
    prints = dict(
        govde=on_bed(body),
        kapak=on_bed(lid.rotate([180, 0, 0])),                 # dış yüz tablaya
        bacak_sag=on_bed(legR.rotate([180, 0, 0])),            # üst plaka tablaya
        bacak_sol=on_bed(legL.rotate([180, 0, 0])),
        ayak_sag=on_bed(footR), ayak_sol=on_bed(footL),
        panel_ayagi=on_bed(panel_ayagi()),
        deneme_parcasi=on_bed(deneme()),
    )
    return world, prints, info

if __name__ == "__main__":
    os.makedirs(STL, exist_ok=True)
    world, prints, info = build()
    rep = {}
    for k, m in prints.items():
        t = to_trimesh(m)
        t.export(os.path.join(STL, f"{k}.stl"))
        bb = m.bounding_box()
        rep[k] = dict(vol_cm3=round(m.volume()/1000, 2), size=[round(bb[3]-bb[0], 2), round(bb[4]-bb[1], 2), round(bb[5]-bb[2], 2)],
                      watertight=bool(t.is_watertight), genus=m.genus(), status=str(m.status()))
    print(json.dumps(rep, indent=1, ensure_ascii=False))
    print("Z0", Z0, "ZT", ZT, "Z_HTAB", Z_HTAB, "PLATE_BOT", PLATE_BOT, "LEG_TOP", LEG_TOP)
