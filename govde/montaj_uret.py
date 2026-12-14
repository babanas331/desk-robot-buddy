# -*- coding: utf-8 -*-
"""Adım adım 3B montaj rehberi: çizilen gerçek parçalar + kartlar -> montaj-rehberi.html"""
import json, os
import numpy as np
import govde_cad as G
import kontrol as K

HERE = os.path.dirname(os.path.abspath(__file__))

def to3(m, nd=2):
    t = m.to_mesh()
    v = np.asarray(t.vert_properties)[:, :3]
    v3 = np.stack([-v[:, 0], v[:, 2], v[:, 1]], axis=1)   # three: x = -x, y = z, z = y (dönme, ayna değil)
    return dict(v=np.round(v3, nd).ravel().tolist(), f=np.asarray(t.tri_verts).ravel().tolist())

world, prints, info = G.build()
SHELL = "#EEF0EC"; SERVO = "#3D6FB6"; HORN = "#F4F4F0"; SOLAR = "#24406E"
COL = dict(power="#D9534F", brain="#2E9E6A", wire="#B04AC0", face="#2A3330", sound="#E59A2F", opt="#19A8B8")
objs = []
def add(name, m, color, printed=False):
    d = to3(m); d.update(n=name, c=color, p=printed); objs.append(d)

add("govde", world["govde"], SHELL, True)
add("kapak", world["kapak"], SHELL, True)
for k in ("bacak_sag", "bacak_sol", "ayak_sag", "ayak_sol"):
    add(k, world[k], SHELL, True)
for x, y in G.SPACER_XY:
    add("panel_ayagi", G.cyl_z(x, y, G.ZT + 1.2, G.ZT + 4.2, 3.0, 24), SHELL, True)
add("panel", G.box(-33, 33, -33, 33, G.ZT + 4.2, G.ZT + 7.2), SOLAR)
for s, side in ((1, "sag"), (-1, "sol")):
    st, mv = K.hip(s, G.D_NOM); add(f"kalca_{side}", st, SERVO); add(f"kalca_kol_{side}", mv, HORN)
    st, mv = K.ankle(s, G.D_NOM); add(f"bilek_{side}", st, SERVO); add(f"bilek_kol_{side}", mv, HORN)
boxes = {b[0]: b for b in K.comp_boxes()}
grp = dict(pertinaks="power", pil="power", esp32="brain", esp_pin_row_arka="wire", esp_pin_row_on="wire", oled="face",
           hoparlor="sound", amfi="sound", tp4056="power", **{"5v_modul": "power"}, ana_anahtar="power", panel_anahtari="power",
           mpu6050="opt", ttp223="opt")
for n, g in grp.items():
    add(n, K.bm(boxes[n]), COL[g])
add("mikrofon", K.mic_model(), COL["sound"])
add("kenar_sensoru", K.tof_model()[0], COL["opt"])

# ------------------------------------------------------------------ adımlar
# kamera ve hedef dünya koordinatında (x sağ, y ön, z yukarı); off = parçanın geldiği yön (mm)
ISO = dict(cam=[150, 230, 170], tgt=[0, 0, 58])
STEPS = [
    dict(t="Bütün parçalar yerinde", parts=[], have="", mode="solid", cam=[150, 230, 170], tgt=[0, 0, 58], off=[0, 0, 0],
         p=["Robotun önü ekran penceresinin olduğu yüz. Sol yanında hoparlör delikleri, sağ yanında USB delikleri ve düğme var.",
            "Sonraki adımlar her parçayı takılma sırasıyla gösteriyor. Yeni parça kayarak yerine gelir ve sarı parlar.",
            "Modeli fareyle ya da parmakla çevirebilirsin."]),
    dict(t="Kalça servoları", parts=["kalca_sag", "kalca_sol"], have="sg90", mode="open", cam=[90, 150, 230], tgt=[0, 0, 55], off=[0, 0, 45],
         p=["Gövdenin içinden, mili aşağı bakacak şekilde tabandaki dikdörtgen deliğe sok.",
            "Servonun iki yanındaki kulaklar deliğin uçlarındaki altlıklara oturur. Servonun kendi 2 vidasıyla vidala.",
            "Kablosu gövdenin içinde kalır."]),
    dict(t="Bacaklar", parts=["bacak_sag", "bacak_sol", "kalca_kol_sag", "kalca_kol_sol"], have="sg90", mode="solid", cam=[140, 210, 25], tgt=[0, 0, 40], off=[0, 0, -30],
         p=["Önce servoyu kol takmadan ortaya (90°) getir.",
            "Çift kolu bacağın üst plakasındaki yuvaya yapıştır; kol yana doğru yatar.",
            "Bacağı ileri bakacak şekilde kalça miline it, vidayı alttan bacağın içinden sık.",
            "Hangi bacak sağ: yuvarlak delik hangi yan duvara yakınsa o duvar robotun ortasına bakar."]),
    dict(t="Bilek servoları", parts=["bilek_sag", "bilek_sol"], have="", mode="solid", cam=[170, 190, 35], tgt=[0, 0, 22], off=[0, 40, 0],
         p=["Servoyu bacağa önden kaydır: mili öne, kablo ucu yukarı baksın.",
            "Kulaklar bacağın içindeki dayanaklara oturur. Üst kulağı vidala.",
            "Kablosu bacağın üstündeki yarıktan çıkar, kalçanın yanındaki taban yarığından gövdeye girer."]),
    dict(t="Ayaklar", parts=["ayak_sag", "ayak_sol", "bilek_kol_sag", "bilek_kol_sol"], have="", mode="solid", cam=[150, 200, 45], tgt=[0, 0, 20], off=[0, 40, 0],
         p=["Tek kolu ayağın önündeki kanadın arkasına, yukarı bakacak şekilde yapıştır.",
            "Ayak masaya düz basarken bilek miline tak, vidayı kanadın önündeki delikten sık.",
            "İki ayak tıpatıp aynı; hangisi nereye gitse olur."]),
    dict(t="Pil", parts=["pil"], have="", mode="open", cam=[-70, 150, 240], tgt=[0, -10, 60], off=[0, 0, 60],
         p=["Arka duvarın dibine dik koy.",
            "Yanlardaki dolgu ve öndeki 12 mm'lik dudak pili tutar. Fişi yukarıda kalsın."]),
    dict(t="Pertinaks", parts=["pertinaks"], have="", mode="open", cam=[-70, 150, 240], tgt=[0, 0, 58], off=[0, 0, 60],
         p=["Tabanın ortasına, iki kalça servosunun arasına koy.",
            "Servo fişleri ve sensörlerin güç kabloları buraya takılır. Çift taraflı bant ya da sıcak silikonla sabitle."]),
    dict(t="Şarj modülü TP4056", parts=["tp4056"], have="var", mode="glass", cam=[190, -150, 140], tgt=[15, -15, 85], off=[-35, 0, 0],
         p=["Arka sağ üst köşeye, çipli yüzü içe bakacak şekilde koy.",
            "USB-C soketi sağ duvardaki dikdörtgen pencereye oturur.",
            "Kart iki dikmeye yaslanır, alt kenarı iki küçük takoza oturur; arkasında havalandırma yarıkları kalır."]),
    dict(t="5 V modülü", parts=["5v_modul"], have="", mode="glass", cam=[-150, -190, 140], tgt=[-15, -15, 85], off=[0, 0, 50],
         p=["Arka sol üst köşeye, arka duvara yaslanacak şekilde koy.",
            "Alt kenarı küçük takoza oturur; sıcak silikonla duvara sabitle."]),
    dict(t="Anahtarlar", parts=["ana_anahtar", "panel_anahtari"], have="", mode="glass", cam=[150, -210, 120], tgt=[10, -15, 75], off=[-25, 25, 0],
         p=["Ana anahtar sağ duvarın arka altındaki yuvarlak deliğe içeriden girer, dışarıdan somunuyla sıkılır.",
            "Panel anahtarı arka duvardaki küçük deliğe; düğmesi dışarı çıkar, gövdesi iki tutucunun arasında durur."]),
    dict(t="Hoparlör ve amfi", parts=["hoparlor", "amfi"], have="var", mode="glass", cam=[-240, 90, 110], tgt=[-25, -5, 72], off=[30, 0, 0],
         p=["Hoparlör sol duvardaki iki rayın arasına girer, zarı delikli yüze bakar. Kenarını sıcak silikonla yapıştır.",
            "Amfi hoparlörün arkasına, sol duvara yapışır."]),
    dict(t="Mikrofon", parts=["mikrofon"], have="var", mode="glass", cam=[-70, 240, 110], tgt=[-20, 15, 75], off=[0, -25, 0],
         p=["Pinlerini çipin olduğu yüze lehimle.",
            "Ses deliği olan düz yüzü duvara bakacak şekilde ön duvardaki halkanın içine oturt; delik ön yüzdeki küçük deliğe gelir.",
            "Karşıdan bakınca robotun ön yüzünün sağ alt tarafında."]),
    dict(t="Ekran", parts=["oled"], have="", mode="glass", cam=[60, 250, 120], tgt=[0, 15, 85], off=[0, -25, 0],
         p=["Baş aşağı, pinleri altta kalacak şekilde ön duvardaki iki rayın arasına koy.",
            "Ekranı yakıp görüntü pencerenin ortasına gelene kadar yukarı aşağı kaydır, sonra yapıştır."]),
    dict(t="Kenar sensörü", parts=["kenar_sensoru"], have="", mode="cut", cam=[230, 120, 60], tgt=[0, 15, 50], off=[0, -18, 18],
         p=["Ön alt pahın arkasındaki iki rayın üstüne koy, sensör yüzü pahtaki küçük pencereye baksın.",
            "45° aşağı bakar ve robotun önündeki masayı görür."]),
    dict(t="Hareket ve dokunma sensörü", parts=["mpu6050", "ttp223"], have="", mode="glass", cam=[250, 80, 110], tgt=[25, 5, 75], off=[-25, 0, 0],
         p=["Hareket sensörü sağ duvarın ön kısmına içten yapışır.",
            "Dokunma sensörü sağ duvarın ortasına, dıştaki oyuk halkanın tam arkasına yapışır; dokunuşu duvarın içinden algılar."]),
    dict(t="ESP32 ve kapak", parts=["esp32", "esp_pin_row_arka", "esp_pin_row_on", "kapak"], have="esp", mode="glass", cam=[200, 170, 170], tgt=[0, 0, 85], off=[0, 0, 45],
         p=["ESP32'yi modülünün metal kapağından çift taraflı köpük bantla kapağın altına yapıştır; pinleri aşağı bakar.",
            "Kapağı takınca kartın USB ucu sağ duvarın üstündeki çentiğe gelmeli.",
            "Kabloları karta taktıktan sonra kapağı gövdeye geçir."]),
    dict(t="Güneş paneli", parts=["panel_ayagi", "panel"], have="", mode="solid", cam=[150, 230, 190], tgt=[0, 0, 70], off=[0, 0, 35],
         p=["4 küçük ayağı kapaktaki deliklere tak.",
            "Paneli ayakların üstüne yapıştır; kablosu kapağın arkasındaki delikten girer."]),
]
HAVE = {"var": "Elinde var, şimdi provası yapılabilir",
        "sg90": "Yedek SG90 servoyla şimdi provası yapılabilir",
        "esp": "ESP32 elinde var, kapakla provası yapılabilir",
        "": "Robotistan siparişiyle gelecek"}
for s in STEPS:
    s["h"] = HAVE[s["have"]]; s["hk"] = "yes" if s["have"] else "no"

tpl = open(os.path.join(HERE, "montaj_sablon.html"), encoding="utf-8").read()
html = tpl.replace("%%OBJS%%", json.dumps(objs, ensure_ascii=False, separators=(",", ":"))).replace(
    "%%STEPS%%", json.dumps(STEPS, ensure_ascii=False, separators=(",", ":")))
out = os.path.join(HERE, "montaj-rehberi.html")
open(out, "w", encoding="utf-8").write(html)
print(out, round(len(html)/1024), "KB")
