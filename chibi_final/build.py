import sys, os, json; sys.path.insert(0,os.path.dirname(__file__))
from lib import *
IMG="/tmp/claude-0/-home-user-RepAgenteIA/c1aafacb-634e-5b25-a663-f75fcf465450/images/%d.jpg"
# (hoja, bbox aproximada del componente) -> nombre   [bbox = x0,y0,x1,y1 en la hoja]
MAP={
 15:{ "back_hair":(4,21,581,888),"front_hair_bangs":(598,36,1199,481),"side_lock_L":(640,513,821,895),
      "side_lock_R":(976,511,1155,883),"ahoge_long":(1110,657,1245,1224),
      "eye_open_L":(273,949,550,1089),"eye_open_R":(715,949,994,1089),
      "eye_closed_L":(280,1158,549,1228),"eye_closed_R":(718,1158,989,1228)},
 16:{ "head_base":(277,12,985,765),"ear_L":(37,660,389,864),"ear_R":(877,658,1229,864),
      "blush_L":(203,1044,376,1213),"blush_R":(887,1044,1059,1213),"nose":(599,1093,663,1189)},
 12:{ "brow_L":(134,99,570,180),"brow_R":(702,99,1138,181),
      "eyelid_upper_L":(43,680,510,823),"eyelid_upper_R":(754,680,1221,823),
      "iris_L":(429,856,593,1042),"iris_R":(671,857,832,1040),
      "eyelash_closed_L":(93,970,328,1043),"eyelash_closed_R":(925,970,1158,1043),
      "eyelid_lower_L":(177,1131,423,1194),"eyelid_lower_R":(828,1131,1075,1194)},
 13:{ "jacket_L":(39,321,348,937),"torso_top_corset":(408,335,850,969),"jacket_R_flame_band":(891,320,1224,939)},
 14:{ "belt_buckle":(69,42,841,368),"belt_pouch_double":(834,54,1124,307),"shorts_stripes":(170,229,666,461),
      "leg_knee_L":(173,485,386,809),"leg_knee_R":(701,485,918,809),
      "boot_L":(216,826,476,1235),"boot_R":(739,823,1001,1237)},
}
GROUP={"back_hair":"HAIR","front_hair_bangs":"HAIR","side_lock_L":"HAIR","side_lock_R":"HAIR","ahoge_long":"HAIR",
 "eye_open_L":"EYES","eye_open_R":"EYES","eye_closed_L":"EYES","eye_closed_R":"EYES","iris_L":"EYES","iris_R":"EYES",
 "eyelid_upper_L":"EYES","eyelid_upper_R":"EYES","eyelid_lower_L":"EYES","eyelid_lower_R":"EYES","eyelash_closed_L":"EYES","eyelash_closed_R":"EYES",
 "brow_L":"FACE","brow_R":"FACE","head_base":"FACE","ear_L":"FACE","ear_R":"FACE","blush_L":"FACE","blush_R":"FACE","nose":"FACE",
 "mole":"FACE","jacket_L":"BODY","torso_top_corset":"BODY","jacket_R_flame_band":"BODY","belt_buckle":"BODY","belt_pouch_double":"BODY",
 "shorts_stripes":"BODY","leg_knee_L":"BODY","leg_knee_R":"BODY","boot_L":"BODY","boot_R":"BODY"}
PAD=4
out="pieces"; pieces={}
for sheet,items in MAP.items():
    rgb=load(IMG%sheet); fg=fg_mask(rgb)
    lab,res=components(fg,dil=3,min_area=40 if sheet==16 else 300)
    for name,(x0,y0,x1,y1) in items.items():
        # componente cuyo bbox mejor coincide
        best=min(res,key=lambda r:abs(r[0]-x0)+abs(r[1]-y0)+abs(r[2]-x1)+abs(r[3]-y1))
        if abs(best[0]-x0)+abs(best[1]-y0)+abs(best[2]-x1)+abs(best[3]-y1)>40: print("SIN MATCH",name,best); continue
        m=ndi.binary_dilation(lab==best[5],iterations=3)&fg
        # conserva interiores blancos encerrados dentro de la pieza
        if name!="belt_buckle": m=ndi.binary_fill_holes(m)
        else:
            nw=(rgb.min(axis=2)>=238)&m; l2,n2=ndi.label(nw)
            for k in range(1,n2+1):
                if (l2==k).sum()>3000: m&=~(l2==k)
        rgba=to_rgba(rgb,m,fill=(name!="belt_buckle"))
        x0,y0,x1,y1=best[:4]
        crop=rgba[max(0,y0-PAD):y1+PAD,max(0,x0-PAD):x1+PAD]
        pieces[name]=Image.fromarray(crop,"RGBA")
# lunar: componente diminuto en hoja 16
rgb=load(IMG%16); fg=fg_mask(rgb)
lab,res=components(fg,dil=0,min_area=20)
dot=[r for r in res if r[0]>740 and r[1]>1150 and (r[2]-r[0])<40]
if dot:
    r=dot[0]; rgba=to_rgba(rgb,ndi.binary_fill_holes(lab==r[5]))
    pieces["mole"]=Image.fromarray(rgba[r[1]-3:r[3]+3,r[0]-3:r[2]+3],"RGBA")
for g in set(GROUP.values()): os.makedirs(f"{out}/{g}",exist_ok=True)
for n,im in pieces.items(): im.save(f"{out}/{GROUP[n]}/{n}.png")
print(len(pieces),"piezas:",sorted(pieces))
# preview en fondo oscuro/color para detectar halos o huecos
def sheet(names,fn,bgc):
    W=2000;x=y=rh=0;S=Image.new("RGBA",(W,3000),bgc)
    for n in names:
        im=pieces[n]; s=0.7; im=im.resize((int(im.width*s),int(im.height*s)))
        if x+im.width>W: x=0;y+=rh+10;rh=0
        S.alpha_composite(im,(x,y));x+=im.width+10;rh=max(rh,im.height)
    S.convert("RGB").crop((0,0,W,y+rh+10)).save(fn)
sheet(list(pieces),"preview_check.png",(70,110,150,255))

# ---- ATLAS 2000x2000 ----
def pack(scale):
    items=sorted(((n,im.resize((max(1,int(im.width*scale)),max(1,int(im.height*scale))),Image.LANCZOS)) for n,im in pieces.items()),key=lambda t:-t[1].height)
    A=Image.new("RGBA",(2000,2000),(0,0,0,0)); x=y=rh=0; key={}
    for n,im in items:
        if x+im.width>2000: x=0;y+=rh+8;rh=0
        if y+im.height>2000: return None,None
        A.alpha_composite(im,(x,y)); key[n]={"group":GROUP[n],"x":x,"y":y,"w":im.width,"h":im.height}; x+=im.width+8; rh=max(rh,im.height)
    return A,key
for sc in (1.0,0.9,0.85,0.8,0.75,0.7,0.65,0.6):
    A,key=pack(sc)
    if A: break
print("escala atlas",sc)
A.save("chibi_atlas_2000.png"); json.dump({"scale":sc,"pieces":key},open("atlas_key.json","w"),indent=1)
bg=Image.new("RGBA",(2000,2000),(70,110,150,255)); bg.alpha_composite(A); bg.convert("RGB").resize((1000,1000)).save("atlas_preview.png")
