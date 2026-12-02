"""v3: rellena los huecos personalizados de CoffeeBean_14/15/16 (ajustes segun pruebas en EmoteLab)."""
import json, numpy as np
from PIL import Image, ImageOps, ImageDraw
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
def eye_with_sclera(iris):
    """ojo completo para el hueco ovalado: blanco del ojo + iris con pupila rasgada, sin pestañas."""
    W,H=240,300; S=4
    c=Image.new("RGBA",(W*S,H*S),(0,0,0,0)); d=ImageDraw.Draw(c)
    d.ellipse([6*S,6*S,(W-6)*S,(H-6)*S],fill=(252,252,255,255),outline=OL,width=7*S)
    ir=iris.resize((int(W*.82*S),int(W*.82*S*iris.height/iris.width)),Image.LANCZOS)
    c.alpha_composite(ir,((W*S-ir.width)//2,int(H*S*0.50-ir.height/2)))
    return c.resize((W,H),Image.LANCZOS)
import sys; sys.path.insert(0,"/home/user/RepAgenteIA/chibi_final")
from lib import load, fg_mask, to_rgba
_rgb=load(BASE+"images/49.jpg"); _fg=fg_mask(_rgb); _a=to_rgba(_rgb,_fg); _im=Image.fromarray(_a,"RGBA")
_h=_im.width//2
def _crop(im): return im.crop(im.getbbox())
leg_L=_crop(_im.crop((0,0,_h,_im.height))); leg_R=_crop(_im.crop((_h,0,_im.width,_im.height)))
jackets=pair(piece("BODY/jacket_L"),piece("BODY/jacket_R_flame_band"))
import sys; sys.path.insert(0,"/home/user/RepAgenteIA/coffeebean_out")
from chibi_eye import chibi_eye
def _stretch(p,k=2.9):
    im=Image.open(p).convert("RGBA"); return im.resize((im.width,int(im.height*k)),Image.LANCZOS)
CHIBI_L=_stretch("/home/user/RepAgenteIA/coffeebean_out/eyeA_L.png"); CHIBI_R=_stretch("/home/user/RepAgenteIA/coffeebean_out/eyeA_L.png")
def sclera():
    W,H=300,170; S=4; c=Image.new("RGBA",(W*S,H*S),(0,0,0,0)); d=ImageDraw.Draw(c)
    d.ellipse([6*S,6*S,(W-6)*S,(H-6)*S],fill=(252,252,255,255),outline=OL,width=7*S); return c.resize((W,H),Image.LANCZOS)
def eye_white(name):
    im=piece(name).convert("RGBA"); a=np.array(im).astype(int); R,G,B,A=a[...,0],a[...,1],a[...,2],a[...,3]
    red=(R>90)&(R-G>45)&(R-B>40)&(A>0)
    red=ndi.binary_closing(red,iterations=6); red=ndi.binary_fill_holes(red)
    a[red,0:3]=252; a[red,3]=255
    return Image.fromarray(a.astype("uint8"),"RGBA")
scl=sclera(); eyeW_L=eye_white("EYES/eye_open_L"); eyeW_R=eye_white("EYES/eye_open_R")
def round_iris(iris):
    W=240; S=4; c=Image.new("RGBA",(W*S,W*S),(0,0,0,0)); d=ImageDraw.Draw(c)
    d.ellipse([int(W*.30*S),int(W*.02*S),int(W*.98*S),int(W*.70*S)],fill=(252,252,255,255))      # creciente blanco arriba-derecha
    ir=iris.resize((int(W*.88*S),int(W*.88*S*iris.height/iris.width)),Image.LANCZOS)
    c.alpha_composite(ir,(int(W*.06*S),int(W*.14*S)))
    return c.resize((W,W),Image.LANCZOS)
irisL=round_iris(piece("EYES/iris_L")); irisR=ImageOps.mirror(round_iris(piece("EYES/iris_L")))
# (archivo, punto, imagen, nombre, opciones)  opciones: anchor='top' | fill=True (estira al hueco)
SLOTS=[
 (14,(364,1700),piece("HAIR/front_hair_bangs"),"Hair Side (masa de pelo tras la cara)",{}),
 (14,(1744,46),piece("FACE/brow_L"),"Brows L",{}),
 (14,(1900,46),piece("FACE/brow_R"),"Brows R",{}),
 (14,(1254,150),piece("HAIR/ahoge_long"),"Hair Ahoge (incierto)",{}),
 (15,(1202,746),piece("HAIR/side_lock_L"),"Mechon largo L (hueco fino)",{}),
 (15,(1204,955),piece("HAIR/side_lock_R"),"Mechon largo R (hueco fino)",{}),
 (15,(782,1033),piece("FACE/blush_L"),"Cheek L",{}),
 (15,(965,1033),piece("FACE/blush_R"),"Cheek R",{}),
 (15,(1890,1175),jackets,"Outfit Outer (chaqueta)",{"anchor":"top"}),
 (15,(1890,1385),piece("BODY/torso_top_corset"),"Outfit Inner (torso, reducido)",{"scale":0.62,"anchor":"top"}),
 (15,(1824,1573),leg_L,"Leg L",{"fill":True}),
 (16,(1472,1628),CHIBI_L,"Eye L (diseno del usuario, apunta a la izquierda)",{"rectfit":True}),
 (16,(1595,1628),CHIBI_R,"Eye R (mismo ojo, apunta a la izquierda)",{"rectfit":True}),
 (16,(489,1298),piece("FACE/ear_R"),"Ear 2 (R, mismo modelo y direccion)",{"rectfit":True}),
 (16,(241,1329),piece("FACE/ear_R"),"Ear 2 (recuadro celeste)",{"rectfit":True}),
 (16,(1947,1778),leg_R,"Leg R",{"fill":True}),
]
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
def clear(f,r): out[f].paste(Image.new("RGBA",(r[3]-r[1],r[4]-r[2]),(0,0,0,0)),(r[1],r[2]))
def place(f,pt,pc,name,opt):
    rects=json.load(open(RECTS%f)); r=rect_at(rects,pt); base=out[f]; rgb=np.array(base)[...,:3]
    bx0,by0,bx1,by1=sil_bbox(rgb,r)
    if opt.get("rectfit"):
        mx,my=int((r[3]-r[1])*.05),int((r[4]-r[2])*.05); bx0,by0,bx1,by1=r[1]+mx,r[2]+my,r[3]-mx,r[4]-my
    clear(f,r); bw,bh=bx1-bx0,by1-by0
    if opt.get("fill"):               # estira al hueco: piernas mas gruesas y largas
        p1=pc.resize((bw,bh),Image.LANCZOS); base.alpha_composite(p1,(bx0,by0))
    else:
        s=min(bw/pc.width,bh/pc.height); p1=pc.resize((max(1,int(pc.width*s)),max(1,int(pc.height*s))),Image.LANCZOS)
        if opt.get("scale"): p1=p1.resize((int(p1.width*opt["scale"]),int(p1.height*opt["scale"])),Image.LANCZOS)
        y=by0 if opt.get("anchor")=="top" else (by0+by1)//2-p1.height//2
        base.alpha_composite(p1,((bx0+bx1)//2-p1.width//2,y))
    legend.append({"file":f"CoffeeBean_{f}","hueco":[int(v) for v in r[1:5]],"parte":name})
for f,pt,pc,name,opt in SLOTS: place(f,pt,pc,name,opt)
# borra la plantilla grande de la cara y re-pega mejillas
_r=rect_at(json.load(open(RECTS%15)),(845,1130)); clear(15,_r)
for f,pt,pc,name,opt in [x for x in SLOTS if x[3].startswith('Cheek')]: place(f,pt,pc,name,opt)
def silhouette_fill(f,pt,hairpiece,name,crop=None):
    """rellena una silueta de la guia con la textura del cabello (mascara = silueta, contorno oscuro)."""
    rects=json.load(open(RECTS%f)); r=rect_at(rects,pt); base=out[f]; rgb=np.array(base)[...,:3]
    m=sil_mask(rgb,r); x0,y0,x1,y1=r[1:5]
    full=ndi.binary_fill_holes(m); core=ndi.binary_erosion(full,iterations=9); dark=full&~core
    hp=hairpiece.copy(); bb=hp.getbbox(); hp=hp.crop(bb)
    if crop: W,H_=hp.size; hp=hp.crop((int(W*crop[0]),int(H_*crop[1]),int(W*crop[2]),int(H_*crop[3])))
    bgc=Image.new("RGBA",hp.size,(170,24,44,255)); bgc.alpha_composite(hp); ta=np.array(bgc.resize((x1-x0,y1-y0),Image.LANCZOS).convert("RGB"))
    H=np.zeros((y1-y0,x1-x0,4),np.uint8); H[...,:3]=ta; H[...,3]=(core|dark).astype(np.uint8)*255; H[dark,:3]=OL[:3]
    clear(f,r); base.alpha_composite(Image.fromarray(H,"RGBA"),(x0,y0))
    legend.append({"file":f"CoffeeBean_{f}","hueco":[int(v) for v in r[1:5]],"parte":name})
# Hair Rear: la U oscura de CoffeeBean_14 con el cabello trasero (la parte baja con puntas rosadas)
silhouette_fill(14,(1100,1710),piece("HAIR/back_hair"),"Hair Rear (cabello trasero)")
# herradura de CoffeeBean_15 (se mantiene de la v2)
silhouette_fill(15,(1540,1360),piece("HAIR/front_hair_bangs"),"Hair Bang Extended (herradura, flequillo delantero)")
for f,im in out.items():
    im.save(f"/home/user/RepAgenteIA/coffeebean_out/CoffeeBean_{f}.png")
    chk=Image.new("RGBA",im.size,(120,150,180,255)); chk.alpha_composite(im); chk.convert("RGB").resize((1000,1000)).save(BASE+f"scratchpad/chk_{f}.png")
json.dump(legend,open("/home/user/RepAgenteIA/coffeebean_out/slots_usados.json","w"),indent=1,ensure_ascii=False)
print(len(legend),"huecos")
