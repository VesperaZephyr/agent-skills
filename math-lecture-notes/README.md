# math-lecture-notes

一套面向研究生与高年级本科生的**中文数学讲义与读书笔记写作技能（Agent Skill）**，专为 LaTeX（特别是 `AJbook.cls` 等中文数学专著模板）设计。

## 为什么需要这个 Skill？

通用中文写作技能（面向大众科普、技术博客或研究报告）在写高阶数学讲义时，常常会与数学写作的底层需求冲突，导致大模型产出以下典型问题：

1. **头重脚轻**：每节开头硬贴几句“循循善诱”的科普导语，一进核心证明却压缩成几行跳步梗概；
2. **结构扁平化**：把重要定义、定理和构造拆散揉进大段散文纯文本，丢失数学专著的模块化可读性；
3. **机械句号病（电报体）**：为了追求“主干短句”，每隔十几个字就用句号斩断同一条数学推理链；
4. **排版与标点错配**：擅自改用全角中文标点、混用中英文标点、误用 `ntheorem` 不支持的 `\qedhere`、或在章节标题中裸写 `$...$` 导致 PDF 书签损坏；
5. **AI 防御性废话**：充斥“需要注意的是”“总的来说”“具体情况需结合实际”等无信息量套话。

`math-lecture-notes` 针对上述痛点，将**现代数学专著/讲义体**（对标 Folland / Conway / Stein / Forster 的中文高阶讲义化）沉淀为清晰的工作流、写作规范、对照示例与零依赖 Python 验收工具。

## 目录结构

```text
math-lecture-notes/
├── SKILL.md                             # Agent 技能入口、工作流与底线约束
├── README.md                            # 项目说明与使用指南
├── LICENSE                              # MIT 许可证
├── references/
│   ├── workflow.md                      # 数学讲义四阶段工作流（前置确认与覆盖矩阵 -> 规划 -> 精写 -> 验收）
│   ├── style-guide.md                   # 风格规范、证明颗粒度、标题规范与反模式清单
│   ├── latex-conventions.md             # AJbook / XeLaTeX / ntheorem / hyperref / tikzcd 规范
│   ├── figures-and-diagrams.md          # 插图尺度与 TikZ / tikzcd / 本地 Mathematica 分工规范
│   └── multi-agent-review.md            # 多智能体三轨独立审查协议（覆盖度 / 严谨性 / 讲义风格）
├── examples/
│   ├── before-after-comparison.md       # AI 常见毛病 vs 理想数学讲义体改写对照
│   └── sample-section.tex               # 可直接参考的高质量 LaTeX 单节范例
└── scripts/
    ├── audit_math_notes.py              # 零外部依赖的 LaTeX 数学讲义静态体检工具
    ├── build_and_verify.py              # 一键 xelatex + biber 编译与日志自动验收工具
    └── render_mathematica_fig.py        # 调用本地 Mathematica (wolframscript) 渲染 3D 图形工具
```

## 快速上手

### 1. 在支持 Agent Skills 的环境中调用

将本目录放入你的技能目录（例如 `~/.agents/skills/math-lecture-notes` 或 `~/.codex/skills/math-lecture-notes`），在提示词中指明参考书、范围与符号约定即可，例如：

```text
使用 math-lecture-notes 技能，参照 Forster GTM 81 第一章 §§1-8 与 Miranda 的代数曲线例子，
整理并重写 Riemann_Surfaces_Notes 中的 chapter1.tex。代数拓扑记号以 Rotman 为准，覆盖变换群用 \Deck。
```

### 2. 独立使用内置 Python 工具

两个脚本均仅依赖 Python 3 标准库，无需安装任何第三方包。

**静态体检（标点、散文化、LaTeX 坑点、机翻腔、电报碎句、术语一致、未定义引用）：**

```bash
python scripts/audit_math_notes.py path/to/chapter1.tex
python scripts/audit_math_notes.py path/to/notes_dir --strict
python scripts/audit_math_notes.py path/to/notes_dir --json
```

> 提示：v1.1.0 起内置 14 项静态检测（默认无环境散文阈值为 `--max-prose-lines 8`），新增代数/拓扑高频机翻直译词（如“识别为”“送到”“底集”“有限群完备化”“前/后复合”）、公式间误用顿号、跨文件术语漂移（共变/协变、射影有限/投射有限、原像/原象）以及电报体碎句集群告警。但**脚本零告警只是工程底线，仍须配合母语盲读与三轨审查**。

**一键编译并解析日志验收（`xelatex` + `biber` + `xelatex`）：**

```bash
python scripts/build_and_verify.py path/to/Riemann_Surfaces_Notes.tex
python scripts/build_and_verify.py path/to/Riemann_Surfaces_Notes.tex --no-biber
```

## 许可证

本项目采用 [MIT License](LICENSE)。
