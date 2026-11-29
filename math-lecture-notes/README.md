# math-lecture-notes

面向研究生与高年级本科生的中文高阶数学讲义写作技能，适用于实分析、泛函分析、复分析、概率论、代数拓扑等主题。可从可靠材料规划新章节，也可逐节重构已有 LaTeX 讲义，重点改善证明、例题、结构和数学表达。

技能入口是 [`SKILL.md`](SKILL.md)，其中规定 Agent 必须遵循的工作流与写作底线。本 README 供使用者了解能力、资源、安装和适用边界。

## 适用场景

- 改写含糊、跳步或难以复算的证明，补全量词、假设、关键估计及极限交换依据。
- 梳理定义、定理、例题、反例和注记的依赖关系，形成清楚的章节主线。
- 改善中文数学表达、证明分块、LaTeX 环境、交叉引用与书签。
- 对已有 `.tex` 运行静态体检，并按项目工具链进行构建与日志验收。

目标是结构清楚的现代数学讲义：证明完整可复算，解释围绕真正的数学难点展开；不把结论写成卡片，不把证明缩成提纲，也不靠空泛套话填充正文。

## 工作流程

修改旧讲义时，先通读目标章节，弄清文档类、自定义宏、书目、符号约定与参考材料，再逐节重构陈述、例题和证明。脚本用于筛查与验收，不能代替数学判断。

1. **项目勘察与数学解构**：确认主文件、类文件、宏包、书目、材料和记号；先推通数学，再写正文。
2. **模块化规划**：列出定义、定理、例题、注记及交叉引用依赖；大型章节按逻辑模块拆分。
3. **分批精写**：完整陈述假设和结论；多部分结论与证明逐项对应；解释关键构造、估计和推理。
4. **静态体检与构建验收**：严格模式审计，再按项目工具链编译；检查错误、引用、书签和严重版面问题。

## 资源

| 路径 | 用途 |
|---|---|
| [`SKILL.md`](SKILL.md) | Agent 入口、任务路由、工作流与底线 |
| [`references/workflow.md`](references/workflow.md) | 从项目勘察到验收的四阶段流程 |
| [`references/style-guide.md`](references/style-guide.md) | 证明颗粒度、数学中文、反例与反模式 |
| [`references/latex-conventions.md`](references/latex-conventions.md) | AJbook、XeLaTeX、ntheorem、标点和书签规范 |
| [`references/figures-and-diagrams.md`](references/figures-and-diagrams.md) | TikZ、tikzcd 与 Mathematica 插图规范 |
| [`examples/before-after-comparison.md`](examples/before-after-comparison.md) | 含糊写法与讲义体改写对照 |
| [`examples/sample-section.tex`](examples/sample-section.tex) | 完整小节范例 |
| [`scripts/audit_math_notes.py`](scripts/audit_math_notes.py) | LaTeX 结构和文本模式审计 |
| [`scripts/build_and_verify.py`](scripts/build_and_verify.py) | XeLaTeX / Biber 构建与日志验收 |
| [`scripts/render_mathematica_fig.py`](scripts/render_mathematica_fig.py) | 调用本机 WolframScript 执行图形脚本 |
| [`LICENSE`](LICENSE) | MIT 许可证 |

## 安装与调用

将整个 `math-lecture-notes/` 放入 Agent 可发现的 skills 目录，例如：

- Codex：`~/.agents/skills/math-lecture-notes/` 或 `~/.codex/skills/math-lecture-notes/`
- WorkBuddy：`~/.workbuddy/skills/math-lecture-notes/`
- 其他支持 Agent Skills 的环境：使用其配置的 skills 目录

调用时给出目标文件、章节范围、参考材料和项目约定：

```text
使用 $math-lecture-notes，逐节重写 chapters/chapter3.tex 中含糊的证明。
保留定理结论和记号；补全每一步所用的假设与估计，并按项目文档类检查环境和交叉引用。
```

若 Agent 不支持技能标签，可要求它先阅读 `SKILL.md`。改写旧稿应先通读目标范围；只检查局部时，不应据此声称整章已核对。

## 脚本

脚本仅依赖 Python 3 标准库。以下命令从技能目录运行，项目路径按实际情况替换。

**静态审计：**

```bash
python scripts/audit_math_notes.py path/to/chapter.tex
python scripts/audit_math_notes.py path/to/notes --strict
python scripts/audit_math_notes.py path/to/notes --json
```

`--strict` 在出现警告或错误时返回非零退出码，适合作为交付门槛。审计器只筛查已编码模式，不能判定定理真伪或代替逐行核读。

**构建与日志验收：**

```bash
python scripts/build_and_verify.py path/to/main.tex
python scripts/build_and_verify.py path/to/main.tex --no-biber
python scripts/build_and_verify.py path/to/main.tex --json
```

需要可调用的 `xelatex`；使用 BibLaTeX 的项目还需 `biber`。脚本会在主文件目录多轮构建，检查编译错误、未定义引用与文献、书签警告和严重 overfull 项。运行前请确认该目录可写入辅助文件与 PDF。

**Mathematica 图形（可选）：**

```bash
python scripts/render_mathematica_fig.py path/to/figure.wl
python scripts/render_mathematica_fig.py path/to/figure.wl --wolframscript /path/to/wolframscript
```

此工具需要本机安装 Mathematica / WolframScript，不是写作或验收的必要依赖。

## 适用边界

- 本技能不替代教材、论文或用户提供的源材料；结论及适用条件仍须核对。
- 静态审计不能证明推理完整，构建成功也不能证明数学正确或版面已通过目视检查。
- 自定义类、宏和书目流程以项目配置为准，不要机械套用 AJbook 示例。
- 扫描原书逐页核对、公式编号审计或书籍重排保真度，请使用仓库中的相应专项技能。

## 许可证

本技能采用 [MIT License](LICENSE)。
