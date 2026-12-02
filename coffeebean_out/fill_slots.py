"""v2: rellena los huecos personalizados de CoffeeBean_14/15/16 segun el modelo de ejemplo (rosado)."""
import json, numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFilter
from scipy import ndimage as ndi
BASE="/tmp/claude-0/-home-user-RepAgenteIA/c1aafacb-634e-5b25-a663-f75fcf465450/"
IMG=BASE+"images/%d.webp"; RECTS=BASE+"scratchpad/rects_%d.json"
P="/home/user/RepAgenteIA/chibi_final/pieces/%s.png"
SRC={14:20,15:21,16:22}
OL=(42,14,22,255)
def piece(n,mirror=False):
    im=Image.open(P%n).convert("RGBA"); return ImageOps.mirror(im) if mirror else im
def stack(top,bottom,overlap=40):
    w=max(top.width,bottom.width); h=top.height+bottom.height-overlap
    c=Image.new("RGBA",(w,h),(0,0,0,0)); c.alpha_composite(bottom,((w-bottom.width)//2,top.height-overlap))
    c.alpha_composite(top,((w-top.width)//2,0)); return c
def pair(a,b,gap=20):
    c=Image.new("RGBA",(a.width+b.width+gap,max(a.height,b.height)),(0,0,0,0))
    c.alpha_composite(a,(0,(c.height-a.height)//2)); c.alpha_composite(b,(a.width+gap,(c.height-b.height)//2)); return c
leg_L=stack(piece("BODY/leg_knee_L"),piece("BODY/boot_L")); leg_R=stack(piece("BODY/leg_knee_R"),piece("BODY/boot_R"))
jackets=pair(piece("BODY/jacket_L"),piece("BODY/jacket_R_flame_band"))
# (archivo, punto dentro del hueco, imagen, nombre del hueco)
SLOTS=[
 (14,(1695,760),piece("HAIR/back_hair"),"Hair Rear"),
 (14,(364,1700),piece("HAIR/front_hair_bangs"),"Hair Bang (casquete/flequillo)"),
 (14,(1744,46),piece("FACE/brow_L"),"Brows L (recuadro Mask)"),
 (14,(1900,46),piece("FACE/brow_R"),"Brows R (recuadro Mask)"),
 (14,(1254,150),piece("HAIR/ahoge_long"),"Hair Ahoge (barra fina) [incierto]"),
 (15,(240,600),piece("HAIR/side_lock_L"),"Mechon frontal L"),
 (15,(1530,890),piece("HAIR/side_lock_R"),"Mechon frontal R"),
 (15,(782,1033),piece("FACE/blush_L"),"Cheek L"),
 (15,(965,1033),piece("FACE/blush_R"),"Cheek R"),
 (15,(1890,1175),jackets,"Outfit Outer (chaqueta L+R)"),
 (15,(1890,1385),piece("BODY/torso_top_corset"),"Outfit Inner (torso)"),
 (15,(1824,1573),leg_L,"Leg L"),
 (15,(1204,955),piece("FACE/nose"),"Nose [incierto]"),
 (16,(1472,1628),piece("EYES/iris_L"),"Eye L"),
 (16,(1595,1628),piece("EYES/iris_R"),"Eye R"),
 (16,(1947,1778),leg_R,"Leg R"),
 (16,(1805,1217),piece("FACE/ear_L").rotate(-90,expand=True),"Ear L [incierto]"),
 (16,(369,1071),piece("FACE/ear_R").rotate(90,expand=True),"Ear R [incierto]"),
]
HORSESHOE=(15,(1540,1360),"Hair Side (herradura)")
def rect_at(rects,pt):
    x,y=pt; c=[r for r in rects if r[1]<=x<=r[3] and r[2]<=y<=r[4]]
    return min(c,key=lambda r:(r[3]-r[1])*(r[4]-r[2]))
def sil_mask(rgb,r):
    x0,y0,x1,y1=r[1:5]; sub=rgb[y0:y1,x0:x1].astype(int)
    border=np.concatenate([sub[:5].reshape(-1,3),sub[-5:].reshape(-1,3),sub[:,:5].reshape(-1,3),sub[:,-5:].reshape(-1,3)])
    bg=np.median(border,axis=0); d=np.abs(sub-bg).sum(axis=2)>90
    return ndi.binary_opening(d,structure=np.ones((9,9)))
def sil_bbox(rgb,r):
    x0,y0,x1,y1=r[1:5]; rw,rh=x1-x0,y1-y0; d=sil_mask(rgb,r); ys,xs=np.where(d)
    if len(xs)==0: return (x0,y0,x1,y1)
    bb=(x0+xs.min(),y0+ys.min(),x0+xs.max()+1,y0+ys.max()+1)
    if (bb[2]-bb[0])*(bb[3]-bb[1])<0.30*rw*rh:
        mx,my=int(rw*0.05),int(rh*0.05); return (x0+mx,y0+my,x1-mx,y1-my)
    return bb
out={f:Image.open(IMG%s).convert("RGBA") for f,s in SRC.items()}
legend=[]
def place(f,pt,pc,name):
    rects=json.load(open(RECTS%f)); r=rect_at(rects,pt); base=out[f]; rgb=np.array(base)[...,:3]
    bx0,by0,bx1,by1=sil_bbox(rgb,r)
    base.paste(Image.new("RGBA",(r[3]-r[1],r[4]-r[2]),(0,0,0,0)),(r[1],r[2]))
    s=min((bx1-bx0)/pc.width,(by1-by0)/pc.height); p1=pc.resize((max(1,int(pc.width*s)),max(1,int(pc.height*s))),Image.LANCZOS)
    base.alpha_composite(p1,((bx0+bx1)//2-p1.width//2,(by0+by1)//2-p1.height//2))
    legend.append({"file":f"CoffeeBean_{f}","hueco":[int(v) for v in r[1:5]],"parte":name})
for f,pt,pc,name in SLOTS: place(f,pt,pc,name)
_r=rect_at(json.load(open(RECTS%15)),(845,1130)); out[15].paste(Image.new("RGBA",(_r[3]-_r[1],_r[4]-_r[2]),(0,0,0,0)),(_r[1],_r[2]))
# re-pega las mejillas encima de la plantilla ya borrada
for f,pt,pc,name in [x for x in SLOTS if x[3].startswith('Cheek')]: place(f,pt,pc,name)
# herradura: usa la silueta de la guia como mascara y rellena con la textura del cabello trasero
f,pt,name=HORSESHOE; rects=json.load(open(RECTS%f)); r=rect_at(rects,pt); base=out[f]; rgb=np.array(base)[...,:3]
m=sil_mask(rgb,r); x0,y0,x1,y1=r[1:5]; sub=rgb[y0:y1,x0:x1].astype(int)
full=ndi.binary_fill_holes(m); core=ndi.binary_erosion(full,iterations=9); dark=full&~core; inner=core
hair=Image.open(P%"HAIR/back_hair").convert("RGBA"); bb=hair.getbbox(); hair=hair.crop(bb); W,H_=hair.size; hair=hair.crop((int(W*.22),int(H_*.12),int(W*.78),int(H_*.80)))
tex=hair.resize((x1-x0,y1-y0),Image.LANCZOS).convert("RGB"); ta=np.array(tex)
H=np.zeros((y1-y0,x1-x0,4),np.uint8); H[...,:3]=ta; H[...,3]=(inner|dark).astype(np.uint8)*255
H[dark,:3]=OL[:3]
base.paste(Image.new("RGBA",(x1-x0,y1-y0),(0,0,0,0)),(x0,y0)); base.alpha_composite(Image.fromarray(H,"RGBA"),(x0,y0))
legend.append({"file":f"CoffeeBean_{f}","hueco":[int(v) for v in r[1:5]],"parte":name+" [incierto: usa textura del cabello trasero]"})
for f,im in out.items():
    im.save(f"/home/user/RepAgenteIA/coffeebean_out/CoffeeBean_{f}.png")
    chk=Image.new("RGBA",im.size,(120,150,180,255)); chk.alpha_composite(im); chk.convert("RGB").resize((1000,1000)).save(BASE+f"scratchpad/chk_{f}.png")
json.dump(legend,open("/home/user/RepAgenteIA/coffeebean_out/slots_usados.json","w"),indent=1,ensure_ascii=False)
print(len(legend),"huecos")
