"""Genera piezas chibi (colores incluidos) + atlas 2000x2000 para EmoteLab. Uso: python3 make_atlas.py"""
import os, json, numpy as np
from PIL import Image, ImageDraw, ImageChops, ImageOps
S=2; K=0.75
OL=(42,14,22,255); RED=(226,24,48,255); RED_D=(158,12,32,255); RED_L=(248,96,110,255); PINK=(250,150,170,255)
WHITE=(250,250,252,255); GREY=(206,206,218,255); SKIN=(255,233,227,255); SKIN_S=(246,194,190,255)
BLK=(30,30,36,255); BLK_L=(78,78,92,255); GOLD=(238,186,66,255); GOLD_D=(190,132,34,255); BELT=(176,38,42,255); BELT_D=(120,22,28,255); YEL=(230,222,60,255)
HEEL=(160,62,42,255)

def cr(pts,closed=True,n=10):
    P=[np.array(p,float) for p in pts]; m=len(P); out=[]
    rng=range(m) if closed else range(m-1)
    for i in rng:
        p0=P[(i-1)%m] if (closed or i>0) else P[0]
        p1=P[i]; p2=P[(i+1)%m]; p3=P[(i+2)%m] if (closed or i+2<m) else P[-1]
        for t in np.linspace(0,1,n,endpoint=False):
            t2,t3=t*t,t*t*t
            out.append(0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t2+(-p0+3*p1-3*p2+p3)*t3))
    if not closed: out.append(P[-1])
    return out

class Piece:
    def __init__(s,name,w,h):
        s.name=name; s.w=int(w*K); s.h=int(h*K)
        s.img=Image.new("RGBA",(s.w*S,s.h*S),(0,0,0,0))
    def px(s,pts): return [(x*s.w*S/100,y*s.h*S/100) for x,y in pts]
    def poly_mask(s,pts,closed=True):
        m=Image.new("L",s.img.size,0); ImageDraw.Draw(m).polygon(s.px(cr(pts)),fill=255); return m
    def line(s,pts,color,width,closed=False,smooth=True):
        P=s.px(cr(pts,closed) if smooth else pts); d=ImageDraw.Draw(s.img); w=int(width*K*S)
        d.line(P+([P[0]] if closed else []),fill=color,width=w,joint="curve")
        for x,y in (P[:1]+P[-1:] if not closed else P[::4]): d.ellipse([x-w/2,y-w/2,x+w/2,y+w/2],fill=color)
    def shape(s,pts,color,shades=(),outline=OL,ow=8,detail=None):
        m=s.poly_mask(pts); layer=Image.new("RGBA",s.img.size,(0,0,0,0)); layer.paste(color,mask=m)
        for sp,sc in shades:
            sm=s.poly_mask(sp); sm=ImageChops.multiply(sm,m); layer.paste(sc,mask=sm)
        s.img.alpha_composite(layer)
        if detail: detail(s)
        if outline: s.line(pts,outline,ow,closed=True)
    def clip_line(s,shape_pts,pts,color,width):
        t=Piece.__new__(Piece); t.name="t";t.w=s.w;t.h=s.h;t.img=Image.new("RGBA",s.img.size,(0,0,0,0)); t.line(pts,color,width)
        m=s.poly_mask(shape_pts); a=ImageChops.multiply(t.img.split()[3],m); t.img.putalpha(a); s.img.alpha_composite(t.img)
    def ell(s,cx,cy,rx,ry,color):
        W,H=s.w*S/100,s.h*S/100; ImageDraw.Draw(s.img).ellipse([(cx-rx)*W,(cy-ry)*H,(cx+rx)*W,(cy+ry)*H],fill=color)
    def done(s): return s.img.resize((s.w,s.h),Image.LANCZOS)

pieces={}
def add(p): pieces[p.name]=p.done()

# ---------- PELO ----------
p=Piece("back_hair",640,640)
sh=[(50,2),(70,4),(86,16),(94,36),(97,60),(99,82),(96,97),(88,90),(84,99),(74,91),(66,100),(56,92),(50,98),(44,92),(34,100),(26,91),(16,99),(12,90),(4,97),(1,82),(3,60),(6,36),(14,16),(30,4)]
tip=[(0,86),(10,81),(20,88),(30,82),(40,88),(50,82),(60,88),(70,82),(80,88),(90,81),(100,86),(100,101),(0,101)]
p.shape(sh,RED,shades=[([(0,0),(14,10),(9,50),(13,100),(0,101)],RED_D),([(100,0),(86,10),(91,50),(87,100),(100,101)],RED_D),(tip,PINK)],
  detail=lambda q:[q.clip_line(sh,l,RED_D,5) for l in ([(50,6),(32,45),(24,94)],[(50,6),(68,45),(76,94)],[(50,8),(50,55),(48,96)],[(50,8),(40,50),(38,92)],[(50,8),(60,50),(62,92)])])
add(p)

p=Piece("front_hair_bangs",640,440)
sh=[(50,2),(72,3),(90,14),(98,36),(99,60),(96,80),(98,98),(88,86),(84,100),(76,80),(70,96),(62,74),(60,78),(52,98),(46,70),(40,96),(34,76),(26,100),(20,78),(12,94),(6,76),(2,56),(2,36),(10,14),(28,3)]
streak=[(41,3),(53,5),(52,40),(47,72),(44,98),(39,74),(39,40)]
tipb=[(0,84),(20,78),(40,86),(60,80),(80,86),(100,82),(100,101),(0,101)]
def det(q):
    q.clip_line(sh,[(14,24),(40,17),(70,19),(90,28)],RED_L,10)
    q.clip_line(sh,[(66,10),(76,40),(70,80)],RED_D,4); q.clip_line(sh,[(26,12),(20,40),(16,76)],RED_D,4)
p.shape(sh,RED,shades=[(tipb,PINK),(streak,WHITE)],detail=det)
p.clip_line(sh,[(41,3),(39,40),(44,98)],OL,4); p.clip_line(sh,[(53,5),(52,40),(47,72)],OL,4)
add(p)

p=Piece("side_lock_L",180,520)
sh=[(38,1),(72,4),(90,25),(88,55),(78,80),(90,90),(98,100),(80,101),(58,93),(40,72),(20,46),(8,26),(15,8)]
p.shape(sh,RED,shades=[([(0,84),(100,80),(100,102),(0,102)],PINK),([(10,10),(30,12),(24,60),(14,40)],RED_D)],
  detail=lambda q:q.clip_line(sh,[(60,8),(68,45),(62,85)],RED_L,5))
add(p); pieces["side_lock_R"]=ImageOps.mirror(pieces["side_lock_L"])

p=Piece("ahoge",200,280)
p.shape([(30,100),(20,70),(26,40),(45,12),(75,4),(96,22),(90,40),(72,38),(62,26),(52,34),(50,55),(46,80),(52,100)],RED,
  shades=[([(52,30),(60,28),(52,100),(44,100)],RED_D)]); add(p)

# ---------- CARA ----------
p=Piece("head_base",720,660)
sh=[(50,2),(80,4),(96,20),(99,50),(92,78),(70,96),(50,99),(30,96),(8,78),(1,50),(4,20),(20,4)]
p.shape(sh,SKIN,shades=[([(0,70),(30,92),(70,92),(100,70),(100,101),(0,101)],SKIN_S)],ow=9); add(p)

p=Piece("ear_L",240,190)
p.shape([(98,45),(78,12),(40,2),(2,8),(30,45),(55,80),(80,92),(100,80)],SKIN,
  shades=[([(90,48),(72,26),(40,14),(20,16),(40,40),(60,64),(84,76)],SKIN_S)],ow=7); add(p); pieces["ear_R"]=ImageOps.mirror(pieces["ear_L"])

p=Piece("eye_L",240,190)
scl=[(2,60),(20,30),(50,12),(80,22),(98,50),(86,78),(55,92),(25,86)]
p.shape(scl,WHITE,outline=None,detail=None)
t=Piece.__new__(Piece)
for (cx,cy,rx,ry,c) in [(55,52,23,40,RED_D),(55,52,19,34,RED),(55,62,16,20,RED_L)]: p.ell(cx,cy,rx,ry,c)
p.ell(55,52,4.5,26,(15,5,8,255)); p.ell(44,36,6,9,WHITE); p.ell(66,70,3,4.5,WHITE)
m=p.poly_mask(scl); a=ImageChops.multiply(p.img.split()[3],m); p.img.putalpha(a)
p.line(scl[:6],OL,13); p.line([(92,44),(100,32)],OL,9); p.line([(88,38),(98,22)],OL,7); p.line([(10,78),(55,92),(88,78)],OL,5)
add(p); pieces["eye_R"]=ImageOps.mirror(pieces["eye_L"])

p=Piece("brow_L",180,70)
p.shape([(2,70),(30,30),(70,14),(98,20),(80,40),(50,50),(20,70)],RED_D,ow=5); add(p); pieces["brow_R"]=ImageOps.mirror(pieces["brow_L"])

p=Piece("mouth_closed_fang",220,120)
p.line([(5,30),(30,72),(70,72),(95,30)],OL,9)
p.shape([(26,66),(44,68),(36,104)],WHITE,ow=5); add(p)

p=Piece("mouth_open_fangs",220,180)
m=[(5,15),(95,15),(88,60),(70,90),(50,98),(30,90),(12,60)]
p.shape(m,(122,22,42,255),shades=[([(22,78),(50,60),(78,78),(72,102),(28,102)],PINK)],ow=7)
p.shape([(9,14),(26,14),(18,50)],WHITE,ow=5); p.shape([(74,14),(91,14),(82,50)],WHITE,ow=5); add(p)

for nm in ("blush_L","blush_R"):
    n=int(140*K); yy,xx=np.mgrid[-1:1:n*1j,-1:1:n*1j]; a=np.clip(1-np.sqrt(xx**2+yy**2),0,1)**0.7
    arr=np.zeros((n,n,4),np.uint8); arr[...,0]=255;arr[...,1]=120;arr[...,2]=140;arr[...,3]=(a*210).astype(np.uint8)
    pieces[nm]=Image.fromarray(arr,"RGBA")
p=Piece("mole",40,40); p.ell(50,50,30,30,OL); add(p)
p=Piece("neck_stitch_scar",320,100)
p.line([(4,50),(96,50)],OL,6,smooth=False)
for x in (14,26,38,62,74,86): p.line([(x,34),(x,66)],OL,5,smooth=False)
p.shape([(50,6),(55,44),(64,50),(55,56),(50,94),(45,56),(36,50),(45,44)],OL,outline=None); add(p)

# ---------- ROPA / CUERPO ----------
def jacket(flame):
    p=Piece("jacket_R" if flame else "jacket_L",330,440)
    sh=[(60,2),(90,12),(96,40),(92,70),(98,92),(60,100),(20,95),(2,70),(6,40),(22,18)]
    def det(q):
        if flame:
            for l,w in (([(50,38),(36,52),(54,66),(40,86)],13),([(64,46),(74,60),(60,74)],10),([(46,26),(40,38)],9)): q.clip_line(sh,l,RED,w)
            q.clip_line(sh,[(0,24),(100,20)],BLK,34)
        else:
            q.clip_line(sh,[(14,30),(14,90)],GREY,4)
    p.shape(sh,WHITE,shades=[([(70,10),(100,30),(100,100),(70,100)],GREY)],detail=det)
    p.shape([(52,0),(100,4),(86,30),(56,24)],WHITE,shades=[([(70,10),(100,4),(86,30)],GREY)],ow=7)
    add(p)
jacket(False); jacket(True)

p=Piece("top_black",440,420)
sh=[(35,2),(65,2),(72,22),(92,44),(98,70),(90,92),(60,100),(40,100),(10,92),(2,70),(8,44),(28,22)]
p.shape(sh,BLK,shades=[],detail=lambda q:(q.ell(25,62,10,9,BLK_L),q.ell(75,62,10,9,BLK_L)))
p.shape([(50,30),(66,46),(50,68),(34,46)],SKIN,shades=[([(34,46),(50,68),(66,46),(50,56)],SKIN_S)],ow=6); add(p)

p=Piece("corset",400,420)
sh=[(15,2),(85,2),(95,40),(90,98),(10,98),(5,40)]
def det(q):
    for y in (40,58,76): q.ell(50,y,3.2,3,BLK_L)
    for y in (46,60,74): q.clip_line(sh,[(66,y),(98,y-2)],YEL,6)
p.shape(sh,BLK,detail=det); add(p)

p=Piece("belt_buckle",540,150)
p.shape([(0,20),(100,10),(100,64),(0,72)],BELT,shades=[([(0,50),(100,42),(100,64),(0,72)],BELT_D)],ow=7)
p.shape([(43,2),(57,2),(66,50),(57,98),(43,98),(34,50)],GOLD,shades=[([(50,2),(57,2),(66,50),(57,98),(50,98)],GOLD_D)],ow=7); p.ell(50,50,6,12,OL); add(p)

p=Piece("belt_pouch",190,220)
p.shape([(6,10),(94,10),(96,92),(4,92)],BELT,shades=[([(52,10),(94,10),(96,92),(52,92)],BELT_D)],ow=7,
  detail=lambda q:[q.line(l,BELT_D,5) for l in ([(20,50),(38,40),(34,64)],[(60,50),(78,40),(74,64)])]); add(p)

p=Piece("shorts_stripes",460,300)
sh=[(4,2),(96,2),(100,40),(92,98),(60,92),(50,70),(40,92),(8,98),(0,40)]
p.shape(sh,BLK,detail=lambda q:[q.clip_line(sh,[(0,y),(24,y+6)],YEL,6) for y in (44,58,72)]); add(p)

p=Piece("thigh_knee_L",280,340)
sh=[(15,0),(85,0),(92,40),(80,100),(20,100),(8,40)]
p.shape(sh,BLK,detail=lambda q:q.clip_line(sh,[(30,0),(26,60)],BLK_L,8))
p.shape([(28,64),(72,64),(66,94),(50,102),(34,94)],GOLD,shades=[([(50,64),(72,64),(66,94),(50,102)],GOLD_D)],ow=6); add(p)
pieces["thigh_knee_R"]=ImageOps.mirror(pieces["thigh_knee_L"])

p=Piece("boot_L",280,420)
sh=[(26,0),(78,0),(82,55),(74,78),(80,88),(66,90),(34,94),(6,100),(2,94),(20,84),(24,60)]
def det(q):
    q.shape([(24,10),(80,8),(82,22),(24,24)],GOLD,ow=5,outline=OL)
    q.shape([(40,26),(62,26),(58,64),(42,64)],GOLD,ow=5,outline=OL)
p.shape(sh,BLK,detail=det)
p.shape([(2,94),(34,92),(40,101),(2,101)],HEEL,ow=6); p.shape([(66,88),(78,88),(74,101),(66,101)],HEEL,ow=5); add(p)
pieces["boot_R"]=ImageOps.mirror(pieces["boot_L"])

p=Piece("hand_L",180,180)
p.shape([(50,5),(72,8),(88,25),(95,50),(92,78),(78,95),(55,98),(34,92),(14,76),(10,50),(20,28),(32,12)],SKIN,shades=[([(60,60),(100,50),(100,101),(50,101)],SKIN_S)],
  detail=lambda q:[q.line(l,OL,5) for l in ([(40,80),(40,94)],[(56,82),(56,96)],[(72,78),(72,92)])]); add(p)
pieces["hand_R"]=ImageOps.mirror(pieces["hand_L"])

p=Piece("sleeve_black_L",140,340)
sh=[(20,2),(80,2),(92,40),(88,90),(100,98),(5,98),(12,90),(8,40)]
p.shape(sh,BLK,detail=lambda q:q.clip_line(sh,[(30,6),(26,80)],BLK_L,8)); add(p)
pieces["sleeve_black_R"]=ImageOps.mirror(pieces["sleeve_black_L"])

p=Piece("torso_skin",300,260)
p.shape([(30,2),(70,2),(94,30),(96,80),(80,98),(20,98),(4,80),(6,30)],SKIN,shades=[([(0,70),(100,70),(100,101),(0,101)],SKIN_S)]); add(p)

# ---------- ATLAS ----------
os.makedirs("parts",exist_ok=True)
items=sorted(pieces.items(),key=lambda kv:-kv[1].height)
A=Image.new("RGBA",(2000,2000),(0,0,0,0)); x=y=sh_h=0; pad=12; key={}
for nm,im in items:
    if x+im.width>2000: x=0; y+=sh_h+pad; sh_h=0
    if y+im.height>2000: print("SIN ESPACIO",nm); continue
    A.alpha_composite(im,(x,y)); key[nm]={"x":x,"y":y,"w":im.width,"h":im.height}
    im.save(f"parts/{nm}.png"); x+=im.width+pad; sh_h=max(sh_h,im.height)
A.save("chibi_atlas_2000.png"); json.dump(key,open("atlas_key.json","w"),indent=1)
bg=Image.new("RGBA",(2000,2000),(150,170,190,255)); bg.alpha_composite(A); bg.convert("RGB").resize((1000,1000)).save("preview.png")
print(len(key),"piezas; alto usado",y+sh_h)
