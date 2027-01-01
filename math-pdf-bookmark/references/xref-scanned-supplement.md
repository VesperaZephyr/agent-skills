先读 [扫描选区与旧链复核](selection-and-link-review.md)。原 898 条旧链的补链实验只做过目视抽样。后续在 2047 条版本已发现残留错链。plan 同时生成 legacy.json，逐条核对未匹配旧链，另用 link_review.py 在最终副本上重建带哈希清单。

# 英文扫描本补链与旧链接校正

先跑通用工具做基线。若报告把 `Theorem 13.35` 拆成 `Theorem 13`，或目标明显稀疏，继续核查印刷页上的编号方式。已有大量 /Link 只能说明此前写过注释。抽看点击框是否压住印刷编号，并核对它指向的实际标题。

## 按原书校准

- 清点实际的正文、习题、附录和索引页段。书签可帮助找到章及习题区起点，印刷页用于确认边界。标题编号在前时，按左边距、标题词和章内递增序列联合选取定义点。节、定理、引理和例题可能共享章内序列。输出每章的缺号、重号和候选坐标，对照原页补漏。
- 成组及断行引用应分项识别，如 `Theorems 1.21, 1.22`、`Sec- / tions 11.6 and 11.7`。确认编号的来源裁剪框完整、各项可独立点击。类型词后没有足够的编号证据时，保留待核记录。
- 单整数公式通常按定理、节或证明重编号。在原页确认标签出现在左栏还是右栏，用标签与公式之间的留白、连续序列及附近公式确认定义点。引用默认查当前作用域。`(4) of Section 1.44` 与 `(3) and (5) of Section 9.10` 共用显式指定的远端作用域。识别为函数值、区间、条件或等式正文的括号数字须按上下文判断。重复编号和作用域边界仍有疑义时看扫描图。
- 在隐藏文字层词框漂移的书里，用英语 OCR 重读扫描图，按 OCR 词框给引用定位。保留原有文字层作为标题和行文的补充证据。整页 OCR 漏掉陈列公式旁的孤立标签时，可再对标签列裁条 OCR，记录裁条左上角和 DPI，换回整页坐标。不同 OCR 都可能把正文行首的 `(15).` 当成标签，只有样式和上下文符合时才建立目标。
- 先将旧链接按来源页、来源行及目标页和标题纵坐标匹配。只有双向唯一时，才可校正其点击框。对于旧框盖住错误文字甚至盖住另一引用的情况，仅按矩形相交去重会漏链。目标冲突需对照扫描页和旧动作，明确错跳后再改目标。
- 审核新增与修正项的来源及目标裁剪图。回读原始 /XYZ，检查目标页对象和纵坐标，比较原件与副本的逐页内容。对交叉引用任务，`pdf_integrity.py` 的差异若只有 `links` 属预期，同时核对未发现 `UNVERIFIED`。视觉验收按实际查看范围汇报。

## 通用英文 WinOCR 词框入口（`scripts/xref_en_words.py`）

对于英文扫描本（含隐藏文字层错位或中文模式 OCR 乱码的英文书），优先使用 1-based 物理页口径的 `scripts/xref_en_words.py` 与 `scripts/toc_links.py --words`：

```powershell
powershell -NoProfile -File references/winocr.ps1 -PngDir "$job/png" -OutFile "$job/words.txt" -Dpi 240 -LangCode en-US -Words -Resume
python scripts/toc_links.py match --pdf $pdf --toc-pages 4 --items "$job/items.json" --words "$job/words.txt" --out "$job/toc_plan.json"
python scripts/toc_links.py apply --pdf $pdf --plan "$job/toc_plan.json" --out "$job/with_toc.pdf" --link-border red
python scripts/xref_en_words.py scan --pdf "$job/with_toc.pdf" --words "$job/words.txt" --body 5 260 --sections "$job/sections.json" --bibliography-map "$job/bib.json" --shared-numbering --bare-refs --index "$job/index.json" --report "$job/xref_plan.json" --skipped "$job/skipped.json"
python scripts/xref_en_words.py build --pdf "$job/with_toc.pdf" --plan "$job/xref_plan.json" --out $candidate --link-border red --apply
python scripts/xref_en_words.py audit --pdf $candidate --plan "$job/xref_plan.json" --words "$job/words.txt"
```

该流程在 `sections.json` 节作用域下自动恢复常见英文 OCR 编号错误（`I/l`→`1`、`O`→`0`、小数点误识为 `0/4/+/*` 或漏点、标题词与编号粘连），支持复数分组引用与裸三级编号，并通过外部文献守卫避免把 `[Author] Theorem X.Y` 或 `Propositions 8.1 and 8.3 in [Author]` 误链到本书内部结果。写入后自动校验内容流不变性与非对称 `CropBox` 下的原始 `/XYZ` 落点。

## Rudin 第二版实测

`examples/xref_rudin.py` 适用于现有 433 页扫描，书签显示第 1 章在 PDF 第 13 页、第 13 章在第 357 页、附录 B 在第 406 页。其他扫描应重新测页段、版心、OCR 参数和专用覆盖项。书的印刷页与 PDF 页偏移有变化，脚本输入、审查清单及补链计划使用 0-based PDF 索引。肉眼查看时加 1 获得 PDF 顺序页码。

以下命令在技能目录执行，工作目录用绝对路径。用有英语 OCR 的 Windows PowerShell 运行 OCR。

```powershell
python examples/xref_rudin.py render --pdf $pdf --work $job
powershell -NoProfile -File references/winocr.ps1 -PngDir "$job/pages" -OutFile "$job/words.txt" -Dpi 240 -LangCode en-US -Words -Resume
powershell -NoProfile -File references/winocr.ps1 -PngDir "$job/left-margin" -OutFile "$job/margin-words.txt" -Dpi 360 -LangCode en-US -Words -Resume
python examples/xref_rudin.py plan --pdf $pdf --work $job
# 审查清单和原页后，应用已核对的计划
python examples/xref_rudin.py apply --pdf $pdf --work $job --out $candidate
python references/pdf_integrity.py --base $pdf --new $candidate --json "$job/integrity.json"
```

`heads.txt` 和 `eq.txt` 保存 OCR 目标清点。`candidates.txt` 记录拟新增的来源与目标，`unresolved.txt` 和 `blocked.txt` 保存需要判读的候选，`plan.json` 与 `moves.json` 是拟写入计划。每条计划使用 `[来源页, 来源矩形, 目标页, 目标行顶, 类型, 编号, 引用上下文, 目标行, 来源证据, 目标矩形]`。审查阶段可移除或改正条目。配套的源文件哈希防止计划误用于不同副本。`apply` 增量写新文件，逐条回读，并在核验失败时撤销候选文件。它的结构校验与扫描图验收是两项不同的工作。

在含 898 条旧链接的备份上重跑，生成 1,149 项新增及 839 项已有链接定位修正，其中一个旧跳转同时改了目标。433 页全文完整性比对只有链接差异，110 条书签读回一致。原页目视验收覆盖抽样和 OCR 补救候选。


## 可见链接边框

运行通用 `build --apply --link-border red` 时，新链接使用细红框。Rudin 的 `apply --link-border red` 使所有内部 GoTo 链接显示红框。若在已有链接的 PDF 上单独切换显示，用 `xref_link_border.py --pdf 原件.pdf --out 新副本.pdf --link-border red` 或 `--link-border hidden`。独立命令只更新内部 GoTo 链接的边框，逐页回读验证其点击区域和目标地址。默认生成无边框新链接。
