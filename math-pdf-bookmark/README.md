# math-pdf-bookmark · 数学书 PDF 导航与扫描文字修复

让书签跳到标题，让阅读器里输入的页码对应书上印的数字。对扫描书，还可以修复选区漂移，把正文里的定理、习题和文献引用做成可点击的链接。

**默认保留原件，交付新副本。** 只要求书签时，会顺带检查阅读器页码。写入 OCR 文字层和添加正文链接需要单独提出。纯扫描件也能只加链接。

## 怎样使用

将本目录完整复制到代理的技能目录，例如 Codex 的 `~/.agents/skills/math-pdf-bookmark/`，保留 scripts、references 和 tests。交给代理可读取的 PDF 路径，按需选用下面的说法。

| 你想解决的问题 | 可以直接这样说 |
|---|---|
| 书签只跳到页首 | 用 $math-pdf-bookmark 按印刷目录修复 book.pdf 的书签，定位到标题，并校准页码。 |
| 搜得到单词，选中的却是旁边一段 | 用 $math-pdf-bookmark 修复 book.pdf 的 OCR 选区。先做几页，给我看选区对照和整段复制效果。 |
| 已经有链接，但偶尔跳错 | 用 $math-pdf-bookmark 检查 book.pdf 的旧链接，核对引用和目标，修正错链，保留其他注释。 |
| 整本都是扫描图 | 用 $math-pdf-bookmark 为 book.pdf 加书签、阅读器页码、可搜索文字层、可点击目录和正文交叉引用，输出副本及核验摘要。 |

阅读器页码只改变导航标签。目录里的一个条目可能跨两行，因而对应两个点击框。默认链接边框隐藏，可指定细红框方便校对。

## 怎样检查成品

1. **翻页**。输入正文第一页、中间一页和末页的印刷数字，再检查前言、目录与附录。遇到漏扫、重扫或编号重启，应分段校准。
2. **选字**。在同一行首、中、尾各拖选一个词，试选半个词、短编号和连续两行。粘贴到纯文本编辑器，检查空格、断词和顺序。公式、花体字、上下标仍可能识别错误。
3. **点链接**。试点目录、同页定理、跨章引用和编号相同的习题。检查数字前后的字有没有残留错链。遇到不能确定的目标，应在核验摘要中列明。
4. **看验证范围**。区分程序回读、原图目视核对、阅读器实测。用生成文字层时的 OCR 词框回读，只能测定位和提取一致性，不能当成识别准确率。

## 三本书暴露了什么

| 实测图书 | 发现与处理 |
|---|---|
| GTM 15 | 第 31 个 PDF 页的 neighborhoods 选到了前面的 groups。按扫描图逐词定位，避免替代字体造成行尾漂移。 |
| Rudin《Functional Analysis》 | 第 300 个 PDF 页的 11.18 已能正确跳转，但旁边的 of 仍跳到 11.1。复查旧链接时要覆盖相邻且不重叠的框。 |
| Grothendieck《Topological Vector Spaces》 | 第 4 章目录列 137，正文从 136 开始。255 页中保留了一张空白页，94 条书签与 108 个目录点击框分别计数。 |

见[扫描书实测与操作步骤](references/selection-and-link-review.md)。上述页码只适用于当时核过的扫描版。仓库只含工具、说明和合成测试，不分发书籍或 OCR 全文。

## 本地工具

在本目录下运行。基础环境为 Python 3.11+、PyMuPDF 和 Pillow。Windows OCR 路线还需要 Windows PowerShell 5.1 和对应语言的 OCR 包。其他系统可用外部 OCR 数据，RapidOCR 路线另需其运行环境。

~~~powershell
python -m pip install pymupdf pillow
python scripts/_pdf_common.py book.pdf
python scripts/ocr_router.py recommend --task xref --lang zh
python scripts/bm_locate.py diagnose --help
python scripts/link_review.py book.pdf review
python scripts/toc_links.py --help
python scripts/xref_en_words.py --help
python scripts/xref_link_border.py --pdf book.pdf --out red.pdf --link-border red
~~~

第二行快速判定文字层类型与扫描原生 DPI，第三行按语言与任务自动在 Windows OCR 与 RapidOCR（可选 `pip install rapidocr onnxruntime`）间路由并可产出统一词框 TSV，第五行在新目录生成内部跳转及 `non_goto` 动作清单，第六、七行分别生成可点击印刷目录（支持 `--words` 扫描目录）与英文扫描本正文交叉引用，第八行单独创建红框副本。需要重建扫描文字层时，先按[词框小样流程](references/selection-and-link-review.md)检查版面。`scripts/word_layer.py` 现已支持西文（`helv`）与中文/希腊文/Unicode（`--font auto` / `china-s` 或自定义 `--fontfile`）单图扫描页。中文扫描引用见[中文补链说明](references/xref-zh-rescan.md)，历史单书案例模板归档在 [examples/README.md](examples/README.md)。

代理执行入口见 [SKILL.md](SKILL.md)。维护者可在 UTF-8 环境运行 `python -W error -m unittest discover -s tests -v`。
