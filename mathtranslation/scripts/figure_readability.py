"""Review compiled label sizes after figure_size_review.py --source. No TeX edits."""
import argparse,csv,hashlib,json,math,statistics
from pathlib import Path
import pymupdf as pdf

def _sha256_file(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            digest.update(chunk)
    return digest.hexdigest()

def suggest(sizes,width,height,limit,maxheight,target,ppi=None,cap=1.3,min_ppi=150.0):
    ppi_val=ppi if ppi and ppi>0 else None
    if not sizes:
        res={'decision':'inspect_raster_or_outlines'}
        if ppi_val is not None:
            res['trial_ppi']=round(ppi_val,1)
            if ppi_val<min_ppi:
                res['ppi_flag']='low_ppi'
        return res
    median=statistics.median(sizes)
    ppi_cap=(ppi_val/110) if ppi_val else cap
    factor=max(1,min(target/median,limit/width,maxheight/height,cap,ppi_cap))
    trial_ppi=round(ppi_val/factor,1) if ppi_val else ''
    note='inspect_small' if median<target else 'keep_candidate'
    if width>limit+.1 or height>maxheight+.1:note='inspect_fit'
    elif median<target and factor<=1.02:note='inspect_limit'
    elif ppi_val is not None and ppi_val<min_ppi and note=='keep_candidate':note='inspect_low_ppi'
    out=dict(decision=note,span_count=len(sizes),median_pt=round(median,2),
             trial_width_mm=round(width*factor,2),trial_height_mm=round(height*factor,2),
             trial_median_pt=round(median*factor,2),trial_ppi=trial_ppi)
    if median<target and ppi_val is not None and median*factor<target and abs(factor-ppi_cap)<=0.01:
        out['ppi_flag']='ppi_limited'
    elif ppi_val is not None and ppi_val<min_ppi:
        out['ppi_flag']='low_ppi'
    return out

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('book',type=Path)
    ap.add_argument('report',type=Path)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--width-mm',type=float,required=True)
    ap.add_argument('--height-mm',type=float,required=True)
    ap.add_argument('--target-pt',type=float,default=6.5)
    ap.add_argument('--min-ppi',type=float,default=150.0,
                    help='flag raster layers below this effective PPI (default: 150)')
    a=ap.parse_args()
    if not all(math.isfinite(v) and v>0 for v in [a.width_mm,a.height_mm,a.target_pt,a.min_ppi]):
        ap.error('dimensions, target and min-ppi must be finite positive numbers')
    meta=json.loads((a.report/'scale.json').read_text(encoding='utf8'))
    if _sha256_file(a.book)!=meta['book_sha256']:
        ap.error('stale measurements: rerun scale comparison on this PDF')
    with (a.report/'scale.csv').open(encoding='utf-8-sig') as stream:
        rows=list(csv.DictReader(stream))
    if len(rows)!=meta['rows'] or not rows:ap.error('incomplete measurements')
    with pdf.open(a.book) as doc:
        for r in rows:
            r['decision']='unresolved'
            if r['status']!='measured':continue
            rect=pdf.Rect(*map(float,r['translated_bbox_pt'].split(',')))
            page=doc[int(r['pdf_page'])-1]
            if rect.is_empty or not (page.rect+(-0.1,-0.1,0.1,0.1)).contains(rect):
                r['decision']='inspect_clip'
                continue
            sizes=[s['size'] for b in page.get_text('dict',clip=rect,flags=0)['blocks']
                   for line in b.get('lines',[]) for s in line['spans']
                   if s['size']>0 and s['text'].strip()]
            r.update(suggest(sizes,rect.width*25.4/72,rect.height*25.4/72,
                             a.width_mm,a.height_mm,a.target_pt,float(r.get('layer_min_ppi') or 0),
                             min_ppi=a.min_ppi))
    with a.out.open('x',encoding='utf-8-sig',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader();w.writerows(rows)
if __name__=='__main__':main()
