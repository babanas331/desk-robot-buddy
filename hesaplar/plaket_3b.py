# -*- coding: utf-8 -*-
"""Dağıtım kartının (pertinaks) bitmiş hali, 3B görüntü: üstten, alttan ve kablolar takılıyken."""
import json, os, subprocess, sys
import numpy as np
import manifold3d as mf
M = mf.Manifold
HERE = os.path.dirname(os.path.abspath(__file__))
CHROME = r"C:/Program Files/Google/Chrome/Application/chrome.exe"
PITCH = 2.54

def box(x0, x1, y0, y1, z0, z1): return M.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
def cyl(cx, cy, z0, z1, r, n=24): return M.cylinder(z1 - z0, r, r, n).translate([cx, cy, z0])
def hx(c): return (c - 4) * PITCH
def hy(r): return (6 - r) * PITCH

objs = []
def add(m, color, group="kart"):
    t = m.to_mesh(); v = np.asarray(t.vert_properties)[:, :3]
    v3 = np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=1)          # three: y yukarı
    objs.append(dict(v=np.round(v3, 3).ravel().tolist(), f=np.asarray(t.tri_verts).ravel().tolist(), c=color, g=group))

def union(ms): return M.batch_boolean(ms, mf.OpType.Add)

# kart ve delikler, bakır halkalar (altta)
W, Hh = 9 * PITCH + 0.6, 13 * PITCH + 0.6
board = box(-W / 2, W / 2, -Hh / 2, Hh / 2, 0, 1.6)
holes = union([cyl(hx(c), hy(r), -1, 3, 0.5, 12) for c in range(9) for r in range(13)])
add(board - holes, "#C9A46A")
pads = union([cyl(hx(c), hy(r), -0.06, 0.0, 0.95, 16) - cyl(hx(c), hy(r), -1, 1, 0.5, 12) for c in range(9) for r in range(13)])
add(pads, "#D19A4A")
# köşe işareti (sol üst, kırmızı nokta)
add(cyl(hx(0) - 1.6, hy(0) + 1.6, 1.6, 1.65, 0.7), "#C62828")

PINS = [(c, r) for r in (0, 2, 4, 6) for c in (0, 1, 2, 4)] + [(0, 8), (1, 8), (0, 9), (1, 9), (0, 10), (6, 10), (7, 10), (8, 10)]
GROUPS = [((0, 2), 0), ((4, 4), 0), ((0, 2), 2), ((4, 4), 2), ((0, 2), 4), ((4, 4), 4), ((0, 2), 6), ((4, 4), 6),
          ((0, 1), 8), ((0, 1), 9), ((0, 0), 10), ((6, 8), 10)]
plastic = union([box(hx(c0) - 1.27, hx(c1) + 1.27, hy(r) - 1.27, hy(r) + 1.27, 1.6, 4.1) for (c0, c1), r in GROUPS])
add(plastic, "#1E1E1E")
pins = union([box(hx(c) - 0.32, hx(c) + 0.32, hy(r) - 0.32, hy(r) + 0.32, -2.6, 10.0) for c, r in PINS])
add(pins, "#E3C15A")
# alt yüz: lehim konileri, raylar (yatırılmış pinler), köprüler
solder = union([M.cylinder(1.1, 0.95, 0.35, 16).rotate([180, 0, 0]).translate([hx(c), hy(r), 0]) for c, r in PINS])
rails = union([box(hx(c) - 0.32, hx(c) + 0.32, hy(12) - 0.5, hy(0) + 0.5, -0.75, -0.11) for c in (0, 1)])
rail_solder = union([M.cylinder(0.8, 0.95, 0.5, 16).rotate([180, 0, 0]).translate([hx(c), hy(r), 0]) for c in (0, 1) for r in range(13)])
bridges = union([box(hx(2) - 0.8, hx(4) + 0.8, hy(r) - 0.75, hy(r) + 0.75, -0.7, 0) for r in (0, 2, 4, 6)] +
                [box(hx(6) - 0.8, hx(8) + 0.8, hy(10) - 0.75, hy(10) + 0.75, -0.7, 0)])
add(union([solder, rail_solder, bridges]), "#C7CCD3")
add(rails, "#AEB4BC")
# kondansatör: bacaklar 13. sıra 1. ve 2. delik, gövde kartın dışına yatık
cx = (hx(0) + hx(1)) / 2
capb = M.cylinder(12, 4, 4, 32).rotate([90, 0, 0]).translate([cx, hy(12) - 2.5, 4.0])
add(capb, "#2B2F6B")
stripe = (M.cylinder(12.02, 4.03, 4.03, 32) ^ box(cx - 5, cx - 2.2, -100, 100, -10, 20)).rotate([90, 0, 0], ) if False else None
add(box(cx - 4.05, cx - 2.6, hy(12) - 14.4, hy(12) - 2.6, 2.4, 5.6), "#B9BFE8")
legs = union([box(hx(c) - 0.25, hx(c) + 0.25, hy(12) - 0.25, hy(12) + 0.25, -2.0, 4.0) for c in (0, 1)] +
             [box(hx(c) - 0.25, hx(c) + 0.25, hy(12) - 2.6, hy(12) + 0.25, 3.75, 4.25) for c in (0, 1)])
add(legs, "#C7CCD3")
# kablolar takılı hali: servo fişleri ve dişi-dişi kablo uçları
plugs, wires = [], []
for r in (0, 2, 4, 6):
    plugs.append(box(hx(0) - 1.3, hx(2) + 1.3, hy(r) - 1.3, hy(r) + 1.3, 4.3, 18.0))
    for c, col in ((0, "#6B3E1F"), (1, "#C62828"), (2, "#EF8A17")):
        wires.append((cyl(hx(c), hy(r), 18.0, 30.0, 0.55, 10), col))
    plugs.append(box(hx(4) - 1.27, hx(4) + 1.27, hy(r) - 1.27, hy(r) + 1.27, 4.3, 18.0))
    wires.append((cyl(hx(4), hy(r), 18.0, 30.0, 0.55, 10), "#EF8A17"))
for (c, r, col) in ((0, 8, "#222222"), (1, 8, "#C62828"), (0, 9, "#222222"), (1, 9, "#C62828"), (0, 10, "#222222"),
                    (6, 10, "#2E9E6A"), (7, 10, "#2E9E6A"), (8, 10, "#2E9E6A")):
    plugs.append(box(hx(c) - 1.27, hx(c) + 1.27, hy(r) - 1.27, hy(r) + 1.27, 4.3, 18.0))
    wires.append((cyl(hx(c), hy(r), 18.0, 30.0, 0.55, 10), col))
p = union(plugs); t = p.to_mesh()
add(p, "#2A2A2A", "kablo")
for m, col in wires: add(m, col, "kablo")
# güç kabloları (altta, raylara lehimli)
for r in (11, 12):   # GND (siyah) 1. sütundan, artı (kırmızı) 2. sütundan; kırmızı siyahın altından geçer
    add(box(hx(0) - 14.5, hx(0) + 0.3, hy(r) - 0.5, hy(r) + 0.5, -1.5, -0.5), "#222222", "alt")
    add(box(hx(1) - 17.0, hx(1) + 0.3, hy(r) - 0.5, hy(r) + 0.5, -2.7, -1.7), "#C62828", "alt")
    add(box(hx(1) - 0.4, hx(1) + 0.4, hy(r) - 0.4, hy(r) + 0.4, -1.8, -0.4), "#C7CCD3", "alt")

tpl = """<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:transparent}</style>
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script></head><body><script>
const D=%%DATA%%; const q=new URLSearchParams(location.hash.slice(1)); const v=q.get('v')||'ust';
const W=900,H=700; const r=new THREE.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true});
r.setPixelRatio(2); r.setSize(W,H); r.setClearColor(0,0); document.body.appendChild(r.domElement);
const s=new THREE.Scene(); s.add(new THREE.HemisphereLight(0xffffff,0x777777,0.8));
const l=new THREE.DirectionalLight(0xffffff,0.6); l.position.set(30,80,60); s.add(l);
const l2=new THREE.DirectionalLight(0xffffff,0.35); l2.position.set(-40,-60,-30); s.add(l2);
const G=new THREE.Group(); s.add(G);
D.forEach(o=>{ if(o.g==='kablo' && v!=='kablolu') return;
  let g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.Float32BufferAttribute(o.v,3)); g.setIndex(o.f);
  g=g.toNonIndexed(); g.computeVertexNormals();
  G.add(new THREE.Mesh(g,new THREE.MeshLambertMaterial({color:o.c,side:THREE.DoubleSide}))); });
if(v==='alt') G.rotation.z=Math.PI;   // sağa doğru ters çevrilmiş kart
const c=new THREE.PerspectiveCamera(26,W/H,1,2000);
const P={ust:[0,88,52], alt:[0,88,52], kablolu:[0,105,78]}; const p=P[v];
c.position.set(p[0],p[1],p[2]); c.lookAt(0, v==='kablolu'?6:0, 4); r.render(s,c);
</script></body></html>"""
html = tpl.replace("%%DATA%%", json.dumps(objs, separators=(",", ":")))
hp = os.path.join(HERE, "plaket_3b.html"); open(hp, "w", encoding="utf-8").write(html)
for v in ("ust", "alt", "kablolu"):
    out = os.path.join(HERE, f"plaket_3b_{v}.png").replace("\\", "/")
    subprocess.run([CHROME, "--headless=new", "--window-size=900,700", "--default-background-color=00000000",
                    "--force-device-scale-factor=1", "--virtual-time-budget=6000", f"--screenshot={out}",
                    "file:///" + hp.replace("\\", "/") + f"#v={v}"], capture_output=True, timeout=90)
print("ok")
