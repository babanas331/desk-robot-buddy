# Builds robot-prototip.html from yerlesim.json
import json, math, os
D = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(os.path.join(D, "yerlesim.json"), encoding="utf-8"))
B = data["body"]; parts = data["parts"]

# ---- numbers / labels for the cutaways ----
order = ["hip_sol", "hip_sağ", "perf", "battery", "esp", "esp_jump_f", "oled", "speaker", "amp", "mic",
         "tp4056", "boost", "sw_main", "sw_panel", "tof", "imu", "touch"]
num = {n: i+1 for i, n in enumerate(order)}
P = {p["name"]: p for p in parts}
where = {
    "hip_sol": "Gövde tabanı, sol. Mili tabandan aşağı bacağa iner.",
    "hip_sağ": "Gövde tabanı, sağ. Mili tabandan aşağı bacağa iner.",
    "perf": "Tabanın ortası, iki kalça servosunun arası. Servo fişleri ve sensörlerin güç pinleri burada.",
    "battery": "Arka duvarın altı, dik duruyor. Ağırlık aşağıda kalsın diye en altta.",
    "esp": "Üst katta yatay, pinleri aşağı bakıyor. Programlama USB'si sağ duvardaki delikte, kartın üstü ile tavan arası 1,6 mm.",
    "esp_jump_f": "Kartın altında iki sıra kablo; kalça servolarının ve plaketin üstünde kalıyor.",
    "oled": "Ön yüzün ortası, yüz penceresinin arkası. Baş aşağı takılı, pinleri altta; görüntü yazılımla çevrilir.",
    "speaker": "Sol yan duvar, kulak ızgarasının arkası. Arkası kapalı küçük yuva.",
    "amp": "Sol yan duvarın arka kısmı, pilin üstünde; hoparlöre kısa kablo.",
    "mic": "Ön duvarın sol alt kısmı; ses deliği ön yüzde. Fişleri ESP32 kartına değmesin diye aşağıda.",
    "tp4056": "Arka duvarın üst sağı, pilden 5 mm yukarıda. USB-C şarj soketi sağ yandan dışarı bakar; çipli yüzü içe dönük, arkasında havalandırma.",
    "boost": "Arka duvarın üst solu.",
    "sw_main": "Sağ yan duvarın alt arkası. Kolu dışarıda.",
    "sw_panel": "Arka duvarın üst ortası, şarj modülü ile 5 V modülünün arası. Panelin kablosu hemen üstündeki delikten iner.",
    "tof": "Ön alt köşedeki eğik yüzeyin (pah) arkasında, 45° aşağı bakıyor. Pinleri alt kenarda, fişleri plakete değmesin diye. Dışarıdan sadece küçük koyu bir pencere görünür.",
    "imu": "Sağ iç duvarın ön kısmı, ESP32'nin USB ucunun altında. Fişleri kartın iki kablo sırası arasından geçer.",
    "touch": "Sağ yan duvarın üst ortası, içten duvara yapışık. Dışarıda işaretli yere dokununca 1 mm duvarın içinden algılar.",
}

def bnd(p):
    return (p["cx"]-p["sx"]/2, p["cx"]+p["sx"]/2, p["cy"]-p["sy"]/2, p["cy"]+p["sy"]/2, p["cz"]-p["sz"]/2, p["cz"]+p["sz"]/2)

GROUP_CLASS = {"pla": "g-pla", "servo": "g-servo", "power": "g-power", "brain": "g-brain", "wire": "g-wire",
               "face": "g-face", "sound": "g-sound", "opt": "g-opt"}

def cutaway(view):
    # view 'front': horizontal x, sort by y (back first); 'side': horizontal y (front to the right), sort by x
    S = 4.0
    if view == "front":
        h0, h1 = -48, 48
    else:
        h0, h1 = -40, 105
    v0, v1 = 0, 122
    W = (h1-h0)*S; H = (v1-v0)*S
    def X(h): return (h-h0)*S
    def Y(v): return (v1-v)*S
    out = [f'<svg viewBox="0 0 {W:.0f} {H+30:.0f}" role="img" aria-label="{"Önden" if view=="front" else "Yandan"} kesit: gövdenin içindeki modüllerin yerleşimi">']
    # table line
    out.append(f'<line class="table" x1="0" y1="{Y(0):.1f}" x2="{W:.0f}" y2="{Y(0):.1f}"/>')
    # body shell outline
    if view == "front":
        out.append(f'<rect class="shell" x="{X(B["x0"]):.1f}" y="{Y(B["z1"]):.1f}" width="{(B["x1"]-B["x0"])*S:.1f}" height="{(B["z1"]-B["z0"])*S:.1f}" rx="14"/>')
    else:
        pts = [(B["y0"], B["z0"]), (B["y1"]-14, B["z0"]), (B["y1"], B["z0"]+14), (B["y1"], B["z1"]), (B["y0"], B["z1"])]
        out.append('<polygon class="shell" points="' + " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in pts) + '"/>')
    seq = [p for p in parts if p["name"] not in ("shell", "misc")]
    key = (lambda p: p["cy"]) if view == "front" else (lambda p: -p["cx"])
    for p in sorted(seq, key=key):
        x0, x1, y0, y1, z0, z1 = bnd(p)
        h_lo, h_hi = (x0, x1) if view == "front" else (y0, y1)
        cls = GROUP_CLASS.get(p["group"], "g-pla") + (" opt" if p.get("optional") else "")
        if p["name"].startswith(("leg_", "foot_")):
            cls += " outer"
        out.append(f'<rect class="part {cls}" x="{X(h_lo):.1f}" y="{Y(z1):.1f}" width="{(h_hi-h_lo)*S:.1f}" height="{(z1-z0)*S:.1f}" rx="2"><title>{p["label"]}</title></rect>')
    # tof beam in side view
    if view == "side":
        t = P["tof"]; sy = t["cy"]+t["sy"]/2; sz = t["cz"]
        d = sz/math.tan(math.radians(45))
        out.append(f'<line class="beam" x1="{X(sy):.1f}" y1="{Y(sz):.1f}" x2="{X(sy+d):.1f}" y2="{Y(0):.1f}"/>')
        out.append(f'<circle class="beam-dot" cx="{X(sy+d):.1f}" cy="{Y(0):.1f}" r="5"/>')
        out.append(f'<text class="lbl" x="{X(sy+d):.1f}" y="{Y(0)-14:.1f}" text-anchor="middle">baktığı nokta</text>')
        out.append(f'<text class="lbl" x="{X(sy)+14:.1f}" y="{Y(sz)+6:.1f}">45°</text>')
    # number badges for inside parts
    OFF = {"front": {"perf": (-6, 47), "battery": (-24, 64), "oled": (8, 92), "tof": (9, 53), "esp": (0, 98.4),
                     "speaker": (-30, 55), "amp": (-29, 76), "mic": (-21, 72), "tp4056": (16, 92.5), "boost": (-16, 92),
                     "sw_main": (29, 61), "sw_panel": (0, 91.5), "imu": (29, 84), "touch": (32, 98)},
           "side": {"hip_sol": (-10, 49), "perf": (4, 54), "speaker": (-3, 66), "sw_main": (-16, 62), "sw_panel": (-25, 92),
                    "imu": (8, 84), "touch": (-14, 98), "amp": (-17, 76), "tp4056": (-25, 99), "boost": (-25, 86), "oled": (24, 92), "mic": (24, 72),
                    "battery": (-25, 55)}}
    for n in order:
        if n not in P: continue
        p = P[n]
        if view == "side" and n == "hip_sağ": continue
        if view == "front" and n == "esp_jump_f": continue
        hc = p["cx"] if view == "front" else p["cy"]
        vc = p["cz"]
        if n in OFF[view]:
            hc, vc = OFF[view][n]
        cls = "badge opt" if p.get("optional") else "badge"
        out.append(f'<g class="{cls}"><circle cx="{X(hc):.1f}" cy="{Y(vc):.1f}" r="11"/><text x="{X(hc):.1f}" y="{Y(vc)+4.5:.1f}" text-anchor="middle">{num[n]}</text></g>')
    # axis caption
    cap = "önden bakış · sol ← → sağ" if view == "front" else "yandan bakış · arka ← → ön"
    out.append(f'<text class="cap" x="{W/2:.0f}" y="{H+22:.0f}" text-anchor="middle">{cap}</text>')
    out.append('</svg>')
    return "\n".join(out)

front_svg = cutaway("front")
side_svg = cutaway("side")

# ---- centre of mass and margins ----
def com(include_opt):
    ps = [p for p in parts if include_opt or not p.get("optional")]
    m = sum(p["mass"] for p in ps)
    return m, sum(p["mass"]*p["cx"] for p in ps)/m, sum(p["mass"]*p["cy"] for p in ps)/m, sum(p["mass"]*p["cz"] for p in ps)/m
m, cx, cy, cz = com(False)
mo, cxo, cyo, czo = com(True)
L = 2.1
lat = 2.1  # cm lateral shift to the foot centre
theta = math.degrees(math.asin(min(1, lat/(cz/10))))
def need(mass_g, L_cm, h_cm, th_deg, t):
    mkg = mass_g/1000
    I = mkg*(h_cm/100)**2
    a = 4*math.radians(th_deg)/t**2
    return mkg*L_cm + I*a/9.81*100
avail = {3.4: 2.0*3.4/4.8, 3.0: 2.0*3.0/4.8}
rows = []
for label, t in (("Yavaş (0,5 sn'de eğilme)", 0.5), ("Hızlı (0,25 sn'de eğilme)", 0.25)):
    n_ = need(mo, L, czo/10, theta, t)
    rows.append((label, n_, avail[3.4]/n_, avail[3.0]/n_))
AN = json.load(open(os.path.join(D, "analiz_son.json"), encoding="utf-8"))
theta = AN["theta_star"]
print("com", m, cx, cy, cz, "with opt", mo, czo, "theta", theta)
for r in rows: print(r)

# ---- placement table ----
trs = []
for n in order:
    p = P[n]
    dims = f'{p["sx"]:g} × {p["sy"]:g} × {p["sz"]:g}'
    opt = ' <span class="mk">seçmeli</span>' if p.get("optional") else ""
    trs.append(f'<tr><td class="no">{num[n]}</td><td>{p["label"]}{opt}</td><td>{where[n]}</td><td class="m">{dims}</td><td class="num">{p["mass"]:g} g</td></tr>')
table_rows = "\n".join(trs)

three_parts = [dict(n=p["name"], l=p["label"], g=p["group"], o=bool(p.get("optional")), c=[p["cx"], p["cy"], p["cz"]], s=[p["sx"], p["sy"], p["sz"]])
               for p in parts if p["name"] not in ("misc",)]

tpl = open(os.path.join(D, "prototip_sablon.html"), encoding="utf-8").read()
html = (tpl.replace("%%FRONT%%", front_svg).replace("%%SIDE%%", side_svg).replace("%%ROWS%%", table_rows)
        .replace("%%PARTS%%", json.dumps(three_parts, ensure_ascii=False)).replace("%%ORDER%%", json.dumps(order, ensure_ascii=False))
        .replace("%%MASS%%", f"{mo:.0f}").replace("%%MASS0%%", f"{m:.0f}")
        .replace("%%CZ%%", f"{czo:.0f}").replace("%%CY%%", f"{abs(cyo):.1f}".replace(".", ",")).replace("%%CX%%", f"{cxo:.1f}".replace(".", ","))
        .replace("%%THETA%%", f"{theta:.0f}")
        .replace("%%SLOW34%%", f"{rows[0][2]:.1f}".replace(".", ",")).replace("%%SLOW30%%", f"{rows[0][3]:.1f}".replace(".", ","))
        .replace("%%FAST34%%", f"{rows[1][2]:.1f}".replace(".", ",")).replace("%%FAST30%%", f"{rows[1][3]:.1f}".replace(".", ","))
        .replace("%%NSLOW%%", f"{rows[0][1]:.2f}".replace(".", ",")).replace("%%NFAST%%", f"{rows[1][1]:.2f}".replace(".", ",")))
open(os.path.join(D, "robot-prototip.html"), "w", encoding="utf-8").write(html)
print("written", len(html))
