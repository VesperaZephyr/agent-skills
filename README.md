# agent-skills

一组面向**数学写作、数学文档处理**与**课程备考**的 Agent 技能。每个目录是一个独立技能，
以 `SKILL.md` 为入口，按需附带 `references/`、`scripts/` 和 `assets/`，不绑定任何特定的 Agent 运行时——WorkBuddy、Codex、
Claude Code 或任何支持该加载机制的 Agent 都能直接用。

这里汇集工作流程、审阅方法与配套工具。部分技能提供可执行脚本，另一些以方法说明为主；
实际目录、依赖与适用范围请查看各技能的 README 和 `SKILL.md`。

## 技能清单

### 一、数学书 LaTeX：重排 / 翻译 / 审计

对数学专著做高保真重排与中文翻译，并配套一组「对照原书逐页核对」的专项审计技能。两个主控
技能（重排、翻译）之下挂多个审计子技能，构成闭环。

| 技能 | 做什么 | 典型触发 |
|---|---|---|
| **[`latex-book-retypeset`](latex-book-retypeset/README.md)** | 数学书**重排**（re-typeset，不翻译）：GTM 类西文书、中文书、分章页码专著、单卷裸编号专著四类原书的工程方法与坑位库；含编译输入追踪、嵌套 AUX 解析、漏引排查及最终 PDF 落点验收 | 「重排这本书」「把 PDF 排成 LaTeX」「修 overfull」「补交叉引用」「编号对不上原书」 |
| **[`mathtranslation`](mathtranslation/README.md)** | 数学书 / 论文 / 讲义的中文 LaTeX **翻译与审校**：以原书 PDF 为内容权威，含批量审校台账、闭包横线核对、编译可视化验证与硬编码引用转链接；支持按原书设计中文模板，附 v3.3 工程、双语术语查询和可续审账本 | 「翻译这本书」「审校译稿」「修译稿的引用」 |
| **[`latex-eq-numbering-audit`](latex-eq-numbering-audit/README.md)** | 对照原书逐节核对**公式编号**并直接修复：标签与渲染号矛盾、编号公式被压成行内、罗马数字误成阿拉伯数字 | 「公式编号与原书不一致」 |
| **[`latex-display-layout-audit`](latex-display-layout-audit/README.md)** | 修正**行间公式的怪异版面**且不动任何编号：过拆、假对齐、嵌套显示环境、连续单行堆叠 | 「公式被拆得太碎」「对齐方式不对」 |
| **[`latex-footnote-fidelity-audit`](latex-footnote-fidelity-audit/README.md)** | 确保 OCR 记录的**每个脚注都落到 PDF 上**：怪异脚注记号、正文缺失、位置异常、连带丢失的索引条目 | 「脚注丢了」「脚注号不对」 |
| **[`latex-ocr-math-defect-audit`](latex-ocr-math-defect-audit/README.md)** | 修 OCR 在抵达 LaTeX **之前**就破坏的数学：积分被吞进指数、积分域下标丢失、集合括号错位、微分跑到数学环境外 | 「OCR 把公式弄错了」 |
| **[`latex-array-diagram-audit`](latex-array-diagram-audit/README.md)** | 绘制与审校交换图、态射图、正合列网格（`tikzcd`），检查矩阵维数与括号碰撞、辫图曲线和分图箭头，含藏在 `array`/`matrix` 里的图 | 「交换图不对」「画个交换图」 |
| **[`latex-bookmark-anchor-audit`](latex-bookmark-anchor-audit/README.md)** | 修 LaTeX 文档的**书签与目录超链点错位置**：星号标题无锚点、`\phantomsection` 顺序偏移、`.toc` 借用锚点 | 「书签跳错页」「目录点进去不对」 |
| **[`latex-translation-fidelity-audit`](latex-translation-fidelity-audit/README.md)** | 译稿**保真度三段审查**：结构性缺失 → 模式扫描（算子宏、哥特字母、残留英文）→ 原书 PDF ↔ OCR ↔ 译稿逐段比对 | 「检查译文有没有漏译」 |

### 二、高阶数学讲义与读书笔记

面向中文高阶数学内容的写作与重构，重点是讲清定义、证明和例题，并按项目工具链完成静态审计与构建验收。

| 技能 | 做什么 | 典型触发 |
|---|---|---|
| **[`math-lecture-notes`](math-lecture-notes/README.md)** | 编写或重写高阶中文数学讲义；完整陈述假设，展开可复算证明，整理反例、例题和交叉引用，并提供 LaTeX 静态审计与 XeLaTeX / Biber 验收脚本 | 「把这段证明改清楚」「重构这一章讲义」「检查数学笔记的证明与排版」 |

### 三、PDF 处理

| 技能 | 做什么 | 典型触发 |
|---|---|---|
| **[`pdf`](pdf/README.md)** | 通用 PDF 读写、渲染与验证，含可填表单（AcroForm）的字段提取与填写 | 「读这个 PDF」「生成一份 PDF」「填表单」 |
| **[`pdf-image-text-extractor`](pdf-image-text-extractor/README.md)** | 从图片或 PDF 提取文字：扫描页交视觉模型识别，表格用 PyMuPDF 提取；需要 API Key | 「提取这个 PDF 的文字」「识别这张图」 |
| **[`pdf-scanned-ocr-bookmark`](pdf-scanned-ocr-bookmark/README.md)** | 给纯扫描（无文字层）PDF 加**可搜索隐藏文本层**（离线 OCR），并据识别文本重建书签树 | 「扫描件不能搜索」「批量 OCR 加目录」 |
| **[`math-pdf-bookmark`](math-pdf-bookmark/README.md)** | 按标题定位数学书书签，校准阅读器页码。可按需修复扫描书选区、添加和复核正文交叉引用 | 「给这个文件夹的 PDF 加书签」 |

### 四、学业与备考

| 技能 | 做什么 | 典型触发 |
|---|---|---|
| **[`exam-passing`](exam-passing/README.md)** | 通用理工科期末考试助教：课件解析 → 平时作业规范作答 → 期末复习讲义体系化编写（支持 L1 真题驱动 / L2 仅 PPT 详尽讲义 / L3 考纲骨架三层模式与双轨矢量绘图环境检测）→ 模拟卷与评分细则；内含跨科目规范与十个纯标准库脚本 | 「写一份期末复习讲义」「只有 PPT 帮我写复习讲义」「验收这份讲义」「出套模拟卷」 |

`exam-passing` 是本仓库唯一不面向「文档本身」、而面向「课程内容」的技能。它同样不含任何
具体课程的教材与题库：教材 OCR、作业、真题、课件都由当前项目提供。

### 五、技能管理（Agent 无关）

| 技能 | 做什么 | 典型触发 |
|---|---|---|
| **[`skill-creator`](skill-creator/README.md)** | **Agent 无关**的技能创建、维护与工程校验：初始化骨架（`agents/openai.yaml` 改为可选）、`--strict` 静态检查（断链/EOL/YAML 控制字符/本机路径/资源对账）与多技能套件漂移审计 | 「新建一个技能」「校验这个技能」「查一下多技能漂移」 |
| **[`skill-installer`](skill-installer/README.md)** | **Agent 无关**的 GitHub 技能安装与生命周期管理：支持列出远端技能、固定 commit 安装、`.skill-source.json` 溯源、`check` / `update` / `rollback` 及安装后自检；默认目录按 `$SKILLS_HOME` → `$CODEX_HOME/skills` → `~/.agents/skills` 解析 | 「从 GitHub 安装技能」「检查技能更新」「回滚技能」 |

## 如何选择技能

- 重排原书选择 `latex-book-retypeset`；中文翻译或综合审校选择 `mathtranslation`。
- 已知问题集中在公式编号、公式版面、脚注、OCR 数学、图表、书签或译文保真时，选择对应的专项审计技能。
- 通用 PDF 操作用 `pdf`；文字与表格提取可用 `pdf-image-text-extractor`；扫描件需建立文字层及书签时可参考 `pdf-scanned-ocr-bookmark`，数学书精确书签可用 `math-pdf-bookmark`。
- 编写高阶数学讲义、逐节改写含糊证明或审校讲义结构，使用 `math-lecture-notes`；课程复习资料、作业和模拟卷使用 `exam-passing`。

技能入口是各目录的 `SKILL.md`，各自的 README 说明实际资源与限制。PDF、TeX 和 OCR 工作通常需要相应的外部工具；`pdf-image-text-extractor` 需要 PyMuPDF、requests 和 RedFox API Key，其扫描页识别还需要支持图像识别的 Agent。`pdf-scanned-ocr-bookmark` 的部分管线脚本须按说明自行准备。

## 目录

```text
agent-skills/
├── latex-book-retypeset/            重排主控
├── mathtranslation/                 翻译主控
├── latex-eq-numbering-audit/        公式编号
├── latex-display-layout-audit/      行间公式版面
├── latex-footnote-fidelity-audit/   脚注保真
├── latex-ocr-math-defect-audit/     OCR 数学缺陷
├── latex-array-diagram-audit/       交换图与图表
├── latex-bookmark-anchor-audit/     书签与目录锚点
├── latex-translation-fidelity-audit/ 翻译保真度
├── math-lecture-notes/              高阶数学讲义与读书笔记
├── pdf/                             通用 PDF 处理
├── pdf-image-text-extractor/        图片 / PDF 文字提取
├── pdf-scanned-ocr-bookmark/        扫描件 OCR + 书签
├── math-pdf-bookmark/               数学 PDF 批量精确书签
├── exam-passing/                    课程备考
├── skill-creator/                   Agent 无关技能创建与严格审计
└── skill-installer/                 Agent 无关技能安装与生命周期管理
```

## 快速开始

```bash
# 取全部
git clone https://github.com/VesperaZephyr/agent-skills.git
cp -r agent-skills/latex-book-retypeset ~/.workbuddy/skills/
cp -r agent-skills/math-lecture-notes ~/.workbuddy/skills/

# 只取一个（不下载整仓历史）
git clone --filter=blob:none --sparse https://github.com/VesperaZephyr/agent-skills.git agent-skills-sparse
cd agent-skills-sparse
git sparse-checkout set math-lecture-notes
```

| Agent | 技能目录 |
|---|---|
| WorkBuddy | `~/.workbuddy/skills/<skill-name>/` |
| Claude Code / Codex | 各自的 skills 路径 |
| 其它 | 任意目录，让模型先读该技能的 `SKILL.md` |

加载后，Agent 依据 `SKILL.md` frontmatter 里的 `description` 判断何时调用；也可以在对话里
直接说「使用 `<skill-name>`」。

## 一个技能里有什么

```text
<skill-name>/
├── SKILL.md          入口。frontmatter 的 name / description 决定何时被触发
├── README.md         给人读的说明：定位、能力、结构、边界（不参与触发）
├── references/       按需提供的参考文档与工具
├── scripts/          按需提供的可执行脚本
└── assets/           按需提供的模板与素材
```

其中 `mathtranslation/assets/template-v3.3/` 提供基于 `mathtranslation.cls` v3.3 的示例工程；新译本可复制该目录作为起点。审校功能包括批量登记源文单位、闭包横线核验和冻结版本证据管理。

`SKILL.md` 正文写的是**工作流与红线**：先做什么、按什么顺序、哪些绝对不许做、如何验收。
细节展开到 `references/`，可机器判定的部分交给 `scripts/`。这样拆分的好处是：Agent 只在
需要时读对应的参考文档，不必把几万字规范一次性塞进上下文。

## 这个仓库的偏好

- **先看渲染结果，再下结论**。`pdftotext` 干净、编译零警告，都不代表 PDF 是对的。
- **验收门槛写死成数字**：0 错误、0 缺字符、0 未定义引用、无新增 overfull、0 `??`。不写
  「尽量」「尽可能」。
- **坑位表来自实际失败**。每条坑都记了症状、根因、修复方式和「在哪一层能发现它」。
- **脚本优先纯标准库**。能离线跑、能在受限环境跑，比少写几行代码重要。
- **重复的内容合并，相似的内容对照**。这条既是讲义规范，也是这些技能自身的组织方式。

## 许可

除下表列出的例外，本仓库内容采用
[Creative Commons Attribution 4.0 International（CC BY 4.0）](https://creativecommons.org/licenses/by/4.0/)
许可：可复制、改编、商用，须保留署名与出处说明。完整条款见根目录 [`LICENSE`](LICENSE)。

| 目录 | 许可 | 说明 |
|---|---|---|
| `mathtranslation/` | MIT | 用户维护的 v3.3 类文件随技能分发；logo 授权及来源见该目录 `NOTICE.md` |
| `math-lecture-notes/` | MIT | 以技能目录中的 `LICENSE` 为准 |
| `skill-creator/` | Apache-2.0 | 衍生自 OpenAI `skill-creator`，原文许可与修改说明见 `license.txt` 及 `NOTICE.md` |
| `skill-installer/` | Apache-2.0 | 衍生自 OpenAI `skill-installer`，原文许可与修改说明见 `LICENSE.txt` 及 `NOTICE.md` |
| `pdf/` | Proprietary | 第三方技能声明引用的 `LICENSE.txt` 未随包提供；使用或再分发前应核实条款 |

引用、改编上述两个目录的内容时，请遵循其自身条款。

## 反馈

各技能的 `README.md` 记录了使用方式和已知限制。发现某个技能在特定场景失效，最有用的反馈是
带上最小复现：输入文件类型、Agent 运行环境、失败时的日志或渲染页。方法论层面的问题（某条
规范在别的学科不成立）同样欢迎，但请附上反例。
