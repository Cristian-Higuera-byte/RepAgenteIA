"""Exporta cada capa del PSD como PNG (canvas completo, misma alineacion) en carpetas por grupo.
Uso: python3 export_layers.py OC_EmoteLab_template.psd salida/   (requiere: pip install psd-tools)"""
import sys, os
from PIL import Image
from psd_tools import PSDImage
psd = PSDImage.open(sys.argv[1]); out = sys.argv[2]
def walk(layers, path):
    for l in layers:
        if l.is_group():
            if l.name.startswith("REFERENCE"): continue
            walk(l, os.path.join(path, l.name))
        else:
            os.makedirs(path, exist_ok=True)
            canvas = Image.new("RGBA", psd.size, (0,0,0,0))
            img = l.composite()
            if img: canvas.paste(img, (l.left, l.top))
            canvas.save(os.path.join(path, l.name + ".png"))
walk(psd, out)
