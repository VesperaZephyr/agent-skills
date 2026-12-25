# 改写前后对照示例：AI 常见毛病 vs 现代数学讲义体

以下示例展示了大模型写中文数学笔记时最常出现的五种问题，以及按 `math-lecture-notes` 规范重构后的标准写法。

---

## 对照 1：电报体碎句 + 压缩梗概 $\to$ 分块可复算证明

### 改写前（典型 AI 压缩电报体）
> 由局部标准形，分歧点孤立，各纤维也离散。取目标坐标中的一个紧圆盘 $K$，$p^{-1}(K)$ 紧，故其中只含有限多个分歧点。因此 $B=p(R)$ 局部有限。每条纤维紧且离散，所以有限。真映射在这里是闭映射。特别地，$p(Y)$ 闭，又开，所以满射。

**问题诊断**：每十来字一个句号，切断推理链；“真映射在这里是闭映射”完全没证；全角中文标点。

### 改写后（标准数学讲义体）
```latex
\textbf{第一步 (闭离散性与闭映射性)}: 由局部标准形定理~\ref{def-thm:local-normal-form}, $p$ 的每个分歧点都是孤立的, 且每条纤维 $p^{-1}(x)$ 都是离散子集. 对任意 $x \in X$, 取 $x$ 的一个紧坐标圆盘邻域 $K$, 因 $p$ 是真映射故 $p^{-1}(K)$ 紧致. 紧集中的离散闭子集必有限, 由此知 $p^{-1}(K)$ 仅含有限多个分歧点, 从而 $B = p(R)$ 与 $K$ 交于有限集, 即 $B$ 在 $X$ 中闭离散; 同理每条纤维 $p^{-1}(x)$ 均有限.

进一步, 局部紧 Hausdorff 空间之间的真映射必为闭映射: 若 $F \subseteq Y$ 闭, 为证 $p(F)$ 在 $X$ 中闭, 只需证对每个紧邻域 $K \subseteq X$, $p(F) \cap K = p(F \cap p^{-1}(K))$ 为闭集; 而 $F \cap p^{-1}(K)$ 是紧集 $p^{-1}(K)$ 的闭子集因而紧致, 其像在 Hausdorff 空间 $X$ 中必闭. 特别地, $p(Y)$ 在 $X$ 中既闭又开 (推论~\ref{cor:holo-props}(2)), 由 $X$ 连通得 $p$ 为满射.
```

---

## 对照 2：散文化揉定理 $\to$ 模块化环境 + 清晰推导

### 改写前（把核心引理与定理揉进纯文本）
> 给定可逆矩阵 $T$，总能选常矩阵 $B$ 使 $e^{2\pi i B} = T$。事实上，每个 Jordan 块可写为 $\lambda(I+N)$，对数用级数写出，因为幂零所以有限项。现在若 $\Phi$ 具有自守因子 $T$，则 $\Phi = \Psi e^{Bu}$，因为两者乘同一个 $T$ 所以下降到去心圆盘。

**问题诊断**：矩阵对数引理与 Floquet 分解两个完全独立的结论被揉在同一自然段里，既无法被 `\ref` 引用，也没有交代 $e^L = \lambda(I+N)$ 为何严格成立（$(\log\lambda)I$ 与 $N$ 可交换）。

### 改写后（模块化拆分为 `lemma` + `proposition`）
```latex
\begin{lemma}[可逆矩阵的对数]\label{lem:matrix-log}
对任意 $T \in \GL(n, \CC)$, 存在矩阵 $B \in \Mat_{n \times n}(\CC)$ 使得 $e^{2\pi i B} = T$.
\end{lemma}

\begin{proof}
将 $T$ 相似化为 Jordan 标准形 $T = P J P^{-1}$, 只需对每个 Jordan 块构造对数即可. 设某 $m \times m$ Jordan 块为 $\lambda I + N_0$, 其中特征值 $\lambda \neq 0$, $N_0$ 为严格上三角幂零矩阵. 改写为 $\lambda(I + N)$ (其中 $N \coloneqq \lambda^{-1} N_0$ 满足 $N^m = 0$). 任选 $\log \lambda \in \CC$ 使 $e^{\log \lambda} = \lambda$, 定义
\[
	L \coloneqq (\log \lambda) I + \sum_{j=1}^{m-1} \frac{(-1)^{j-1}}{j} N^j.
\]
由于 $(\log \lambda) I$ 与 $N$ 交换且 $N^m = 0$, 矩阵指数的形式幂级数恒等式 $\exp\bigl(\sum_{j=1}^{m-1} \frac{(-1)^{j-1}}{j} N^j\bigr) = I + N$ 仅涉及有限项乘积因而严格成立, 故 $e^L = e^{\log \lambda}(I + N) = \lambda(I + N)$. 对各块拼成对数矩阵 $\widetilde{L}$, 令 $B \coloneqq \frac{1}{2\pi i} P \widetilde{L} P^{-1}$, 即有 $e^{2\pi i B} = T$.
\end{proof}
```

---

## 对照 3：科普套话 + 防御性废话 $\to$ 反例驱动动机

### 改写前
> 在数学分析中，完备性是一个极其重要的概念。需要注意的是，并不是所有空间都具有完备性，在没有完备性的情况下，许多看似显然的定理可能会失效，具体情况需要结合空间的性质仔细分析。下面我们来看一个例子，以加深对这一重要现象的理解。

### 改写后
```latex
显然联合有界必蕴含分别有界; 当至少一个因子空间完备时, 逆命题亦成立 (定理~\ref{thm:banach-steinhaus-bilinear}). 下例说明该完备性假设不可去掉.

\begin{example}[非完备空间上分别有界但非联合有界的双线性泛函]\label{ex:separately-not-jointly}
设 $c_{00}$ 为仅有有限项非零的标量序列空间, 配备上确界范数 $\|\xi\|_\infty \coloneqq \sup_n |\xi_n|$. 定义双线性泛函 $\mathcal{R} \colon c_{00} \times c_{00} \to \mathbb{K}$ 为 $\mathcal{R}(\xi, \eta) \coloneqq \sum_{n=1}^\infty n \xi_n \eta_n$. 对任意固定的 $\xi \in c_{00}$ (设 $n > N$ 时 $\xi_n = 0$), 有 $|\mathcal{R}(\xi, \eta)| \le \bigl(\sum_{n=1}^N n |\xi_n|\bigr) \|\eta\|_\infty$, 故 $\mathcal{R}$ 分别有界. 然而对标准基向量 $e_k \in c_{00}$ 有 $\|e_k\|_\infty = 1$ 但 $|\mathcal{R}(e_k, e_k)| = k \to \infty$, 故 $\mathcal{R}$ 不是联合有界的.
\end{example}
```

---

## 对照 4：英文原著直译 + 短句堆砌 $\to$ 地道中文复句与清晰模块

### 改写前（参考英文代数拓扑原著时的典型机翻腔）
> 依 (2), $d_g$ 是把 $\widetilde x_0$ 送到 $g$ 所代表的道路类的唯一覆盖态射. 其在任一道路类上的取值可由 (1) 的提升公式和道路拼接得到. 因而 $d_g\circ d_h=d_{gh}$, 且 $d_{g^{-1}}$ 为其逆. 又 $\pi^{-1}(x_0)$ 恰是 $G$ 的底集, 故 (2) 给出所述群同构. 在 $x_0$ 上的纤维由 $s\mapsto[s,\widetilde x_0]$ 识别为 $S$.

**问题诊断**：直译英文表达（“送到”“底集”“识别为”）；5 个孤立短句缺乏连贯推进；且未写出 $d_g \circ d_h = d_{gh}$ 的显式验证。

### 改写后（地道中文数学复句）
```latex
依 (2), 存在唯一的覆盖态射 $d_g \colon \widetilde{X} \to \widetilde{X}$ 使 $d_g(\widetilde{x}_0) = \widetilde{x}_0 \cdot g$. 对任意 $g, h \in G$, 由于 $d_g$ 为覆盖态射而在纤维上 $G$-等变, 有
\[
	(d_g \circ d_h)(\widetilde{x}_0) = d_g(\widetilde{x}_0 \cdot h) = d_g(\widetilde{x}_0) \cdot h = (\widetilde{x}_0 \cdot g) \cdot h = \widetilde{x}_0 \cdot (gh) = d_{gh}(\widetilde{x}_0),
\]
由提升唯一性即得 $d_g \circ d_h = d_{gh}$, 特别地 $d_{g^{-1}} = d_g^{-1}$, 故 $d_g \in \Aut_X(\widetilde{X})$. 又 $\widetilde{x}_0 \cdot g$ 遍历纤维 $\pi^{-1}(x_0)$ 中的全部元素, 结合 (2) 的双射性可知 $g \mapsto d_g$ 为群同构 $G \xrightarrow{\sim} \Aut_X(\widetilde{X})$.
```


## 隐蔽的学术防御

### 1. 把修正说清楚
- 原稿　严格来说, 准确地说, 这个映射只能在某种意义下看成嵌入.
- 改写　指数映射 $\exp \colon \mathbb C \to \mathbb C^\times$ 的导数处处非零, 故为局部双全纯映射. 由 $\exp(0) = \exp(2\pi i)$ 知它不是嵌入.

### 2. 用反例划清界限
- 原稿　这并不意味着我们可以简单地交换极限与积分, 不能简单地下结论.
- 改写　在 $[0, 1]$ 上令 $f_n \coloneqq n\mathbf{1}_{(0, 1/n)}$. 对每个固定的 $x$, 当 $n$ 充分大时 $f_n(x) = 0$, 而 $\int_0^1 f_n(x)\,dx = 1$. 因此积分的极限为 $1$, 极限函数的积分为 $0$.

### 3. 写出良定义的验证
- 原稿　这里不展开, 读者需自行验证诱导映射良定义.
- 改写　设 $T \colon V \to W$ 为线性映射, $U$ 为 $\ker T$ 的子空间. 若 $v + U = w + U$, 则 $v - w \in U$, 故 $Tv - Tw = T(v - w) = 0$. 于是 $v + U \mapsto Tv$ 与代表元的选取无关.

### 4. 找出所缺的条件
- 原稿　连续像仍闭仅为直觉, 在没有额外假设的情况下应谨慎理解.
- 改写　连续映射 $\exp \colon \mathbb R \to \mathbb R$ 将闭集 $\mathbb R$ 映为非闭集 $(0, \infty)$. 若定义域紧致且值域为 Hausdorff 空间, 则闭集紧致, 其连续像也紧致, 从而在值域中闭.

### 5. 在证明中核实除法的前提
- 原稿　两边约去 $x$. 为严谨起见, 这里还需注意零因子问题.
- 改写　由 $xy = xz$ 得 $x(y - z) = 0$. 因所给环为整环且 $x \ne 0$, 故 $y - z = 0$, 即 $y = z$.
