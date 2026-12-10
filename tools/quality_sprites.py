"""Autonomous technical acceptance; uncertain candidates remain quarantined."""
from pathlib import Path
import json, hashlib, shutil
from PIL import Image
import numpy as np
import cv2

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sprite-candidates"
OUT = ROOT / "sprites"
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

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
        explicit = review.get("sha256")==sha and review.get("decision")=="approved" and bool(review.get("reviewer"))
        rejected = review.get("sha256")==sha and review.get("decision")=="rejected"
        # Conservative automatic acceptance for isolated upright scenery only.
        auto = False
        if not issues and e["asset_type"]=="sprite_candidate" and e["category"] in {"architecture","vegetation","props","entities"}:
            ratio = w/h
            largest = areas[0]/max(1,mask.sum()) if len(areas) else 0
            x,y,bw,bh = e["bbox"]
            auto = (55<=w<=240 and 55<=h<=260 and .35<=ratio<=1.8 and .12<=fill<=.85 and largest>=.94 and x>0 and y>0)
        approved = not issues and not rejected and (explicit or auto)
        status = "approved" if approved else "technical_reject" if issues else "quarantined"
        report.append(dict(id=e["id"],path=e["path"],category=e["category"],sha256=sha,status=status,issues=issues))
        if approved:
            dest = stage / e["path"]
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p,dest)
            published.append(dict(e,approved=True,sha256=sha,reviewer=review["reviewer"] if explicit else "automated-quality-gate",approval_method="visual_review" if explicit else "technical_auto"))
    # Never silently remove previously published assets.
    missing = set(previous) - {e["id"] for e in published}
    if missing: raise RuntimeError("Previously published assets missing approval: "+str(sorted(missing)))
    (stage/"registry.json").write_text(json.dumps({"sprites":published},indent=2)+"\n")
    summary = {"candidates":len(report),"technical_rejects":sum(r["status"]=="technical_reject" for r in report),"quarantined":sum(r["status"]=="awaiting_visual_review" for r in report),"approved":len(published),"newly_published":sum(e["id"] not in previous for e in published)}
    (SRC/"quality-report.json").write_text(json.dumps({"summary":summary,"sprites":report},indent=2))
    if OUT.exists(): shutil.rmtree(OUT)
    stage.rename(OUT)
    print(json.dumps(summary,indent=2))
if __name__ == "__main__": main()
