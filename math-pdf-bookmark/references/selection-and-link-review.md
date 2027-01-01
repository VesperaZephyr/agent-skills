# 扫描书的文字选区和交叉引用

适用于英文及中文扫描书。依赖 Python 3.11+、PyMuPDF、Pillow 和 Windows OCR（或外部 JSON 词框数据）。下文页码从 1 开始，单位为从左上角起算的 PDF 点。`examples/xref_rudin.py` 自己的缓存从 0 开始，禁止混用。工具仅写新文件。

## 先做小样

在开头、中间、末尾、公式密集页和已知错例上试验。用未画标注的扫描图，在行首、中、尾手工圈定单词、短编号、标点和公式，记录期望文字。先查原件，再用相同矩形查成品。检查拖选半个单词、连续几行、复制顺序和换行。能搜到同一串、字框有墨迹、目标页号相同都不足以验收。若水平误差随行内位置增大，禁止用统一偏移或沿用旧 rawdict。只做链接时保留旧文字层。

~~~powershell
python scripts/selection_probe.py book.pdf batch --dpi auto --render 31 51 100 180 250 310 340
# 从 batch/meta.json 读取实际渲染 DPI，再传给 winocr.ps1（支持 -Resume 续跑）
powershell.exe -NoProfile -File references/winocr.ps1 -PngDir batch -OutFile words.txt -Words -LangCode en-US -Dpi 288 -Resume
python scripts/selection_probe.py book.pdf before.jsonl --lang en --audit words.txt
python scripts/word_layer.py book.pdf words.txt candidate.pdf --font auto
python scripts/selection_probe.py candidate.pdf after.jsonl --lang en --audit words.txt
~~~

每批使用新目录。核对 `batch/meta.json` / `batch/source.sha256` 与输入、实际语言、全页尺寸、页序和文字文件来源。相同尺寸不保证同一页。仅在用户要求重做 OCR 时运行最后两步。`word_layer.py` 支持独立单图流、可选的已知 `3 Tr` 隐藏行流、缩放导出的 `scale!=1` 词表及 JSON 词框输入；`--font auto` 对纯西文默认用 Helvetica，遇到中文/希腊字母/Unicode 自动切换至内置 CID 字体 `china-s`（零额外字体依赖且体积极小），也可传 `--fontfile` 并自动子集化。整页替换所列页的旧层，逐词按字宽、升降部缩放，重开检查字符、起点、渲染、链接、目录及页标。遇混合可见文字（如出版社页脚水印）、未知流、旋转、缺字或裁条应停下分析。不可放宽流白名单直接删除内容。大文件先评估内存。

audit 在英文模式（`--lang en`）统计至少五个 ASCII 字母的纯英文词，中文模式（`--lang zh`）另统计至少两个汉字的词块，在词框外扩 0.2 点后提取文字并比较，逐页列出失败项。零样本记未验证。此项与写入共用 OCR 框，只测坐标回读，不能当识别率。另将最终 search_for 框画回扫描图，人工对照预留真值，核对短数字、数学符号、漏行、误拆词、词内字符和段落复制。词框只能约束两端，内部仍依赖字体比例。漏字、乱序、异常换行或邻行污染应保留候选，人工校订或重新分行。不可把未经复核的整批 OCR 当终稿。逐页比较原图及导航，保留未改页完整性报告。

## 旧链与新链

~~~powershell
python scripts/link_review.py book.pdf review
python scripts/link_review.py book.pdf tiles --tiles 17591 18487
python scripts/link_review.py book.pdf linked.pdf --apply reviewed.json
python scripts/link_review.py linked.pdf final
~~~

`review/inventory.json` 含原文件 SHA-256、`page_base: 1`、全部可解析的内部 GoTo，以及单独汇总的 `non_goto`（URI、命名动作、Launch 等，防止误删出版社 DOI 链接）。flags 标记同一行重叠或相距不足 50 点且目标页不同的邻居。并列引用也会触发。未标记旧链同样需要查验，尤其是没有匹配到 OCR 候选的孤立旧框。逐一核对编号全长、上下文、作用域、重复扫描和目标定义。禁止把 11.18 截成 11.1，把 L² 当成 1.2，或把 OCR 整词框分摊给多个编号。遇范围和粘连标点，在高分辨率原图上按实际字形细分。相同页不同纵坐标也可能错跳。

复制 inventory.json，保留 sha256，仅把已目视确认的修改放入 edits。删除时保留该条所有原字段并加 action=drop 和具体 reason。新增例子如下。修正位置或落点可先删除再新增，仅限普通无特殊样式的内部跳转。新增采用默认隐藏边框，特殊动作和样式另行保留。不要用旧文件的 xref 操作新文件。

~~~json
{"action":"add","page":31,"box":[97.7,128,117,138.5],"target":23,"to":[0,73],"reason":"扫描图确认例 (2.4) 引用及定义"}
~~~

最终副本重新取 inventory，按新 xref 用 --tiles 对照红框与绿线。裁图仅支持普通未旋转的直接 A/D XYZ，长页宽于 392 点、目标靠右或上下文不足时扩大取图。结合 pdf_integrity.py 检查仅预期差异。分别报告旧链总数、疑点、已审、修改、遗漏与未决。禁止依据计数宣称语义通过。

## 真实回归用例（仅适用于核对过的扫描版）

- GTM 15 共 358 页，源文件无链接。物理页 31 的 neighborhoods 从 x≈153 漂到前面的 groups，图上实际从 x≈232 开始。例 (2.4) 应跳到物理页 23，见上例。
- Rudin 共 433 页。物理页 31 的 origin 旧框覆盖 centered 的末尾。物理页 33 的 1.25 应到 30，旁边遗留 1.2 错链。物理页 300 的 11.18 应到 299，前面的 of 遗留 11.1 错链，两个框并不相交。物理页 36 至 39 重复印刷页 26、27。不得跨版本硬编码删除。

## 从单页试验扩展到整书

Grothendieck《Topological Vector Spaces》的 255 页扫描版提供了一个完整案例。以下数字用于复核同版结果，换书时重新识别边界。

### 先固定页序和阅读顺序

- 原扫描分辨率为 300 dpi。分批 OCR 时在文件名保留全书物理页号。合并前检查各批的语言、DPI 和 scale 一致，合并后查重复页及缺页。先把每页词框按基线分组，再按横坐标排序。双栏须先分栏，避免把相邻栏合成一行。
- 第 6 页目视为空白，保留该页。第 5 至 10 页使用 v 至 x，正文第 1 至 245 页对应物理第 11 至 255 页。第 4 章印刷目录列 137，正文标题位于 136，书签及目录链接统一指向物理页 146。
- 对已经按阅读顺序整理、包含第 6 页空记录的这份词表，可运行下列命令。仅在核对图像后列出空白页。没有空白页则省略 --blank。脚本拒绝未经确认的空结果，不能用该参数掩盖漏识别。

~~~powershell
python scripts/word_layer.py book.pdf words.txt candidate.pdf --spaces --blank 6
~~~

--spaces 只在同一行相邻词框间距较小且纵向充分相交时补入空格。它不会自动分栏、重新排序或校正拼写。试搜跨词短语，再复制有断词、斜体、上下标的段落。该书出现过 suffces、coeffcients 等连字漏识别。先核对印刷图，再在词表中按位置修改。不要全书替换数学字母 I、l、O 或花体符号。

### 引用目标要带上编号所在范围

1. 按实际标题坐标切分范围。第 4、5 章的 Part 可能从页面中段开始，不能给整页指定同一个 Part。记录 (物理页, 标题纵坐标)，再为每个引用找其上方最近的有效范围。
2. 如遇 Chapter 4, Part 2, Section 3, Theorem 2，跨行合并上下文后再解析。章、Part、节和定理分别定位，点击框仍使用各词原来的页和行。推论还要核对所属命题或定理。排除 Bourbaki 等其他书的章节。无法确认唯一目标时记录上下文。
3. 将目录续行绑定到前一条，逐行生成互不覆盖的点击区。实测 94 条书签、108 个目录框、528 个正文章节框、651 个数学条目引用和 2 个前言页码引用。总计 1,289 个链接。框数与书签数无需相等。
4. 逐页比较原始扫描图流和关闭注释后的渲染结果。对最终文件回读原始 /XYZ、来源框及目标页对象。上次成品的 1,015 个英文长词回读一致，另检查过 10 页选区图。这些数字不代表全书公式识别率，也不代表每条引用的数学含义都已复核。
