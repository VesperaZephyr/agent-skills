# 数学正文翻译高频陷阱与反机翻指南

本指南补足 [已确定数学译名](confirmed-terminology.md) 与 [法语数学翻译指南](french-mathematics.md) 之外最容易被不同大模型踩中的**英文数学正文动词、形容词、副词、逻辑连接词、拉丁短语与句式重构陷阱**。

这些词绝大多数不会出现在专业名词术语表里，却在每一页数学书正文里反复出现。翻译与第一遍审校（Pass 1）必须逐类排查，避免直译机翻腔与逻辑失真。

---

## 1. 高频数学动词（假朋友重灾区）

| 英文动词 / 搭配 | 常见机翻（禁止） | 地道中文数学译法 | 语境辨析与示例 |
|---|---|---|---|
| `identify $A$ with $B$` | 将 $A$ **识别**为 $B$ | **等同于 / 将 $A$ 与 $B$ 等同 / 视作** | `We identify $V$ with $V^{**}$` →「我们将 $V$ 与 $V^{**}$ 等同（或：视 $V$ 为 $V^{**}$）」（仅当原意确为辨认某对象是什么时才作「辨认/确定」） |
| `write $x = \dots$` / `we write` | 我们**写** $x=\dots$ | **记 / 写作 / 写成 / 令 / 写下** | `Write $f = u + iv$` →「令 $f = u + iv$」或「将 $f$ 写作 $u + iv$」；`We write $G/H$ for ...` →「记……为 $G/H$」 |
| `send $x$ to $y$` | 把 $x$ **送到** $y$ | **将 $x$ 映到 / 映为 $y$** | `the map sending $x$ to $x^2$` →「将 $x$ 映到 $x^2$ 的映射」 |
| `vanish` / `vanish at infinity` | **湮没**（强机翻味）；或一律硬译成「为零」 | **为零 / 恒为零 / 以 `d` 阶为零 / 消失**（固定术语保留**消没**） | 按语境区分：(1) 分析/方程中的动词（`$f$ vanishes on $U$`, `vanishes to order $d$`）优先译「为零 / 恒为零 / 以 $d$ 阶为零」；(2) 代数几何/拓扑固定搭配保留「**消没定理**」（*vanishing theorem*）、「**消没闭链**」（*vanishing cycle*）及上同调「消没」（`$H^i$ vanishes`）；(3) 无穷远处趋零（如 Folland §4.5：`we say that $f$ vanishes at infinity if for every $\epsilon>0$ the set $\{x:|f(x)|\ge\epsilon\}$ is compact`）并非在某点取值为 0，宜译「**在无穷远处消失**」；**严禁译作「湮没」** |
| `preserve` / `respect` | **保存**均值 / **尊重**乘法 | **保持** / **保持……结构 / 与……相容** | `preserves inner products` →「保持内积」；`respects the grading` →「保持分次（或：与分次相容）」 |
| `admit` | **承认**一个分解 | **允许 / 存在 / 具有** | `$X$ admits a triangulation` →「$X$ 允许三角剖分（或：具有三角剖分）」 |
| `enjoy` / `possess` | **享受**这一性质 | **具有 / 满足** | `enjoys the universal property` →「具有万有性质」 |
| `factor through` | 通过 $Y$ **分解**（生硬） | **经由 $Y$ 分解 / 通过 $Y$ 诱导** | `$f$ factors through $X/N$` →「$f$ 经由 $X/N$ 分解」 |
| `pass to` | **传递到**极限 / 商空间 | **转到 / 取…… / 过渡到** | `passing to the limit` →「取极限」；`passing to the quotient` →「转到商空间 / 取商」；`passing to a subsequence` →「取子列（或：必要时取子列）」 |
| `reduce to` | **减少到**情形 (1) | **归结为 / 化归为** | `The proof reduces to $n=1$` →「证明归结为 $n=1$ 的情形」 |
| `amount to` / `boil down to` | **总计为** / 煮沸到 | **等价于 / 归结为 / 无非是** | `This amounts to showing that ...` →「这等价于证明……」 |
| `drop` / `suppress` / `omit` | **丢弃**下标 / **抑制**参数 | **省去 / 略去不写** | `We suppress the subscript $n$` →「我们略去下标 $n$ 不写」 |
| `carry` | **携带**度量；把 $A$ **携带**到 $B$ | **带有 / 配备 / 赋予**；**将 $A$ 映为 $B$** | `carries a natural topology` →「带有自然拓扑」；`carries $U$ onto $V$` →「将 $U$ 满射到 $V$」 |
| `observe` / `note` / `notice` | **观察到**…… | **注意到**…… | 中文数学证明中几乎不用「观察到」，统一用「注意到」 |
| `claim` | **宣称**…… | **断言**…… | `We claim that ...` →「我们断言……」 |
| `recall` | **回忆起**…… | **回顾**……（或：由前文知） | `Recall that ...` →「回顾……」 |
| `hold` / `fail` | **持有** / **失败** | **成立** / **不成立 / 失效** | `fails without compactness` →「去掉紧性后不再成立」 |
| `agree` / `coincide` | **同意** | **一致 / 重合 / 相等** | `$f$ and $g$ agree on $U$` →「$f$ 与 $g$ 在 $U$ 上一致」 |
| `dominate`（分析） | **支配** | **控制** | `dominated by $g \in L^1$` →「被可积函数 $g$ 所控制」 |
| `recover` | **恢复**原群 | **重构 / 还原 / 重新得到** | `recover $G$ from $\operatorname{Rep}(G)$` →「由 $\operatorname{Rep}(G)$ 重构 $G$」 |
| `realize $A$ as $B$` | **意识到** | **将 $A$ 实现为 $B$** | 注意区分 `realize that ...`（意识到）与 `realize $A$ as $B$`（实现为） |
| `exhaust` | **耗尽** | **穷竭** | `exhausts $X$ by compact sets` →「用紧集穷竭 $X$」 |
| `extend` / `restrict` | **延伸** / 限制 | **延拓** / 限制 | `extends uniquely to $\overline{U}$` →「唯一延拓至 $\overline{U}$」 |
| `lift` / `descend` | **举起** / 下降 | **提升** / **下降** | `lifts to the universal cover` →「提升至万有覆叠」 |
| `glue` / `patch` | **胶合** / 打补丁 | **黏合 / 粘贴** | `gluing along $U \cap V$` →「沿 $U \cap V$ 黏合」 |
| `kill` / `annihilate` | **杀死** | **零化 / 消去** | `kills $\pi_1$` →「消去 $\pi_1$」；`annihilates $M$` →「零化 $M$」 |
| `hit` | **击中** | **映到 / 取到 / 落入** | `hits every component` →「与每个连通分支相交 / 落入每个分支」 |
| `pin down` / `single out` | **钉住** / 挑出 | **唯一确定 / 刻画 / 选出** | `uniquely pins down the constant` →「唯一确定该常数」 |
| `force` | **强迫** | **迫使 / 蕴含 / 必有** | `forces $x=0$` →「迫使 $x=0$（或：必有 $x=0$）」 |
| `treat` | **治疗 / 对待** | **处理 / 讨论 / 视为** | `treat the two cases separately` →「分别讨论这两种情形」 |

---

## 2. 高频形容词、副词与固定短语

| 英文表达 | 常见机翻（禁止） | 地道中文数学译法 | 说明 |
|---|---|---|---|
| `up to ...` | **直到**一个同构 / 常数 | **在……意义下（唯一）/ 相差…… / 除……外** | `unique up to isomorphism` →「在同构意义下唯一」；`up to sign` →「相差一个符号」；`up to a constant` → 按语境明确写「相差一个常数因子 / 常数加数」；`up to order` →「不计顺序」 |
| `modulo ...` | 模……（硬译） | **在模……意义下 / 忽略……** | `modulo lower-order terms` →「忽略低阶项（或在模低阶项意义下）」 |
| `say`（插入语） | **说** | **不妨记作 / 设为 / 例如** | `Take a point, say $x_0$` →「任取一点, 记作 $x_0$」；`for large $n$, say $n \ge 10$` →「对充分大的 $n$, 例如 $n \ge 10$」 |
| `trivial` / `nontrivial` | **琐碎的** / 不琐碎的 | **平凡的 / 非平凡的** | 绝大多数数学语境作「平凡 / 非平凡」 |
| `well-behaved` / `nice` | **表现良好的** / 漂亮的 | **性质良好的 / 良态的** | 切忌「表现良好的函数」 |
| `naive` | **天真的** / 简单的 | **朴素的** | `naive set theory` →「朴素集合论」；避免用「简单」与 `simple`（单）冲突 |
| `elementary` | **小学的** / 基本的 | **初等的** | `elementary proof` →「初等证明」 |
| `formal` | **正式的** | **形式的** | `formal power series` →「形式幂级数」 |
| `generic` | **通用的 / 广泛的** | **普遍的 / 泛的 / 一般的** | 遵循香蕉空间与领域约定，切忌译为日常词「广泛的」 |
| `underlying` | **潜在的** / 隐藏的 | **底层的 / 作为……的** | `the underlying set` →「底层集合（或：作为集合）」 |
| `ambient` | **周围的** / 环境的 | **外围的 / 环境……** | `ambient space` →「外围空间 / 环境空间」 |
| `sharp`（估计/界） | **尖锐的** | **最优的 / 精确的 / 不可改进的** | `This bound is sharp` →「该界是最优的」 |
| `vacuously true` | **空洞地为真** | **空真** | 前提不满足而自动成立 |
| `identically zero` | **相同地为零** | **恒为零** | 区分局部为零与恒为零 |
| `by abuse of notation` | **通过虐待记号** | **略微滥用记号（或不加区分地记作）** | 切忌「虐待记号」 |
| `by inspection` | **通过检查** | **直接观察即可见 / 一目了然** | — |
| `in terms of` | **在……条款中** | **用……表示 / 依……表出** | `express $A$ in terms of $B$` →「用 $B$ 表示 $A$」 |
| `with respect to` | **尊重** / 相对于（生硬） | **关于** | `continuous w.r.t. the weak topology` →「关于弱拓扑连续」 |
| `in the sense of` | 在……的感觉里 | **在……意义下** | `in the sense of distributions` →「在广义函数（分布）意义下」 |
| `precomposition / postcomposition` | **前复合 / 后复合** | **右复合 / 左复合**（并配显式公式） | 避免因映射书写方向 $g \circ f$ 造成「前后」歧义 |

---

## 3. 逻辑连接词、量词、冠词与拉丁缩写

1. **`Indeed, ...`**：在数学证明中**不是**日常英语的「确实如此」，而是引出前一句断言的证明理由或展开验证，应译为 **「事实上, ……」**。
2. **`rather`**：`Not $A$, rather $B$` / `Rather, ...` 表示纠正或推进，应译 **「而是……」** / **「确切地说, ……」**，切忌译作「宁愿 / 相当」。
3. **`where`**：紧跟公式后的 `where $c$ is ...` 译 **「其中 $c$ 为……」**，与前面公式同属一段（不空行、不起新段）。
4. **`conversely`**：严格开启逆向蕴含，译 **「反之」**，不可混作「相反地 / 另一方面」。
5. **`for any` 的量词歧义**：肯定句中多为 $\forall$（「对任意」），但条件句与否定句中（`if $P(x)$ holds for any $x$`、`there is not any $x$`）常表 $\exists$ / $\neg\exists$（「存在某个 / 任何」），必须依数学语义核定。
6. **定冠词 `the` vs 不定冠词 `a/an`**：`the map $f$` 往往暗含**唯一性**，而 `a map $f$` 仅断言存在。中文无冠词，需用「唯一的 / 该」与「一个 / 某个」忠实保留强度。
7. **`not all ...` vs `none of ...`**：`not all` 是「并非所有」（$\neg\forall$），绝不可错翻成「所有都不」（$\forall\neg$）。
8. **`only if`、`unless`、`provided (that)`、`whenever`**：
   - `A only if B` =「仅当 B 时 A 成立」（$A \implies B$），切忌错翻成「只要 B 就 A」；
   - `A unless B` =「除非 B, 否则 A」（$\neg B \implies A$）；
   - `provided (that)` =「只要 / 在……条件下」；`whenever` =「每当 / 只要」。
9. **`respectively`**：切忌照英文留在句尾写「……分别地」，应把「分别」前移到对应谓语前并核对两组对象顺序一一对应。
10. **常用拉丁短语与缩写**：`mutatis mutandis`（作相应修改后）、`a priori`（先验地）、`a fortiori`（从而更有 / 进而）、`cf.`（参看 / 比较，常含对比之意）、`i.e.` / `viz.`（即）、`w.l.o.g.`（不妨设 / 不失一般性）、`resp.`（分别 / 相应地）。

---

## 4. 跨语境约定与句式重构纪律

- **人名专有名词一律保留外文姓氏不音译**：凡以非华人数学家命名的数学专有名词（空间、群、环、定理、引理、猜想、流形、算子等），一律保留拉丁姓氏原形、不音译为中文（`-ian`/`-ean` 词缀回落为姓氏原形），例如 `Hilbert 空间`、`Banach 空间`、`Riesz 表示定理`、`Grothendieck 群`、`Hodge 猜想`、`Abel 群`、`Noether 环`、`Euclid 空间`、`Riemann 度量`、`Hermite 矩阵`、`Cauchy 序列`、`Gauss 曲率`、`Poincaré 引理`、`Lebesgue 积分`、`Fourier 变换`；**禁写**「希尔伯特空间」「巴拿赫空间」「里斯表示定理」「格罗滕迪克群」「霍奇猜想」「阿贝尔群」「Abelian 群」「李群」。华人数学家保留汉字（`陈类`、`周群`、`华罗庚引理`、`Calabi–丘流形`）；已定型的非姓氏汉语词保留（`交换化`、`勾股定理`、`孙子定理`、`辗转相除法`、`两点分布`）；传记/历史语境指代人物本身时可用中文译名。
- **译名优先级**：遇到不同来源的译名流派冲突时，默认**以香蕉空间（Banana Space）为准**（见 [confirmed-terminology.md](confirmed-terminology.md)）；当前用户的显式要求优先级最高。
- **代数 `form` 的并行通行译法**：在双线性型、二次型、迹型等代数语境下，`form` 译为「**型**」或「**形式**」皆为通行译法（例如 `bilinear form` 有「双线性型 / 双线性形式」，`trace form` 有「迹型 / 迹形式」）；同一本书选定其一保持全书统一即可。微分形式、模形式、自守形式等则固定作「形式」。
- **英法默认约定差异**：法语 `positif` 为非负（$\ge 0$）、`strictement positif` 为严格正（$>0$），英语 `positive` 通常为严格正（$>0$）；Bourbaki 与代数几何中 `compact` 默认含 Hausdorff，`quasi-compact` 才仅指有限子覆盖；`countable` 是否包含有限集依原书定义。
- **长句重构与防碎句**：
  - 将英文长后置定语（`Let $X$ be a ... such that ... which satisfies ...`）拆为自然的中文流水复句（`设 $X$ 为……, 满足……, 使得……`），杜绝四五层「的」字嵌套；
  - 将英文被动语态（`it can be shown that`、`is defined to be`）转为中文无主/主动句（`可证`、`定义为`）；
  - 精炼绝不等于电报体碎句，保留「设、令、由……得、从而、故、进而、特别地」维持推理流；严禁擅自添加原文不存在的 AI 防御套话（「需要注意的是」「值得注意的是」「综上所述」）。
