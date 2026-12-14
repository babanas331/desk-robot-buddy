# -*- coding: utf-8 -*-
"""Montajlı robotun ve basılacak parçaların görüntüsü (three.js sayfası, headless Chrome ile ekran görüntüsü)."""
import json, os, subprocess, sys
import numpy as np
import govde_cad as G
import kontrol as K

HERE = os.path.dirname(os.path.abspath(__file__))

def mesh_json(m, color, opacity=1.0):
    t = m.to_mesh()
    v = np.round(np.asarray(t.vert_properties)[:, :3], 2).ravel().tolist()
    f = np.asarray(t.tri_verts).ravel().tolist()
    return dict(v=v, f=f, c=color, o=opacity)

def main():
    world, prints, info = G.build()
    objs = []
    col = dict(govde="#e9e4da", kapak="#d9d2c4", bacak_sag="#e9e4da", bacak_sol="#e9e4da", ayak_sag="#d9d2c4", ayak_sol="#d9d2c4")
    for k, m in world.items():
        objs.append(mesh_json(m, col[k]))
    for s in (1, -1):
        st, mv = K.hip(s, G.D_NOM); objs.append(mesh_json(st, "#3a3f4b")); objs.append(mesh_json(mv, "#f2f2f2"))
        st, mv = K.ankle(s, G.D_NOM); objs.append(mesh_json(st, "#3a3f4b")); objs.append(mesh_json(mv, "#f2f2f2"))
    for x, y in G.SPACER_XY:
        objs.append(mesh_json(G.cyl_z(x, y, G.ZT + 1.2, G.ZT + 4.2, 3.0), "#d9d2c4"))
    objs.append(mesh_json(G.box(-33, 33, -33, 33, G.ZT + 4.2, G.ZT + 7.2), "#1d2a4a", 0.92))
    inner = []
    for b in K.comp_boxes():
        inner.append(mesh_json(K.bm(b), "#4c9a6a", 0.85))
    inner.append(mesh_json(K.mic_model(), "#4c9a6a", 0.85))
    inner.append(mesh_json(K.tof_model()[0], "#c0504d", 0.9))
    # basılacak parçalar tabla üzerinde yan yana
    pr = []
    xoff = 0
    for k in ("govde", "kapak", "bacak_sag", "bacak_sol", "ayak_sag", "ayak_sol", "deneme_parcasi"):
        m = prints[k]; bb = m.bounding_box()
        pr.append(mesh_json(m.translate([xoff - bb[0], -(bb[1] + bb[4])/2, 0]), "#e9e4da"))
        xoff += (bb[3] - bb[0]) + 8
    data = dict(robot=objs, ic=inner, baski=pr)
    html = open(os.path.join(HERE, "onizleme_sablon.html"), encoding="utf-8").read().replace("%%DATA%%", json.dumps(data))
    out = os.path.join(HERE, "onizleme.html")
    open(out, "w", encoding="utf-8").write(html)
    print(out)

if __name__ == "__main__":
    main()
