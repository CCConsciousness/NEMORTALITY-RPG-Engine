"""Autonomous technical acceptance; uncertain candidates remain quarantined."""
from pathlib import Path
import json, hashlib, shutil
from PIL import Image
import numpy as np
import cv2

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sprite-candidates"
OUT = ROOT / "sprite-visual-approved"
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def repair(p, e, stage):
    # One bounded attempt: remove tiny disconnected fragments, never split
    # ambiguous touching objects or invent missing pixels.
    with Image.open(p) as im:
        rgba = np.array(im.convert("RGBA"))
    mask = (rgba[:,:,3]>32).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask,8)
    if n<3: return None
    main = 1+int(np.argmax(stats[1:,cv2.CC_STAT_AREA]))
    total = int(mask.sum())
    area = int(stats[main,cv2.CC_STAT_AREA])
    if not total or not .80 <= area/total < .94: return None
    if any(stats[i,cv2.CC_STAT_AREA] > .08*area for i in range(1,n) if i!=main): return None
    keep = labels==main
    rgba[~keep] = 0
    ys,xs = np.where(keep)
    l,t,r,b = int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1
    w,h = r-l,b-t
    fill = area/(w*h)
    if not (55<=w<=240 and 55<=h<=260 and .35<=w/h<=1.8 and .12<=fill<=.85): return None
    x,y,_,_ = e["bbox"]
    if x<=0 or y<=0: return None
    dest = stage/e["path"]
    dest.parent.mkdir(parents=True,exist_ok=True)
    Image.fromarray(rgba[t:b,l:r]).save(dest,optimize=True)
    return dict(e,width=w,height=h,bbox=[x+l,y+t,w,h],anchor=[.5,1],approved=True,sha256=digest(dest),source_sha256=digest(p),reviewer="automated-repair-gate",approval_method="technical_repair")

def main():
    registry = json.loads((SRC / "registry.json").read_text())
    review_file = ROOT / "tools/sprite-approvals.json"
    reviews = json.loads(review_file.read_text()) if review_file.exists() else {}
    previous = {}
    if (OUT / "registry.json").exists():
        previous = {e["id"]: e for e in json.loads((OUT / "registry.json").read_text())["sprites"]}
    report, published, seen = [], [], set()
    stage = ROOT / "sprite-production-stage"
    if stage.exists(): shutil.rmtree(stage)
    stage.mkdir()
    for e in registry["sprites"]:
        p = (SRC / e["path"]).resolve()
        if not p.is_relative_to(SRC.resolve()): raise ValueError("Unsafe sprite path")
        issues = []
        sha = None
        try:
            sha = digest(p)
            with Image.open(p) as im:
                a = np.array(im.convert("RGBA"))[:,:,3]
            h,w = a.shape
            if (w,h) != (e["width"],e["height"]): issues.append("dimension mismatch")
            if min(w,h)<12 or max(w,h)>1024: issues.append("size")
            if e["asset_type"] != "sky_panel":
                mask = (a>32).astype(np.uint8)
                fill = mask.mean()
                if not .03 <= fill <= .98: issues.append("alpha coverage")
                n,_,stats,_ = cv2.connectedComponentsWithStats(mask,8)
                areas = sorted(stats[1:,cv2.CC_STAT_AREA],reverse=True)
                if len(areas)>1 and areas[1] > .25*areas[0]: issues.append("multiple large components")
            if sha in seen: issues.append("exact duplicate")
            seen.add(sha)
        except (OSError, ValueError) as exc:
            issues.append("unreadable image")
        review = reviews.get(e["id"],{})
        explicit = review.get("sha256")==sha and review.get("decision")=="approved" and bool(review.get("reviewer")) and bool(review.get("visual_evidence")) and sha is not None
        rejected = review.get("sha256")==sha and review.get("decision")=="rejected"
        # Conservative automatic acceptance for isolated upright scenery only.
        auto = False
        if not issues and e["asset_type"]=="sprite_candidate" and e["category"] in {"architecture","vegetation","props","entities"}:
            ratio = w/h
            largest = areas[0]/max(1,mask.sum()) if len(areas) else 0
            x,y,bw,bh = e["bbox"]
            auto = (55<=w<=240 and 55<=h<=260 and .35<=ratio<=1.8 and .12<=fill<=.85 and largest>=.94 and x>0 and y>0)
        # Specialized classes are published separately from upright scenery.
        role = "scenery"
        if not issues and e["asset_type"]=="sky_panel":
            auto = 200<=w<=1024 and 120<=h<=768 and 1.2<=w/h<=2.5 and float((a>240).mean())>=.98
            role = "sky_backdrop"
        elif not issues and e["category"] in {"temples","masters","cosmic","terrain"}:
            ratio = w/h
            largest = areas[0]/max(1,mask.sum()) if len(areas) else 0
            x,y,_,_ = e["bbox"]
            if e["category"]=="terrain":
                auto = 100<=w<=260 and 100<=h<=260 and .8<=ratio<=1.25 and .35<=fill<=.98 and largest>=.97 and x>0 and y>0
                role = "terrain_candidate"
            elif e["category"]=="temples":
                auto = 100<=w<=500 and 100<=h<=500 and .55<=ratio<=2.2 and .15<=fill<=.9 and largest>=.97 and x>0 and y>0
                role = "landmark"
            elif e["category"]=="masters":
                auto = 55<=w<=240 and 100<=h<=300 and .3<=ratio<=1.1 and .12<=fill<=.85 and largest>=.97 and x>0 and y>0
                role = "character_candidate"
            else:
                auto = 55<=w<=300 and 55<=h<=300 and .5<=ratio<=2 and .12<=fill<=.85 and largest>=.97 and x>0 and y>0
                role = "cosmic_decoration"
        approved = not issues and not rejected and explicit
        repaired = None
        if False:  # Destructive component repair requires separate visual review.
            repaired = repair(p,e,stage)
            if repaired and repaired["sha256"] in seen:
                (stage/e["path"]).unlink()
                repaired = None
            if repaired:
                seen.add(repaired["sha256"])
                published.append(repaired)
        status = "repaired" if repaired else "approved" if approved else "technical_reject" if issues else "technical_pass_pending_visual" if auto else "quarantined"
        report.append(dict(id=e["id"],path=e["path"],category=e["category"],sha256=sha,status=status,issues=issues,technical_pass=bool(auto)))
        if approved:
            dest = stage / e["path"]
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p,dest)
            published.append(dict(e,render_role=role,approved=True,sha256=sha,reviewer=review["reviewer"],approval_method="visual_review"))
    # Never silently remove previously published assets.
    missing = set(previous) - {e["id"] for e in published}
    if missing: raise RuntimeError("Previously published assets missing approval: "+str(sorted(missing)))
    categories = {}
    for asset in published:
        category = asset["category"]
        categories[category] = categories.get(category,0)+1
    (stage/"registry.json").write_text(json.dumps({"sprites":published},indent=2)+"\n")
    summary = {"candidates":len(report),"technical_rejects":sum(r["status"]=="technical_reject" for r in report),"quarantined":sum(r["status"]=="quarantined" for r in report),"repaired":sum(r["status"]=="repaired" for r in report),"approved":len(published),"newly_published":sum(e["id"] not in previous for e in published),"by_category":categories}
    (SRC/"quality-report.json").write_text(json.dumps({"summary":summary,"sprites":report},indent=2))
    if OUT.exists(): shutil.rmtree(OUT)
    stage.rename(OUT)
    # Keep candidate artifact self-contained; never touch the live sprites directory.
    shutil.copytree(OUT, SRC / "visual-approved", dirs_exist_ok=True)
    print(json.dumps(summary,indent=2))
if __name__ == "__main__": main()
