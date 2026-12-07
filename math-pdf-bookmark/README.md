# 数学 PDF 批量精确书签 / math-pdf-bookmark

给数学 PDF（单本或整个文件夹）添加、审计或修复**精确、可点击**的书签——跳转到标题的精确 `y` 坐标而非页顶，并同步校准阅读器页码标签使其等于原书印刷页码；在用户明确要求时，还支持为含文字层或纯扫描 PDF 添加正文交叉引用跳转，以及字符级修复劣质不可见 OCR 文字层。

> 平台无关 Agent Skill：以英文主文件 [SKILL.md](SKILL.md) 为准，`README.md` 供人快速查阅。

## 快速试用

将整个 `math-pdf-bookmark/` 目录放入 Agent 的技能目录，保持 `SKILL.md`、`scripts/`、`references/`、`tests/` 相对位置不变，使用时提供本地 PDF 路径并说明要处理书签、阅读器页码还是正文引用：

> 使用 `$math-pdf-bookmark`，给这本扫描版数学书的正文补上定理、节和公式跳转，保留现有书签。链接显示细红框，先输出一份 PDF 副本。

已有内部链接的 PDF 可直接切换边框样式（不重写正文图像与文字层）：

```powershell
python scripts/xref_link_border.py --pdf book.pdf --out book-red-links.pdf --link-border red
```

将 `red` 改为 `hidden` 可隐藏边框。通用补链工具 `xref_links.py build` 也提供 `--link-border`，默认无边框。

## 能力总览

| 能力 | 说明 |
|---|---|
| 分类诊断 | 先按文字层 / 扫描件 / 图像目录书分型，再选路线 |
| 书签生成与精确落点 | 从文字层 span 或印刷目录重建多层书签，两探针读原始 `/XYZ` 标定落到标题上沿 |
| 页码标签 | 常规核对阅读器页码，候选副本用 `page_labels_candidate.py` 写入经原书核对的分段方案 |
| 质量复审与无损验收 | `bm_quality.py` 筛查异常，`verify_writeback.py` 分自动层/人工层出四档结论（`PASS`/`AUTO-PASS`/`INCOMPLETE`/`FAIL`） |
| 可选：修 OCR 文字层 | 用户明确要求才做；字符级修正劣质扫描件的不可见文本层（`render_mode=3`），保护底图与链接 |
| 可选：正文交叉引用 | 用户明确要求才做；覆盖定理/节/公式与参考文献 `[12]`，支持英/中文扫描件及零文字层直接写 `/Link` |

## 核心纪律（不可让步）

- 书签必须落到**标题 `y` 坐标**；只跳页顶视为未完成。
- 印刷目录是**白名单**；页码须对照原书 folio 实测分段。
- 单本精修的 OCR dump 放在 PDF **外面**（ROUTE P-IMG），不污染原文件。
- 落点必须用 `landing_audit.py` 从原始 `/XYZ` 反算，绝不拿 `get_toc()` 回读值作独立证据；区分「写入=计划」与「计划压对标题」两问，纯扫描件不得报"自动验证通过"。
- `verify_writeback.py` 必须同时给 `--orig`、`--items` 与全量 `--manual-review` 才可判 `PASS`；`pdf_integrity.py` 遇 `UNVERIFIED`（exit 2）绝不视作相等。

## 目录结构

```text
math-pdf-bookmark/
├── SKILL.md                         英文技能主文件（含快速路由与完整资源索引）
├── README.md                        中文说明
├── scripts/
│   ├── bm_locate.py                 旧树分型 diagnose / 定位 locate / 拼版差分 chunks
│   ├── bookmark_candidate.py        候选书签生成（两探针读原始 /XYZ 标定）
│   ├── ocr_rows.py                  OCR 词级 dump 重组成行
│   ├── xref_links.py                正文交叉引用（有文字层，含 --lang zh）：scan / build / audit
│   ├── xref_bibliography.py         参考文献编号映射与引用匹配辅助
│   ├── xref_link_border.py          切换已有链接边框样式（red / hidden）
│   ├── xref_word_scan.py            词级交叉引用候选扫描
│   ├── xref_rudin.py                Rudin《Functional Analysis》2nd ed. (433p) 专用补链工具
│   ├── ocr_cache.py                 整书行级 OCR 缓存（RapidOCR，可续跑）
│   ├── char_ocr.py                  引用页字符级 bbox（链接框精确到字）
│   ├── xref_ocr.py                  零文字层扫描件直接写 /Link
│   ├── fix_ocr.py                   劣质不可见 OCR 文本层字符级修正：apply / verify
│   ├── render_links.py              链接源位置红框拼版图
│   └── render_targets.py            跳转目标红线拼版图
├── references/
│   ├── bm_quality.py                文件夹书签质量筛查（argparse CLI）
│   ├── landing_audit.py             原始 /XYZ 落点真值审计与拼版生成
│   ├── pdf_integrity.py             逐页多 facet 内容完整性比对
│   ├── verify_writeback.py          一键写回四档验收（自动层 + 人工层）
│   ├── heading_scan.py / ink_audit.py / reanchor.py / page_labels_candidate.py / label_folio_check.py / folio_runs.py / shift_probe.py / size_census.py / toc_zoom.py / render_range.py / scan_toc_data.py
│   ├── 路线模板与案例辅助脚本         cn_build / cn_verify / crop_reanchor / dirtytext_build / pureimage_build / scan_build / scan_verify / routeP_cn_lihong / routeP_schiff / inkband / missdiag / sheet / verify_r
│   ├── winocr.ps1                   Windows WinRT OCR 回退脚本
│   └── *.md 说明文档                bookmark-tools-guide / detailed-rules / detailed-pipeline / page-label-guide / scanned-bookmark-guide / scanned-ocr-pipeline / routes-chinese-and-scan / routes-english-and-fast / verification-and-cases / ode-lessons / pde-lessons / xref-scanned-supplement / xref-zh-rescan
└── tests/
    └── test_bookmark_tools.py       全脚本编译、--help、脱敏路径与核心功能回归测试
```

## 运行单元测试

```bash
python -W error -m unittest discover -s math-pdf-bookmark/tests -v
```

## 安装与调用

```text
使用 $math-pdf-bookmark 给 <books_dir>/analysis 这个文件夹的 PDF 加精确书签，
逐本跳到标题位置，并核对印刷页码。
```

## 边界

书签忠实提取原书**正式目录**；误抓正文/习题/公式视为失败。纯扫描件无目录页时按 ROUTE P-IMG 定点 OCR，不能凭空编号。
