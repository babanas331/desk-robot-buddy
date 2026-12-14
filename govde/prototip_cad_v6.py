# -*- coding: utf-8 -*-
"""Prototip sayfası: çizilen gerçek parçalar (CAD) + iç yerleşim + kontrol sonuçları -> robot-prototip.html"""
import base64, json, math, os, subprocess
import numpy as np
import govde_cad as G
import kontrol as K

HERE = os.path.dirname(os.path.abspath(__file__))
CHROME = r"C:/Program Files/Google/Chrome/Application/chrome.exe"
R = json.load(open(os.path.join(HERE, "kontrol_sonuc.json"), encoding="utf-8"))

def to3(m, nd=2):
    """dünya (x sağ, y ön, z yukarı) -> three (x = -x, y = z, z = y); dönme matrisi, ayna değil"""
    t = m.to_mesh()
    v = np.asarray(t.vert_properties)[:, :3]
    v3 = np.stack([-v[:, 0], v[:, 2], v[:, 1]], axis=1)
    return dict(v=np.round(v3, nd).ravel().tolist(), f=np.asarray(t.tri_verts).ravel().tolist())

def fmt(x, n=1):
    return f"{x:.{n}f}".replace(".", ",")

world, prints, info = G.build()
SHELL = "#EEF0EC"; SERVO = "#3D6FB6"; HORN = "#F4F4F0"; SOLAR = "#24406E"
COL = dict(power="#D9534F", brain="#2E9E6A", wire="#B04AC0", face="#2A3330", sound="#E59A2F", opt="#19A8B8", pla="#B9C1BA")

# ------------------------------------------------------------------ 3B sahnedeki nesneler
objs = []
def add(name, m, color, kind, label="", num=None, opacity=1.0):
    d = to3(m); d.update(n=name, c=color, k=kind, l=label, o=opacity)
    if num: d["no"] = num
    objs.append(d)

add("govde", world["govde"], SHELL, "shell", "Gövde")
add("kapak", world["kapak"], SHELL, "lid", "Kapak")
for k in ("bacak_sag", "bacak_sol", "ayak_sag", "ayak_sol"):
    side = "R" if k.endswith("sag") else "L"
    add(k, world[k], SHELL, "leg" + side, {"bacak": "Bacak", "ayak": "Ayak"}[k.split("_")[0]])
for x, y in G.SPACER_XY:
    add("panel_ayagi", G.cyl_z(x, y, G.ZT + 1.2, G.ZT + 4.2, 3.0, 24), SHELL, "lid", "Panel ayağı")
add("panel", G.box(-33, 33, -33, 33, G.ZT + 4.2, G.ZT + 7.2), SOLAR, "lid", "Güneş paneli", num=19)
# servolar: kalça (duran kısım gövdede, kol bacakla döner), bilek (bacakla döner)
for s, side in ((1, "R"), (-1, "L")):
    st, mv = K.hip(s, G.D_NOM)
    add(f"kalca_{side}", st, SERVO, "in", "Kalça servosu MG90S", num=1 if s < 0 else 2)
    add(f"kalca_kol_{side}", mv, HORN, "leg" + side, "Kalça servosunun kolu")
    st, mv = K.ankle(s, G.D_NOM)
    add(f"bilek_{side}", st, SERVO, "leg" + side, "Bilek servosu MG90S", num=3)
    add(f"bilek_kol_{side}", mv, HORN, "leg" + side, "Bilek servosunun kolu")

# iç parçalar: numara, ad, renk grubu, nerede
INNER = [
    ("pertinaks", 4, "Pertinaks (22 pin, 1000 µF, fişler)", "power", "Tabanın ortası, iki kalça servosunun arası. Servo fişleri ve sensörlerin güç pinleri burada."),
    ("pil", 5, "LiPo 950 mAh", "power", "Arka duvarın altında dik; yanlarda dolgu, önde 12 mm'lik dudak tutar."),
    ("esp32", 6, "ESP32-S3 kartı", "brain", "Kapağın altına modülün metal kapağından köpük bantla yapışır, pinleri aşağıda. USB ucu sağ duvarın üstündeki çentikte."),
    ("esp_pin_row_arka", 7, "ESP32 kablo sıraları", "wire", "Kartın altında iki sıra fiş; kalça servolarının ve plaketin üstünde kalıyor."),
    ("oled", 8, "Ekran OLED", "face", "Ön duvarda iki rayın arasında, baş aşağı (pinler altta). Görüntü pencerenin ortasına gelene kadar kaydırılıp yapıştırılır."),
    ("hoparlor", 9, "Hoparlör 20×30", "sound", "Sol duvarda iki rayın arasında, zarı ızgaraya bakar; altında küçük takoz."),
    ("amfi", 10, "Amfi MAX98357", "sound", "Sol duvarın arka kısmı, hoparlörün arkasında."),
    ("mikrofon", 11, "Mikrofon INMP441", "sound", "Ön duvarın sol alt kısmında (karşıdan bakınca sağda), halkanın içinde; ses deliği olan düz yüzü 3 mm deliğe bakar."),
    ("tp4056", 12, "Şarj modülü TP4056", "power", "Arka duvarın üst sağı, duvardan 3,5 mm uzakta iki dikmeye dayalı, iki küçük takozun üstünde. USB-C sağ duvardaki pencereden çıkar, arkasında havalandırma."),
    ("5v_modul", 13, "5 V modülü", "power", "Arka duvarın üst solu, küçük takoza oturur."),
    ("ana_anahtar", 14, "Ana anahtar IC139", "power", "Sağ duvarın alt arkası, 6,4 mm delikten somunla."),
    ("panel_anahtari", 15, "Panel anahtarı 7×7", "power", "Arka duvarda, iki tutucunun arası; düğmesi 4,4 mm delikten çıkar."),
    ("kenar_sensoru", 16, "Kenar sensörü VL53L0X", "opt", "Ön alt pahın arkasında iki rayın üstünde, 45° aşağı bakar; dışarıdan küçük pencere görünür."),
    ("mpu6050", 17, "Hareket sensörü MPU6050", "opt", "Sağ duvarın ön kısmı, ESP32 çentiğinin altında."),
    ("ttp223", 18, "Dokunma sensörü TTP223", "opt", "Sağ duvarın ortası, içten yapışık. Dışta oyuk halka nereye dokunulacağını gösterir."),
]
boxes = {b[0]: b for b in K.comp_boxes()}
rows_html = []
row_names = []
for name, no, label, grp, where in INNER:
    if name == "mikrofon":
        m = K.mic_model(); dims = "⌀14 × 1,2"; mass = 1.5
    elif name == "kenar_sensoru":
        m = K.tof_model()[0]; dims = "25 × 15,6"; mass = 2.0
    else:
        b = boxes[name]; m = K.bm(b); mass = b[7]
        dims = f"{b[2]-b[1]:g} × {b[4]-b[3]:g} × {b[6]-b[5]:g}".replace(".", ",")
    add(name, m, COL[grp], "in", label, num=no)
    if name == "esp_pin_row_arka":
        add("esp_pin_row_on", K.bm(boxes["esp_pin_row_on"]), COL[grp], "in", label, num=no)
        mass = boxes["esp_pin_row_arka"][7] + boxes["esp_pin_row_on"][7]
        dims = "2 sıra × 56 × 14"
    rows_html.append(f'<tr><td class="no">{no}</td><td>{label}</td><td>{where}</td><td class="m">{dims}</td><td class="num">{fmt(mass, 1)} g</td></tr>')
    row_names.append(name)
servo_rows = [
    (1, "Kalça servosu MG90S, sol", "Gövde tabanındaki delikten içeriden takılır, kulakları tabandaki altlıklara kendi vidasıyla vidalanır. Mili aşağıda, bacağın üst plakasındaki çift kola girer."),
    (2, "Kalça servosu MG90S, sağ", "Solun aynası."),
    (3, "Bilek servoları MG90S (2)", "Bacağın içinde dik, mili öne bakar. Ayağın önündeki kanatta yukarı bakan tek kola takılır."),
]
srows = [f'<tr><td class="no">{n}</td><td>{l}</td><td>{w}</td><td class="m">22,8 × 12,2 × 28,5</td><td class="num">13,9 g</td></tr>' for n, l, w in servo_rows]
row_names = ["kalca_L", "kalca_R", "bilek_R"] + row_names
rows_html = srows + rows_html + ['<tr><td class="no">19</td><td>Güneş paneli</td><td>Kapağın üstünde 4 küçük ayağın üstünde, 3 mm hava boşluğuyla. Kablosu arkadaki delikten girer.</td><td class="m">66 × 66 × 3</td><td class="num">12,0 g</td></tr>']
row_names.append("panel")

# kenar sensörünün bakışı (dünya): pencere merkezinden 45° aşağı masaya
sl = G.CH*math.sqrt(2); mid = 0.5 + 0.75/sl
wy, wz = G.Y1 - G.CH + G.CH*mid, G.Z0 + G.CH*mid
beam = dict(a=[0, wz, wy], b=[0, 0.4, wy + wz])

# ------------------------------------------------------------------ dış görünüş resimleri (şeffaf PNG)
rd = dict(robot=[o for o in objs if not o["n"].startswith("esp_pin_row")],
          baski=[])
xoff = 0
for k in ("deneme_parcasi", "ayak_sol", "ayak_sag", "bacak_sol", "bacak_sag", "kapak", "govde"):   # ayna yüzünden ters sıra: soldan gövde
    m = prints[k]; bb = m.bounding_box()
    mm = m.translate([xoff - bb[0], -(bb[1] + bb[4])/2, 0])
    d = to3(mm); d["c"] = "#EEF0EC" if k != "deneme_parcasi" else "#D9C9A3"; rd["baski"].append(d)
    xoff += (bb[3] - bb[0]) + 10
cx = xoff/2
for d in rd["baski"]:
    v = d["v"]
    for i in range(0, len(v), 3): v[i] = round(v[i] + cx, 2)   # three x = -x: ortala
html = open(os.path.join(HERE, "render_sablon.html"), encoding="utf-8").read().replace("%%DATA%%", json.dumps(rd))
rp = os.path.join(HERE, "render.html"); open(rp, "w", encoding="utf-8").write(html)
imgs = {}
os.makedirs(os.path.join(HERE, "resim"), exist_ok=True)
for v, (w, h) in dict(on=(330, 520), sol=(330, 520), sag=(330, 520), arka=(330, 520), baski=(1000, 380)).items():
    out = os.path.join(HERE, "resim", f"dis_{v}.png").replace("\\", "/")
    url = "file:///" + rp.replace("\\", "/") + f"#v={v}&w={w}&h={h}"
    subprocess.run([CHROME, "--headless=new", f"--window-size={w},{h}", "--default-background-color=00000000",
                    "--force-device-scale-factor=2", "--virtual-time-budget=8000", f"--screenshot={out}", url],
                   capture_output=True, timeout=90)
    from PIL import Image
    im = Image.open(out); bb = im.getchannel("A").getbbox()
    if bb: im.crop((max(0, bb[0]-8), max(0, bb[1]-8), min(im.width, bb[2]+8), min(im.height, bb[3]+8))).save(out)
    imgs[v] = "data:image/png;base64," + base64.b64encode(open(out, "rb").read()).decode()
dilim = "data:image/png;base64," + base64.b64encode(open(os.path.join(HERE, "resim", "dilim_seffaf.png"), "rb").read()).decode()

# ------------------------------------------------------------------ sayfa
k = R["kutle"]; yp = R["yurume_payi"]; dv = R["devrilme"]
rep = {
    "%%OBJS%%": json.dumps([{kk: o[kk] for kk in ("v", "f", "c", "k", "n", "l", "o") if kk in o} | ({"no": o["no"]} if "no" in o else {}) for o in objs], ensure_ascii=False, separators=(",", ":")),
    "%%BEAM%%": json.dumps(beam), "%%ROWNAMES%%": json.dumps(row_names), "%%ROWS%%": "\n".join(rows_html),
    "%%HIP%%": json.dumps([G.HX, G.HY]),
    "%%IMG_ON%%": imgs["on"], "%%IMG_SOL%%": imgs["sol"], "%%IMG_SAG%%": imgs["sag"], "%%IMG_ARKA%%": imgs["arka"], "%%IMG_BASKI%%": imgs["baski"],
    "%%IMG_DILIM%%": dilim,
    "%%MASS%%": f"{k['toplam']:.0f}", "%%CZ%%": fmt(k["agirlik_merkezi"][2]), "%%CY%%": fmt(abs(k["agirlik_merkezi"][1])),
    "%%THETA%%": fmt(R["yatma_acisi"]),
    "%%M05%%": fmt(yp["3.4"]["0.5"], 2), "%%M05L%%": fmt(yp["3.0"]["0.5"], 2), "%%M04%%": fmt(yp["3.4"]["0.4"], 2), "%%M04L%%": fmt(yp["3.0"]["0.4"], 2),
    "%%M03%%": fmt(yp["3.4"]["0.3"], 2), "%%M03L%%": fmt(yp["3.0"]["0.3"], 2), "%%M025%%": fmt(yp["3.4"]["0.25"], 2), "%%M025L%%": fmt(yp["3.0"]["0.25"], 2),
    "%%T_ON%%": fmt(dv["one"]), "%%T_ARKA%%": fmt(dv["arkaya"]), "%%T_YAN%%": fmt(dv["yana"]),
    "%%SWING%%": fmt(R["havadaki_ayak_mm"]), "%%HIPLOAD%%": fmt(R["kalca_yuku_%"]),
    "%%OPP_IN%%": str(R["bacaklar_birbirine"]["ice_ilk_carpma"]), "%%OPP_OUT%%": str(R["bacaklar_birbirine"]["disa_ilk_carpma"]),
    "%%G_GOVDE%%": fmt(k["baskili"]["govde"]), "%%G_KAPAK%%": fmt(k["baskili"]["kapak"]), "%%G_BACAK%%": fmt(k["baskili"]["bacak_sag"]), "%%G_AYAK%%": fmt(k["baskili"]["ayak_sag"]),
}
tpl = open(os.path.join(HERE, "prototip_cad_sablon.html"), encoding="utf-8").read()
for a, b in rep.items():
    assert a in tpl, a
    tpl = tpl.replace(a, b)
left = [t for t in tpl.split("%%")[1::2] if t.isupper() and len(t) < 20]
assert not left, left
out = os.path.join(HERE, "robot-prototip.html")
open(out, "w", encoding="utf-8").write(tpl)
print(out, round(len(tpl)/1024), "KB")
