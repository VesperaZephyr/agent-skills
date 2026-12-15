# LaTeX 数学书重排工程 / latex-book-retypeset

为**高保真重排（re-typeset，非翻译）**沉淀的工程方法论、坑位库与终检脚本集。它不绑定具体书目，按原书版式给出可复用的架构路线：① Springer GTM 类西文书（共享 `gtmitem` 计数器、原生 TikZ、xelatex 构建）；② 中文数学书（`xeCJK` + Fandol + 自建 `cls`）；③ 分章页码专著（`\chapcode` 版式，如 Serre《Abelian l-Adic Representations》）；④ 单卷连续页码、按节裸编号专著（Samuel 类）；并覆盖 OCR 数学字体恢复、手写笔记、窄栏 AMS 与回忆版试卷等专项。

> 平台无关 Agent Skill：以英文主文件 [SKILL.md](SKILL.md) 为准，`README.md` 供人快速查阅。

## 能力总览

| 能力 | 说明 | 入口 |
|---|---|---|
| 西文书（GTM 类） | OCR 双层文本乱码、编号公式共享计数器、Claim 按章编号、overfull 修复 | `references/discipline.md`、`references/pitfalls.md` |
| 中文书（`xeCJK`） | TikZ `plot[domain]` 转 `plot[smooth] coordinates`、Fandol 缺字回退、`CJKglue` 松排、biber 中文书目 | `references/cjk-retypeset.md` |
| 分章页码专著 | `\chapcode` 页码机制、`\pagestyle{empty}` 泄漏、`biblatex` sortkey、目录页码超链接 | `references/chapcode-retypeset.md` |
| 裸编号专著 | 按关键词/按节重启、`\folio` 只锁分部起点、`bib:n`/`exer:` 锚点、`.aux` 配平解析 | `references/samuel-style-retypeset.md` |
| OCR 数学字体 | 行内/行间统一恢复数学斜体、语义正体保护、允许清单、成品字形证据 | `references/math-font-retypeset.md`、`scripts/audit_math_fonts.py`、`scripts/sample_math_glyphs.py` |
| 手写笔记 / 回忆版试卷 / 窄栏 AMS | 条带细读与双向校勘、OCR 与原题错误分离、窄版心左置编号 | `references/handwritten-notes-retypeset.md`、`references/recalled-exams.md`、`references/narrow-ams-retypeset.md` |
| 交叉引用补全 | 七轮递进策略 + 习题 label 安全重建 + 裸编号书链接化 + 编号一致性审计 | `references/crossref.md`、`scripts/audit_label_numbers.py`、`scripts/audit_internal_links.py` |
| 现稿逐句审阅与原页取证 | 印次核验、正反对读、缺页/微小字形高清取证、无文字层扫描件对照图 | `references/content-audit.md`、`references/page-evidence-review.md`、`references/evidence-comparison.md` |
| 有界并行与索引专项 | 文件所有权、来源映射台账、原书索引与成品双向对账 | `references/parallel-retypeset.md`、`scripts/compare_index_ledgers.py` |
| 普通数学插图（矢量 PDF 优先） | 矢量 PDF 裁切复用、原生 TikZ/PGFPlots 重绘、绕排回归与整页对账 | `../mathtranslation/references/illustrations.md`、`scripts/figure_page_pair_review.py`、`scripts/figure_size_review.py` |
| 验收与终检 | 多遍构建日志审计、正文三项终检（引用/标点/多行公式）、全书终检器 | `references/verification.md`、`scripts/audit_log_4pass.py`、`scripts/verify_cjk_book.py` |

## 核心纪律（红线）

- **0 LaTeX 错误 / 0 缺字符（`Missing character`）/ 0 未定义引用 / 0 重复标签 / 0 死链 / 无新增 overfull**。
- **出版原书 PDF 图像是内容唯一权威**，OCR 仅作检索定位；不得静默「修正」疑似原书错误。
- **矢量 PDF 优先**：可靠原书矢量图直接裁切矢量 PDF 复用（`\includegraphics` 显式加 `clip`），重绘与中文化标签用原生 TikZ/PGFPlots；**400-DPI PNG 是位图，不是无损矢量复用**。
- 生成器工程只改生成器源头并重新生成；直接维护 TeX 的工程改真实源文件。严禁删正文、公式或引用以绕过编译报错。
- 编号与链接正确性必须从**最终渲染 PDF 实抽与目标核验**，不能只看编译退出码。

## 目录结构

```text
latex-book-retypeset/
├── SKILL.md                           英文技能主文件（含快速路由表与全套红线）
├── README.md                          中文说明
├── references/
│   ├── discipline.md                  文档类/计数器速查、页码映射、文献区参数
│   ├── pitfalls.md                    西文书坑位总表
│   ├── cjk-retypeset.md               中文书（xeCJK）专项
│   ├── chapcode-retypeset.md          分章页码专著专项（Serre 类）
│   ├── samuel-style-retypeset.md      单卷裸编号专著专项（Samuel 类）
│   ├── math-font-retypeset.md         OCR 数学字体与行内/行间字形专项
│   ├── handwritten-notes-retypeset.md 手写扫描稿细读与双向校勘
│   ├── narrow-ams-retypeset.md        窄版心与左置编号 AMS 排版案例
│   ├── recalled-exams.md              中文回忆版试卷合集专项
│   ├── crossref.md                    交叉引用七轮 + 习题重建 + 裸编号书链接化
│   ├── content-audit.md               逐句审阅流程与 Conway 两册复盘
│   ├── page-evidence-review.md        原页高清取证与最终 PDF 修订复核
│   ├── evidence-comparison.md         原书—重排对照材料（无文字层配对与裁切）
│   ├── parallel-retypeset.md          有界并行、来源映射台账与页级 OCR 底稿
│   └── verification.md                构建命令、正文三项终检与验收清单
├── scripts/
│   ├── audit_log_4pass.py             多遍 XeLaTeX（按需 Biber/索引）与全面日志审计
│   ├── audit_label_numbers.py         label 编号尾段 ↔ aux 渲染号一致性核对（支持 --roman-as-is）
│   ├── audit_internal_links.py        \ref/\eqref/\pageref/\autoref/\cref/\hyperref 全量核验
│   ├── audit_bare_xrefs.py            屏蔽已链接文本后的裸引用枚举
│   ├── audit_text_refs.py             硬编码关键词引用扫描（只读清单）
│   ├── audit_display_paragraphs.py    行间公式前后空行与 \item 衔接候选扫描
│   ├── audit_math_fonts.py            单字母正体包装扫描 + 允许清单 + --strict 回归
│   ├── unify_punct_halfwidth.py       全角→半角标点与 TeX 引号统一（保护注释/verbatim/单 BOM）
│   ├── rebuild_exercise_labels.py     习题 label 安全重建（默认 dry-run）
│   ├── verify_cjk_book.py             中文书全书终检（?? / 书签 / 回填落点 / 文献 / 缺字）
│   ├── dump_page_heads.py             分章页码书页眉/页码 + 目录 page.* 超链接终检
│   ├── check_link_color.py            PDF Link 矩形像素采样，断言链接颜色
│   ├── gen_tikz_curve.py              参数/笛卡尔/极坐标曲线 → plot[smooth] coordinates
│   ├── render_page_evidence.py        物理页整页图、高清局部图与 SHA-256 取证清单导出
│   ├── pair_page_by_text.py           扫描件无文字层单调 OCR 文本对页配对
│   ├── make_compare_crops.py          原书—重排归一化对照裁切与墨迹行带坐标
│   ├── figure_page_pair_review.py     按图号生成原书/重排稿整页配对表（与 mathtranslation 同步）
│   ├── figure_size_review.py          测量最终 PDF 插图尺寸并生成可读性复核候选（与 mathtranslation 同步）
│   ├── sample_math_glyphs.py          成品 PDF 行内/行间字形裁样与拼图台账
│   └── compare_index_ledgers.py       原书 vs 成品三列 TSV 索引台账对账
└── tests/
    └── test_scripts.py                核心审计与规范化脚本单元测试套件
```

## 脚本参考

| 脚本 | 用途 | 写盘 |
|---|---|---|
| `audit_log_4pass.py` | 多遍 XeLaTeX（有 `.bcf` 才跑 `biber`，可选 `--index`/`--audit-only`）并查全部日志红线 | 编译产物 / 只读 |
| `audit_label_numbers.py` | 剥离 `kind:` 前缀后比对 label 尾号与 aux 渲染号（支持 `--roman-as-is`），错位即 exit 1 | 只读 |
| `audit_internal_links.py` | 跳过注释与宏参数 `#1`，校验 `\ref/\eqref/\pageref/\autoref/\cref/\Cref/\hyperref` 对 aux 解析 | 只读 |
| `audit_bare_xrefs.py` | 屏蔽已链接文本与数学后枚举 STMT/PAREN/FORM/BIB/EXERC 裸引用 | 只读 |
| `audit_text_refs.py` | 扫描 `.tex` 中尚未 `\ref` 化的关键词引用 | 只读 |
| `audit_display_paragraphs.py` | 扫描行间公式前后及 `\item` 后空行候选 | 只读 |
| `audit_math_fonts.py` | 扫描单字母正体/文字盒包装，支持允许清单和 `--strict`；语义字母表列为 PROTECTED | 只读 |
| `unify_punct_halfwidth.py` | 全角→半角标点及中文弯引号→TeX `` ``...'' ``（保护注释含 `\\%`、verbatim 与单 BOM） | 默认 dry-run，`--apply` 写盘 |
| `rebuild_exercise_labels.py` | 安全重建 `exercise:c.s.i` | 默认 dry-run |
| `verify_cjk_book.py` | 中文书全书硬门槛终检（`??` / 书签 / 回填引用 / 文献 / 缺字） | 只读 |
| `dump_page_heads.py` | 逐页导出顶/底文本带并可选 `--check-toc-links` 校验目录锚点 | 只读 |
| `check_link_color.py` | 渲染 PDF 后对 Link 矩形采样 RGB，防 `\hypersetup` 后写覆盖 | 只读 |
| `gen_tikz_curve.py` | 生成 `plot[smooth] coordinates` 曲线片段 | 输出片段 |
| `render_page_evidence.py` | 按指定物理页导出整页图、高清局部图及 SHA-256 清单 | 写证据目录 |
| `pair_page_by_text.py` | 无文字层扫描件单调 OCR 文本对页配对 | 写 `pairs.json` |
| `make_compare_crops.py` | 归一化对照裁切与墨迹行带坐标输出 | 写裁切图 |
| `figure_page_pair_review.py` | 按图号生成原书/重排稿整页配对表（支持实际放置页清单） | 写审阅报告 |
| `figure_size_review.py` | 测量最终 PDF 插图尺寸并生成人工复核候选 | 写审阅报告 |
| `sample_math_glyphs.py` | 按 TSV 裁取行内/行间字形样本，生成拼图与绑定成品哈希的台账 | 写证据目录 |
| `compare_index_ledgers.py` | 比对原书与成品 `(index, path, locator)` TSV 索引台账 | 输出 TSV |

## 运行单元测试

```bash
python -m unittest discover -s latex-book-retypeset/tests -v
```

## 边界

纯翻译使用 mathtranslation。翻译兼重排时，可按原书设计样式并结合两套技能验收。重排要求「忠于原书、不改内容」；任何疑似原书错误的修正都必须单独记录并经确认。
