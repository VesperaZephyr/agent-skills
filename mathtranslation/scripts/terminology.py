"""Read the bundled English–Chinese glossary together with project conventions."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1] / "references"
BASE = "math_terminology_glossary_20261223"


def key(text):
    # Preserve TeX commands and math case. Normalization only finds candidates.
    text = " ".join(unicodedata.normalize("NFC", text).split())
    if "$" in text or "\\" in text:
        return text
    return re.sub("[‐‑–—]", "-", text).casefold()


def policy_rows(root):
    for file, kind in [("confirmed-terminology", "confirmed"),
                       ("terminology-exceptions", "exception")]:
        for n, line in enumerate((root / (file + ".md")).read_text("utf-8-sig").splitlines(), 1):
            if line.startswith("## 人物姓名"):
                break
            if not line.startswith("| ") or line.startswith("| 英文"):
                continue
            en, zh, scope, note = line[2:-2].split(" | ")
            yield dict(kind=kind, en=en, zh=zh, scope=scope, note=note, line=n)


def evidence(row):
    return "/".join(k for k in ("EN", "ZH") if row[k.lower()+"_sources"]) or "—"


def check_markdown(root, rows):
    actual = []
    category = sub = ""
    for line in (root / (BASE + ".md")).read_text("utf-8-sig").splitlines():
        if line.startswith("## "):
            category = line[3:]
        elif line.startswith("### "):
            sub = line[4:]
        elif line.startswith("| ") and not line.startswith("| 英文术语 |"):
            actual.append([category, sub] + line[2:-2].split(" | "))
    if len(actual) != len(rows):
        raise ValueError("Markdown/JSON row count differs")
    for row, found in zip(rows, actual):
        label = "[" + row["disambig"] + "] " if row.get("disambig") else ""
        names = (label + "；".join(row["aliases"])).strip() or "—"
        expected = [row[k] for k in ("category", "subcategory", "en", "zh")]
        expected.extend([names, chr(96)+row["id"]+chr(96), evidence(row)])
        if expected != found:
            raise ValueError("Markdown/JSON mismatch: " + row["id"])


class Glossary:
    def __init__(self, root=ROOT):
        self.root = root
        self.rows = json.loads((root / (BASE + ".json")).read_text("utf-8-sig"))
        self.policy = list(policy_rows(root))
        self.by_en = defaultdict(list)
        self.by_id = {}
        for item in self.policy:
            for word in re.split(r";|；| / ", item["en"]):
                if word.strip():
                    self.by_en[key(word)].append(item)
        for item in self.rows:
            for ident in [item["id"], *item.get("merged_from", [])]:
                if key(ident) in self.by_id:
                    raise ValueError("duplicate id: " + ident)
                self.by_id[key(ident)] = item

    def classify(self, row):
        related = self.by_en.get(key(row["en"]), [])
        if any(r["kind"] == "exception" for r in related):
            return "review"
        if not related:
            return "supplement"
        if any(r["zh"] == row["zh"] for r in related):
            return "same"
        return "variant"

    def lookup(self, query):
        q = key(query)
        if not q:
            raise ValueError("empty query")
        if q in self.by_id:
            hits = [self.by_id[q]]
        else:
            hits = [r for r in self.rows if q in map(key, [r["en"], r["zh"], *r["aliases"]])]
        policies = [r for r in self.policy if r in self.by_en.get(q, []) or
                    q in map(key, re.split(r"；| / ", r["zh"]))]
        if not hits:
            hits = [r for r in self.rows if any(p in policies for p in self.by_en.get(key(r["en"]), []))]
        for row in hits:
            for item in self.by_en.get(key(row["en"]), []):
                if item not in policies:
                    policies.append(item)
        return dict(query=query, policy=policies, senses=[
            dict(**r, evidence=evidence(r), comparison=self.classify(r)) for r in hits])

    def crosswalk(self):
        lines = ["# 新版术语对照索引", "",
                 "按英文词形和旧表英文别名对照。保留不同学科、义项与例外，以下差异需结合定义判断。"
                 "完整出处用编号查询，见 [使用说明](terminology-guide.md)。", ""]
        for status, title in (("supplement", "旧表未命中的英文词形"),
                              ("variant", "译名或排印形式不同"),
                              ("review", "涉及例外表")):
            group = [r for r in self.rows if self.classify(r) == status]
            lines.extend([f"## {title}（{len(group)}）", "",
                          "| 编号 | 英文 | 分支及语境 | 新表用词 | 既有定译或疑点 | 出处 |",
                          "|---|---|---|---|---|---|"])
            for r in group:
                prior = "；".join(("疑点 " if t["kind"] == "exception" else "定译 ") +
                                  t["zh"] + "（" + t["scope"] + "）"
                                  for t in self.by_en.get(key(r["en"]), []))
                fields = (r["id"], r["en"], r["subcategory"] + " " + r.get("disambig", ""),
                          r["zh"], prior or "—", evidence(r))
                lines.append("| " + " | ".join(v.strip().replace("|", r"\|") for v in fields) + " |")
            lines.append("")
        return "\n".join(lines)

    def validate(self):
        check_markdown(self.root, self.rows)
        if (self.root / "terminology-crosswalk.md").read_text("utf-8-sig") != self.crosswalk():
            raise ValueError("stale terminology-crosswalk.md")
        return dict(rows=len(self.rows), former_ids=len(self.by_id)-len(self.rows),
                    policy=dict(Counter(r["kind"] for r in self.policy)),
                    comparison=dict(Counter(map(self.classify, self.rows))),
                    sources=dict(Counter(map(evidence, self.rows))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("terms", nargs="*")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--sources", action="store_true", help="print full original sources")
    parser.add_argument("--json", action="store_true", help="all fields, including sources")
    args = parser.parse_args()
    if not args.terms and not args.check:
        parser.error("provide a term, ID or --check")
    db = Glossary()
    if args.check and args.terms:
        parser.error("run --check separately from queries")
    if args.check:
        print(json.dumps(db.validate(), ensure_ascii=False))
    results = [db.lookup(q) for q in args.terms]
    if args.json and results:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    elif results:
        for result in results:
            print("\n" + result["query"])
            for p in result["policy"]:
                print(f"  [{p['kind']} L{p['line']}] {p['en']} → {p['zh']} | {p['scope']} | {p['note']}")
            for r in result["senses"]:
                print(f"  [{r['id']} {r['comparison']} {r['evidence']}] {r['en']} → {r['zh']} | "
                      f"{r['category']} / {r['subcategory']} {r.get('disambig', '')}")
                if r["aliases"]:
                    print("    别名 / 相关用语", "；".join(r["aliases"]))
                if args.sources:
                    for v in r["en_sources"] + r["zh_sources"] + r["refs"]:
                        print("    " + v)
            if not result["senses"] and not result["policy"]:
                print("  未命中")
    return int(any(not r["policy"] and not r["senses"] for r in results))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    sys.exit(main())
