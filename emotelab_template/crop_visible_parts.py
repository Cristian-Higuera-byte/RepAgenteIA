"""Recorta las zonas VISIBLES de la imagen de cuerpo completo hacia PNG_parts (aprox., con color + cajas)."""
import numpy as np, os, sys
from PIL import Image
src = sys.argv[1]; out = sys.argv[2]
im = Image.open(src).convert("RGBA"); A = np.array(im).astype(int)
R,G,B,AL = A[...,0],A[...,1],A[...,2],A[...,3]
H,W = R.shape
hair  = (R>110)&(G<95)&(B>=G+8)&(R>B+40)          # carmesi
pink  = (R>200)&(G>110)&(G<200)&(B>=G-10)&(B>120)&(R-G>35)&(R-B<90) # puntas rosadas
hairm = hair|pink
dark  = (np.maximum(np.maximum(R,G),B)<95)
black = dark
gold  = (R>170)&(G>120)&(B<130)&(R-B>70)&(G>B+40)
yellow= (R>150)&(G>150)&(B<110)
white = (np.minimum(np.minimum(R,G),B)>175)&((np.max(A[...,:3],axis=2)-np.min(A[...,:3],axis=2))<30)
skin  = (R>215)&(G>165)&(B>140)&(R-B>22)&(R>=G)&(G>=B)
redc  = (R>90)&(R-G>50)&(R-B>40)                   # rojo oscuro/belt/print/tacon
heel  = (R>110)&(R-G>60)&(G>=B-5)&(~hair)
def box(x0,y0,x1,y1):
    m=np.zeros((H,W),bool); m[y0:y1,x0:x1]=True; return m
P = {  # nombre: (carpeta, caja, filtro)
 "ARMS_L/hand_L_palm":      ((85,700,270,815), ~dark&(AL>0)),
 "ARMS_L/forearm_sleeve_L": ((245,712,400,795), dark),
 "ARMS_L/jacket_sleeve_L":  ((320,680,410,770), white),
 "ARMS_R/hand_R_palm":      ((760,740,920,885), ~dark&(AL>0)),
 "ARMS_R/forearm_sleeve_R": ((712,715,812,805), dark),
 "ARMS_R/jacket_sleeve_R":  ((640,520,800,730), white),
 "ARMS_R/jacket_flame_print_R": ((575,515,675,700), redc&~skin),
 "ARMS_R/armband_R":        ((682,530,760,580), dark),
 "JACKET_BODY/jacket_front_L": ((380,380,520,780), white),
 "JACKET_BODY/jacket_front_R": ((520,380,700,740), white),
 "TORSO_OUTFIT/halter_top_chest_cutout": ((415,330,640,600), dark),
 "TORSO_OUTFIT/corset":     ((415,590,660,795), dark),
 "TORSO_OUTFIT/corset_yellow_stripes": ((550,665,620,755), yellow),
 "TORSO_OUTFIT/belt_buckle_gold": ((485,555,535,595), gold|yellow),
 "TORSO_OUTFIT/belt_main":  ((385,580,720,880), redc&~hair),
 "TORSO_OUTFIT/belt_pouch_double": ((615,800,735,935), redc),
 "HIPS/shorts":             ((330,785,650,945), dark),
 "BODY_BASE/chest_skin_under_cutout": ((430,380,620,640), skin),
 "BODY_BASE/torso":         ((420,770,660,810), skin),
 "HIPS/hips_skin":          ((330,780,700,1100), skin),
 "LEGS_L/thigh_yellow_stripes_L": ((320,820,415,930), yellow),
 "LEGS_L/thigh_strap_L":    ((320,930,505,995), redc),
 "LEGS_L/thigh_L_stocking": ((300,960,500,1415), dark),
 "LEGS_L/knee_armor_L":     ((335,1295,420,1420), gold),
 "LEGS_L/boot_L":           ((335,1380,475,1840), dark),
 "LEGS_L/boot_L_gold":      ((335,1480,475,1760), gold|yellow),
 "LEGS_L/heel_L":           ((245,1720,455,1930), heel|dark),
 "LEGS_R/thigh_R_stocking": ((560,960,795,1415), dark),
 "LEGS_R/knee_armor_R":     ((685,1280,790,1410), gold),
 "LEGS_R/boot_R":           ((695,1380,905,1900), dark),
 "LEGS_R/boot_R_gold":      ((695,1430,880,1730), gold|yellow),
 "LEGS_R/heel_R":           ((810,1700,940,1960), heel|dark),
}
S=2; made=[]
for name,(bx,flt) in P.items():
    m = box(*bx)&flt&(AL>0)
    if name.startswith(("BODY_BASE","HIPS/hips_skin")): m &= ~hair
    elif name.split("/")[1] not in ("belt_main","belt_pouch_double","thigh_strap_L","jacket_flame_print_R"):
        m &= ~hairm
    arr=np.array(im); arr[...,3]=np.where(m,arr[...,3],0)
    piece=Image.fromarray(arr.astype("uint8"),"RGBA")
    canvas=Image.new("RGBA",(W*S,H*S),(0,0,0,0))
    canvas.paste(piece.resize((W*S,H*S),Image.LANCZOS),(0,0))
    d=os.path.join(out,os.path.dirname(name)); os.makedirs(d,exist_ok=True)
    # el lienzo del PSD es 2250x4000 = 2x la imagen de 1125x2000
    canvas.save(os.path.join(out,name+".png")); made.append(name)
print(len(made),"piezas")
