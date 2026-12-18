"""Review compiled label sizes after figure_size_review.py --source. No TeX edits."""
import argparse,csv,hashlib,json,math,statistics
from pathlib import Path
import pymupdf as pdf

def suggest(sizes,width,height,limit,maxheight,target,ppi=None,cap=1.3):
    if not sizes:
        return {'decision':'inspect_raster_or_outlines'}
    median=statistics.median(sizes)
    factor=max(1,min(target/median,limit/width,maxheight/height,cap,ppi/110 if ppi else cap))
    note='inspect_small' if median<target else 'keep_candidate'
    if width>limit+.1 or height>maxheight+.1:note='inspect_fit'
    elif median<target and factor<=1.02:note='inspect_limit'
    return dict(decision=note,span_count=len(sizes),median_pt=round(median,2),
                trial_width_mm=round(width*factor,2),trial_height_mm=round(height*factor,2),
                trial_median_pt=round(median*factor,2),trial_ppi=round(ppi/factor,1) if ppi else '')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('book',type=Path)
    ap.add_argument('report',type=Path)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--width-mm',type=float,required=True)
    ap.add_argument('--height-mm',type=float,required=True)
    ap.add_argument('--target-pt',type=float,default=6.5)
    a=ap.parse_args()
    if not all(math.isfinite(v) and v>0 for v in [a.width_mm,a.height_mm,a.target_pt]):
        ap.error('dimensions and target must be finite positive numbers')
    meta=json.loads((a.report/'scale.json').read_text(encoding='utf8'))
    if hashlib.sha256(a.book.read_bytes()).hexdigest()!=meta['book_sha256']:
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
            if rect.is_empty or not page.rect.contains(rect):
                r['decision']='inspect_clip'
                continue
            sizes=[s['size'] for b in page.get_text('dict',clip=rect,flags=0)['blocks']
                   for line in b.get('lines',[]) for s in line['spans']
                   if s['size']>0 and s['text'].strip()]
            r.update(suggest(sizes,rect.width*25.4/72,rect.height*25.4/72,
                             a.width_mm,a.height_mm,a.target_pt,float(r.get('layer_min_ppi') or 0)))
    with a.out.open('x',encoding='utf-8-sig',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader();w.writerows(rows)
if __name__=='__main__':main()
