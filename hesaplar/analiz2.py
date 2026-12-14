# Final check of the "son" layout: fit incl. plug housings, mass, walking dynamics, friction, electrics, heat, pins, cables.
import math, json, itertools, os
from model import layout
import analiz as A
D = os.path.dirname(os.path.abspath(__file__))
G = 9.81; KGCM = 0.0980665
L = layout("son"); IN = L["IN"]; B = L["BODY"]
P = {p["name"]: p for p in L["parts"]}
R = {}

def bnd(p): return (p['cx']-p['sx']/2, p['cx']+p['sx']/2, p['cy']-p['sy']/2, p['cy']+p['sy']/2, p['cz']-p['sz']/2, p['cz']+p['sz']/2)
def overlap(a, b):
    A_, B_ = bnd(a), bnd(b)
    return [min(A_[1], B_[1])-max(A_[0], B_[0]), min(A_[3], B_[3])-max(A_[2], B_[2]), min(A_[5], B_[5])-max(A_[4], B_[4])]

# ---------------- PINS (final map) ----------------
PINS = [("J1", 1, "3V3", "Mikrofon VDD"), ("J1", 2, "3V3", "Ekran VCC"), ("J1", 4, 4, "Mikrofon SCK"), ("J1", 5, 5, "Mikrofon WS"),
        ("J1", 6, 6, "Mikrofon SD"), ("J1", 7, 7, "Amfi DIN"), ("J1", 8, 15, "Amfi BCLK"), ("J1", 9, 16, "Amfi LRC"),
        ("J1", 10, 17, "Hareket SDA"), ("J1", 11, 18, "Hareket SCL"), ("J1", 12, 8, "Dokunma OUT"), ("J1", 15, 9, "Dokunma VCC"),
        ("J1", 16, 10, "Servo 1"), ("J1", 17, 11, "Servo 2"), ("J1", 18, 12, "Servo 3"), ("J1", 19, 13, "Servo 4"),
        ("J1", 21, "5V", "5 V modülü +"), ("J1", 22, "GND", "5 V modülü −"),
        ("J3", 1, "GND", "Mikrofon GND"), ("J3", 6, 42, "Ekran SCL"), ("J3", 7, 41, "Ekran SDA"), ("J3", 9, 39, "Kenar PWM"),
        ("J3", 21, "GND", "Dokunma GND"), ("J3", 22, "GND", "Ekran GND")]
def pin_x(idx): return -26.67 + (idx-1)*2.54
def pin_y(h): return -3.9 if h == "J1" else 18.9
gp = [p[2] for p in PINS if isinstance(p[2], int)]
R["pins"] = dict(used=len(gp), dup=sorted({g for g in gp if gp.count(g) > 1}), bad=[g for g in gp if g in A.FORBID],
                 free=[g for g in A.SAFE if g not in gp], gnd=sum(1 for p in PINS if p[2] == "GND"), v33=sum(1 for p in PINS if p[2] == "3V3"))

# ---------------- FIT ----------------
inner = [p for p in L["parts"] if p["inside"] and p["name"] not in ("shell", "misc")]
out = []
for p in inner:
    x0, x1, y0, y1, z0, z1 = bnd(p)
    g = dict(sol=x0-IN['x0'], sag=IN['x1']-x1, arka=y0-IN['y0'], on=IN['y1']-y1, alt=z0-IN['z0'], ust=IN['z1']-z1)
    bad = {k: round(v, 2) for k, v in g.items() if v < -0.01}
    if bad: out.append((p["name"], bad))
# chamfer: inner surface z = z0 + tf + (y - (y1 - 14))  for y > y1-14 (45 deg); check corners of inside parts
ch = []
for p in inner:
    x0, x1, y0, y1, z0, z1 = bnd(p)
    zc = B["z0"] + L["t_floor"] + (y1 - (B["y1"] - 14.0)) - 0.4
    if y1 > B["y1"] - 14 and z0 < zc and p["name"] != "tof": ch.append((p["name"], round(zc - z0, 1)))
coll = []
for a, b in itertools.combinations(inner, 2):
    if {a["name"], b["name"]} <= {"esp_jump_b", "esp_jump_f", "esp"}: continue
    o = overlap(a, b)
    if min(o) > 0.01: coll.append((a["name"], b["name"], [round(v, 1) for v in o]))
# ESP pin housings (only the pins that are used) + plugs
hous = [dict(name=f"{h}-{i}", cx=pin_x(i), cy=pin_y(h), cz=86.5, sx=2.6, sy=2.6, sz=14) for h, i, _, _ in PINS]
plug_coll = []
others = [p for p in inner if p["name"] not in ("esp_jump_b", "esp_jump_f")]
own = {"plug_oled": "oled", "plug_mic_top": "mic", "plug_mic_bot": "mic", "plug_amp": "amp", "plug_imu": "imu", "plug_touch": "touch", "plug_tof": "tof"}
for pl in L["plugs"]:
    for p in others + hous + [q for q in L["plugs"] if q is not pl]:
        if p["name"] == own[pl["name"]]: continue
        o = overlap(pl, p)
        if min(o) > 0.01: plug_coll.append((pl["name"], p["name"], [round(v, 1) for v in o]))
R["fit"] = dict(out=out, chamfer=ch, coll=coll, plug_coll=sorted({tuple([a, b]) for a, b, _ in plug_coll}))

# ---------------- MASS ----------------
m, c, I = A.massprops(L)
R["mass"] = dict(m=m, com=c, I=I, shell=P["shell"]["mass"])
grp = {}
for p in L["parts"]: grp[p["group"]] = grp.get(p["group"], 0) + p["mass"]
R["mass"]["groups"] = grp

# ---------------- WALKING ----------------
tilt = {}
for V in (3.4, 3.2, 3.0):
    me = A.max_effort(m, c, I[1], V)
    mj = {T: A.min_jerk(m, c, I[1], V, T) for T in (0.25, 0.3, 0.4, 0.5)}
    tilt[V] = dict(me=me, mj=mj)
R["tilt"] = tilt
mm_, rx, rz, Iax, th_star = A.tilt_geometry(m, c, I[1])
R["theta_star"] = math.degrees(th_star)
# swing-foot clearance when the body is tilted by theta* about the support ankle axis (x=21, z=15)
def rot(px, pz, th):
    rx_, rz_ = px - 21.0, pz - 15.0
    return 21.0 + rx_*math.cos(th) - rz_*math.sin(th), 15.0 + rx_*math.sin(th) + rz_*math.cos(th)
# the robot rolls toward +x (onto the right foot): the left foot (x -36..-6, z 0) rises
lo = min(rot(x, 0.0, -th_star)[1] for x in (-36.0, -6.0))
R["clearance"] = lo
# stability (feet now y -25..21)
fy0, fy1 = -25.0, 21.0
ds = dict(lateral=min(c[0]+36, 36-c[0]), front=fy1-c[1], back=c[1]-fy0)
tip = {k: math.degrees(math.atan2(v, c[2])) for k, v in ds.items()}
z_ss = 15 + (-rx*math.sin(th_star) + rz*math.cos(th_star))*1000
R["stab"] = dict(ds=ds, tip=tip, z_ss=z_ss, ss_lat=math.degrees(math.atan2(15, z_ss)),
                 ss_front=math.degrees(math.atan2(fy1-c[1], z_ss)), ss_back=math.degrees(math.atan2(c[1]-fy0, z_ss)))
# friction: linear (tilt) and twist (hip yaw on one foot)
def mean_r(a, b, n=200):
    s = 0.0
    for i in range(n):
        for j in range(n):
            x = (i+0.5)/n*a - a/2; y = (j+0.5)/n*b - b/2; s += math.hypot(x, y)
    return s/(n*n)
rm = mean_r(30, 46)/1000
N = m/1000*G
fr = {}
for T in (0.3, 0.5):
    tau = A.hip_yaw(m, c, I[2], T=T)*KGCM
    fr[T] = dict(tau=tau, cap03=0.3*N*rm, cap06=0.6*N*rm)
R["twist"] = dict(r_mean=rm*1000, rows=fr)
# hip servo load (yaw) vs available
R["hip_load"] = A.hip_yaw(m, c, I[2], T=0.3) / (2.0*3.4/4.8)

# ---------------- EDGE SENSOR ----------------
t = P["tof"]; sy = t["cy"] + 2; sz = t["cz"] - 2
hit = sy + sz; toe = 21.0
d0 = sz*math.sqrt(2)
# reading when the body is rolled by theta* (beam direction rotated about the y axis): vertical comp. shrinks
d_roll = sz/(math.sin(math.radians(45))*math.cos(th_star))
R["tof"] = dict(hit=hit, ahead=hit-toe, d0=d0, d_roll=d_roll, step=15.0)

# ---------------- ELECTRICS (refined servo model) ----------------
RT = 0.15; ETA = 0.87
ts34, w034, ist34 = A.servo_at(3.4)
I_RUN = 0.12          # A, MG90S moving with no load at ~3.4 V (gear friction)
I_DET = 0.006         # A, servo electronics with the signal off
I3 = dict(listen=0.110, talk=0.150, peak=0.340)
OLED, MIC, TOUCH, BOARD = 0.018, 0.0014, 0.002, 0.008
TOF, TOFMAX, MPU = 0.019, 0.040, 0.005
def bus(ocv, i_bat_direct, p5):
    v = ocv
    for _ in range(80):
        i = i_bat_direct + p5/(ETA*v)
        v = ocv - i*RT
    return v, i
walk = tilt[3.4]["mj"][0.4]
ankle_load_avg = walk["iavg"] - A.SERVO["i0"]          # load part of the average current of the loaded ankle
modes = {
    "Bekleme, dinleme": dict(direct=4*I_DET + TOF + MPU + 0.002, p5=5*(I3["listen"]+OLED+MIC+TOUCH+BOARD)),
    "Konuşma": dict(direct=4*I_DET + TOF + MPU + 0.15/0.85/3.7 + 0.002, p5=5*(I3["talk"]+OLED+MIC+TOUCH+BOARD)),
    "Yürüme (ortalama)": dict(direct=4*I_RUN + ankle_load_avg*1.5 + TOF + MPU + 0.002, p5=5*(I3["listen"]-0.02+OLED+MIC+TOUCH+BOARD)),
    "Yürüme, servo kalkış anı": dict(direct=4*ist34 + TOFMAX + MPU + 0.002, p5=5*(I3["peak"]+OLED+MIC+TOUCH+BOARD)),
    "Mutlak en kötü (+ yüksek ses)": dict(direct=4*ist34 + TOFMAX + MPU + 1.0/0.85/3.3, p5=5*(I3["peak"]+OLED+MIC+TOUCH+BOARD)),
}
el = {}
for k, md in modes.items():
    el[k] = {ocv: bus(ocv, md["direct"], md["p5"]) for ocv in (4.15, 3.75, 3.5, 3.3)}
    el[k]["i5"] = md["p5"]/5
R["el"] = el
R["boost_in_peak"] = modes["Yürüme, servo kalkış anı"]["p5"]/(ETA*el["Yürüme, servo kalkış anı"][3.5][0])
R["ldo"] = dict(i_peak=I3["peak"]+OLED+MIC+TOUCH+BOARD, w_avg=(5-3.3)*(I3["listen"]+OLED+MIC+TOUCH+BOARD), w_peak=(5-3.3)*(I3["peak"]+OLED+MIC+TOUCH+BOARD))
cap = 0.95*0.85
ia = {k: el[k][3.75][1] for k in el}
prof = {"Sadece bekleme": (1, 0, 0), "Az kullanım (80/15/5)": (0.8, 0.15, 0.05), "Orta (70/20/10)": (0.7, 0.2, 0.1),
        "Çok (50/30/20)": (0.5, 0.3, 0.2), "Sürekli yürüme": (0, 0, 1)}
keys = ["Bekleme, dinleme", "Konuşma", "Yürüme (ortalama)"]
R["life"] = {k: (sum(w[j]*ia[keys[j]] for j in range(3)), cap/sum(w[j]*ia[keys[j]] for j in range(3))) for k, w in prof.items()}
# capacitor: how long 1000 uF holds the servo spike if the battery path were absent, and ripple share
R["cap"] = dict(dv_per_ms_at_2A=2.0*0.001/0.001)
# path loss in single vs doubled jumper wires (28 AWG CCA ~0.34 ohm/m), 200 mm of power wire in total
R["wire"] = dict(single=0.34*0.2, double=0.34*0.2/2)

# ---------------- HEAT ----------------
th = []
for vb in (3.2, 3.6, 3.9, 4.1):
    p = (5.0-vb)*1.0
    th.append((vb, p, 25 + p*70, min(1.0, (120-25)/70/(5.0-vb))))
A_sh = L["shell_area"]/1e6
p_idle = 5*(I3["listen"]+OLED+MIC+TOUCH+BOARD)/ETA - 5*(I3["listen"]+OLED+MIC+TOUCH+BOARD) + (5-3.3)*(I3["listen"]+OLED+MIC+TOUCH+BOARD) + 3.3*I3["listen"] + 3.7*(TOF+MPU)
p_talk = p_idle + 3.3*(I3["talk"]-I3["listen"]) + 1.7*(I3["talk"]-I3["listen"]) + 0.15*0.15/0.85
# sun: panel 66x66 absorbs ~85 % of 700 W/m2 (behind a window), 10 % becomes electricity; both faces shed heat
Ap = 0.066*0.066
q = 700*Ap*0.85*0.9
dT_panel = q/(12*2*Ap)
R["heat"] = dict(tp=th, air_charge=1.3/(11*A_sh), p_idle=p_idle, air_idle=p_idle/(11*A_sh), p_talk=p_talk, air_talk=p_talk/(11*A_sh),
                 panel_q=q, panel_dT=dT_panel, area_cm2=L["shell_area"]/100)

# ---------------- CABLES ----------------
def man(a, b): return sum(abs(a[i]-b[i]) for i in range(3))
def route(a, b): return 1.2*man(a, b)
def esp(h, i): return (pin_x(i), pin_y(h), 80.0)
EP = {"mic_top": (-27, 11.4, 77.5), "mic_bot": (-27, 11.4, 66.5), "amp": (-19.5, -17.5, 80.7), "oled": (0, 10.4, 74.5),
      "tof": (0, 17.0, 56), "imu": (19.5, 1.3, 84.5), "touch": (20.5, -14, 74.0), "boost_out": (-11, -24.4, 90),
      "perf_sig": (0, -8, 68), "perf_amp": (-8, -16, 68), "perf_imu": (8, 2, 68), "perf_tof": (0, 12, 68)}
J = [("Mikrofon VDD", "mic_top", "J1", 1), ("Mikrofon GND", "mic_top", "J3", 1), ("Mikrofon SD", "mic_top", "J1", 6),
     ("Mikrofon SCK", "mic_bot", "J1", 4), ("Mikrofon WS", "mic_bot", "J1", 5),
     ("Amfi DIN", "amp", "J1", 7), ("Amfi BCLK", "amp", "J1", 8), ("Amfi LRC", "amp", "J1", 9),
     ("Ekran VCC", "oled", "J1", 2), ("Ekran GND", "oled", "J3", 22), ("Ekran SCL", "oled", "J3", 6), ("Ekran SDA", "oled", "J3", 7),
     ("Servo 1 sinyal", "perf_sig", "J1", 16), ("Servo 2 sinyal", "perf_sig", "J1", 17), ("Servo 3 sinyal", "perf_sig", "J1", 18), ("Servo 4 sinyal", "perf_sig", "J1", 19),
     ("Kenar PWM", "tof", "J3", 9), ("Hareket SDA", "imu", "J1", 10), ("Hareket SCL", "imu", "J1", 11),
     ("Dokunma OUT", "touch", "J1", 12), ("Dokunma VCC", "touch", "J1", 15), ("Dokunma GND", "touch", "J3", 21),
     ("5 V modülü + (yarısı lehim)", "boost_out", "J1", 21), ("5 V modülü − (yarısı lehim)", "boost_out", "J1", 22)]
rows = [(n, f"{h}-{i}", round(route(EP[e], esp(h, i)))) for n, e, h, i in J]
for n, a, b in (("Amfi Vin", "amp", "perf_amp"), ("Amfi GND", "amp", "perf_amp"), ("Hareket VCC", "imu", "perf_imu"), ("Hareket GND", "imu", "perf_imu"),
                ("Kenar VCC", "tof", "perf_tof"), ("Kenar GND", "tof", "perf_tof")):
    rows.append((n, "plaket", round(route(EP[a], EP[b]))))
sold = [("TP4056 OUT+ → ana anahtar ×2", (10, -25.9, 88), (31.5, -16, 64)), ("Ana anahtar → plaket + ray ×2", (31.5, -16, 64), (8, -16, 50)),
        ("TP4056 OUT− → plaket − ray ×2", (10, -25.9, 88), (5, -16, 50)), ("Plaket + ray → 5 V modülü girişi", (-8, -18, 50), (-33, -24.4, 86)),
        ("Plaket − ray → 5 V modülü GND", (-5, -18, 50), (-33, -24.4, 86)), ("Panel + → panel anahtarı", (0, -15, 102.4), (0, -22, 95)),
        ("Panel anahtarı → TP4056 IN+", (2, -22, 91.5), (33, -25, 92.5)), ("Panel − → TP4056 IN−", (2, -15, 102.4), (33, -25, 92.5)),
        ("Hoparlör → amfi", (-34, 2, 63), (-34, -10, 64)), ("Pil fişi → TP4056 B+ B−", (30, -24.6, 79), (10, -25.9, 86))]
srows = [(n, round(route(a, b))) for n, a, b in sold]
srv = []
for nm, a in (("Bilek servosu", (21, 0, 22)), ("Kalça servosu", (18, -2, 52))):
    via = (18, -2, 42); bpt = (0, -3, 68)
    if nm.startswith("Bilek"): need = 1.3*(man(a, via) + man(via, bpt)) + 40
    else: need = 1.3*man(a, bpt) + 10
    srv.append((nm, round(need)))
n_plug = len(rows); n_double = 6; n_sold_single = 2; n_panel = 3
R["cables"] = dict(rows=rows, sold=srows, servo=srv, budget=dict(plug=n_plug, power_double=n_double, boost_in=n_sold_single, panel=n_panel))

json.dump(R, open(os.path.join(D, "analiz_son.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
json.dump(dict(body=B, wall=L["t_side"], parts=L["parts"]), open(os.path.join(D, "yerlesim.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---------------- PRINT ----------------
print("PINS", R["pins"])
print("FIT out", out, "chamfer", ch); print("coll", coll); print("plug coll", R["fit"]["plug_coll"])
print(f"MASS {m:.1f} g, CoM {[round(v,1) for v in c]}, shell {P['shell']['mass']:.1f}, groups", {k: round(v, 1) for k, v in grp.items()})
print("I", [f"{v:.2e}" for v in I], "theta*", round(R["theta_star"], 1), "clearance", round(lo, 1))
for V, tt in tilt.items():
    print(f" V {V}: static {tt['me']['static_margin']:.2f}x, max-effort {tt['me']['t']:.3f}s; " +
          "; ".join(f"T{T}: {mj['margin']:.2f}x ipk {mj['ipk']:.2f} mu {mj['a_lin']/G:.3f}" for T, mj in tt["mj"].items()))
print("STAB", {k: (round(v, 1) if isinstance(v, float) else {a: round(b, 1) for a, b in v.items()}) for k, v in R["stab"].items()})
print("TWIST r_mean mm", round(R["twist"]["r_mean"], 1), {T: {k: round(v*1000, 2) for k, v in d.items()} for T, d in fr.items()}, "(mN*m)")
print("hip load", round(R["hip_load"]*100, 1), "%")
print("TOF", {k: round(v, 1) for k, v in R["tof"].items()})
for k, e in el.items():
    print(f" {k:32s} 5V {e['i5']:.3f} A | " + " | ".join(f"{oc}: {e[oc][0]:.2f} V {e[oc][1]:.2f} A" for oc in (4.15, 3.75, 3.5, 3.3)))
print("boost in peak", round(R["boost_in_peak"], 2), "LDO", {k: round(v, 3) for k, v in R["ldo"].items()})
for k, (a, h) in R["life"].items(): print(f"  {k:24s} {a:.3f} A {h:.2f} h")
print("wire", R["wire"])
print("HEAT", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in R["heat"].items() if k != "tp"})
for r in th: print("  TP4056", [round(x, 2) for x in r])
for r in rows: print("  J", r, "OK" if r[2] <= 90 else "UZUN")
for r in srows: print("  S", r)
print("  servo", srv)
print("budget", R["cables"]["budget"], "total jumpers", n_plug + n_double + n_sold_single)
