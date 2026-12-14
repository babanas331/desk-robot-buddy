# Kol yuvası deneme parçası: bacaktaki yuvanın aynısı, 4 farklı boşlukla (her yanda 0,45 / 0,60 / 0,75 / 0,90 mm).
# Bacak gibi yuva yüzü tablaya gelecek şekilde basılır. Üstteki nokta sayısı = yuva numarası.
import numpy as np, trimesh, manifold3d as mf
import govde_cad as G
M, CS = mf.Manifold, mf.CrossSection
BOSLUK = [0.45, 0.60, 0.75, 0.90]
T, DERIN = 3.0, 1.8
def yuva(cl, extra=0.0):
    us = np.linspace(-22, 22, 48)
    hw = lambda u: (G.HORN_W0 - G.HORN_K * min(abs(u), 18.5)) / 2 + cl + extra
    top = [(u, hw(u)) for u in us]; bot = [(u, -hw(u)) for u in us[::-1]]
    return CS([G.ccw(top + bot)]) + CS([G.ccw(G.circle_pts(0, 0, G.HUB_R - 0.3 + cl + extra))])
parts, cut = [G.box(-20, 20, -6, 6 + 11 * 3, 0, T)], []
for i, cl in enumerate(BOSLUK):
    y = 11 * i
    cut.append(M.extrude(yuva(cl), DERIN + 0.01).translate([0, y, -0.01]))
    cut.append(M.extrude(yuva(cl, 0.35), 0.4).translate([0, y, -0.01]))          # bacaktaki gibi fil ayağı payı
    cut.append(G.cyl_z(0, y, 0, T + 1, G.SCREW_SHANK_R, 32))
    for k in range(i + 1):
        parts.append(G.cyl_z(-17 + k * 2.6, y + 4.3, T - 0.01, T + 0.6, 0.9, 20))   # üstte nokta
m = G.union(parts) - G.union(cut)
mesh = m.to_mesh(); t = trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts))
t.export("stl/kol_deneme.stl"); print("ok", m.volume() / 1000, "cm3")
