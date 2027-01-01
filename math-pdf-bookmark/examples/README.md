# 案例模板与历史单书脚本 (`examples/`)

本目录保存早期单书实战沉淀下来的专用脚本与经验笔记，供对照版式或改写新书专用流程时参考；**请勿直接当通用 CLI 对其他书运行**。

| 文件 | 适用场景 / 原书案例 |
|---|---|
| `xref_rudin.py` | 英文扫描书交叉引用专用脚本（Rudin《Functional Analysis》433 页扫描版，0-based 缓存） |
| `cn_build.py`, `cn_verify.py` | 中文教材书签构建与抽检案例模板 |
| `dirtytext_build.py` | 劣质 OCR 文字层中文扫描书书签模板 |
| `pureimage_build.py` | 纯图扫描书基于 OCR 行摘要的书签构建模板 |
| `routeP_cn_lihong.py`, `routeP_schiff.py` | Route P 中文/英文单书案例模板 |
| `scan_build.py`, `scan_toc_data.py`, `scan_verify.py` | 早期纯图扫描目录重建模板 |
| `verify_r.py` | 早期回归核验脚本模板 |
| `ode-lessons.md`, `pde-lessons.md` | ODE / PDE 教材实战踩坑笔记 |

通用新任务请优先使用 `scripts/`（`bm_locate.py`、`bookmark_candidate.py`、`toc_links.py`、`word_layer.py`、`link_review.py`、`xref_links.py`、`xref_ocr.py`、`selection_probe.py`、`fix_ocr.py`）与 `references/` 核心审计工具（`bm_quality.py`、`landing_audit.py`、`pdf_integrity.py`、`verify_writeback.py`、`page_labels_candidate.py`）。
