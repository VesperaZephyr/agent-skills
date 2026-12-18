# 数学书工程、构建与续审

命令从工程根目录运行。把 MT 和 RT 分别替换为 mathtranslation 和 latex-book-retypeset 的 scripts 目录。两套技能各带相同的 book_project.py 和 book_build.py，更新时同步两份并比较字节。单独安装时将脚本目录整体保留。Python 3.10+，PDF 解析需要支持 resolve_names 的 PyMuPDF。

## 1. 建立工程范围

~~~text
python MT/book_project.py main.tex --fls main.fls --aux main.aux
python MT/audit_latex.py . --entry main.tex --fls main.fls --strict
python RT/audit_internal_links.py --root . --entry main.tex --aux main.aux --fls main.fls
python RT/audit_label_numbers.py main.aux
~~~

初次编译前省略 fls 和 aux。解析器按输入顺序处理常见的 input、include、subfile、局部文档类、宏包和书目，跟踪嵌套 AUX，忽略注释、常见逐字环境及历史审校目录。显式提供本次完整编译的 fls 时，按记录筛选本地实际输入，单列静态路径无法解释的输入。入口路径相对工程根，fls 和 aux 相对命令工作目录。不要使用部分编译的记录作整书结论。无 entry 的旧目录扫描仍可用于排查孤立稿件。

这是静态分析，不能执行条件、宏展开、动态文件名、复杂路径搜索或生成器。遇到循环、重复输入、缺文件、记录过期、范围外文件或额外输入，核对真实编译链及生成源，必要时手工补查。计数器由实际编译后的 AUX 决定。标签数字检查只覆盖可比较的标签，比较数为零时不得宣称已核过编号。外部跨书目标另查。

## 2. 同一套构建验收

~~~text
python MT/build_and_check.py . --entry main.tex --verify-pdf
python RT/audit_log_4pass.py main.tex --verify-pdf
~~~

按工程选一条。XeLaTeX 启用 recorder，首遍后按本轮 BCF 或主 AUX 的 `\bibdata` 自动选择 Biber 或 BibTeX，可用 `--bib auto|biber|bibtex|none` 指定，`--no-biber` 等同 `--bib none`，索引选择 --index makeindex 或 --index texindy。翻译默认 texindy，重排默认 none，发现 idx 而未选择后端时会报错。沿用项目自有构建系统时，用相应构建流程并独立核查产物。--audit-only 仅核日志，不覆盖构建报告。

检查子进程、末遍日志及 PDF 更新、正页数、文件头尾、日志错误、缺字、引用、重复目标、重跑警告和水平/垂直溢出。报告 _build_report.txt 记录 SHA-256。--verify-pdf 另查 PDF 可解析性、实际页数和可枚举内部链接的目标页范围。零链接、目标存在或页码一致均不能证明链接完整、语义正确或排版合格。对照链接原文、目标锚点及落点图像复核。

先冻结未改动日志，再用 --baseline-log before.log 比较。只抵扣文本完全相同的溢出日志行及对应次数，重复增加仍失败。行号变化会要求复核，同文同次数的异处问题可能无法区分。--allow-overfull 是整体豁免，仅用于排查。不可抵扣其他错误。

## 3. 引用清单和安全写回

~~~text
python MT/audit_bare_references.py --entry main.tex --fls main.fls --output inventory.json
python MT/convert_hardrefs.py --entry main.tex --fls main.fls --plan named.json
python MT/convert_hardrefs.py --entry main.tex --fls main.fls --apply-plan named.json
~~~

在第二、三条之间，逐条对照原书与上下文，只把确认无误的 approved 改为 true。其余字段不得修改。只替换原号码为 \ref，保留前缀、括号、空白、BOM 和换行。按输入位置跟踪章界和环境，读取 AUX 第一字段，支持多段号及字母附录前缀。裸号用 convert_bare_refs.py 另走一轮，先重新编译。裸号缺类型信息，必须核实对象类型。混合列表、外书文献、跨章、手编号、非标准公式、宏生成内容或多个匹配留给人工。清单不代替完整的裸引用清点。数学、已有链接、注释及逐字区域的保护是启发式的。

两步可同带 --config rules.json，例如 `{"environments":{"satz":"theorem"},"scopes":{"partA.tex":"supp","partB.tex":"supp"}}`。scopes 对整个文件生效，勿用于一文件跨多章。默认用章出现顺序，同节裸号冲突保留待查。必须先完整重编译。计划记录源码、配置、AUX 和所选 fls 哈希，过期或歧义拒绝写回。备份位于 .review/frozen/refs-*。单文件逐个替换，非跨文件事务，中断后对照备份。生成器项目只生成计划，在生成源落实修改。单片段历史入口 --apply 只适配无 main.tex 的单一 part*.tex 及旧引用宏。旧裸号 EXACT/HAND 配置只在 --legacy 中使用，勿直接套用旧工程配置。

## 4. 严格验收与交接

~~~text
python MT/review_ledger.py init --source original.pdf --translation frozen/T0.pdf --ledger-dir .review/book --entry main.tex --watch tools/generate.py
python MT/review_ledger.py report --ledger-dir .review/book --output HANDOFF.md
python MT/review_ledger.py snapshot --ledger-dir .review/book --name T1 --translation frozen/T1.pdf --entry main.tex
python MT/review_ledger.py report --ledger-dir .review/book --require-complete --output HANDOFF.md
~~~

按实际情况选用。--watch 可重复，显式补充生成器、外置宏、字体、插图等输入，无生成器可省。新快照继承之前的入口及监视列表，重传 watch 时提供完整列表。原有账本继续使用，不重新 init。首次严格验收前若缺输入绑定，完成构建后登记新快照。按原流程用 add-unit 或 import_review_units.py 建清单、mark-page 核对双向覆盖及质疑、mark-unit 登记审校和修复。每个单元保留稳定 ID、原书物理页、章节定位、TeX 文件、译本锚点。复验后使用 --pdf-status verified --output-physical-page 12 --evidence-path evidence/T1-u12.png 绑定具体证据。旧证据缺哈希时须重核，勿批量改状态。

交接文件列出版本、原书范围、未结单元、失效原因和待查页。普通报告用于进度。严格模式返回 0 表示已登记范围闭合，1 表示待处理，2 表示结构或命令错误。无内容页须写明原因。内容单元为空、未决缺陷、缺证据、失效版本、公共输入改变或物理页越界均阻止闭合。公共输入变化保守地要求重新构建、登记快照和复验 PDF。若宏改变数学语义，另重查受影响单元。账本不能证明未登记的内容已审过，也不能代替阅读证据。
