# Full engineering check of the desk robot: fit, mass properties, walking dynamics, electrics, heat, pins, cables.
import math, json, itertools, os, sys
from model import layout
D = os.path.dirname(os.path.abspath(__file__))
G = 9.81
KGCM = 0.0980665          # N*m per kg*cm
OUT = {}

def bounds(p):
    return (p['cx']-p['sx']/2, p['cx']+p['sx']/2, p['cy']-p['sy']/2, p['cy']+p['sy']/2, p['cz']-p['sz']/2, p['cz']+p['sz']/2)

# ------------------------------------------------------------------ fit
def fit(L):
    IN = L["IN"]; inner = [p for p in L["parts"] if p["inside"] and p["name"] not in ("shell", "misc")]
    out, coll = [], []
    for p in inner:
        x0, x1, y0, y1, z0, z1 = bounds(p)
        g = dict(sol=x0-IN['x0'], sag=IN['x1']-x1, arka=y0-IN['y0'], on=IN['y1']-y1, alt=z0-IN['z0'], ust=IN['z1']-z1)
        bad = {k: round(v, 2) for k, v in g.items() if v < -0.01}
        if bad: out.append((p["name"], bad))
    for a, b in itertools.combinations(inner, 2):
        A, B = bounds(a), bounds(b)
        o = [min(A[1], B[1])-max(A[0], B[0]), min(A[3], B[3])-max(A[2], B[2]), min(A[5], B[5])-max(A[4], B[4])]
        if min(o) > 0.01: coll.append((a["name"], b["name"], [round(v, 1) for v in o]))
    vin = (IN['x1']-IN['x0'])*(IN['y1']-IN['y0'])*(IN['z1']-IN['z0'])/1000
    vp = sum(p['sx']*p['sy']*p['sz'] for p in inner)/1000
    return dict(out=out, coll=coll, v_in=vin, v_parts=vp, fill=vp/vin)

# ------------------------------------------------------------------ mass properties
def massprops(L):
    ps = L["parts"]
    m = sum(p["mass"] for p in ps)
    c = [sum(p["mass"]*p[k] for p in ps)/m for k in ("cx", "cy", "cz")]
    I = [0.0, 0.0, 0.0]   # Ixx, Iyy, Izz about CoM, kg*m^2
    for p in ps:
        mk = p["mass"]/1000; sx, sy, sz = p["sx"]/1000, p["sy"]/1000, p["sz"]/1000
        f = 5/3 if p["name"] == "shell" else 1.0       # thin-walled box vs solid box
        if p["name"] == "misc": sx = sy = sz = 0.04     # wires spread through the body
        dx, dy, dz = (p["cx"]-c[0])/1000, (p["cy"]-c[1])/1000, (p["cz"]-c[2])/1000
        I[0] += f*mk*(sy**2+sz**2)/12 + mk*(dy**2+dz**2)
        I[1] += f*mk*(sx**2+sz**2)/12 + mk*(dx**2+dz**2)
        I[2] += f*mk*(sx**2+sy**2)/12 + mk*(dx**2+dy**2)
    return m, c, I

# ------------------------------------------------------------------ servo model (MG90S, Robotistan page: 2.0 kg*cm, 0.11 s/60deg @4.8 V)
SERVO = dict(stall48=2.0, t60_48=0.11, istall48=0.75, i0=0.05)
def servo_at(V):
    ts = SERVO["stall48"]*KGCM*V/4.8
    w0 = (math.pi/3)/SERVO["t60_48"]*V/4.8
    istall = SERVO["istall48"]*V/4.8
    return ts, w0, istall

AX = (21.0, 15.0)   # support-ankle roll axis (x, z) in mm; foot centre x = 21, axis height 15

def tilt_geometry(m_g, c, Iyy):
    m = m_g/1000
    rx = (c[0]-AX[0])/1000; rz = (c[2]-AX[1])/1000
    Iax = Iyy + m*(rx**2+rz**2)
    th_star = math.atan2(-rx, rz)                 # CoM straight above the ankle axis
    return m, rx, rz, Iax, th_star

def lever(rx, rz, th):                            # horizontal distance CoM -> axis (positive = CoM still inside, needs lifting)
    return -(rx*math.cos(th) + rz*math.sin(th))

def max_effort(m_g, c, Iyy, V):
    m, rx, rz, Iax, th_star = tilt_geometry(m_g, c, Iyy)
    ts, w0, ist = servo_at(V)
    th = w = t = 0.0; dt = 1e-5; amax = 0.0
    while th < th_star and t < 3:
        tau_s = max(0.0, ts*(1-w/w0)); tau_g = m*G*lever(rx, rz, th)
        a = (tau_s - tau_g)/Iax
        if a <= 0 and w <= 1e-9: return dict(ok=False, t=None)
        amax = max(amax, a); w += a*dt; th += w*dt; t += dt
    return dict(ok=True, t=t, th_star=math.degrees(th_star), static_margin=ts/(m*G*lever(rx, rz, 0)))

def min_jerk(m_g, c, Iyy, V, T):
    m, rx, rz, Iax, th_star = tilt_geometry(m_g, c, Iyy)
    ts, w0, ist = servo_at(V)
    worst = 0.0; ipk = 0.0; isum = 0.0; n = 2000; acc_pk = 0.0
    for i in range(n+1):
        s = i/n; t = s*T
        th = th_star*(10*s**3 - 15*s**4 + 6*s**5)
        w = th_star*(30*s**2 - 60*s**3 + 30*s**4)/T
        a = th_star*(60*s - 180*s**2 + 120*s**3)/T**2
        tau = Iax*a + m*G*lever(rx, rz, th)
        avail = ts*(1 - w/w0)
        ratio = tau/avail if avail > 0 else 9
        worst = max(worst, ratio)
        cur = SERVO["i0"] + max(0.0, tau)/ts*(ist - SERVO["i0"])
        ipk = max(ipk, cur); isum += cur
        acc_pk = max(acc_pk, abs(a))
    d = math.hypot(rx, rz)
    return dict(load=worst, margin=1/worst, ipk=ipk, iavg=isum/(n+1), a_lin=acc_pk*d)

def hip_yaw(m_g, c, Izz, T=0.3, ang=25):
    m = m_g/1000
    dx = (c[0]-18)/1000; dy = (c[1]+2)/1000
    I = Izz + m*(dx**2+dy**2)
    alpha = 5.774*math.radians(ang)/T**2
    return I*alpha/KGCM

def stability(c, m_g, Iyy):
    feet_x = (-36.0, 36.0); feet_y = (-19.0, 27.0)
    ds = dict(lateral=min(c[0]-feet_x[0], feet_x[1]-c[0]), front=feet_y[1]-c[1], back=c[1]-feet_y[0])
    tip = {k: math.degrees(math.atan2(v, c[2])) for k, v in ds.items()}
    m, rx, rz, Iax, th = tilt_geometry(m_g, c, Iyy)
    z_ss = AX[1] + (-rx*math.sin(th) + rz*math.cos(th))*1000
    ss_tip = math.degrees(math.atan2(15.0, z_ss))
    return ds, tip, z_ss, ss_tip

# ------------------------------------------------------------------ electrics
R = dict(hucre=0.040, jst=0.035, koruma=0.035, anahtar=0.020, kablo=0.020)   # ohm; power path wires doubled
RT = sum(R.values())
ETA = 0.87
def boost_in(p5, v): return p5/(ETA*v)
def bus_solve(ocv, i_fixed, p5, p_amp):
    v = ocv
    for _ in range(60):
        i = i_fixed + boost_in(p5, v) + (p_amp/(0.88*v) if p_amp else 0) + 0.0024
        v = ocv - i*RT
    return v, i

def electrics(walk, peak):
    I3_listen = 0.100 + 0.015 + 0.0014
    I3_talk = 0.150 + 0.015 + 0.0014
    I3_peak = 0.340 + 0.020 + 0.0014
    mpu, tof, tof_max = 0.0039, 0.019, 0.040
    modes = {}
    srv_idle = 4*0.005
    modes["Bekleme / dinleme"] = dict(i_fixed=srv_idle, p5=5*(I3_listen+mpu), p_amp=0.0)
    modes["Konuşma"] = dict(i_fixed=srv_idle, p5=5*(I3_talk+mpu), p_amp=0.15)
    modes["Yürüme (ortalama)"] = dict(i_fixed=2*walk["iavg"] + 2*0.08, p5=5*(I3_listen+mpu+tof), p_amp=0.0)
    modes["Yürüme tepe anı"] = dict(i_fixed=2*peak["ipk"] + 2*0.15, p5=5*(I3_peak+mpu+tof_max), p_amp=0.15)
    ts, w0, ist = servo_at(3.4)
    modes["Mutlak en kötü (4 servo kilitli, yüksek ses)"] = dict(i_fixed=4*ist, p5=5*(I3_peak+mpu+tof_max), p_amp=1.0)
    res = {}
    for k, md in modes.items():
        r = {}
        for ocv in (4.15, 3.75, 3.50):
            v, i = bus_solve(ocv, md["i_fixed"], md["p5"], md["p_amp"])
            r[ocv] = (v, i)
        res[k] = dict(p5=md["p5"], i5=md["p5"]/5, I3=None, r=r)
    return res, dict(I3_peak=I3_peak, ldo_peak_w=(5-3.3)*I3_peak, ldo_avg_w=(5-3.3)*I3_listen)

def battery_life(res):
    cap = 0.95*0.85
    i = {k: v["r"][3.75][1] for k, v in res.items()}
    prof = {"Sadece bekleme": (1, 0, 0), "Az kullanım (80/15/5)": (0.8, 0.15, 0.05), "Orta (70/20/10)": (0.7, 0.2, 0.1), "Çok (50/30/20)": (0.5, 0.3, 0.2), "Sürekli yürüme": (0, 0, 1)}
    keys = ["Bekleme / dinleme", "Konuşma", "Yürüme (ortalama)"]
    out = {}
    for k, w in prof.items():
        avg = sum(w[j]*i[keys[j]] for j in range(3))
        out[k] = (avg, cap/avg)
    return out

def thermal(shell_area_mm2):
    rows = []
    for vb in (3.2, 3.7, 4.0):
        p = (5.0-vb)*1.0
        theta = 70.0
        dT = p*theta
        i_lim = min(1.0, (120-25)/theta/(5.0-vb))
        rows.append((vb, p, dT, i_lim))
    A = shell_area_mm2/1e6
    h = 11.0
    air_charge = 1.3/(h*A)
    p_idle = 5*(0.1164+0.0039)/ETA          # all of it ends up as heat inside
    air_idle = p_idle/(h*A)
    return rows, air_charge, air_idle, p_idle

# ------------------------------------------------------------------ pins
PINS = [  # (header, index, gpio, function)
    ("J1", 1, "3V3", "Mikrofon VDD"), ("J1", 2, "3V3", "Ekran VCC"), ("J1", 4, 4, "Mikrofon SCK (I2S0)"), ("J1", 5, 5, "Mikrofon WS (I2S0)"),
    ("J1", 6, 6, "Mikrofon SD (I2S0)"), ("J1", 7, 7, "Amfi DIN (I2S1)"), ("J1", 8, 15, "Amfi BCLK (I2S1)"), ("J1", 9, 16, "Amfi LRC (I2S1)"),
    ("J1", 10, 17, "Hareket SDA (I2C1)"), ("J1", 11, 18, "Hareket SCL (I2C1)"), ("J1", 12, 8, "Ekran SDA (I2C0)"), ("J1", 15, 9, "Ekran SCL (I2C0)"),
    ("J1", 16, 10, "Servo 1 (LEDC)"), ("J1", 17, 11, "Servo 2 (LEDC)"), ("J1", 18, 12, "Servo 3 (LEDC)"), ("J1", 19, 13, "Servo 4 (LEDC)"),
    ("J1", 20, 14, "Kenar sensörü PWM (RMT girişi)"), ("J1", 21, "5V", "5 V hattı"), ("J1", 22, "GND", "5 V hattı GND"),
    ("J3", 1, "GND", "Mikrofon GND"), ("J3", 4, 1, "Dokunma çıkışı"), ("J3", 5, 2, "Dokunma VCC (çıkış HIGH)"), ("J3", 21, "GND", "Dokunma GND"), ("J3", 22, "GND", "Ekran GND"),
]
FORBID = {0: "açılış", 3: "açılış", 45: "açılış", 46: "açılış", 19: "USB", 20: "USB", 35: "PSRAM", 36: "PSRAM", 37: "PSRAM", 43: "seri port", 44: "seri port", 48: "LED"}
SAFE = [1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 21, 38, 39, 40, 41, 42, 47]
def pin_audit():
    gp = [p[2] for p in PINS if isinstance(p[2], int)]
    dup = sorted({g for g in gp if gp.count(g) > 1})
    bad = [(g, FORBID[g]) for g in gp if g in FORBID]
    free = [g for g in SAFE if g not in gp]
    gnd_used = sum(1 for p in PINS if p[2] == "GND"); v33 = sum(1 for p in PINS if p[2] == "3V3")
    periph = dict(I2S="2 / 2", I2C="2 / 2", LEDC="4 / 8 kanal", RMT="1 / 4 kanal")
    return dict(used=len(gp), safe=len(SAFE), dup=dup, bad=bad, free=free, gnd=f"{gnd_used} / 4", v33=f"{v33} / 2", periph=periph)

# ------------------------------------------------------------------ cables
def pin_xyz(header, idx):
    x = -26.67 + (idx-1)*2.54
    y = -3.9 if header == "J1" else 18.9
    return (x, y, 87.5)
def cables(L):
    IN = L["IN"]; P = {p["name"]: p for p in L["parts"]}
    oled = P["oled"]; mic = P["mic"]; touch = P["touch"]; amp = P["amp"]
    ends = {
        "Mikrofon": (mic["cx"], IN["y1"]-5, mic["cz"]-7), "Amfi": (amp["cx"]+3, amp["cy"], amp["cz"]+9),
        "Ekran": (0, IN["y1"]-6, oled["cz"]+12), "Plaket sinyal pinleri": (0, -16, 54), "Plaket 5 V hattı": (6, 10, 54),
        "Kenar sensörü": (0, 16, 56), "Hareket sensörü": (IN["x1"]-3, 0, 76), "Dokunma sensörü": (IN["x1"]-3, -19, touch["cz"]-14),
    }
    conns = [("Mikrofon", "J1", 1), ("Mikrofon", "J3", 1), ("Mikrofon", "J1", 4), ("Mikrofon", "J1", 5), ("Mikrofon", "J1", 6),
             ("Amfi", "J1", 7), ("Amfi", "J1", 8), ("Amfi", "J1", 9),
             ("Ekran", "J1", 2), ("Ekran", "J3", 22), ("Ekran", "J1", 12), ("Ekran", "J1", 15),
             ("Plaket sinyal pinleri", "J1", 16), ("Plaket sinyal pinleri", "J1", 17), ("Plaket sinyal pinleri", "J1", 18), ("Plaket sinyal pinleri", "J1", 19),
             ("Plaket 5 V hattı", "J1", 21), ("Plaket 5 V hattı", "J1", 22),
             ("Kenar sensörü", "J1", 20), ("Hareket sensörü", "J1", 10), ("Hareket sensörü", "J1", 11),
             ("Dokunma sensörü", "J3", 4), ("Dokunma sensörü", "J3", 5), ("Dokunma sensörü", "J3", 21)]
    rows = []
    for mod, hdr, idx in conns:
        a = pin_xyz(hdr, idx); b = ends[mod]
        man = sum(abs(a[i]-b[i]) for i in range(3))
        need = man*1.2 + 10
        rows.append((mod, f"{hdr}-{idx}", round(need), need <= 100))
    # module-to-perfboard jumpers (not ESP pins)
    extra = [("Amfi gücü → plaket", (amp["cx"]+3, amp["cy"], amp["cz"]+9), (8, -14, 54)),
             ("Kenar sensörü gücü → plaket 5 V", ends["Kenar sensörü"], (6, 10, 54)),
             ("Hareket sensörü gücü → plaket 5 V", ends["Hareket sensörü"], (6, 10, 54))]
    for name, a, b in extra:
        man = sum(abs(a[i]-b[i]) for i in range(3)); need = man*1.2 + 10
        rows.append((name, "plaket", round(need), need <= 100))
    soldered = []
    seg = [("Pil → TP4056 (JST)", (30, -24.6, 79), (8, -25, 85)), ("TP4056 OUT+ → ana anahtar", (20, -25, 84), (IN["x1"]-5, -10, 66)),
           ("Ana anahtar → plaket + ray", (IN["x1"]-5, -10, 66), (8, -10, 46)), ("TP4056 OUT− → plaket − ray", (20, -25, 84), (-8, -10, 46)),
           ("Plaket → 5 V modülü girişi", (-8, -14, 46), (-22, IN["y0"]+4, 83)), ("5 V modülü çıkışı → plaket 5 V hattı", (-22, IN["y0"]+4, 92), (6, 10, 50)),
           ("Güneş paneli → panel anahtarı", (0, -15, L["BODY"]["z1"]), (IN["x1"]-3, 3, 66)), ("Panel anahtarı → TP4056 giriş", (IN["x1"]-3, 3, 66), (10, -25, 95)),
           ("Hoparlör → amfi", (P["speaker"]["cx"], P["speaker"]["cy"], P["speaker"]["cz"]), (amp["cx"]+2, amp["cy"], amp["cz"]-9))]
    for name, a, b in seg:
        man = sum(abs(a[i]-b[i]) for i in range(3)); soldered.append((name, round(man*1.2 + 10)))
    servo = []
    for nm, a in (("Bilek servosu", (21, 0, 22)), ("Kalça servosu", (18, -2, 52))):
        via = (18, -2, 42)
        b = (6, -3, 66)
        if nm.startswith("Bilek"):
            man = sum(abs(a[i]-via[i]) for i in range(3)) + sum(abs(via[i]-b[i]) for i in range(3)); need = man*1.3 + 40
        else:
            man = sum(abs(a[i]-b[i]) for i in range(3)); need = man*1.3 + 10
        servo.append((nm, round(need), 250 - round(need)))
    return rows, soldered, servo

# ------------------------------------------------------------------ run
def run(variant):
    L = layout(variant)
    F = fit(L)
    m, c, I = massprops(L)
    res = dict(variant=variant, dims=(L["W"], L["D"], L["H"]), mass=m, com=c, I=I, fit=F)
    res["shell_mass"] = [p for p in L["parts"] if p["name"] == "shell"][0]["mass"]
    res["tilt"] = {}
    for V in (3.4, 3.0):
        me = max_effort(m, c, I[1], V)
        mj = {T: min_jerk(m, c, I[1], V, T) for T in (0.25, 0.3, 0.4, 0.5)}
        res["tilt"][V] = dict(me=me, mj=mj)
    res["hip_tau"] = hip_yaw(m, c, I[2])
    res["stab"] = stability(c, m, I[1])
    return L, res

if __name__ == "__main__":
    results = {}
    for v in ("eski", "yeni"):
        L, r = run(v)
        results[v] = r
        print(f"\n===== {v}: {r['dims']} mass {r['mass']:.1f} g (shell {r['shell_mass']:.1f}) CoM {[round(x,1) for x in r['com']]}")
        print("  fit out:", r['fit']['out'], "coll:", r['fit']['coll'], f"fill {r['fit']['fill']*100:.0f}% of {r['fit']['v_in']:.0f} cm3")
        print("  I (kg m2) xx yy zz:", [f"{x:.2e}" for x in r['I']])
        for V, t in r["tilt"].items():
            me = t["me"]
            print(f"  V={V}: static margin {me['static_margin']:.2f}x, theta* {me['th_star']:.1f} deg, max-effort tilt time {me['t']:.3f} s")
            for T, mj in t["mj"].items():
                print(f"     T={T}s: worst load {mj['load']*100:.0f}% (margin {mj['margin']:.2f}x), servo I peak {mj['ipk']:.2f} A avg {mj['iavg']:.2f} A, CoM accel {mj['a_lin']:.2f} m/s2 -> mu_req {mj['a_lin']/G:.3f}")
        print(f"  hip yaw torque 25deg/0.3s: {r['hip_tau']:.3f} kg*cm")
        ds, tip, zss, sst = r["stab"]
        print("  double support margins mm", {k: round(v, 1) for k, v in ds.items()}, "tip deg", {k: round(v, 1) for k, v in tip.items()})
        print(f"  single support CoM height {zss:.1f} mm, lateral tip angle {sst:.1f} deg")
        if v == "yeni":
            walk = r["tilt"][3.4]["mj"][0.4]; peak = r["tilt"][3.4]["mj"][0.3]
            el, ldo = electrics(walk, peak)
            print("  ELECTRICS (bus V, battery I) at OCV 4.15 / 3.75 / 3.50; R total", RT)
            for k, e in el.items():
                print(f"   {k:45s} 5V load {e['i5']:.3f} A | " + " | ".join(f"{oc}: {vv:.2f} V {ii:.2f} A" for oc, (vv, ii) in e['r'].items()))
            print("  LDO", ldo)
            bl = battery_life(el)
            for k, (a, h) in bl.items(): print(f"   {k:25s} {a:.3f} A -> {h:.1f} h")
            th, ac, ai, pi = thermal(L["shell_area"])
            for row in th: print(f"   TP4056 Vbat {row[0]} V: {row[1]:.2f} W, dT {row[2]:.0f} C, current after thermal limit {row[3]:.2f} A")
            print(f"   air rise charging {ac:.1f} C, idle heat {pi:.2f} W -> air rise {ai:.1f} C, shell area {L['shell_area']/100:.0f} cm2")
            pa = pin_audit(); print("  PINS", pa)
            rows, sold, srv = cables(L)
            for row in rows: print("   jumper", row)
            for row in sold: print("   solder", row)
            for row in srv: print("   servo", row)
            results["el"] = {k: {str(oc): e["r"][oc] for oc in e["r"]} | {"i5": e["i5"]} for k, e in el.items()}
            results["ldo"] = ldo; results["life"] = bl; results["thermal"] = (th, ac, ai, pi); results["pins"] = pa
            results["cables"] = (rows, sold, srv)
            import json as _j
            # write the layout for the prototype page
            json.dump(dict(body=L["BODY"], wall=L["t_side"], parts=L["parts"]), open(os.path.join(D, "yerlesim.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(results, open(os.path.join(D, "analiz.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print("\nsaved")
