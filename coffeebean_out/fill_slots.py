"""Rellena los huecos personalizados de las guias CoffeeBean_14/15/16 con las piezas del OC (color final)."""
import json, sys, numpy as np
from PIL import Image, ImageOps
from scipy import ndimage as ndi
IMG="/tmp/claude-0/-home-user-RepAgenteIA/c1aafacb-634e-5b25-a663-f75fcf465450/images/%d.webp"
RECTS="/tmp/claude-0/-home-user-RepAgenteIA/c1aafacb-634e-5b25-a663-f75fcf465450/scratchpad/rects_%d.json"
P="/home/user/RepAgenteIA/chibi_final/pieces/%s.png"
SRC={14:20,15:21,16:22}
# (archivo, punto dentro del hueco, pieza, espejar?)  -- punto en px del lienzo 2000x2000
SLOTS=[
 (14,(1695,770),"HAIR/back_hair",False,"Hair Rear"),
 (14,(364,1768),"HAIR/front_hair_bangs",False,"Hair Bang"),
 (15,(239,603),"HAIR/side_lock_L",False,"Hair Side <<"),
 (15,(1540,894),"HAIR/side_lock_R",False,"Hair Side >>"),
 (16,(1758,1451),"FACE/blush_L",False,"Cheek (par)"),   # el hueco trae las dos mejillas juntas
 (16,(978,1466),"EYES/eye_open_L",False,"Eye L"),
 (16,(1253,1466),"EYES/eye_open_R",False,"Eye R"),
 (16,(1805,1217),"FACE/ear_L",False,"Ear L"),
 (16,(369,1071),"FACE/ear_R",False,"Ear R"),
]
def rect_at(rects,pt):
    x,y=pt; c=[r for r in rects if r[1]<=x<=r[3] and r[2]<=y<=r[4]]
    return min(c,key=lambda r:(r[3]-r[1])*(r[4]-r[2]))
def silhouette_bbox(rgb,r):
    x0,y0,x1,y1=r[1:5]; sub=rgb[y0:y1,x0:x1].astype(int)
    border=np.concatenate([sub[:5].reshape(-1,3),sub[-5:].reshape(-1,3),sub[:,:5].reshape(-1,3),sub[:,-5:].reshape(-1,3)])
    bg=np.median(border,axis=0); d=np.abs(sub-bg).sum(axis=2)>90
    d=ndi.binary_opening(d,structure=np.ones((9,9)))
    ys,xs=np.where(d)
    rw,rh=x1-x0,y1-y0
    if len(xs)==0: return (x0,y0,x1,y1)
    bb=(x0+xs.min(),y0+ys.min(),x0+xs.max()+1,y0+ys.max()+1)
    if (bb[2]-bb[0])*(bb[3]-bb[1]) < 0.30*rw*rh:   # silueta palida: usa el hueco completo con margen
        mx,my=int(rw*0.05),int(rh*0.05); return (x0+mx,y0+my,x1-mx,y1-my)
    return bb
out={}
for f,sid in SRC.items():
    out[f]=Image.open(IMG%sid).convert("RGBA")
legend=[]
for f,pt,piece,mir,name in SLOTS:
    rects=json.load(open(RECTS%f)); r=rect_at(rects,pt)
    base=out[f]; rgb=np.array(base)[...,:3]
    bx0,by0,bx1,by1=silhouette_bbox(rgb,r)
    # limpia el hueco (fondo y cuadricula de la guia) y pega la pieza
    clear=Image.new("RGBA",(r[3]-r[1],r[4]-r[2]),(0,0,0,0)); base.paste(clear,(r[1],r[2]))
    pc=Image.open(P%piece).convert("RGBA")
    if mir: pc=ImageOps.mirror(pc)
    bw,bh=bx1-bx0,by1-by0
    if piece=="FACE/blush_L":   # hueco con dos mejillas: una a cada lado
        bw2=bw//2; s=min(bw2/pc.width,bh/pc.height)*0.9; p1=pc.resize((int(pc.width*s),int(pc.height*s)),Image.LANCZOS)
        for k,pcx in enumerate((bx0+bw2//2,bx0+bw2+bw2//2)):
            base.alpha_composite(p1,(pcx-p1.width//2,(by0+by1)//2-p1.height//2))
    else:
        s=min(bw/pc.width,bh/pc.height); p1=pc.resize((max(1,int(pc.width*s)),max(1,int(pc.height*s))),Image.LANCZOS)
        base.alpha_composite(p1,((bx0+bx1)//2-p1.width//2,(by0+by1)//2-p1.height//2))
    legend.append({"file":f"CoffeeBean_{f}","rect":[int(v) for v in r[1:5]],"silhouette":[int(bx0),int(by0),int(bx1),int(by1)],"part":name,"piece":piece})
for f,im in out.items():
    im.save(f"/home/user/RepAgenteIA/coffeebean_out/CoffeeBean_{f}.png")
    chk=Image.new("RGBA",im.size,(120,150,180,255)); chk.alpha_composite(im); chk.convert("RGB").resize((1000,1000)).save(f"/tmp/claude-0/-home-user-RepAgenteIA/c1aafacb-634e-5b25-a663-f75fcf465450/scratchpad/chk_{f}.png")
json.dump(legend,open("/home/user/RepAgenteIA/coffeebean_out/slots_usados.json","w"),indent=1,ensure_ascii=False)
print(len(legend),"huecos rellenados")
