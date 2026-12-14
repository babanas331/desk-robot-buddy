# -*- coding: utf-8 -*-
"""Basılacak parçaların kontrolü: servo ve kartlarla çakışma, hareket ederken sürtünme, ağırlık ve yürüme payı."""
import json, math, os, sys, itertools
import numpy as np
import manifold3d as mf
import trimesh
import govde_cad as G
from govde_cad import box, cyl_z, cyl_y, union, mirror_x, place, M, CS, ccw, circle_pts

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "hesaplar"))
import analiz as A

PLA = 1.24e-3
R = {}
TOL = 0.02   # mm^3 altı kesişim = temas, çakışma sayılmaz
SURUM1 = os.environ.get("SURUM1") == "1"   # 21 Kasım akşam: kullanıcı tüm sensörleri geri taktı -> varsayılan tam sistem. Eski not: 21 Kasım sadeleştirme: kenar sensörü, hareket sensörü, dokunma sensörü, güneş paneli ve panel anahtarı yok
PANEL = os.environ.get("PANEL") == "1"   # sadeleştirilmiş sürüme güneş panelini geri eklemek için
CIKAN = {"mpu6050", "mpu_fis", "ttp223", "ttp_fis", "panel_anahtari"}

def iv(a, b):
    v = (a ^ b).volume()
    return v if v > TOL else 0.0

def rot_about(m, axis, center, deg):
    c = np.array(center, float)
    r = [0, 0, 0]; r["xyz".index(axis)] = deg
    return m.translate((-c).tolist()).rotate(r).translate(c.tolist())

# ------------------------------------------------------------------ servo modelleri (konik kol)
def horn2d(kind):
    def hw(u):
        u = abs(u)
        return 2.8 if u <= 3.5 else (2.0 if u >= 16 else 2.8 + (2.0 - 2.8)*(u - 3.5)/(16 - 3.5))
    if kind == "double": us = np.linspace(-17, 17, 60)
    else: us = np.linspace(0, 19, 40)
    pts = [(u, hw(u)) for u in us] + [(u, -hw(u)) for u in us[::-1]]
    return CS([ccw(pts)]) + CS([ccw(circle_pts(0, 0, 3.5))])

def servo_parts(d, kind, horn_dir):
    L, W, SH = G.SV["L"], G.SV["W"], G.SV["SH"]
    static = union([box(-SH, L-SH, -W/2, W/2, -G.SV["BOT"], G.SV["TOP"]),
                    box(G.UCEN - G.SV["TAB"]/2, G.UCEN + G.SV["TAB"]/2, -W/2, W/2, -G.SV["TABT"], 0),
                    M.cylinder(d - 4.4 - G.SV["TOP"], G.SV["BOSS_R"], G.SV["BOSS_R"], 64).translate([0, 0, G.SV["TOP"]])])
    hub = M.cylinder(4.2, 3.5, 3.5, 64).translate([0, 0, d - 4.2])
    horn = M.extrude(horn2d(kind), 1.5).rotate([0, 0, horn_dir]).translate([0, 0, d - 1.5])
    return static, hub + horn

def hip(side, d):
    st, mv = servo_parts(d, "double", 90.0)
    f = lambda m: place(m, (G.HX, G.HY, G.Z_HTAB), (0, 1, 0), (1, 0, 0), (0, 0, -1))
    st, mv = f(st), f(mv)
    return (st, mv) if side > 0 else (mirror_x(st), mirror_x(mv))

def ankle(side, d):
    st, mv = servo_parts(d, "single", 0.0)
    f = lambda m: place(m, (G.AXX, G.YT, G.AXZ), (0, 0, 1), (1, 0, 0), (0, 1, 0))
    st, mv = f(st), f(mv)
    return (st, mv) if side > 0 else (mirror_x(st), mirror_x(mv))

# ------------------------------------------------------------------ iç parçalar (dünya, mm)
def comp_boxes(esp_len=63.5, esp_w=28.0, row_sp=22.86):
    ZF, ZT = G.ZF, G.ZT
    esp_x0 = G.XI - esp_len; esp_cx = (esp_x0 + G.XI)/2
    rows = []
    for yc in (7.5 - row_sp/2, 7.5 + row_sp/2):
        rows.append((f"esp_pin_row_{'arka' if yc < 7.5 else 'on'}", esp_cx - 27.94, esp_cx + 27.94, yc - 1.3, yc + 1.3, ZT - 1 - 4.8 - 14.0, ZT - 1 - 4.8, 3.0))
    XI, YI, DX, FZ = G.XI, G.YI, G.DX, G.FACE_DZ
    B = [
        ("pil", -32.5, 32.5, -YI + 0.3, -YI + 7.3, ZF, ZF + 35, 28.45),
        ("pertinaks", -8.0, 8.0, -YI + 8.5, -YI + 8.5 + 39.0, ZF, ZF + 26, 6.0),   # 6 x 15 delik, fişler ve servo fişleri üstte
        ("oled", -13.5, 13.5, YI - 4.4, YI, 75.35 + FZ, 102.35 + FZ, 3.0),
        ("oled_fis", -5.1, 5.1, YI - 18.4, YI - 4.4, 76.0 + FZ, 78.6 + FZ, 0.5),
        ("mik_fis_ust", -30.8, -23.2, YI - 16.4, YI - 2.4, 79.05 + FZ, 81.65 + FZ, 0.3),
        ("mik_fis_alt", -30.8, -23.2, YI - 16.4, YI - 2.4, 68.05 + FZ, 70.65 + FZ, 0.3),
        ("hoparlor", -XI, -XI + 4.0, -7.0, 13.0, 50.85, 80.85, 3.0),
        ("amfi", -XI, -XI + 3.0, -27.6, -9.6, 65.85, 84.85, 3.0),
        ("amfi_fis", -XI + 3.0, -XI + 17.0, -27.0, -10.0, 82.2, 84.8, 0.6),
        ("tp4056", 8.5 + DX, XI, -YI + 3.5, -YI + 8.7, 87.0, 104.0, 2.0),
        ("5v_modul", -35.0, -3.0, -YI, -YI + 8.0, 86.0, 104.0, 4.5),
        ("ana_anahtar", XI - 10.0, XI, -19.0, -11.0, 60.35, 73.35, 5.0),
        ("panel_anahtari", 0.5, 7.5, -YI, -YI + 9.0, 91.5, 98.5, 0.8),
        ("mpu6050", XI - 3.0, XI, 0.0, 16.0, 75.85, 96.85, 2.1),
        ("mpu_fis", XI - 17.0, XI - 3.0, 0.0, 2.6, 76.2, 96.5, 0.4),
        ("ttp223", XI - 2.0, XI, -8.0, 21.0, 58.0, 74.0, 1.2),
        ("ttp_fis", XI - 16.0, XI - 2.0, 18.0, 21.0, 64.7, 67.3, 0.2),
        ("esp32", esp_x0, G.XI, 7.5 - esp_w/2, 7.5 + esp_w/2, ZT - 1 - 4.8, ZT - 1, 12.0),
    ] + rows
    if SURUM1: B = [b for b in B if b[0] not in CIKAN]
    return B

def mic_model():
    return cyl_y(-27.0, 74.85 + G.FACE_DZ, G.YI - 2.4, G.YI, 7.0)

def tof_model():
    # kart 25 x 15,6 x 4, rayların üstünde (pahın iç yüzeyinden 2 mm içeride), bileşenler 2 mm daha içe
    c = 1/math.sqrt(2)
    T = [[1, 0, 0, 0], [0, c, -c, 0], [0, c, c, 0]]
    base = (0, (G.Y1 - G.CH + G.Y1)/2 - c*G.TS, (G.Z0 + G.Z0 + G.CH)/2 + c*G.TS)
    # sensör yüzü pencereye bakar (raylar 2 mm), kart + arka lehimler 2,6 mm; kart 1,5 mm yukarı kaydırılmış
    board = box(-12.5, 12.5, -7.8 + 1.5, 7.8 + 1.5, 2.0, 4.6).transform(T).translate(list(base))
    plug = box(-9, 9, 17, 23, G.Z0 + 12.2, G.Z0 + 18.2)
    return board, plug

def bm(b):
    return box(*b[1:7])

# ------------------------------------------------------------------ kontroller
def main():
    world, prints, info = G.build()
    body, lid = world["govde"], world["kapak"]
    legR, legL, footR, footL = world["bacak_sag"], world["bacak_sol"], world["ayak_sag"], world["ayak_sol"]
    out = {}

    # 1) iç parçalar: gövde ile, birbirleriyle, kapakla
    for esp_v in ((63.5, 28.0, 22.86), (63.5, 28.0, 25.4), (69.0, 25.4, 22.86), (70.0, 28.0, 25.4)):
        B = comp_boxes(*esp_v)
        hits = []
        mans = {b[0]: bm(b) for b in B}
        mans["mikrofon"] = mic_model()
        if not SURUM1:
            tb, tp = tof_model(); mans["kenar_sensoru"] = tb; mans["kenar_fis"] = tp
        for s in (1, -1):
            st, mv = hip(s, G.D_NOM); mans[f"kalca_servo_{'sag' if s > 0 else 'sol'}"] = st
        for n, m in mans.items():
            v = iv(m, body)
            if v: hits.append((n, "govde", round(v, 2)))
            v = iv(m, lid)
            if v: hits.append((n, "kapak", round(v, 2)))
        for (a, ma), (b, mb) in itertools.combinations(mans.items(), 2):
            if {a, b} <= {"esp32", "esp_pin_row_arka", "esp_pin_row_on"}: continue
            if {a, b} in ({"oled", "oled_fis"}, {"amfi", "amfi_fis"}, {"mpu6050", "mpu_fis"}, {"ttp223", "ttp_fis"},
                          {"mikrofon", "mik_fis_ust"}, {"mikrofon", "mik_fis_alt"}, {"kenar_sensoru", "kenar_fis"}): continue
            v = iv(ma, mb)
            if v: hits.append((a, b, round(v, 2)))
        out[f"ic_cakisma_esp{esp_v[0]}x{esp_v[1]}_sira{esp_v[2]}"] = hits

    # 2) kapak gövdeye oturuyor mu (etek ile duvar arası boşluk), ESP USB çentikte mi
    out["kapak_govde_kesisim"] = round((lid ^ body).volume(), 3)
    out["kapak_govde_bosluk"] = round(lid.min_gap(body, 2.0), 3)

    # 3) servolar yuvalarında (nominal) ve kol mesafesi aralığında
    srv = {}
    for d in (G.D_MIN, G.D_NOM, G.D_MAX):
        dz = d - G.D_NOM            # gövde (ve kalça servosu) bacağa göre bu kadar yukarıda
        for s, leg, foot in ((1, legR, footR), (-1, legL, footL)):
            hs, hm = hip(s, d)
            hs, hm = hs.translate([0, 0, dz]), hm.translate([0, 0, dz])
            b = body.translate([0, 0, dz])
            as_, am = ankle(s, d)
            fdy = d - G.D_NOM       # ayak, bilek koluna göre bu kadar önde
            f = foot.translate([0, fdy, 0])
            key = f"d{d}_{'sag' if s > 0 else 'sol'}"
            srv[key] = dict(
                kalca_govde=round(iv(hs, b), 2), kalca_kol_bacak=round(iv(hm, leg), 2), kalca_bacak=round(iv(hs, leg), 2),
                bilek_bacak=round(iv(as_, leg), 2), bilek_kol_ayak=round(iv(am, f), 2), bilek_ayak=round(iv(as_, f), 2),
                bacak_govde=round(iv(leg, b), 2), bacak_ust_bosluk=round(leg.min_gap(b, 10.0), 2),
                ayak_bacak=round(iv(f, leg), 2))
    out["servo_yuva"] = srv

    # 4) kalça dönüşü (±30°): bacak+bilek+ayak, gövde ve kalça servosunun duran kısmı ile
    yaw = {}
    for d in (G.D_MIN, G.D_NOM):
        dz = d - G.D_NOM
        b = body.translate([0, 0, dz])
        hs, _ = hip(1, d); hs = hs.translate([0, 0, dz])
        as_, am = ankle(1, d)
        unit = union([legR, footR.translate([0, d - G.D_NOM, 0]), as_, am])
        worst = []
        for a in range(-30, 31, 5):
            u = rot_about(unit, "z", (G.HX, G.HY, 0), a)
            v1, v2 = iv(u, b), iv(u, hs)
            if v1 or v2: worst.append((a, round(v1, 2), round(v2, 2)))
        yaw[f"d{d}"] = worst
    out["kalca_donus_carpma"] = yaw

    # 5) iki bacak/ayak birbirine: aynı yöne ve ters yöne dönüş
    def unit(s):
        leg, foot = (legR, footR) if s > 0 else (legL, footL)
        as_, am = ankle(s, G.D_NOM)
        return union([leg, foot, as_, am])
    uR, uL = unit(1), unit(-1)
    same, opp_in, opp_out = [], None, None
    for a in range(0, 31, 1):
        if iv(rot_about(uR, "z", (G.HX, G.HY, 0), a), rot_about(uL, "z", (-G.HX, G.HY, 0), a)) and not same: same.append(a)
        if opp_in is None and iv(rot_about(uR, "z", (G.HX, G.HY, 0), a), rot_about(uL, "z", (-G.HX, G.HY, 0), -a)): opp_in = a
        if opp_out is None and iv(rot_about(uR, "z", (G.HX, G.HY, 0), -a), rot_about(uL, "z", (-G.HX, G.HY, 0), a)): opp_out = a
    out["bacaklar_birbirine"] = dict(ayni_yon_ilk_carpma=same[0] if same else None, ice_ilk_carpma=opp_in, disa_ilk_carpma=opp_out)

    # 6) bilek dönüşü (±40°): ayak + bilek kolu, bacak ve bilek servosunun duran kısmı ile
    ank = {}
    for d in (G.D_MIN, G.D_NOM, G.D_MAX):
        as_, am = ankle(1, d)
        f = union([footR.translate([0, d - G.D_NOM, 0]), am])
        bad = []
        for a in range(-40, 41, 5):
            fr = rot_about(f, "y", (G.AXX, 0, G.AXZ), a)
            v1, v2 = iv(fr, legR), iv(fr, as_)
            if v1 or v2: bad.append((a, round(v1, 2), round(v2, 2)))
        ank[f"d{d}"] = bad
    out["bilek_donus_carpma"] = ank
    # bacak (eksen altı) en uzak noktası
    mesh = legR.to_mesh(); vv = np.asarray(mesh.vert_properties)[:, :3]
    below = vv[vv[:, 2] < G.AXZ]
    rmax = float(np.max(np.hypot(below[:, 0] - G.AXX, below[:, 2] - G.AXZ))) if len(below) else 0
    out["bacak_eksen_alti_max_yaricap"] = round(rmax, 2)
    out["ayak_tabani_ustu"] = G.SOLE

    # 7) gövde dışına taşan parça var mı (yan/ön/arka, kapak hariç)
    out["olculer"] = dict(govde=[G.W, G.D, G.H], z0=G.Z0, zt=G.ZT, kapak_ust=G.ZT + 1.2,
                          panel_ust=G.ZT + 1.2 + 3.0 + 3.0, bacak_ust=G.LEG_TOP, kalca_bosluk_nom=round(G.Z0 - G.LEG_TOP, 2))

    # 8) ağırlık ve ağırlık merkezi (basılan parçalar CAD hacminden, kartlar kutu)
    parts = []
    def addm(name, m, mass):
        t = trimesh.Trimesh(*[np.asarray(x) for x in (m.to_mesh().vert_properties[:, :3], m.to_mesh().tri_verts)], process=False)
        mp = t.mass_properties
        vol = mp["volume"]
        c = mp["center_mass"]
        I = np.array(mp["inertia"])/vol*mass if vol > 0 else np.zeros((3, 3))  # mm^2 * g
        parts.append(dict(name=name, mass=mass, c=c, I=I))
    dens = dict(govde=1.0, kapak=1.0, bacak=0.95, ayak=0.85)   # ince duvarlar neredeyse dolu
    for k, m in world.items():
        f = dens["bacak" if k.startswith("bacak") else ("ayak" if k.startswith("ayak") else k)]
        addm(k, m, m.volume()*PLA*f)
    for k in range(4 if (not SURUM1 or PANEL) else 0):
        x, y = G.SPACER_XY[k]; addm(f"panel_ayagi{k}", cyl_z(x, y, G.ZT + 1.2, G.ZT + 4.2, 3.0), 0.1)
    if not SURUM1 or PANEL: addm("panel", box(-30, 30, -30, 30, G.ZT + 4.2, G.ZT + 7.2), 11.0)   # gelen panel 60 x 60
    for s in (1, -1):
        st, mv = hip(s, G.D_NOM); addm(f"kalca_servo{s}", st + mv, 13.9)
        st, mv = ankle(s, G.D_NOM); addm(f"bilek_servo{s}", st + mv, 13.9)
    for b in comp_boxes():
        addm(b[0], bm(b), b[7])
    addm("mikrofon", mic_model(), 1.5)
    if not SURUM1: addm("kenar_sensoru", tof_model()[0], 2.0)
    addm("kablolar_vs", box(-25, 25, -20, 20, 60, 115), 15.5 - 1.7 + 4.0)   # 10 cm dişi-dişi kablolar daha ağır    # 18 kablo, lehim, silikon; fişlerin 1,7 g'ı ayrı sayıldı
    m_tot = sum(p["mass"] for p in parts)
    com = sum(p["mass"]*np.asarray(p["c"]) for p in parts)/m_tot
    I = np.zeros((3, 3))
    for p in parts:
        r = np.asarray(p["c"]) - com
        I += p["I"] + p["mass"]*(np.dot(r, r)*np.eye(3) - np.outer(r, r))
    I_kgm2 = I*1e-9   # g*mm^2 -> kg*m^2
    out["kutle"] = dict(toplam=round(m_tot, 1), agirlik_merkezi=[round(v, 1) for v in com],
                        I_kgm2=[f"{I_kgm2[0,0]:.2e}", f"{I_kgm2[1,1]:.2e}", f"{I_kgm2[2,2]:.2e}"],
                        baskili={p["name"]: round(p["mass"], 1) for p in parts if p["name"] in world})

    # 9) yürüme: aynı fizik modeli (analiz.py), yeni bilek ekseni ve yeni kütle
    A.AX = (G.AXX, G.AXZ)
    c = list(com); Iyy = I_kgm2[1, 1]
    walk = {}
    for V in (3.4, 3.0):
        walk[V] = {T: round(A.min_jerk(m_tot, c, Iyy, V, T)["margin"], 2) for T in (0.25, 0.3, 0.4, 0.5)}
    m_, rx, rz, Iax, th = A.tilt_geometry(m_tot, c, Iyy)
    out["yurume_payi"] = {str(k): v for k, v in walk.items()}
    out["yatma_acisi"] = round(math.degrees(th), 1)
    # devrilme açıları (ayaklar y -25..21, x ±36)
    ds = dict(yana=36 - abs(com[0]), one=G.FOOT["y1"] - com[1], arkaya=com[1] - G.FOOT["y0"])
    out["devrilme"] = {k: round(math.degrees(math.atan2(v, com[2])), 1) for k, v in ds.items()}
    # havadaki ayağın yerden yüksekliği (θ* yatınca)
    def rotp(px, pz, t):
        rx_, rz_ = px - G.AXX, pz - G.AXZ
        return G.AXZ + rx_*math.sin(t) + rz_*math.cos(t)
    out["havadaki_ayak_mm"] = round(min(rotp(x, 0.0, -th) for x in (-36.0, -6.0)), 1)
    out["kalca_yuku_%"] = round(A.hip_yaw(m_tot, c, I_kgm2[2, 2], T=0.3)/(2.0*3.4/4.8)*100, 1)

    json.dump(out, open(os.path.join(HERE, "kontrol_sonuc_panelli.json" if PANEL else "kontrol_sonuc.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))

if __name__ == "__main__":
    main()
