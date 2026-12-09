from pathlib import Path
import json, re, hashlib
import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "sprite-candidates"
OUT.mkdir(exist_ok=True)
registry = []
reports = []
for path in sorted(ROOT.glob("*atlas*.png")):
    im = Image.open(path).convert("RGBA")
    a = np.array(im)
    h,w = a.shape[:2]
    # Existing alpha is preferred. Otherwise estimate a uniform border background.
    if np.any(a[:,:,3] < 128):
        mask = (a[:,:,3] > 32).astype(np.uint8)
        method = "alpha"
    else:
        rgb = a[:,:,:3].astype(np.int16)
        border = np.concatenate([rgb[0],rgb[-1],rgb[:,0],rgb[:,-1]])
        bg = np.median(border,axis=0)
        mask = (np.max(np.abs(rgb-bg),axis=2)>35).astype(np.uint8)
        method = "border-color heuristic"
    joined = cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(joined,8)
    boxes = sorted([(int(x),int(y),int(bw),int(bh)) for x,y,bw,bh,area in stats[1:] if area>=150 and bw>=12 and bh>=12 and bw*bh<0.65*w*h],key=lambda b:(b[1],b[0]))
    slug = re.sub(r"[^a-z0-9]+","_",path.stem.lower()).strip("_")
    folder = OUT / slug
    folder.mkdir(exist_ok=True)
    preview = im.copy()
    draw = ImageDraw.Draw(preview)
    for x,y,bw,bh in boxes:
        ident = f"{slug}_{x}_{y}"
        crop = a[y:y+bh,x:x+bw].copy()
        if method != "alpha":
            crop[:,:,3] = mask[y:y+bh,x:x+bw]*255
        Image.fromarray(crop).save(folder / (ident+".png"),optimize=True)
        draw.rectangle((x,y,x+bw-1,y+bh-1),outline="red",width=3)
        registry.append(dict(id=ident,source=path.name,path=f"{slug}/{ident}.png",bbox=[x,y,bw,bh],width=bw,height=bh,anchor=[0.5,1],category=slug.split("_atlas")[0],approved=False,collision=None))
    preview.thumbnail((1200,1200))
    preview.save(folder/"review.png")
    reports.append(dict(source=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),method=method,candidates=len(boxes),requires_review=True))
(OUT/"registry.json").write_text(json.dumps(dict(sprites=registry,atlases=reports),indent=2))
print(json.dumps(reports,indent=2))
if not reports:
    raise SystemExit("No atlas images found")
