# 原页取证与最终 PDF 复核

## 缺项、疑似误植与最终验收

- 核对卷首、空白页和缺项时，先确认所用 PDF 的版次和物理页，整页看完候选页及相邻页，再记录结论。分别记印刷页和 PDF 物理页。OCR、目录和旧台账用于定位。Yosida 第六版序就在扫描物理第 10 页下半部，紧接第五版序。
- 遇到微小上标、撇号和括号，先保留整页图，再从原 PDF 高分辨率渲染局部。并排记录原印、现稿、拟订正文和依据。只有原印与现稿不同才按转录差异处理。原印确有数学错误时，写清推导和编辑决定。Yosida §I.13 的例子中，令 j 为作用在 ψ 上的多指标，则对 ψ(x/ε) 求导带来 ε 的 −|j| 次幂。原印的导数上标不一致，订正时保留原印证据。
- 重编后从实际交付 PDF 重新定位改动段落。对照整页或局部图检查公式、条件和断行，并记录最终 PDF 的哈希。构建报告用于检查其覆盖的结构和排版指标。公式含义和原书忠实度由对读与推导判定。

## 取证命令

工具为 latex-book-retypeset 的 scripts/render_page_evidence.py。需要 Python 3.11+ 和 PyMuPDF（python -m pip install pymupdf）。--page 是从 1 开始的 PDF 物理页，可重复。--out 指定一个新目录。--box 按当前显示方向从左上量取，格式为归一化的 x0,y0,x1,y1。示例：

    python scripts/render_page_evidence.py scan.pdf --page 10 --page 11 --out evidence/front
    python scripts/render_page_evidence.py scan.pdf --page 81 --dpi 600 --box 0.32,0.63,0.68,0.73 --out evidence/formula
    python scripts/render_page_evidence.py main.pdf --page 72 --out evidence/final

每次输出 PNG 和 manifest.json，其中记录 PDF 路径、SHA-256、物理页序号、PDF 页标签、渲染参数及图片哈希。印刷页以页面实际所印页码为准，另记入台账。扫描底图模糊时，提高 DPI 只放大现有信息，无法补回原始细节。
