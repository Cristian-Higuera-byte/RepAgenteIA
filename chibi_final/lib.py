import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi

def load(path): return np.array(Image.open(path).convert("RGB"))

def fg_mask(rgb, thr=238):
    """Fondo = blanco conectado al borde. Lo blanco encerrado por contornos (chaqueta, mecha, brillos) se conserva."""
    nearwhite = (rgb.min(axis=2) >= thr)
    lab, n = ndi.label(nearwhite)
    border = set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))-{0}
    bg = np.isin(lab, list(border))
    return ~bg

def to_rgba(rgb, fg, feather=True, fill=True):
    fg = ndi.binary_opening(fg, iterations=1)
    if fill: fg = ndi.binary_fill_holes(fg) | fg
    a = fg.astype(np.float32)
    if feather:
        a = cv2.GaussianBlur(a,(0,0),0.8)
    # des-halo: oscurece levemente el borde mezclado con blanco
    out = np.dstack([rgb, (a*255).astype(np.uint8)])
    edge = (a>0)&(a<1)
    out[edge,:3] = (out[edge,:3]*0.85).astype(np.uint8)
    return out

def components(fg, dil=0, min_area=300):
    m = ndi.binary_dilation(fg, iterations=dil) if dil else fg
    lab, n = ndi.label(m)
    res=[]
    for i,sl in enumerate(ndi.find_objects(lab),1):
        area=(lab[sl]==i).sum()
        if area<min_area: continue
        res.append((sl[1].start,sl[0].start,sl[1].stop,sl[0].stop,area,i))
    return lab,res
