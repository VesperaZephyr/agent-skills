"""Synthetic regression tests covering Track C upgrades and combat-discovered edge cases."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pymupdf

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_ROOT / "scripts"
REFS_DIR = SKILL_ROOT / "references"
for p in (str(SCRIPTS_DIR), str(REFS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import _pdf_common as common
import bm_quality
import bookmark_candidate
import fix_ocr
import landing_audit
import link_review
import ocr_router
import page_labels_candidate
import selection_probe
import toc_links
import word_layer
import xref_en_words


class UpgradeRegressionTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_asymmetric_cropbox_and_nonzero_mediabox_calibration(self) -> None:
        src = self.root / "boxes.pdf"
        doc = pymupdf.open()
        # Page 1: shifted MediaBox origin [60 108 460 708]
        p1 = doc.new_page(width=400, height=600)
        doc.xref_set_key(p1.xref, "MediaBox", "[60 108 460 708]")
        doc.xref_set_key(p1.xref, "CropBox", "[60 108 460 708]")
        p1 = doc.load_page(0)
        p1.insert_text((72, 120), "1.1 Shifted MediaBox Heading")
        # Page 2: asymmetric CropBox [0 100 400 570] inside [0 0 400 600]
        p2 = doc.new_page(width=400, height=600)
        p2.set_cropbox(pymupdf.Rect(0, 30, 400, 500))
        p2.insert_text((72, 150), "1.2 Asymmetric Crop Heading")
        doc.save(src)
        doc.close()

        items_path = self.root / "items.json"
        items = [
            {"level": 1, "title": "1.1 Shifted MediaBox Heading", "page": 1, "y": 110.0},
            {"level": 1, "title": "1.2 Asymmetric Crop Heading", "page": 2, "y": 140.0},
        ]
        items_path.write_text(json.dumps(items), encoding="utf-8")
        out_pdf = self.root / "cand.pdf"
        rep_txt = self.root / "rep.txt"
        bookmark_candidate.build(src, items_path, out_pdf, rep_txt)

        with pymupdf.open(out_pdf) as d:
            rows = landing_audit.raw_dests(d)
            self.assertEqual(len(rows), 2)
            self.assertAlmostEqual(rows[0]["landing"], 110.0, places=2)
            self.assertAlmostEqual(rows[1]["landing"], 140.0, places=2)

        # verify_writeback AUTO-PASS (rc=2) without manual review, PASS (rc=0) with review
        r_auto = subprocess.run(
            [
                sys.executable, str(REFS_DIR / "verify_writeback.py"),
                "--new", str(out_pdf), "--orig", str(src), "--items", str(items_path), "--quiet",
            ],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        self.assertEqual(r_auto.returncode, 2, r_auto.stdout + r_auto.stderr)

        rev_json = self.root / "review.json"
        rev_json.write_text(json.dumps({
            "reviewed": 2, "total": 2, "sheets": 1,
            "method": "synthetic visual review", "date": "2026-12-31",
        }), encoding="utf-8")
        r_pass = subprocess.run(
            [
                sys.executable, str(REFS_DIR / "verify_writeback.py"),
                "--new", str(out_pdf), "--orig", str(src), "--items", str(items_path),
                "--manual-review", str(rev_json), "--quiet",
            ],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        self.assertEqual(r_pass.returncode, 0, r_pass.stdout + r_pass.stderr)

    def test_named_destinations_and_out_of_range_page_in_landing_audit(self) -> None:
        src = self.root / "named.pdf"
        doc = pymupdf.open()
        p1 = doc.new_page(width=400, height=600)
        p1.insert_text((72, 100), "1.1 Intro")
        p2 = doc.new_page(width=400, height=600)
        p2.insert_text((72, 200), "2.1 Main Theorem")
        dests_xref = doc.get_new_xref()
        doc.update_object(dests_xref, f"<< /sec2 [{p2.xref} 0 R /XYZ 0 400 0] >>")
        doc.xref_set_key(doc.pdf_catalog(), "Dests", f"{dests_xref} 0 R")
        doc.set_toc([
            [1, "1.1 Intro", 1, 100.0],
            [1, "2.1 Main Theorem", 2, 200.0],
            [1, "External Link", -1, {"kind": pymupdf.LINK_URI, "uri": "https://example.org"}],
        ])
        toc = doc.get_toc(simple=False)
        doc.xref_set_key(toc[1][3]["xref"], "A", "<< /S /GoTo /D /sec2 >>")
        doc.save(src)
        doc.close()

        with pymupdf.open(src) as d:
            rows = landing_audit.raw_dests(d)
            self.assertEqual(len(rows), 3)
            self.assertTrue(rows[1]["verified"])
            self.assertAlmostEqual(rows[1]["landing"], 200.0, places=2)
            self.assertIn("nameddest=sec2", rows[1]["note"])
            # External URI bookmark with page=-1 must NOT index doc[-2]
            self.assertFalse(rows[2]["verified"])
            self.assertEqual(rows[2]["page"], -1)

        # bm_quality should convert nameddest bottom-up y (400) to top-down (200)
        q = bm_quality.audit(str(src))
        self.assertEqual(q["top"], 0)

    def test_bm_quality_junk_labels_and_cleanup(self) -> None:
        src = self.root / "junk_labels.pdf"
        doc = pymupdf.open()
        for _ in range(3):
            doc.new_page(width=400, height=600)
        doc.set_page_labels([
            {"startpage": 0, "prefix": "bok001.jpg", "firstpagenum": 1},
            {"startpage": 1, "prefix": "000001.jpg", "firstpagenum": 1},
            {"startpage": 2, "prefix": "Anna\\220s Archive", "firstpagenum": 1},
        ])
        doc.save(src)
        doc.close()

        q = bm_quality.audit(str(src))
        self.assertEqual(q["junk_labels"], 3)
        self.assertEqual(bm_quality.verdict(q), "EMPTY,junk-labels")

        plan_path = self.root / "lbl_plan.json"
        plan_path.write_text(json.dumps([
            {"page": 1, "prefix": "Cover"},
            {"page": 2, "style": "D", "start": 1},
        ]), encoding="utf-8")
        out_pdf = self.root / "clean_labels.pdf"
        rep = self.root / "lbl_rep.json"
        page_labels_candidate.run(src, plan_path, out_pdf, rep)
        q2 = bm_quality.audit(str(out_pdf))
        self.assertEqual(q2["junk_labels"], 0)
        self.assertEqual(bm_quality.verdict(q2), "EMPTY")

    def test_cjk_word_layer_scale_json_and_zh_audit(self) -> None:
        src = self.root / "cjk_scan.pdf"
        with pymupdf.open() as d:
            p = d.new_page(width=400, height=600)
            pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 400, 600))
            pix.clear_with(255)
            p.insert_image(p.rect, pixmap=pix)
            d.save(src)

        # Test scale=0.5 WinOCR dump with mixed CJK + ASCII digits
        dump = self.root / "zh_words.txt"
        dump.write_text(
            "#dpi=144;scale=0.5;lang=zh-Hans-CN\n"
            "##### page_001.png size=400x600\n"
            "50\t40\t54\t14\t辛\n"
            "50\t55\t69\t14\t几\n"
            "50\t70\t84\t14\t何\n"
            "50\t90\t106\t14\t10\n"
            "50\t112\t148\t14\t第1章\n",
            encoding="utf-8",
        )
        out = self.root / "cjk_rebuilt.pdf"
        word_layer.rebuild(src, dump, out, spaces=True, font="auto")
        with pymupdf.open(out) as d:
            txt = d[0].get_text()
            self.assertIn("辛几何", txt)  # No bogus spaces between adjacent CJK chars
            self.assertIn("10", txt)
            self.assertIn("第1章", txt)

        audit_out = self.root / "zh_audit.jsonl"
        selection_probe.audit(out, dump, audit_out, lang="zh")
        row = json.loads(audit_out.read_text(encoding="utf-8").strip())
        self.assertEqual(row["n"], 4)  # 辛, 几, 何, 第1章
        self.assertEqual(row["exact"], 4)

        # Also verify JSON word-box dump format works
        js_dump = self.root / "words.json"
        js_dump.write_text(json.dumps({
            "dpi": 72, "scale": 1.0, "unit": "pt",
            "pages": {"1": {"size": [400, 600], "words": [[40, 50, 84, 64, "辛几何"]]}},
        }, ensure_ascii=False), encoding="utf-8")
        out2 = self.root / "cjk_from_json.pdf"
        word_layer.rebuild(src, js_dump, out2, font="auto")
        with pymupdf.open(out2) as d:
            self.assertIn("辛几何", d[0].get_text())

    def test_toc_links_preserves_uri_and_clamps_overlap(self) -> None:
        src = self.root / "toc_book.pdf"
        doc = pymupdf.open()
        # Page 1: printed TOC with tight adjacent lines + a URI footer link
        p1 = doc.new_page(width=400, height=600)
        p1.insert_text((72, 100), "1.1 First Section ......... 1", fontsize=11)
        p1.insert_text((72, 111), "1.2 Second Section ........ 2", fontsize=11)
        p1.insert_link({"kind": pymupdf.LINK_URI, "from": pymupdf.Rect(20, 570, 180, 585), "uri": "https://doi.org/10.1000/test"})
        p2 = doc.new_page(width=400, height=600)
        p2.insert_text((72, 120), "1.1 First Section", fontsize=12)
        p3 = doc.new_page(width=400, height=600)
        p3.insert_text((72, 160), "1.2 Second Section", fontsize=12)
        doc.save(src)
        doc.close()

        items_path = self.root / "items.json"
        items_path.write_text(json.dumps([
            {"level": 1, "title": "1.1 First Section", "page": 2, "y": 115.0},
            {"level": 1, "title": "1.2 Second Section", "page": 3, "y": 155.0},
        ]), encoding="utf-8")
        plan_path = self.root / "toc_plan.json"
        plan = toc_links.match_toc_lines(src, "1", items_path, plan_path)
        self.assertEqual(plan["matched"], 2)

        out_pdf = self.root / "toc_linked.pdf"
        res = toc_links.apply_toc_links(src, plan_path, out_pdf, link_border="red")
        self.assertEqual(res["boxes_written"], 2)
        self.assertLess(res["max_y_err_pt"], 0.1)

        with pymupdf.open(out_pdf) as d:
            self.assertEqual(len(list(link_review.records(d))), 2)
            ng = link_review.non_goto_summary(d)
            self.assertEqual(ng["by_kind"].get("URI"), 1)

    def test_bm_locate_dotless_sections_and_spread_text_detection(self) -> None:
        src = self.root / "dotless.pdf"
        doc = pymupdf.open()
        for i in range(12):
            pg = doc.new_page(width=400, height=600)
            if i == 4:  # Page 5 intentionally blank (like real front matter)
                continue
            pg.insert_text((60, 100), f"Body paragraph text on page {i + 1} " + "x" * 100, fontsize=10)
        doc[6].insert_text((60, 180), "1.1 Classical Geometry", fontsize=14)
        doc[6].insert_text((60, 240), "1.1.1 Theorem Something", fontsize=11)
        doc.set_toc([[1, "1.1 Classical Geometry", 7, 170.0]])
        doc.save(src)
        doc.close()

        # diagnose must detect text layer despite blank page 5
        r_diag = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "bm_locate.py"), "diagnose", "--pdf", str(src)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        self.assertEqual(r_diag.returncode, 0, r_diag.stdout + r_diag.stderr)
        self.assertNotIn("无可用文字层", r_diag.stdout)

        # locate must match dotless "1.1 Classical Geometry" and ignore "1.1.1 Theorem"
        ent = self.root / "entries.json"
        ent.write_text(json.dumps([
            {"level": 1, "kind": "section", "title": "1.1 Classical Geometry", "num": "1.1", "page": 7},
        ]), encoding="utf-8")
        out_dir = self.root / "loc_out"
        out_dir.mkdir()
        r_loc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "bm_locate.py"), "locate", "--pdf", str(src), "--entries", str(ent), "-o", str(out_dir)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        self.assertEqual(r_loc.returncode, 0, r_loc.stdout + r_loc.stderr)
        items = json.loads((out_dir / "items.json").read_text(encoding="utf-8"))
        self.assertEqual(len(items), 1)
        self.assertAlmostEqual(items[0]["y"], 160.0, delta=20.0)

    def test_fix_ocr_prepare_and_safe_apply(self) -> None:
        src = self.root / "ocr_bug.pdf"
        doc = pymupdf.open()
        pg = doc.new_page(width=400, height=600)
        pg.insert_text((72, 100), "定理 1．2 存在性", fontname="china-s", fontsize=12, render_mode=3)
        doc.save(src)
        doc.close()

        cands_path = self.root / "cands.json"
        n = fix_ocr.prepare(src, cands_path)
        self.assertEqual(n, 1)
        cands = json.loads(cands_path.read_text(encoding="utf-8"))
        # Refuse applying without reviewed fixed string
        with self.assertRaises(ValueError):
            fix_ocr.apply(src, cands, self.root / "bad.pdf")
        # Refuse overwriting source PDF
        cands[0]["fixed"] = "定理 1.2"
        with self.assertRaises(ValueError):
            fix_ocr.apply(src, cands, src)
        # Succeed on new copy
        out_pdf = self.root / "fixed.pdf"
        changed = fix_ocr.apply(src, cands, out_pdf)
        self.assertEqual(changed, 1)
        self.assertEqual(fix_ocr.verify(out_pdf, cands), [])

    def test_pdf_common_page_spec_and_native_dpi(self) -> None:
        self.assertEqual(common.parse_page_spec("1-3,5", 10, page_base=1), [0, 1, 2, 4])
        self.assertEqual(common.parse_page_spec("0-2,4", 10, page_base=0), [0, 1, 2, 4])
        with self.assertRaises(ValueError):
            common.parse_page_spec("11", 10, page_base=1)

    def test_pdfium_tagged_bdc_word_layer(self) -> None:
        src = self.root / "pdfium_scan.pdf"
        with pymupdf.open() as d:
            p = d.new_page(width=400, height=600)
            pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 400, 600))
            pix.clear_with(255)
            p.insert_image(p.rect, pixmap=pix)
            cid = p.get_contents()[0]
            raw = d.xref_stream(cid)
            d.update_stream(cid, b"/Part <</MCID 0 >>BDC\r\n" + raw + b"\r\nEMC\r\n")
            d.save(src)
        dump = self.root / "bdc_words.txt"
        dump.write_text("#dpi=72;scale=1;lang=zh-Hans-CN\n##### page_001.png size=400x600\n50\t40\t80\t14\t代数\n", encoding="utf-8")
        out = self.root / "bdc_out.pdf"
        word_layer.rebuild(src, dump, out, font="auto", spaces=True)
        with pymupdf.open(out) as d:
            self.assertIn("代数", d[0].get_text())

    def test_giant_canvas_landing_audit_and_dpi_cap(self) -> None:
        src = self.root / "giant.pdf"
        doc = pymupdf.open()
        pg = doc.new_page(width=2480, height=3508)
        pg.insert_text((200, 860), "1.2 Random Variables", fontsize=45)
        doc.set_toc([[1, "1.2 Random Variables", 1, 790.0]])
        doc.save(src)
        doc.close()
        with pymupdf.open(src) as d:
            self.assertLessEqual(common.native_scan_dpi(d[0]), 90)
            rows = landing_audit.raw_dests(d)
            txt = landing_audit.landing_text(d[0], rows[0]["landing"])
            self.assertIn("1.2 Random Variables", txt)
            st, _ = landing_audit.judge("1.2 Random Variables", txt)
            self.assertEqual(st, "MATCH")

    def test_corrupt_cmap_and_repeating_watermark_classification(self) -> None:
        wm_pdf = self.root / "wm.pdf"
        with pymupdf.open() as d:
            pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 400, 600))
            pix.clear_with(255)
            for _ in range(6):
                pg = d.new_page(width=400, height=600)
                pg.insert_image(pg.rect, pixmap=pix)
                pg.insert_text((20, 580), "Forum Watermark Banner https://example.invalid/ebook " * 2, fontsize=8)
            d.save(wm_pdf)
        with pymupdf.open(wm_pdf) as d:
            info = common.classify_pdf_layer(d)
            self.assertEqual(info["mode"], "pure-scan-watermarked")
            self.assertTrue(info["repeating_watermark"])

        # Corrupt CMap / custom-encoded TeX text
        mojibake = "14Ù b\x17u\x08–wÍ5u\x08 e¡§·‚ò©þŠ®•†™•ü«œ¹•Äþãn«b\x17\x1bwÍ5u\x08 " * 10
        self.assertTrue(common.is_corrupt_text_layer([mojibake]))
        self.assertFalse(common.is_corrupt_text_layer(["Let X be a smooth projective variety over k. " * 10]))

    def test_bm_quality_pdg_cn_leader_ocr_garble_and_bullet_dot_numkey(self) -> None:
        self.assertTrue(common.is_junk_page_label("000012.pdg"))
        self.assertTrue(common.is_junk_page_label("cov001.pdg"))
        # Chinese OCR dot-leader '一 + page'
        self.assertTrue(bm_quality.title_dirt("2.1 集合的类 ， 一 39")[0])
        self.assertTrue(bm_quality.title_dirt("4 Lebesgue 积分一 110")[0])
        # Cross-script & digit-in-word OCR garble, while preserving valid math symbols
        self.assertTrue(bm_quality.title_dirt("§2.3 c0h0m010")[2])
        self.assertTrue(bm_quality.title_dirt("§2.4 Cohom010U of A 伍仳 and Projecåve Schemes")[2])
        self.assertTrue(bm_quality.title_dirt("§2.2 Spectral Sequencæ")[2])
        self.assertFalse(bm_quality.title_dirt("2.1 Spaces L1, H2, C0 and SL2 on E3")[2])
        # Bullet-dot OCR section separator in landing_audit
        self.assertEqual(landing_audit.numkey("1 ∙ 4 Coherent Sheaves"), (1, 4))
        self.assertEqual(landing_audit.numkey("2\xa0∙\xa06 Local Freeness"), (2, 6))

    def test_xref_en_words_cropbox_ocr_recovery_and_external_guard(self) -> None:
        src = self.root / "ag_crop.pdf"
        with pymupdf.open() as d:
            for _ in range(5):
                pg = d.new_page(width=595, height=842)
                pg.set_cropbox(pymupdf.Rect(25.5, 5.7, 569.7, 827.8))
            d.save(src)

        words = self.root / "words.txt"
        words.write_text(
            "#dpi=72;scale=1;lang=en-US\n"
            "##### page_0001.png size=544x822\n"
            "100\t40\t110\t12\tProposition\n"
            "100\t114\t145\t12\tI.I.I.\n"
            "100\t150\t175\t12\tLet\n"
            "200\t40\t110\t12\tProposition\n"
            "200\t114\t155\t12\t103.23.\n"
            "200\t160\t185\t12\tFor\n"
            "300\t40\t155\t12\tTheorelL2.5.10\n"
            "300\t160\t220\t12\t(Connectedness).\n"
            "400\t40\t100\t12\tCorollary\n"
            "400\t104\t142\t12\t2.7.19.\n"
            "400\t146\t182\t12\t2.5.10\n"
            "400\t186\t220\t12\tholds.\n"
            "##### page_0002.png size=544x822\n"
            "120\t40\t55\t12\tBy\n"
            "120\t60\t130\t12\tPropositions\n"
            "120\t134\t162\t12\t1.1.1\n"
            "120\t166\t186\t12\tand\n"
            "120\t190\t224\t12\t1.3.23,\n"
            "120\t228\t255\t12\tsee\n"
            "120\t259\t295\t12\t2.7.19.\n"
            "180\t40\t75\t12\tUsing\n"
            "180\t80\t185\t12\t[Atiyah-Macdonald]\n"
            "180\t190\t240\t12\tTheorem\n"
            "180\t245\t285\t12\t2.5.10,\n"
            "180\t290\t320\t12\talso\n"
            "180\t324\t360\t12\t1.1.1\n"
            "180\t364\t378\t12\tin\n"
            "180\t382\t480\t12\t[Atiyah-Macdonald].\n",
            encoding="utf-8",
        )
        secs = self.root / "sections.json"
        secs.write_text(json.dumps({
            "1.1": [1, 80.0],
            "1.3": [1, 180.0],
            "2.5": [1, 280.0],
            "2.7": [1, 380.0],
        }), encoding="utf-8")
        bib = self.root / "bib.json"
        bib.write_text(json.dumps({"Atiyah-Macdonald": [5, 160.0]}), encoding="utf-8")

        idx, plan, skipped = xref_en_words.scan_book(
            src, words, (1, 4),
            sections_path=secs, bib_path=bib,
            shared_numbering=True, bare_refs=True,
        )
        found_nums = {r["num"] for r in idx["results"]}
        self.assertEqual(found_nums, {"1.1.1", "1.3.23", "2.5.10", "2.7.19"})
        # Page 1: bare 2.5.10 inside Corollary 2.7.19 line -> 1 link
        # Page 2: Propositions 1.1.1 + grouped 1.3.23 + bare 2.7.19 + 2x [Atiyah-Macdonald] -> 5 links
        # External-book refs ([Atiyah-Macdonald] Theorem 2.5.10 and 1.1.1 in [Atiyah-Macdonald]) MUST NOT be linked!
        p2_links = [l for l in plan["links"] if l["page"] == 2]
        self.assertEqual(len(p2_links), 5)
        self.assertEqual([l["kind"] for l in p2_links].count("Bibliography"), 2)

        plan_path = self.root / "plan.json"
        plan_path.write_text(json.dumps(plan), encoding="utf-8")
        out_pdf = self.root / "ag_linked.pdf"
        res = xref_en_words.build_pdf(src, plan_path, out_pdf, link_border="red", apply=True)
        self.assertEqual(res["written"], len(plan["links"]))
        self.assertLess(res["max_y_err_pt"], 0.05)

    def test_toc_links_winocr_words_and_wide_tile(self) -> None:
        src = self.root / "scan_toc.pdf"
        with pymupdf.open() as d:
            for _ in range(3):
                d.new_page(width=595, height=842)
            d.save(src)
        words = self.root / "toc_words.txt"
        words.write_text(
            "#dpi=72;scale=1;lang=en-US\n"
            "##### page_0001.png size=595x842\n"
            "100\t240\t320\t16\tContents\n"
            "200\t80\t100\t12\t1.1\n"
            "200\t106\t210\t12\tPresheaves\n"
            "200\t490\t510\t12\t1\n"
            "220\t80\t100\t12\t1.2\n"
            "220\t106\t190\t12\tSchemes\n"
            "220\t490\t510\t12\t19\n",
            encoding="utf-8",
        )
        items = self.root / "items.json"
        items.write_text(json.dumps([
            {"level": 1, "title": "Contents", "page": 1, "y": 90.0},
            {"level": 1, "title": "1.1 Presheaves", "page": 2, "y": 120.0},
            {"level": 1, "title": "1.2 Schemes", "page": 3, "y": 160.0},
        ]), encoding="utf-8")
        plan_path = self.root / "toc_plan.json"
        plan = toc_links.match_toc_lines(src, "1", items, plan_path, words_path=words)
        # Contents self-page entry must be skipped; only 1.1 and 1.2 matched
        self.assertEqual(plan["matched"], 2)
        out_pdf = self.root / "scan_toc_out.pdf"
        res = toc_links.apply_toc_links(src, plan_path, out_pdf, link_border="red")
        self.assertEqual(res["boxes_written"], 2)
        # Wide-page tile rendering must succeed without clipping/error
        with pymupdf.open(out_pdf) as d:
            recs = list(link_review.records(d))
            tile_path = self.root / "tile.png"
            link_review.tile(d, recs[0], tile_path)
            self.assertTrue(tile_path.exists())

    def test_ocr_router_selection_rules_and_fallback(self) -> None:
        both = {"winocr": True, "rapidocr": True}
        # Chinese xref & char boxes -> rapidocr
        d1 = ocr_router.select_ocr_engine(task="xref", lang="zh", available=both)
        self.assertEqual(d1["engine"], "rapidocr")
        self.assertFalse(d1["fallback_used"])
        # Dot-leader TOC -> rapidocr
        d2 = ocr_router.select_ocr_engine(task="toc", lang="en", has_dot_leaders=True, available=both)
        self.assertEqual(d2["engine"], "rapidocr")
        # English full-book xref -> winocr
        d3 = ocr_router.select_ocr_engine(task="xref", lang="en", page_count=250, available=both)
        self.assertEqual(d3["engine"], "winocr")
        # Small bookmark triage -> winocr
        d4 = ocr_router.select_ocr_engine(task="bookmark", lang="zh", page_count=12, available=both)
        self.assertEqual(d4["engine"], "winocr")
        # Automatic fallback when preferred engine is missing
        d5 = ocr_router.select_ocr_engine(task="xref", lang="zh", available={"winocr": True, "rapidocr": False})
        self.assertEqual(d5["engine"], "winocr")
        self.assertTrue(d5["fallback_used"])
        # Explicit unavailable override fails fast
        with self.assertRaises(RuntimeError):
            ocr_router.select_ocr_engine(task="xref", lang="en", prefer="rapidocr", available={"winocr": True, "rapidocr": False})


if __name__ == "__main__":
    unittest.main()
