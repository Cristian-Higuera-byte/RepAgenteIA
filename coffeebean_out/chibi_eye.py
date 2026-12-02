import numpy as np
from PIL import Image, ImageDraw, ImageFilter
def chibi_eye(W=480,H=640,flip=False):
    S=1; im=Image.new("RGBA",(W,H),(0,0,0,0))
    cx,cy=W/2,H*0.56; rx,ry=W*0.46,H*0.40
    yy,xx=np.mgrid[0:H,0:W]; d=np.sqrt(((xx-cx)/rx)**2+((yy-cy)/ry)**2)
    mask=(d<=1.0)
    # blanco del ojo asomando arriba/derecha (como el iris rosado con creciente)
    sc=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(sc).ellipse([cx-rx*1.0,cy-ry*1.12,cx+rx*1.08,cy+ry*0.95],fill=(252,250,252,255))
    im.alpha_composite(sc)
    # iris: degradado rojo (oscuro arriba, brillante abajo) con anillo oscuro
    t=np.clip((yy-(cy-ry))/(2*ry),0,1)
    top=np.array([120,10,24]); bot=np.array([235,60,60]); mid=np.array([200,25,40])
    col=np.where(t[...,None]<0.5,top+(mid-top)*(t[...,None]/0.5),mid+(bot-mid)*((t[...,None]-0.5)/0.5))
    ring=np.clip((d-0.72)/0.28,0,1)[...,None]; col=col*(1-0.55*ring)+np.array([60,4,16])*0.55*ring
    ir=np.zeros((H,W,4),np.uint8); ir[...,:3]=np.clip(col,0,255); ir[...,3]=(mask*255).astype(np.uint8)
    im.alpha_composite(Image.fromarray(ir,"RGBA"))
    d2=ImageDraw.Draw(im)
    # pupila rasgada
    d2.ellipse([cx-rx*0.17,cy-ry*0.62,cx+rx*0.17,cy+ry*0.66],fill=(14,4,8,255))
    # brillos
    d2.ellipse([cx-rx*0.62,cy-ry*0.70,cx-rx*0.08,cy-ry*0.22],fill=(255,255,255,255))
    d2.ellipse([cx+rx*0.22,cy+ry*0.25,cx+rx*0.48,cy+ry*0.50],fill=(255,235,235,235))
    # resplandor inferior
    g=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(g).ellipse([cx-rx*0.6,cy+ry*0.35,cx+rx*0.6,cy+ry*0.95],fill=(255,120,110,120)); g=g.filter(ImageFilter.GaussianBlur(14))
    gm=Image.fromarray((mask*255).astype(np.uint8)); ga=np.array(g); ga[...,3]=(ga[...,3]*(np.array(gm)/255)).astype(np.uint8); im.alpha_composite(Image.fromarray(ga,"RGBA"))
    # contorno fino + parpado superior grueso con remate
    d2.ellipse([cx-rx,cy-ry,cx+rx,cy+ry],outline=(34,8,16,255),width=9)
    d2.arc([cx-rx*1.04,cy-ry*1.06,cx+rx*1.04,cy+ry*1.02],200,345,fill=(20,6,12,255),width=26)
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im
if __name__=="__main__":
    chibi_eye().save("/tmp/claude-0/-home-user-RepAgenteIA/c1aafacb-634e-5b25-a663-f75fcf465450/scratchpad/eye_test.png")
