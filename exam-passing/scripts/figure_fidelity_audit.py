"""Screen source/target figure evidence; does not infer visual semantics."""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

def render(root, region, dpi):
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    if not isinstance(region, dict): raise ValueError("missing PDF crop")
    with fitz.open(root / region["pdf"]) as doc:
        n=region["page"]
        if type(n) is not int or not 1<=n<=len(doc): raise ValueError("page out of range")
        p=doc[n-1]; r=fitz.Rect(region["clip"])
        if not r.is_valid or r.is_empty or not p.rect.contains(r): raise ValueError("invalid/out-of-page clip")
        pix=p.get_pixmap(dpi=dpi,clip=r,alpha=False)
        digest=hashlib.sha256(f"{pix.width}x{pix.height}:".encode()+pix.samples).hexdigest()
        return pix.tobytes("png"),digest

def has_unknown(value):
    if value is None: return True
    if isinstance(value,dict): return any(has_unknown(v) for v in value.values())
    if isinstance(value,list): return any(has_unknown(v) for v in value)
    return False

def repair_hint(finding):
    if "mismatch:" in finding or "observed fact" in finding:
        return "Re-read original and target independently; repair geometry/topology, arrow, label or data before rebuilding. Recheck the solution."
    if "stale" in finding:
        return "Re-render changed crop, independently re-extract facts, visually compare and update reviewed hashes."
    if "missing or repeated" in finding or "inventory" in finding or "crop reused" in finding:
        return "Reconcile original page/panel census and actual target occurrences; restore omitted figures; fix wrong crop or option order."
    if "crop" in finding or "evidence:" in finding:
        return "Locate original or final page; correct physical page and bounds. Preserve aspect ratio; use authentic source fallback if necessary."
    if "solution" in finding: return "Re-derive from verified statement and figure; check units, signs and answer."
    if "layout" in finding: return "Fix labels, arrow clearance, cropping and grayscale at final print size; recompile."
    return "Resolve evidence gap; do not certify the figure until independently verified."

def compare_facts(expected, observed):
    if not isinstance(expected,dict) or not expected: return ["missing source/model facts"]
    if not isinstance(observed,dict) or not observed: return ["missing independently observed target facts"]
    errors=[]
    for k in sorted(set(expected)|set(observed)):
        if k not in expected: errors.append("extra observed fact: "+k)
        elif k not in observed: errors.append("missing observed fact: "+k)
        elif has_unknown(expected[k]) or has_unknown(observed[k]): errors.append("unresolved fact: "+k)
        elif json.dumps(expected[k],sort_keys=True,ensure_ascii=False)!=json.dumps(observed[k],sort_keys=True,ensure_ascii=False):
            errors.append("mismatch: "+k)
    return errors

def verified_crop_assets(ledger, dpi=220):
    """Only allow exact current assets after the complete ledger checks pass."""
    import tempfile
    ledger=Path(ledger)
    with tempfile.TemporaryDirectory() as td:
        result=run(ledger,Path(td)/"check","check",dpi)
    if result["errors"]:
        raise ValueError("figure ledger failed: "+"; ".join(result["errors"][:8]))
    data=json.loads(ledger.read_text(encoding="utf-8-sig"))
    return {str((ledger.resolve().parent/r["asset"]).resolve()) for r in data["figures"] if r.get("mode")=="original_crop"}

def run(ledger,out,mode="check",dpi=220):
    from PIL import Image, ImageDraw
    from io import BytesIO
    root=ledger.resolve().parent
    obj=json.loads(ledger.read_text(encoding="utf-8-sig"))
    inv=obj.get("inventory"); rows=obj.get("figures")
    if not isinstance(inv,list) or any(not isinstance(x,str) or not x.strip() for x in inv): raise ValueError("inventory must be a list of independent source IDs")
    if not isinstance(rows,list) or any(not isinstance(r,dict) for r in rows): raise ValueError("figures must be objects")
    out.mkdir(parents=True,exist_ok=False)
    errors=[]; used={}; reports=[]
    counts=Counter(r.get("id") for r in rows)
    for x,n in Counter(inv).items():
        if n>1: errors.append("duplicate inventory ID: "+x)
        if counts[x]!=1: errors.append("source panel missing or repeated: "+x)
    for x,n in counts.items():
        if n>1: errors.append("duplicate target ID: "+str(x))
    for i,r in enumerate(rows,1):
        fid=r.get("id"); kind=r.get("mode"); findings=[]; pics=[]; hashes={}
        if not isinstance(fid,str) or not re.fullmatch(r"[A-Za-z0-9_.-]+",fid): findings.append("invalid ID")
        if kind not in {"redraw","original_crop","generated","unresolved"}: findings.append("invalid mode")
        if kind!="generated" and fid not in inv: findings.append("not in independent inventory")
        if kind=="generated" and fid in inv: findings.append("source panel marked generated")
        if not r.get("source_ref"): findings.append("missing source/model reference")
        if kind=="original_crop":
            if not r.get("fallback_reason"): findings.append("missing original crop fallback reason")
            try:
                asset=root/r["asset"]
                actual=hashlib.sha256(asset.read_bytes()).hexdigest()
                if mode=="check" and actual!=r.get("asset_sha256"): findings.append("original crop asset digest missing or stale")
                hashes["asset"]=actual
            except Exception as exc: findings.append(f"original crop asset evidence: {exc}")
        if kind=="unresolved": findings.append("unresolved source/target")
        for side in ("source","target"):
            if side=="source" and kind=="generated": continue
            try:
                data,sha=render(root,r.get(side),dpi); hashes[side]=sha
                pics.append((side,Image.open(BytesIO(data)).convert("RGB")))
                (out/f"{i:04d}-{side}.png").write_bytes(data)
                if side=="target":
                    region=r[side]
                    key=(str((root/region["pdf"]).resolve()),region["page"],tuple(region["clip"]))
                    if key in used: findings.append("target crop reused by "+str(used[key]))
                    used[key]=fid
            except Exception as exc: findings.append(f"{side} evidence: {exc}")
        if pics:
            canvas=Image.new("RGB",(sum(im.width for _,im in pics)+20*(len(pics)+1),max(im.height for _,im in pics)+60),"white")
            draw=ImageDraw.Draw(canvas);x=20
            for side,im in pics:
                draw.text((x,10),f"{side} | {i} | {dpi} dpi",fill="black")
                canvas.paste(im,(x,40));x+=im.width+20
            canvas.save(out/f"{i:04d}-compare.png")
        if mode=="check":
            findings.extend(compare_facts(r.get("expected"),r.get("observed")))
            review=r.get("review") or {}
            for side,sha in hashes.items():
                if side!="asset" and review.get(side+"_sha256")!=sha: findings.append(side+" evidence not reviewed or stale")
            for k in ("semantic","layout","solution"):
                if review.get(k)!="pass": findings.append(k+" not passed")
            if not str(review.get("notes","")).strip(): findings.append("missing review notes")
        reports.append({"id":fid,"mode":kind,"sha256":hashes,"findings":findings,"repair_hints":[repair_hint(x) for x in findings]})
        errors.extend(f"{fid}: {x}" for x in findings)
    payload={"mode":mode,"dpi":dpi,"source_panels":len(inv),"rows":len(rows),"errors":errors,"repair_hints":[repair_hint(x) for x in errors],"figures":reports}
    (out/"report.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"{len(rows)} rows, {len(inv)} source panels, {len(errors)} findings")
    return payload

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=["prepare","check"])
    p.add_argument("ledger",type=Path);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--dpi",type=int,default=220);p.add_argument("--strict",action="store_true")
    a=p.parse_args()
    if not 72<=a.dpi<=600: p.error("use 72-600 dpi")
    return int(a.strict and bool(run(a.ledger,a.out,a.mode,a.dpi)["errors"]))
if __name__=="__main__": raise SystemExit(main())
