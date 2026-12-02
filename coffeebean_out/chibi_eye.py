import numpy as np
from PIL import Image, ImageDraw, ImageFilter
def chibi_eye(W=480,H=640,flip=False):
    im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    cx,cy=W*0.54,H*0.56; rx,ry=W*0.43,H*0.40
    # creciente blanco asomando por el lado exterior (izquierda), con contorno fino
    d.ellipse([cx-rx-W*0.08,cy-ry*0.98,cx+rx-W*0.08,cy+ry*1.0],fill=(252,250,252,255))
    yy,xx=np.mgrid[0:H,0:W]; dd=np.sqrt(((xx-cx)/rx)**2+((yy-cy)/ry)**2); mask=dd<=1.0
    t=np.clip((yy-(cy-ry))/(2*ry),0,1)[...,None]
    top=np.array([120,10,24]); mid=np.array([200,25,40]); bot=np.array([240,70,64])
    col=np.where(t<0.5,top+(mid-top)*(t/0.5),mid+(bot-mid)*((t-0.5)/0.5))
    ring=np.clip((dd-0.70)/0.30,0,1)[...,None]; col=col*(1-0.5*ring)+np.array([60,4,16])*0.5*ring
    ir=np.zeros((H,W,4),np.uint8); ir[...,:3]=np.clip(col,0,255); ir[...,3]=(mask*255).astype(np.uint8)
    im.alpha_composite(Image.fromarray(ir,"RGBA")); d=ImageDraw.Draw(im)
    d.ellipse([cx-rx*0.15,cy-ry*0.66,cx+rx*0.15,cy+ry*0.70],fill=(14,4,8,255))                  # pupila rasgada
    d.ellipse([cx-rx*0.66,cy-ry*0.62,cx-rx*0.12,cy-ry*0.10],fill=(255,255,255,255))              # brillo grande
    d.ellipse([cx+rx*0.20,cy+ry*0.28,cx+rx*0.46,cy+ry*0.54],fill=(255,235,235,235))              # brillo pequeño
    g=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(g).ellipse([cx-rx*0.6,cy+ry*0.38,cx+rx*0.6,cy+ry*0.98],fill=(255,130,120,110)); g=g.filter(ImageFilter.GaussianBlur(14))
    ga=np.array(g); ga[...,3]=(ga[...,3]*mask).astype(np.uint8); im.alpha_composite(Image.fromarray(ga,"RGBA")); d=ImageDraw.Draw(im)
    d.ellipse([cx-rx,cy-ry,cx+rx,cy+ry],outline=(50,8,18,255),width=6)
    # parpado superior grueso que corta el iris por delante + pestaña con remate hacia fuera
    d.arc([cx-rx*1.03-W*0.02,cy-ry*1.04,cx+rx*1.03,cy+ry*1.02],188,350,fill=(20,6,12,255),width=36)
    d.line([(cx-rx*1.0,cy-ry*0.25),(cx-rx*1.16,cy-ry*0.52),(cx-rx*1.06,cy-ry*0.62)],fill=(20,6,12,255),width=22,joint="curve")
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im
if __name__=="__main__":
    chibi_eye().save("/tmp/claude-0/-home-user-RepAgenteIA/c1aafacb-634e-5b25-a663-f75fcf465450/scratchpad/eye_test.png")
