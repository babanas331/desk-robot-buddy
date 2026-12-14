import json, subprocess, trimesh, numpy as np, os, pathlib
old=trimesh.load('dilim/govde.stl'); new=trimesh.load('stl/govde.stl')
def js(m, dx):
    v=m.vertices-[(m.bounds[0][0]+m.bounds[1][0])/2,(m.bounds[0][1]+m.bounds[1][1])/2,m.bounds[0][2]]
    v=np.c_[v[:,0]+dx, v[:,2], -v[:,1]]
    return dict(v=np.round(v,2).ravel().tolist(), f=m.faces.ravel().tolist())
D=[js(old,-55), js(new,55)]
html="""<!doctype html><html><head><meta charset=utf-8><style>html,body{margin:0;background:#fff}</style>
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script></head><body><script>
const D=%s; const W=1300,H=650; const r=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
r.setPixelRatio(1.5); r.setSize(W,H); r.setClearColor(0xffffff); document.body.appendChild(r.domElement);
const s=new THREE.Scene(); s.add(new THREE.HemisphereLight(0xffffff,0x888888,0.75));
const l=new THREE.DirectionalLight(0xffffff,0.55); l.position.set(-60,120,140); s.add(l);
D.forEach(o=>{let g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.Float32BufferAttribute(o.v,3)); g.setIndex(o.f);
 g=g.toNonIndexed(); g.computeVertexNormals(); s.add(new THREE.Mesh(g,new THREE.MeshLambertMaterial({color:0xd9dde6})));
 s.add(new THREE.LineSegments(new THREE.EdgesGeometry(g,35),new THREE.LineBasicMaterial({color:0x6b7488})));});
const c=new THREE.PerspectiveCamera(30,W/H,1,3000); c.position.set(-120,170,330); c.lookAt(0,38,0); r.render(s,c);
</script></body></html>""" % json.dumps(D,separators=(',',':'))
hp=pathlib.Path('resim/eski_yeni.html').resolve(); hp.write_text(html,encoding='utf-8')
out=pathlib.Path('resim/govde_eski_yeni.png').resolve().as_posix()
subprocess.run(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless=new','--window-size=1300,650','--force-device-scale-factor=1','--virtual-time-budget=8000','--screenshot='+out,'file:///'+hp.as_posix()],capture_output=True,timeout=120)
from PIL import Image, ImageDraw, ImageFont
im=Image.open(out).convert('RGB'); d=ImageDraw.Draw(im); f=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',30)
d.text((330,40),'Eski: 75 × 59 × 61 mm',font=f,fill='#555',anchor='ma'); d.text((900,40),'Yeni: 85 × 65 × 79 mm',font=f,fill='#1a1a1a',anchor='ma')
im.save(out); print(im.size)
