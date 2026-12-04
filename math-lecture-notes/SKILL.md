---
name: math-lecture-notes
description: 编写、整理或重写高阶中文数学讲义与读书笔记（LaTeX / AJbook 模板）。面向研究生与高年级本科生，采用现代数学专著/讲义体：高度模块化环境、反例驱动动机、证明完整可复算且不跳步、标准数学复句、全篇英文标点、精准交叉引用，并提供静态体检与编译验收脚本，杜绝大模型常见的散文化、压缩梗概、电报体短句、英文直译腔和防御性废话。
metadata:
  version: "1.1.0"
  license: "MIT"
---

# 中文数学讲义与读书笔记写作 (`math-lecture-notes`)

本技能用于编写、扩充或重写高阶中文数学讲义与读书笔记（实分析、泛函分析、复分析、黎曼曲面、代数拓扑、代数几何等）。目标风格对标 Folland / Conway / Stein / Forster 的中文高阶讲义化：**高信噪比、结构严密、证明不跳步、反例与注记点睛、零 AI 废话与机翻腔**。

## 快速路由

| 需求 | 阅读资源 / 运行工具 |
|---|---|
| 启动新章节或重写现有讲义 | [四阶段工作流](references/workflow.md) |
| 把握行文风格、证明颗粒度与反模式 | [写作风格规范](references/style-guide.md) |
| 核对 AJbook / XeLaTeX / `ntheorem` / 标点约定 | [LaTeX 与排版规范](references/latex-conventions.md) |
| 把握插图尺度（TikZ / `tikzcd` / 本地 Mathematica） | [插图与可视化规范](references/figures-and-diagrams.md) |
| 启用多智能体分轨独立审查（覆盖/严谨/风格） | [多智能体审查协议](references/multi-agent-review.md) |
| 查看“AI 常见毛病 vs 理想讲义体”改写对照 | [改写前后对照示例](examples/before-after-comparison.md) |
| 参考单节完整 LaTeX 范例 | [标准范例小节](examples/sample-section.tex) |
| 调用本地 Mathematica 渲染 3D 曲面/复杂图形 | `python scripts/render_mathematica_fig.py <script.wl>` |
| 静态体检 `.tex`（标点、散文化、坑点、AI 腔、机翻词、碎句、术语一致） | `python scripts/audit_math_notes.py <path>` |
| 一键 `xelatex + biber` 编译并解析日志验收 | `python scripts/build_and_verify.py <main.tex>` |

## 核心工作流（不可跳过）

完整细则见 [references/workflow.md](references/workflow.md)，核心分为四步：

1. **阶段 0：项目勘察、同章风格对齐、前置知识确认与覆盖矩阵**
   - 读取目标项目的 `.tex` 主文件、`.cls`（如 `AJbook.cls`）、`.sty`（如 `mycommand.sty`）与 `.bib`，锁定可用环境、自定义宏与参考文献键；
   - **续写/补写必读同章前文**：若是在已有章节中补写小节或扩充内容，动笔前必须通读同章已有 `.tex` 文件，锁定**术语译法**（如“共变/协变”“射影有限/投射有限”“原像/原象”）、**符号习惯**与**公式空格风格**，杜绝新旧小节风格割裂；
   - **先确认读者默认已有知识**：若用户未明说，动笔前简明确认前置章节去留——熟知的基础可略去，常用的前置知识放入**附录并加交叉引用**，**严禁擅自整章跳过主参考书内容**；
   - **建立来源覆盖矩阵（范本只多不少）**：若主参考书本身是经典精炼范本（如 Folland、Forster、Rudin、Szamuely），逐节列出全部小节、核心定理、命题与例子，保证讲义内容相对原书**只多不少**，不静默删节。
2. **阶段 1：模块化大纲规划**
   - 优先忠实沿用原书经典章节标题，规划每节的定理/定义/命题/推论/例子/注记清单与交叉引用依赖图；
   - 遇到 8 节以上的整章任务，按逻辑模块拆分为多个 `.tex` 文件（用 `\input{...}` 接入），分批精写，保证前后章节同等深度。
3. **阶段 2：分批精写正文**
   - 严格遵守 [references/style-guide.md](references/style-guide.md) 与 [references/latex-conventions.md](references/latex-conventions.md)；
   - 关键证明必须完整可复算、分块清晰（`\textbf{第一步}:`、`\textbf{必要性}:` / `\textbf{充分性}:`、`(1)$\implies$(2):`），使用标准数学复句；
   - 全篇英文半角标点（`,` `.` `:` `;` `(...)`），仅并列中文短语用 `、`（公式之间不用 `、`）。
4. **阶段 3：多智能体分轨审查与自动化验收**
   - 按 [references/multi-agent-review.md](references/multi-agent-review.md) 启动**覆盖度与结构 / 数学严谨性 / 讲义风格与可读性**三轨独立子智能体审查（单智能体环境则分三轮独立自审并输出覆盖核对清单）；
   - 运行 `python scripts/audit_math_notes.py <target_dir_or_file> --strict`，清零标点、`ntheorem`、标题、引用、无标题环境、机翻怪词、电报体碎句、术语漂移与 `proof` 越界问题；**注意脚本绿灯只是底线，绝不能替代母语数学可读性盲读**；
   - 运行 `python scripts/build_and_verify.py <main.tex>`，确保 `xelatex + biber` 零编译错误、零未定义引用/文献、书签干净。

## 必须守住的六条底线

1. **绝不把重要定义或定理揉进普通散文段，也绝不在定义/定理陈述中越界**——所有核心数学对象与结论必须落入对应 LaTeX 环境，且**每个定义、定理、命题、推论、引理、例题均须配有清晰的方括号标题 `[...]`**；定理陈述严禁提前泄露仅在 `proof` 内部才构造的记号；需要附带性质推导的定义应使用 `definition-proposition`、`definition-theorem` 或 `definition-corollary` 复合环境并配独立 `proof`，不得把小证明硬塞进纯 `definition` 中。
2. **定义与定理陈述同样禁止“速记卡片化”**——必须写全量词、前提条件与符号设定；包含 2 条及以上独立结论或并列定义的环境，必须用 `\begin{enumerate}[(1)]` 或 `itemize` 清晰分项，不得把多条大定理挤成几句无编号短句。
3. **绝不为赶篇幅把难证明或例题压成梗概，也禁止“补丁式敷衍改写”**——修改旧笔记时必须逐节通读并重构陈述、例题与证明，严禁仅靠脚本局部打补丁或只改标点交差；`example` 必须写出关键计算而非三行口述提纲；若命题包含 `(1)(2)...` 分项，对应 `proof` 必须显式标出分项或 `\textbf{...}` 分块；**`proof` 环境只证本定理，证毕即结束，延伸讨论或另证必须移至 `remark`、独立 `proof` 或后续正文**。
4. **绝不写电报体碎句与英文直译机翻词，保留讲义的“作者点评与概念对比”**——“精炼”绝不等于削减逻辑连接词或每十余字打句号；同一逻辑链必须用完整中文数学复句自然包住；杜绝“识别为”（直译 identify with）、“把……送到……”（直译 send to）、“保存均值”“底集”“有限群完备化”等机翻腔；关键定理后适时用 `remark` 交代核心直觉、假设不可去的原因或与前置理论的对照。
5. **绝不写 AI 防御性废话与科普套话**——保留严格数学假设，删光“需要注意的是”“总的来说”等空泛表态，不强行用单一比喻给每节硬凹“起承转合”。
6. **绝不跳过静态体检、母语盲读与编译验收**——任何交付都须以 `audit_math_notes.py --strict` 通过、母语风格复核完成、且 `build_and_verify.py` 零报错为终点。
