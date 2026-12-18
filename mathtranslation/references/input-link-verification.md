# 输入覆盖与链接复核

先运行 python scripts/book_project.py BOOK/main.tex，核对逐文件清单。有真实的最新完整编译记录时加 --fls BOOK/main.fls。静态推断不会执行 TeX 条件、布尔选项或宏展开，未识别的分支仍须人工核对。只读到入口、实体数异常或没有目标时不得签署通过。

支持 InputIfFileExists、定义体开头直接转交文件参数的简单包装器、AJbook 显式文件选项。复杂项目可在入口同目录提供 mathtranslation-audit.json，例如

    {"inputs":{"MyChapter":2},"links":{"MyLinkedText":2},"required":["front/preface.tex","chapters/ch01.tex"]}

inputs 指从 1 起算的文件名参数位置，links 指必选花括号参数总数，首参须为标签，其余为已链接文字。仅注册确实生成链接的命令。required 用于核实必读文件。sourceref 默认为两参。不要把包含未链接正文的命令整体屏蔽。审计采用 --entry 读取项目配置。没有 --entry 的单文件检查不推断项目配置。

用 audit_latex.py 检查定义、引用和裸号，用 audit_bare_references.py 做候选清单。简单定义中含有单个带字面前缀的 label 参数时可推断目标。复杂动态定义需对照 AUX。对 sourceref 的 stmt、eq、fig、tab 键检查明确的显示类型和编号。引理 A.4、A.2 中、后续子项均须人工判读。不要把索引或外书页引照搬为内部引用。可解析的目标仍可能是错链，源书疑误另立校记。原书页首与答案段须分开，保留原印页码，避免用译本页码代替。

双 OCR 入库时只对缺 blocks 的 MinerU 页检查原 PDF。文本、图像、路径、注解、不同裁框或 144 dpi 非白像素都会阻止自动补空。核验过的页号记入 manifest.json 的 verified_blank_pages，原始 JSON 不改。已存在的空数组不代表通过空白页核验。

    python scripts/check_pdf_link_snapshot.py BOOK.pdf --expect baseline.json --output fresh.json

基线由独立终审记录提供，须含 sha256、pdf_pages、named_pdf_annotations，可加 pdf_links、named_destinations。省略 --expect 只作盘点和目标解析检查。报告文件须为新路径。哈希不同的重封装 PDF 需独立核验。零命名链接会报错，只有直接跳页链接的 PDF 需另行核验。脚本不判断语义，也不能由注解总数推出源稿无漏链。索引须单独使用 audit_index_pdf_links.py 及本次 PDF 对应的账本。
