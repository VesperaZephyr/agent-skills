"""Verify a PDF against independently frozen link counts. Never infer semantic correctness."""
import argparse
import hashlib
import json
from pathlib import Path
import pymupdf


def check(pdf, expected):
    sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
    with pymupdf.open(pdf) as doc:
        names = doc.resolve_names()
        count = total = 0
        broken = []
        for page in doc:
            for link in page.get_links():
                total += 1
                name = link.get("nameddest")
                if name and link["kind"] not in (pymupdf.LINK_GOTOR,pymupdf.LINK_LAUNCH,pymupdf.LINK_URI):
                    count += 1
                    dest = names.get(name, {}).get("page", -1)
                    if not 0 <= dest < len(doc) or dest != link.get("page", -1):
                        broken.append([page.number+1,link["xref"],name])
                elif link["kind"] == pymupdf.LINK_GOTO and not 0 <= link.get("page",-1) < len(doc):
                    broken.append([page.number+1,link["xref"],"invalid page"])
        actual = dict(sha256=sha, pdf_pages=len(doc), named_pdf_annotations=count,
                      pdf_links=total, named_destinations=len(names))
    issues = []
    for key,value in actual.items():
        if key in expected and expected[key] != value:
            issues.append(f"{key}: expected {expected[key]}, observed {value}")
    if not count or not names:
        issues.append("no named internal links or destinations; inspect PDF or use a direct-link audit")
    if broken:
        issues.append(f"{len(broken)} unresolved or inconsistent link targets")
    return dict(**actual, broken=broken, issues=issues)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf",type=Path)
    parser.add_argument("--expect",type=Path,help="Independent baseline JSON")
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    baseline={}
    if args.expect:
        baseline=json.loads(args.expect.read_text("utf-8-sig"))
        if not isinstance(baseline,dict) or not {"sha256","pdf_pages","named_pdf_annotations"} <= baseline.keys():
            parser.error("Expected sha256, pdf_pages and named_pdf_annotations")
    result=check(args.pdf,baseline)
    with args.output.open("x",encoding="utf8") as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2)
    print({k:v for k,v in result.items() if k!="broken"})
    raise SystemExit(bool(result["issues"]))
