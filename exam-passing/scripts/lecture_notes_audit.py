#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
lecture_notes_audit.py - 期末复习讲义源码层静态验收 (跨科目通用, 仅需 Python 标准库)

检查项:
  1. 编码 (UTF-8 无 BOM) 与行尾 (CRLF / LF)
  2. 环境统计: 结论型环境, example 与 exercise 各自紧跟 solution 或 proof, 表格, 编号公式
  3. \label 重复与 \cref / \Cref / \ref / \eqref 未定义引用
  4. 题源标注覆盖率, example / exercise 中重复占用的出处
  5. 每个 exercise 是否紧跟完整 solution/proof (证明题用 proof, 求解题用 solution), 且全书不存在「练习提示」段 (硬规则)
  6. 语言红线 (正文禁用词, 全角标点, ASCII 双引号, Markdown 加粗);
     「必背」只允许作末章章名「必背公式与结论手册」, 章名之外仍报 banned-borderline
  7. 版式隐患 (斜杠误写为反斜杠, \label{eq:...} 位置, 提示框参数个数).
     斜杠规则按科目分流: /Cmd 一律 ERROR; /X_ 在 math 为 ERROR, 在 physics / chemistry
     判为比值记号 C_p/C_V, A/Q_1, R_1/R_2 只记 INFO (2026-11-29 修正误报)
  8. 导言区提示框硬编码标题 (信息项, 需人工确认文风)
  9. 复盘改造硬规则: 真题只标卷别未标教材出处 (exam-source),
     definition 内引入的术语未用 \textbf 标出 (term-bold)
  10. 直陈文体基准 (references/lecture_notes_voice.md): 元话语总起句 (voice-meta, WARN),
      编者复述 / 防御性提醒 / 解答末尾回顾 / 提示框密度 / 强制分页
     (voice-recap, voice-tail-recap, voice-defense,
      tip-density, forced-pagebreak, 均为 INFO). 这些码只用于定位, 清零不等于文体达标;
      既有成稿可 --ignore 放行, 问题仍保留在报告中.

退出码: 有 ERROR 返回 1; --strict 时存在 WARN 也返回 1; 否则返回 0。

用法:
  python lecture_notes_audit.py 讲义.tex
  python lecture_notes_audit.py 讲义.tex --strict --json audit.json
  python lecture_notes_audit.py 讲义.tex --eol lf --quiet
"""

import argparse
import bisect
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

CONCLUSION_ENVS = ("definition", "theorem", "proposition", "lemma", "corollary", "conclusion", "defprop", "defthm", "conceptex", "keyconclusion", "method")
PROBLEM_ENVS = ("example", "exercise")
ALL_ENVS = ("definition", "theorem", "proposition", "lemma", "corollary", "conclusion", "defprop", "defthm", "conceptex", "keyconclusion", "method",
            "example", "exercise", "solution", "proof", "remark",
            "tabularx", "equation", "align", "gather", "itemize", "enumerate")

# 明确的攻略腔 / 编纂说明体, 命中即错误 (检查范围为 \begin{document} 之后的正文)
BANNED_ERROR = (
    "本讲义", "本稿", "本册", "本节将", "本章将", "编写体例", "勘误",
    "易错点", "记忆要点", "审题技巧", "避坑指南", "避坑", "Pitfalls",
    "拿到题", "高频失分", "考试范围", "自编",
    "以下把", "下列提示", "考试主要", "答题规范", "考试时间", "时间分配",
    "先遮住", "了解即可", "操作模板", "必须闭卷", "失分点",
)
# 2026-11-15: 「需要注意 / 特别注意 / 建议 / 本章 / 本节 / 题型 / 套路 / 突破口 / 三步走」
# 从禁用与边界词表移出. 它们是正常中文学术写作词, 列入检查表会让 Agent 主动回避, 写成电报体.
# 「必背」已移出边界词表: 期末复习讲义末章章名「必背公式与结论手册」
# 由用户 2026-11-08 明确确认保留; 章名之外的用法在 check_language 里单独警告.
BANNED_WARN = ("解题技巧", "套路", "模板")

# 直陈文体基准 (references/lecture_notes_voice.md) 的高置信度定位码.
# 只收「删掉后不改变数学内容」的固定说法, 避免误伤; 词面清零不等于文体达标.
VOICE_META_WARN = (
    "下列两问", "下列三问", "下列四问", "以下两问", "以下三问",
    "两问依次", "三问依次", "两问分别", "三问分别",
)
VOICE_RECAP_INFO = (
    "这也表明", "这也说明", "此判断使用了", "需要作这一修正",
    "满足全部条件", "验证了上述", "由此也满足",
)
VOICE_DEFENSE_INFO = (
    "适用条件与前提", "如何验证", "两边非负, 平方等价",
    "使用题设的非退化条件", "还须由", "还需要由",
)
# voice §3.2: 解答 / 证明环境末尾的回顾性语句 (只定位, 判删/外移靠人工)
# 2026-11-15: 「由此可见 / 换句话说 / 也就是说 / 不难看出 / 值得注意的是 / 可见」等
# 正常衔接词全部移出; 只保留真正的机械复述与复验说法.
VOICE_TAIL_RECAP_RE = re.compile(
    r"可作校验|校验[:：]|经检验.*完全一致|与标准答案一致|"
    r"此判断使用了题设|满足全部条件|验证了上述|由此也满足|这也再次说明")

# 原生示意图 (voice §7.1): 位图引用是红线.
RASTER_EXT_RE = re.compile(
    r"\\includegraphics\s*(?:\[[^\]]*\])?\s*\{[^}]*\.(?:png|jpe?g|bmp|gif|tiff?|webp)\s*\}",
    re.I)

FULLWIDTH_ERROR = ("；", "：", "（", "）", "“", "”")
FULLWIDTH_WARN = ("、",)

# 斜杠后面直接跟一个多字母 LaTeX 命令名, 几乎必然是把反斜杠误写成斜杠.
# 刻意只收多字母命令: 单字母的 /N, /I, /F, /E, /Z 多为合法商群 / 扩域记号
# (G/N, R/I, E/F, G/Z(G)), 不做整类误报. 带下标的 /Z_p 另由下式捕获.
SUSPECT_SLASH_RE = re.compile(
    r"(?<!\\)/(?:"
    r"infty|alpha|beta|gamma|delta|varepsilon|theta|lambda|sigma|omega|Omega|"
    r"cdots|ldots|vdots|ddots|subseteq|supseteq|leqslant|geqslant|neq|equiv|sim|simeq|approx|propto|"
    r"oplus|otimes|times|cap|cup|land|lor|neg|forall|exists|varnothing|emptyset|"
    r"qquad|quad|to|mapsto|longmapsto|longrightarrow|Rightarrow|Leftrightarrow|"
    r"iso|cong|sum|prod|deg|partial|nabla|sqrt|frac|text|mathrm|mathbf|mathbb|"
    r"overline|underline|bar|hat|tilde|vec|gen|id|chart|Ker|Ima|normal|sgn|bmod|pmod|mid"
    r")\b"
)
# /Z_{pq}, /Q_p 之类: 商记号不会紧跟下标, 属于典型错字.
# 2026-11-29: 该式只在抽象代数语境成立. 物理里 C_p/C_V, A/Q_1, R_1/R_2, n_1/n_2
# 是标准比值记号, 一律判错会让 Agent 每章花掉大量 token 把 C_p/C_V 改写成 \dfrac.
# 现在按科目分流: math 仍报 ERROR, physics / chemistry / 自动识别为理科物理时降为 INFO.
SUSPECT_SLASH_SUB_RE = re.compile(r"(?<!\\)/(?:Q|Z|R|C|N|F)_")

# 高频数学/推导英文直译微动词与机翻腔 (大模型常先用英文思考再转中文)
PROSE_CALQUE_PATTERNS = (
    (re.compile(r"识别为"), "直译 'identify ... with ...'; 数学中文请改用 '等同于 / 视作 / 看作'"),
    (re.compile(r"我们写\s*(?:\\[\(\[]|\$|[A-Za-z])"), "直译 'we write ...'; 请改用 '记 / 令 / 写作 / 写下'"),
    (re.compile(r"湮没"), "机翻腔 'vanish'; 请改用 '为零 / 恒为零 / 消没 / 在无穷远处消失(消没)'"),
    (re.compile(r"(?:把|将)[^。\.\n]{1,28}(?<![传承输寄发推播])送到"), "直译 'send ... to ...'; 请改用 '映到 / 映为'"),
    (re.compile(r"保存(?:测度|均值|期望|内积|范数|定向|概率|结构|运算)"), "直译 'preserve'; 请改用 '保持'"),
    (re.compile(r"尊重(?:该|这个|此|其|乘法|加法|运算|结构|作用|群作用|度量|拓扑|关系|分次|滤过)"), "直译 'respect'; 请改用 '保持 / 与……相容'"),
    (re.compile(r"表现良好"), "直译 'well-behaved'; 请改用 '性质良好 / 良态'"),
    (re.compile(r"直到一个(?:同构|常数|符号|同伦|单位|标量)"), "直译 'up to'; 请改用 '在……意义下唯一 / 相差……'"),
    (re.compile(r"观察到"), "直译 'observe'; 数学推导通常用 '注意到'"),
    (re.compile(r"虐待记号|虐待符号"), "直译 'abuse of notation'; 请改用 '滥用记号'"),
    (re.compile(r"不损失一般性|没有一般性损失"), "直译 'w.l.o.g.'; 请改用 '不失一般性 / 不妨设'"),
)

# 数学科目外文人名音译检查 (仅在 subject == 'math' 时启用, 豁免物理教材通行译名如洛伦兹力/高斯定理)
MATH_EPONYMOUS_PATTERNS = (
    (
        re.compile(
            r"(?:阿贝尔|希尔伯特|巴拿赫|黎曼|欧几里得|诺特|阿廷|伽罗瓦|布尔|勒贝格|"
            r"傅里叶|拉普拉斯|柯西|欧拉|高斯|庞加莱|嘉当|雅可比|狄利克雷|费马|韦伊|"
            r"塞尔|德拉姆|博雷尔|拉格朗日|哈密顿|埃尔米特|厄米|莫尔斯|舒尔|魏尔斯特拉斯|"
            r"康托尔|豪斯多夫|乌雷松|蒂茨|里斯|弗雷歇|索伯列夫|施瓦茨|格林|斯托克斯|"
            r"闵可夫斯基|克罗内克|戴德金|霍普夫|格罗滕迪克|霍奇|弗罗贝尼乌斯|扎里斯基|"
            r"外尔|卡拉比|阿蒂亚|阿基米德)"
            r"(?:空间|群|环|域|模|层|簇|概形|流形|范畴|代数|定理|引理|命题|推论|猜想|"
            r"公式|方程|不等式|算子|矩阵|映射|变换|积分|测度|拓扑|度量|范数|序列|级数|"
            r"多项式|函数|分解|对偶|上同调|同调|纤维|丛|类|数|特征|结构|核|几何|赋值|"
            r"理想|整环|子群|自同构|同态|扩张|表示|谱|过程|问题|悖论|原理|判别法|条件|"
            r"形式|型|括号|导数|乘子|量|曲率|联络|示性数|指标|零点|基|展开|逼近|插值|"
            r"分布|法则|定律)"
        ),
        "数学专名请保留外文数学家姓氏不音译 (如 'Hilbert 空间', 'Banach 空间', 'Riesz 表示定理', 'Grothendieck 群', 'Hodge 猜想', 'Abel 群')",
    ),
    (re.compile(r"李(?:群|代数|括号|导数|环|超代数|子代数|双代数|理想)"), "数学专名请改用 'Lie 群 / Lie 代数 / Lie 括号 / Lie 导数'"),
    (re.compile(r"\bAbelian\s*(?:群|范畴|簇)"), "中文行文请用姓氏原形 'Abel 群 / Abel 范畴 / Abel 簇'"),
)

# 科目自动识别用的强特征词 (命中 >= 3 个不同词即判为物理; 抽代不会出现这些)
PHYS_SUBJECT_MARKERS = (
    "eV", "nm", "\\hbar", "\\text{ K}", "\\text{ J}", "\\text{ Pa}", "\\text{ mol}",
    "\\text{ Hz}", "光子", "波长", "折射率", "热力学", "电场", "磁场", "磁通",
    "熵", "量子", "能级", "干涉", "衍射", "偏振", "光电效应", "半波损失",
    "理想气体", "简谐", "驻波", "霍尔", "洛伦兹", "玻尔", "普朗克", "德布罗意",
)

# 计算机 / 工科系统类的强特征词 (408 四科通用). 命中 >= 3 个不同词判为 cs:
# 数学科目专属的直译微动词与外文人名音译检查不应套在算法 / 系统讲义上.
CS_SUBJECT_MARKERS = (
    "时间复杂度", "空间复杂度", "算法", "数据结构", "二叉树", "散列表", "哈夫曼",
    "进程", "线程", "信号量", "死锁", "页面置换", "虚拟内存", "inode", "文件描述符",
    "Cache", "指令流水线", "寻址方式", "补码", "浮点数", "总线", "中断",
    "路由", "拥塞控制", "滑动窗口", "子网掩码", "数据链路层", "传输层", "TCP", "UDP",
)

SOURCE_RE = re.compile(r"教材|作业|试卷|真题|课件|变式|压轴拓展|拔高综合|经典例题|热身|仿|卷|学年|习题|\bP\.?\s*\d+|\b\d{4}--\d{4}\b")
LABEL_RE = re.compile(r"\\label\{([^}]+)\}")
REF_RE = re.compile(r"\\(?:c|C)?ref\{([^}]+)\}|\\eqref\{([^}]+)\}|\\pageref\{([^}]+)\}")

EQUATION_ENVS = ("equation", "equation*", "align", "align*", "alignat", "alignat*",
                 "gather", "gather*", "multline", "multline*", "flalign", "flalign*")


class Issue(object):
    def __init__(self, level, code, message, line=None, detail=None):
        self.level = level          # ERROR / WARN / INFO
        self.code = code
        self.message = message
        self.line = line
        self.detail = detail

    def as_dict(self):
        return {"level": self.level, "code": self.code,
                "message": self.message, "line": self.line,
                "detail": self.detail}


class Auditor(object):
    def __init__(self, path, eol_mode="crlf", subject="auto", verified_assets=None):
        self.path = Path(path)
        self.eol_mode = eol_mode
        self.subject_arg = subject
        self.verified_assets = set(verified_assets or ())
        self.issues = []
        self.stats = {}
        raw = self.path.read_bytes()
        self.raw = raw
        self.bom = raw.startswith(b"\xef\xbb\xbf")
        crlf = raw.count(b"\r\n")
        lf = raw.count(b"\n")
        self.eol = "CRLF" if crlf > 0 else "LF"
        self.stats["bytes"] = len(raw)
        self.stats["crlf"] = crlf
        self.stats["lf"] = lf
        self.stats["bom"] = self.bom
        self.stats["eol"] = self.eol
        try:
            text = raw.decode("utf-8-sig" if self.bom else "utf-8")
        except UnicodeDecodeError as exc:
            raise SystemExit("无法按 UTF-8 解码: %s" % exc)
        self.text = text.replace("\r\n", "\n").replace("\r", "\n")
        self.line_starts = [0]
        for m in re.finditer("\n", self.text):
            self.line_starts.append(m.end())
        self.code = self._mask_comments(self.text)
        bpos = self.code.find(r"\begin{document}")
        self.body_start = bpos if bpos >= 0 else 0
        self.body = self.code[self.body_start:]
        self.preamble = self.code[:self.body_start]
        self.subject = self._detect_subject()

    def _detect_subject(self):
        """判定科目: 显式 --subject 优先, 否则按物理 / 计算机强特征词自动识别."""
        want = (self.subject_arg or "auto").strip().lower()
        if want != "auto":
            return want
        cs_hits = sum(1 for w in CS_SUBJECT_MARKERS if w in self.body)
        phys_hits = sum(1 for w in PHYS_SUBJECT_MARKERS if w in self.body)
        if cs_hits >= 3 and cs_hits >= phys_hits:
            return "cs"
        return "physics" if phys_hits >= 3 else "math"

    def line_of(self, pos):
        """绝对偏移量 -> 行号."""
        return bisect.bisect_right(self.line_starts, pos)

    def bl(self, pos):
        """正文 (self.body) 内相对偏移量 -> 行号."""
        return self.line_of(self.body_start + pos)

    def add(self, level, code, message, pos=None, detail=None):
        self.issues.append(Issue(level, code, message,
                                 self.line_of(pos) if pos is not None else None,
                                 detail))

    @staticmethod
    def _mask_comments(text):
        """把 % 注释内容替换为空格, 保持长度与行号不变 (忽略 \\% 转义)."""
        out = list(text)
        for m in re.finditer(r"(?m)(?<!\\)%[^\n]*", text):
            for i in range(m.start(), m.end()):
                out[i] = " "
        return "".join(out)

    def env_ranges(self, name, code=None):
        """返回同名环境的 (起点, 终点) 列表; 假定同类环境不嵌套."""
        code = self.code if code is None else code
        begins = [m.start() for m in re.finditer(r"\\begin\{" + re.escape(name) + r"\}", code)]
        ends = [m.end() for m in re.finditer(r"\\end\{" + re.escape(name) + r"\}", code)]
        if len(begins) != len(ends):
            self.add("ERROR", "env-unbalanced",
                     "环境 %s 的 begin/end 数量不等 (%d/%d)" % (name, len(begins), len(ends)))
        return list(zip(begins, ends))

    @staticmethod
    def optional_arg(code, pos):
        """读取 \begin{env} 之后的可选参数, 支持 [{...}] 与内部嵌套括号."""
        i = pos
        n = len(code)
        while i < n and code[i] in " \t\n":
            i += 1
        if i >= n or code[i] != "[":
            return None, i
        sq, br = 1, 0
        j = i + 1
        buf = []
        while j < n:
            c = code[j]
            if c == "\\" and j + 1 < n:
                buf.append(c)
                buf.append(code[j + 1])
                j += 2
                continue
            if c == "{":
                br += 1
            elif c == "}":
                br = max(0, br - 1)
            elif c == "[" and br == 0:
                sq += 1
            elif c == "]" and br == 0:
                sq -= 1
                if sq == 0:
                    break
            buf.append(c)
            j += 1
        return "".join(buf).strip(), j + 1

    @staticmethod
    def brace_groups(code, pos):
        """读取命令后连续的 {..} 参数组, 返回组内容列表."""
        groups = []
        i = pos
        n = len(code)
        while i < n:
            while i < n and code[i] in " \t\n":
                i += 1
            if i >= n or code[i] != "{":
                break
            j = i + 1
            depth = 1
            while j < n and depth:
                c = code[j]
                if c == "\\" and j + 1 < n:
                    j += 2
                    continue
                if c == "{":
                    depth += 1
                elif c == "}":
                    depth -= 1
                j += 1
            groups.append(code[i + 1:j - 1])
            i = j
        return groups

    def check_encoding(self):
        if self.bom:
            self.add("ERROR", "bom", "文件带 UTF-8 BOM")
        if self.stats["crlf"] and self.stats["lf"] != self.stats["crlf"]:
            self.add("WARN", "eol-mixed", "CRLF 与 LF 混用 (%d/%d)" %
                     (self.stats["crlf"], self.stats["lf"]))
        if self.eol_mode != "any":
            want = "CRLF" if self.eol_mode == "crlf" else "LF"
            if self.eol != want:
                self.add("WARN", "eol", "行尾为 %s, 期望 %s (可用 --eol 调整)" % (self.eol, want))
        try:
            self.raw.decode("ascii")
        except UnicodeDecodeError:
            pass

    def check_environments(self):
        counts = {}
        ranges = {}
        for name in ALL_ENVS:
            r = self.env_ranges(name)
            counts[name] = len(r)
            ranges[name] = r
        self.stats["env_counts"] = counts
        self.stats["conclusion_total"] = sum(counts[e] for e in CONCLUSION_ENVS)
        ex, sol, exe = counts["example"], counts["solution"], counts["exercise"]
        # 每个 example 与 exercise 之后都应紧跟 solution 或 proof
        # (证明结论用 proof, 求解/计算/构造用 solution; 按题目性质选用)
        sorted_env_begins = []
        for name in CONCLUSION_ENVS + PROBLEM_ENVS + ("solution", "proof"):
            for s, _e in ranges[name]:
                sorted_env_begins.append((s, name))
        sorted_env_begins.sort()
        unpaired = 0
        for name in PROBLEM_ENVS:
            for s, e in ranges[name]:
                nxt = next((item for item in sorted_env_begins if item[0] > e), None)
                if nxt is None or nxt[1] not in ("solution", "proof"):
                    unpaired += 1
                    self.add("ERROR", "problem-order",
                             "第 %d 行的 %s 之后不是 solution 或 proof (下一个环境: %s); "
                             "练习不得只在章末给提示" %
                             (self.line_of(s), name, nxt[1] if nxt else "无"), s)
        if unpaired:
            self.add("ERROR", "problem-solution",
                     "有 %d 道 example/exercise 未紧跟 solution 或 proof (共 example %d, exercise %d, solution %d, proof %d)" %
                     (unpaired, ex, exe, sol, counts["proof"]))
        self.stats["boxed"] = len(re.findall(r"\\boxed\{", self.code))
        self.stats["takeaway"] = len(re.findall(r"\\takeaway\b", self.code)) - \
                                 len(re.findall(r"\\newcommand\{\\takeaway\}", self.code))
        self.stats["examtip"] = len(re.findall(r"\\examtip\b", self.code)) - \
                                len(re.findall(r"\\newcommand\{\\examtip\}", self.code))

    def check_labels(self):
        labels = []
        label_pos = {}
        for m in LABEL_RE.finditer(self.code):
            k = m.group(1)
            labels.append(k)
            if k not in label_pos:
                label_pos[k] = m.start()
        # geofig 环境内部执行 \refstepcounter{geofig}\label{#1}, 将正文实例首参纳入已定义标签避免 \cref 误报
        for m in re.finditer(r"\\begin\{geofig\}\s*\{([^}]+)\}", self.body):
            k = m.group(1).strip()
            labels.append(k)
            pos = self.body_start + m.start()
            if k not in label_pos:
                label_pos[k] = pos
        dup = [k for k, v in Counter(labels).items() if v > 1]
        for k in dup:
            self.add("ERROR", "label-duplicate", "重复 label: %s" % k)

        sec_starts = [m.start() for m in re.finditer(r"\\(?:chapter|section|subsection)\*?\s*\{", self.code)]
        numbered_sec_starts = [m.start() for m in re.finditer(r"\\(?:chapter|section)\s*\{", self.code)]
        first_sec = numbered_sec_starts[0] if numbered_sec_starts else (sec_starts[0] if sec_starts else self.body_start)
        remark_ranges = self.env_ranges("remark")
        preview_re = re.compile(r"(?:后文|后面|详见|将在|下一节|下章|后节|见后|见第)")

        refs = set()
        forward_refs = 0
        for m in REF_RE.finditer(self.code):
            key = m.group(1) or m.group(2) or m.group(3)
            ref_pos = m.start()
            in_remark = any(s <= ref_pos < e for s, e in remark_ranges)
            ctx_before = self.code[max(self.body_start, ref_pos - 18):ref_pos]
            is_preview = bool(preview_re.search(ctx_before))
            for part in key.split(","):
                part = part.strip()
                if not part:
                    continue
                refs.add(part)
                if (part in label_pos and ref_pos >= first_sec and not in_remark
                        and not is_preview and sec_starts):
                    ref_sec = bisect.bisect_right(sec_starts, ref_pos)
                    def_sec = bisect.bisect_right(sec_starts, label_pos[part])
                    if ref_sec < def_sec:
                        forward_refs += 1
                        self.add("WARN", "forward-ref",
                                 "第 %d 行跨节前向引用 %s (定义于第 %d 行后文小节); "
                                 "核查是否违反前置依赖顺序 (先用后讲)" %
                                 (self.line_of(ref_pos), part, self.line_of(label_pos[part])),
                                 ref_pos)
        undefined = sorted(refs - set(labels))
        for k in undefined:
            self.add("ERROR", "ref-undefined", "未定义引用: %s" % k)
        self.stats["labels"] = len(labels)
        self.stats["label_duplicates"] = len(dup)
        self.stats["refs"] = len(refs)
        self.stats["undefined_refs"] = len(undefined)
        self.stats["forward_refs"] = forward_refs

    def env_optional_args(self):
        """返回 [(起点, 环境名, 可选参数, 终点)], 覆盖所有结论型与题目环境."""
        result = []
        for name in CONCLUSION_ENVS + PROBLEM_ENVS:
            for m in re.finditer(r"\\begin\{" + re.escape(name) + r"\}", self.code):
                arg, _ = self.optional_arg(self.code, m.end())
                end = self.code.find(r"\end{" + name + "}", m.end())
                result.append((m.start(), name, arg, end if end >= 0 else len(self.code)))
        return sorted(result)

    def env_label(self, start, end):
        m = LABEL_RE.search(self.code, start, end)
        return m.group(1) if m else None

    def check_sources(self):
        entries = self.env_optional_args()
        annotated = [x for x in entries if x[2] and SOURCE_RE.search(x[2])]
        problems = [x for x in entries if x[1] in PROBLEM_ENVS]
        problems_annotated = [x for x in problems if x[2] and SOURCE_RE.search(x[2])]
        self.stats["source_annotated"] = len(annotated)
        self.stats["source_envs"] = len(entries)
        self.stats["source_problems"] = len(problems)
        self.stats["source_problems_annotated"] = len(problems_annotated)
        for s, name, arg, _e in problems:
            if not (arg and SOURCE_RE.search(arg)):
                self.add("WARN", "source-missing",
                         "%s 未标注题源 (第 %d 行)" % (name, self.line_of(s)), s)
        # 例 / 练中重复出现的出处字符串
        seen = defaultdict(list)
        for s, name, arg, _e in problems:
            if arg and SOURCE_RE.search(arg):
                key = re.sub(r"\s+", "", arg)
                seen[key].append((self.line_of(s), name))
        dup = {k: v for k, v in seen.items() if len(v) > 1}
        for k, v in dup.items():
            examples = [x for x in v if x[1] == "example"]
            level = "WARN" if len(examples) > 1 else "INFO"
            self.add(level, "source-duplicate",
                     "出处被多处引用 (其中 example %d 处): %s" %
                     (len(examples), k[:70]),
                     detail="%s" % (v,))
        self.stats["source_duplicates"] = len(dup)
        self.stats["source_duplicate_examples"] = sum(
            1 for v in dup.values() if sum(1 for x in v if x[1] == "example") > 1)

    def check_provenance_and_terms(self):
        r"""复盘改造硬规则 (见 references/lecture_notes_revision.md §0).

        1. 真题若源自教材, 卷别与教材出处必须并列; 只写卷别会让课本原题
           看起来像新题, 也无法回教材核对题面. 确无原题的真题应补一个
           概念锚点 (教材 \S X 定义 X.Y), 因此本检查只看有无教材锚点,
           不要求一定有习题号.
        2. definition 与首次引入概念处的术语用 \textbf{} 标出.
        """
        exam_re = re.compile(r"20\d\d\s*[-–—]{1,2}\s*20\d\d")
        book_re = re.compile(r"教材|作业|\bP\.?\s*\d+")
        exam_only = []
        for s, name, arg, _e in self.env_optional_args():
            if arg and exam_re.search(arg) and not book_re.search(arg):
                exam_only.append((s, name, arg[:80]))
        for s, name, arg in exam_only:
            self.add("WARN", "exam-source",
                     "第 %d 行 %s 只标了试卷卷别, 未标教材出处: %s; "
                     "有原题补题号, 无原题补概念锚点, 不得虚构习题号" %
                     (self.line_of(s), name, arg), s)
        self.stats["exam_source_missing"] = len(exam_only)

        ranges = self.env_ranges("definition")
        no_bold = []
        for s, e in ranges:
            body = self.code[s:e]
            nl = body.find("\n")
            body = body[nl + 1:] if nl >= 0 else ""
            if not re.search(r"\\textbf\s*\{", body):
                no_bold.append(s)
        for s in no_bold:
            self.add("WARN", "term-bold",
                     "第 %d 行 definition 正文未见 \\textbf{}, "
                     "本节引入的术语应加粗标出" % self.line_of(s), s)
        self.stats["definition_total"] = len(ranges)
        self.stats["definition_without_bold"] = len(no_bold)

    @staticmethod
    def _next_content_line(lines, k):
        """跳过空行, 注释, \\label, 图块与旧稿残留 \\idea{}, 返回首个内容行下标."""
        n = len(lines)
        while k < n:
            t = lines[k].strip()
            if t == "" or t.startswith("%") or t.startswith(r"\label{"):
                k += 1
                continue
            if t.startswith(r"\begin{geofig}"):
                while k < n and not lines[k].strip().startswith(r"\end{geofig}"):
                    k += 1
                k += 1
                continue
            if t.startswith(r"\idea{"):
                depth = t.count("{") - t.count("}")
                k += 1
                while depth > 0 and k < n:
                    depth += lines[k].count("{") - lines[k].count("}")
                    k += 1
                continue
            break
        return k

    def check_exercise_solutions(self):
        """每道练习紧跟完整 solution 或 proof; 全书禁止「练习提示」段."""
        hint_re = re.compile(r"\\section\*\{[^}]*练习提示[^}]*\}")
        hints = list(hint_re.finditer(self.code))
        for m in hints:
            self.add("ERROR", "hint-section",
                     "第 %d 行存在「练习提示」段; 练习必须与例题一样紧跟完整 solution/proof, "
                     "不得把答案或提示集中到章末" % self.line_of(m.start()), m.start())
        self.stats["hint_sections"] = len(hints)
        ranges = self.env_ranges("exercise")
        paired = 0
        for s, e in ranges:
            tail = self.code[e:e + 800]
            tlines = tail.split("\n")
            k = self._next_content_line(tlines, 0)
            if k < len(tlines) and tlines[k].strip().startswith((r"\begin{solution}", r"\begin{proof}")):
                paired += 1
            else:
                self.add("ERROR", "exercise-solution",
                         "第 %d 行的 exercise 之后未紧跟 solution 或 proof" %
                         self.line_of(s), s)
        self.stats["exercise_solution_total"] = len(ranges)
        self.stats["exercise_solution_paired"] = paired

    def check_language(self):
        stats = {}
        for w in BANNED_ERROR:
            n = self.body.count(w)
            if n:
                hits = [self.bl(m.start())
                        for m in re.finditer(re.escape(w), self.body)]
                self.add("ERROR", "banned-word", "禁用词「%s」命中 %d 次, 行 %s" %
                         (w, n, hits[:8]))
                stats[w] = n
        for w in BANNED_WARN:
            n = self.body.count(w)
            if n:
                self.add("WARN", "banned-borderline", "边界词「%s」命中 %d 次, 请按科目判断" % (w, n))
                stats[w] = n
        # 「必背」只作为期末复习讲义末章章名放行; 其余用法仍按备考攻略腔警告.
        if "必背" in self.body:
            n_all = self.body.count("必背")
            n_title = sum(t.count("必背") for t in
                          re.findall(r"\\(?:chapter|section)\{([^}]*)\}", self.body))
            if n_all - n_title:
                self.add("WARN", "banned-borderline",
                         "边界词「必背」在章名之外命中 %d 次 (只允许作末章章名)" % (n_all - n_title))
        self.stats["banned_hits"] = stats
        for ch in FULLWIDTH_ERROR:
            n = self.body.count(ch)
            if n:
                self.add("ERROR", "fullwidth", "正文出现全角标点「%s」%d 次" % (ch, n))
        for ch in FULLWIDTH_WARN:
            n = self.body.count(ch)
            if n:
                self.add("INFO", "fullwidth-ideographic-comma",
                         "正文出现顿号「%s」%d 次 (规范允许中文并列词语中保留)" % (ch, n))
        # Program-language string delimiters and inline verbatim are literal data.
        prose = re.sub(
            r"\\begin\{(verbatim\*?|lstlisting|minted)\}[\s\S]*?\\end\{\1\}"
            r"|\\verb\*?(?P<delimiter>[^\sA-Za-z])[^\r\n]*?(?P=delimiter)",
            "", self.body,
        )
        n = prose.count('"')
        if n:
            self.add("ERROR", "ascii-quote",
                     "正文出现 ASCII 双引号 %d 处, XeLaTeX 中文下会都排成右引号" % n)
        n = len(re.findall(r"\*\*", self.body))
        if n:
            self.add("ERROR", "markdown-bold", "正文出现 Markdown 加粗标记 %d 处" % n)
        # 剥离数学环境与 verbatim (等长替换为占位符以保留精确行号) 后检查标点前置空格与裸 Unicode µ
        def _mask_span(m):
            return "".join("\n" if ch == "\n" else "X" for ch in m.group(0))

        prose_masked = re.sub(
            r"\\begin\{(?:verbatim\*?|lstlisting|minted|equation\*?|align\*?|alignat\*?|gather\*?|multline\*?|flalign\*?|tikzpicture|tabularx?)\}[\s\S]*?"
            r"\\end\{(?:verbatim\*?|lstlisting|minted|equation\*?|align\*?|alignat\*?|gather\*?|multline\*?|flalign\*?|tikzpicture|tabularx?)\}"
            r"|\\verb\*?(?P<delimiter>[^\sA-Za-z])[^\r\n]*?(?P=delimiter)"
            r"|\\\[[\s\S]*?\\\]|\\\([\s\S]*?\\\)|\$\$[\s\S]*?\$\$|\$(?:\\.|[^$\\\n])*\$",
            _mask_span, self.body,
        )
        sp_hits = [self.bl(m.start()) for m in re.finditer(r"(?:''|\)|[\u4e00-\u9fff])[ \t]+[,.;:?!]", prose_masked)]
        if sp_hits:
            self.add("WARN", "space-before-punct",
                     "标点前出现多余空格 %d 处 (行 %s)" % (len(sp_hits), sp_hits[:8]))
        micro_hits = list(re.finditer(r"[\u00b5\u03bc]", prose_masked))
        if micro_hits:
            self.add("WARN", "unicode-micro",
                     "正文非数学区出现裸 Unicode 微符号 %d 处 (建议改用 $\\mu\\mathrm{...}$)" % len(micro_hits))
        unit_hits = [self.bl(m.start()) for m in re.finditer(r"[\u2103\u2126\u03a9\u00c5\u212b\u00b0]", prose)]
        if unit_hits:
            self.add("WARN", "unicode-unit",
                     "正文出现裸 Unicode 单位/角度符号 (℃/Ω/Å/°) %d 处, 行 %s; "
                     "请改用 siunitx (\\qty/\\unit) 或 ^\\circ/\\Omega/\\text{...}" %
                     (len(unit_hits), unit_hits[:8]))
        circled_hits = [self.bl(m.start()) for m in re.finditer(r"[\u2460-\u2469]", prose)]
        if circled_hits:
            self.add("WARN", "unicode-circled-num",
                     "正文出现裸 Unicode 带圈数字 (①--⑩) %d 处, 行 %s; "
                     "XeLaTeX 默认字体缺字会静默丢失, 请改用 \\textcircled{\\scriptsize 1} 或自定义宏" %
                     (len(circled_hits), circled_hits[:8]))

    def check_layout(self):
        # 斜杠误写分两类, 严宽不同:
        #   a) /Cmd —— 斜杠后紧跟多字母 LaTeX 命令名, 任何科目都是把反斜杠敲成斜杠, ERROR
        #   b) /X_  —— 单字母 + 下标. 抽象代数的 /Z_{pq} 是商记号错字, 但物理的
        #              C_p/C_V, A/Q_1, R_1/R_2 是合法比值记号, 非 math 科目降为 INFO
        cmd_hits = list(SUSPECT_SLASH_RE.finditer(self.body))
        sub_hits = list(SUSPECT_SLASH_SUB_RE.finditer(self.body))
        ratio_exempt = self.subject != "math"
        for m in sorted(cmd_hits, key=lambda x: x.start()):
            snippet = self.body[max(0, m.start() - 45):m.start() + 45].replace("\n", " ")
            self.add("ERROR", "slash-typo",
                     "斜杠命令 %r (第 %d 行) 疑似把反斜杠误写成斜杠" %
                     (m.group(0), self.bl(m.start())),
                     self.body_start + m.start(), detail=snippet)
        for m in sorted(sub_hits, key=lambda x: x.start()):
            snippet = self.body[max(0, m.start() - 45):m.start() + 45].replace("\n", " ")
            if ratio_exempt:
                self.add("INFO", "slash-ratio-notation",
                         "比值记号 %r (第 %d 行) 判为合法, 科目 %s 豁免商记号规则" %
                         (m.group(0), self.bl(m.start()), self.subject),
                         self.body_start + m.start(), detail=snippet)
            else:
                self.add("ERROR", "slash-typo",
                         "斜杠命令 %r (第 %d 行) 疑似把反斜杠误写成斜杠" %
                         (m.group(0), self.bl(m.start())),
                         self.body_start + m.start(), detail=snippet)
        self.stats["slash_typos"] = sum(1 for i in self.issues if i.code == "slash-typo")
        self.stats["slash_ratio_notation"] = sum(1 for i in self.issues
                                                 if i.code == "slash-ratio-notation")
        # \label{eq:...} 必须位于编号公式环境内
        eq_ranges = []
        for name in EQUATION_ENVS:
            eq_ranges.extend(self.env_ranges(name))
        display_ranges = [(m.start(), m.end()) for m in
                          re.finditer(re.escape("\\[") + r"[\s\S]*?" + re.escape("\\]"), self.code)]
        outside = 0
        for m in re.finditer(r"\\label\{(eq:[^}]+)\}", self.code):
            pos = m.start()
            if any(s <= pos < e for s, e in eq_ranges):
                continue
            outside += 1
            where = "位于 \\[ ... \\] 显示公式中" if any(s <= pos < e for s, e in display_ranges) \
                else "不在编号公式环境内"
            if where.startswith("位于"):
                self.add("ERROR", "eq-label-display",
                         "%s 的 \\label 放在 \\[...\\] 中, cleveref 会串到定理计数器 (第 %d 行)" %
                         (m.group(1), self.line_of(pos)), pos)
            else:
                self.add("WARN", "eq-label-outside",
                         "%s 的 \\label %s (第 %d 行)" %
                         (m.group(1), where, self.line_of(pos)), pos)
        self.stats["eq_labels_outside_numbered_env"] = outside
        self.stats["equation_envs"] = len(eq_ranges)
        # 提示框参数个数
        for cmd in ("takeaway", "examtip"):
            decl = re.search(r"\\(?:re)?newcommand\{\\" + cmd + r"\}\[(\d+)\]", self.code)
            if not decl:
                continue
            arity = int(decl.group(1))
            calls = 0
            mismatch = 0
            for m in re.finditer(r"\\" + cmd + r"(?![a-zA-Z])", self.code):
                prefix = self.code[max(0, m.start() - 20):m.start()]
                if prefix.endswith(r"\newcommand{") or prefix.endswith(r"\renewcommand{"):
                    continue
                calls += 1
                got = len(self.brace_groups(self.code, m.end()))
                if got != arity:
                    mismatch += 1
                    self.add("ERROR", "tip-arity",
                             "\\%s 定义为 %d 参数, 第 %d 行调用传了 %d 个" %
                             (cmd, arity, self.line_of(m.start()), got), m.start())
            self.stats[cmd + "_calls"] = calls
            self.stats[cmd + "_arity_mismatch"] = mismatch
        # 导言区提示框硬编码标题: 检查攻略腔或防御性硬编码标题
        for m in re.finditer(r"\\textbf\{([^}]{0,60})\}", self.preamble):
            label = m.group(1)
            if any(w in label for w in ("适用条件与关键前提", "适用条件与前提")):
                self.add("WARN", "tip-label-defense",
                         "导言区提示框硬编码防御性标题「%s」; 应改为参数化具体标题" % label,
                         m.start())
            elif any(w in label for w in ("考点", "技巧", "易错", "记忆", "提示")):
                self.add("INFO", "tip-label",
                         "导言区提示框标题「%s」会显示在 PDF 中, 请确认符合规范 §3" % label,
                         m.start())
        # 章节名 (目录即考纲)
        titles = [m.group(1) for m in re.finditer(r"\\(?:chapter|section)\{([^}]*)\}", self.code)]
        self.stats["chapter_titles"] = [m.group(1) for m in re.finditer(r"\\chapter\{([^}]*)\}", self.code)]
        self.stats["section_count"] = len(titles)
        for m in re.finditer(r"\\(?:chapter|section)\{([^}]*)\}", self.code):
            if re.search(r"本讲义|知识点整理|以下|本章|编写", m.group(1)):
                self.add("WARN", "title-meta",
                         "章节标题含编纂说明体: %s" % m.group(1), m.start())

        # 页眉是否与定制标题同步 (如考研讲义仍残留「期末复习」)
        t_pos = self.preamble.find(r"\title{")
        if t_pos >= 0:
            t_groups = self.brace_groups(self.preamble, t_pos + len(r"\title") - 0)
            title_txt = t_groups[0] if t_groups else ""
            if title_txt and "[课程名]" not in title_txt and "期末复习" not in title_txt:
                if "期末复习" in re.findall(r"\\fancyhead[^\n]*", self.preamble).__repr__():
                    self.add("WARN", "stale-header",
                             "\\title 已定制但 \\fancyhead 仍残留「期末复习」, 请同步修改左右页眉")

        # method 框体完整性与防缩进错位
        for s, e in self.env_ranges("method"):
            _, after_opt = self.optional_arg(self.code, s + len(r"\begin{method}"))
            blk = self.code[after_opt:e - len(r"\end{method}")]
            stripped = re.sub(r"^\s*(?:\\label\{[^}]*\}\s*)*", "", blk)
            ln = self.line_of(s)
            if stripped.startswith(r"\begin{enumerate}"):
                self.add("WARN", "method-structure",
                         "第 %d 行 method 框开头直接接 enumerate (会与标题同行错位), 请先写 \\textbf{适用特征}: ..." % ln, s)
            elif "适用特征" not in blk or "常见变形" not in blk:
                missing = [k for k in ("适用特征", "常见变形") if k not in blk]
                self.add("WARN", "method-structure",
                         "第 %d 行 method 框缺少 %s (按 spec §1.2 应含「适用特征 + 步骤 + 常见变形」)" % (ln, "与".join(missing)), s)

        # tasks 列宽与选项宽度匹配
        for m in re.finditer(r"\\begin\{tasks\}\((\d+)\)([\s\S]*?)\\end\{tasks\}", self.body):
            cols = int(m.group(1))
            opts = [o.strip() for o in re.split(r"\\task\b", m.group(2))[1:]]
            max_len = 0
            for o in opts:
                plain = re.sub(r"\$[^$]*\$|\\[a-zA-Z]+\s*|\{|\}|\\,", "", o)
                max_len = max(max_len, len(plain.strip()))
            if (cols >= 4 and max_len > 12) or (cols == 2 and max_len > 28):
                self.add("WARN", "tasks-cramped",
                         "第 %d 行 tasks(%d) 最长选项约 %d 字符, 建议改用更少列数以免多行挤碎" %
                         (self.bl(m.start()), cols, max_len), self.body_start + m.start())

        # 题干中的 I. II. III. 组合项未用 enumerate
        for name in PROBLEM_ENVS:
            for s, e in self.env_ranges(name):
                blk = self.code[s:e]
                if "I." in blk and "II." in blk and r"\begin{enumerate}" not in blk:
                    self.add("WARN", "bare-roman-items",
                             "第 %d 行 %s 含 I./II. 组合项但未使用 \\begin{enumerate}[I.], 排印会黏连成一行" %
                             (self.line_of(s), name), s)

        # 连续 keyconclusion 堆叠无正文过渡
        for m in re.finditer(r"\\end\{keyconclusion\}\s*\\begin\{keyconclusion\}", self.body):
            self.add("WARN", "consecutive-boxes",
                     "第 %d 行连续堆叠两块 keyconclusion 且中间无正文过渡" % self.bl(m.start()),
                     self.body_start + m.start())

        # 空 \boxed{} 残留 (会在正文中渲染成空方框 □)
        for m in re.finditer(r"\\boxed\s*\{\s*\}", self.body):
            self.add("ERROR", "empty-boxed",
                     "第 %d 行存在空 \\boxed{} (正文中会印成空方框), 请填入最终式或改用文字描述" % self.bl(m.start()),
                     self.body_start + m.start())

        # 手写中文前缀 + \ref 与目标环境类型不一致 (如 定理 \ref{key:...})
        ref_prefix_map = {
            "定义": {"definition"},
            "定理": {"theorem"},
            "命题": {"proposition"},
            "引理": {"lemma"},
            "推论": {"corollary"},
            "结论": {"conclusion"},
            "定义-命题": {"defprop"},
            "定义-定理": {"defthm"},
            "核心结论": {"keyconclusion"},
            "标准方法": {"method"},
            "例题": {"example"},
            "例": {"conceptex", "example"},
            "练习": {"exercise"},
            "题": {"example", "exercise"},
        }
        label_to_env = {}
        for env in ALL_ENVS:
            for s, e in self.env_ranges(env):
                _, after_opt = self.optional_arg(self.code, s + len("\\begin{" + env + "}"))
                head = self.code[after_opt:e]
                nested = head.find(r"\begin{")
                if nested >= 0:
                    head = head[:nested]
                lm = re.search(r"\\label\{([^}]+)\}", head)
                if lm:
                    label_to_env[lm.group(1).strip()] = env
        prefix_re = re.compile(
            r"(定义-命题|定义-定理|核心结论|标准方法|例题|定义|定理|命题|引理|推论|结论|例|练习|题)\s*~?\\ref\{([^}]+)\}"
        )
        for m in prefix_re.finditer(self.body):
            prefix, lbl = m.group(1), m.group(2).strip()
            env = label_to_env.get(lbl)
            if env and env not in ref_prefix_map[prefix]:
                self.add("WARN", "manual-ref-prefix",
                         "第 %d 行手写「%s \\ref{%s}」与目标环境 %s 不一致, 建议改用 \\cref{%s}" %
                         (self.bl(m.start()), prefix, lbl, env, lbl),
                         self.body_start + m.start())

        # tabularx / xltabular 中 \hsize=k\hsize 系数和必须等于 X 列数
        for m in re.finditer(r"\\begin\{(tabularx|xltabular)\}", self.body):
            groups = self.brace_groups(self.body, m.end())
            if len(groups) < 2:
                continue
            colspec = groups[1]
            # 展开一次 *{n}{...} 重复列定义
            def _expand_star(spec):
                out = []
                i = 0
                n = len(spec)
                while i < n:
                    if spec[i] == "*" and i + 1 < n:
                        sg = self.brace_groups(spec, i + 1)
                        if len(sg) >= 2 and sg[0].strip().isdigit():
                            out.append(sg[1] * int(sg[0].strip()))
                            # 跳过 *{n}{...}
                            j = i + 1
                            for _ in range(2):
                                while j < n and spec[j] in " \t\n":
                                    j += 1
                                if j < n and spec[j] == "{":
                                    d = 1
                                    j += 1
                                    while j < n and d:
                                        if spec[j] == "\\" and j + 1 < n:
                                            j += 2
                                            continue
                                        if spec[j] == "{":
                                            d += 1
                                        elif spec[j] == "}":
                                            d -= 1
                                        j += 1
                            i = j
                            continue
                    out.append(spec[i])
                    i += 1
                return "".join(out)
            expanded = _expand_star(colspec)
            hsize_vals = [float(x) for x in re.findall(r"\\hsize\s*=\s*([0-9]*\.?[0-9]+)\s*\\hsize", expanded)]
            if not hsize_vals:
                continue
            # 去掉花括号内部内容后统计顶层 X 列数
            top = []
            depth = 0
            i = 0
            while i < len(expanded):
                c = expanded[i]
                if c == "\\" and i + 1 < len(expanded):
                    i += 2
                    continue
                if c == "{":
                    depth += 1
                elif c == "}":
                    depth = max(0, depth - 1)
                elif depth == 0:
                    top.append(c)
                i += 1
            x_cols = "".join(top).count("X")
            if x_cols > 0 and abs(sum(hsize_vals) - x_cols) > 0.02:
                self.add("WARN", "tabularx-hsize-sum",
                         "第 %d 行 %s 的 \\hsize 系数和为 %.2f, 与 X 列数 (%d) 不一致, 会导致表宽错位" %
                         (self.bl(m.start()), m.group(1), sum(hsize_vals), x_cols),
                         self.body_start + m.start())

        # voice §3.4: 提醒非显然构造处避免含混跳步
        hw_re = re.compile(r"(取使[^，。.\n]{0,20}等号成立|适当选取常数|\(在[^，。.\n]{0,12}有界时\))")
        for env in ("solution", "proof"):
            for s, e in self.env_ranges(env):
                blk = self.code[s:e]
                for m in hw_re.finditer(blk):
                    self.add("INFO", "handwave-construction",
                             "第 %d 行 %s 含含混构造措辞「%s」; 按 voice §3.4 建议显式写出辅助对象与常数" %
                             (self.line_of(s + m.start()), env, m.group(0)), s + m.start())

    def check_voice(self):
        """直陈文体基准 (references/lecture_notes_voice.md §9): 词面只定位, 达标靠连读一章."""
        stats = {}
        for w in VOICE_META_WARN:
            n = self.body.count(w)
            if n:
                hits = [self.bl(m.start())
                        for m in re.finditer(re.escape(w), self.body)]
                self.add("WARN", "voice-meta",
                         "元话语总起句「%s」命中 %d 次, 行 %s; 按 voice §6 改为数学引入句或直接列 enumerate" %
                         (w, n, hits[:8]))
                stats[w] = n
        for w in VOICE_RECAP_INFO:
            n = self.body.count(w)
            if n:
                hits = [self.bl(m.start())
                        for m in re.finditer(re.escape(w), self.body)]
                self.add("INFO", "voice-recap",
                         "编者复述 / 复验「%s」命中 %d 次, 行 %s; 按 voice §2, §4 整句删或前移到该步" %
                         (w, n, hits[:8]))
                stats[w] = n
        n = len(re.findall(r"同一个[^，。；\n]{0,24}解决了[^，。；\n]{0,12}两问", self.body))
        if n:
            self.add("INFO", "voice-recap",
                     "「同一个...解决了...两问」式编者点评命中 %d 次" % n)
            stats["recap-pattern"] = n
        # voice §3.2 解答环境的收尾边界: 环境末 3 行内的回顾句只作定位
        tail_hits = []
        for m in re.finditer(r"(?m)^\\end\{(?:solution|proof)\}\s*$", self.code):
            end_line = self.line_of(m.start())
            start = self.line_starts[max(0, end_line - 4)]
            for lm in re.finditer(r"[^\n]*[\u4e00-\u9fff][^\n]*", self.code[start:m.start()]):
                if VOICE_TAIL_RECAP_RE.search(lm.group(0)):
                    tail_hits.append(self.line_of(start + lm.start()))
        if tail_hits:
            self.add("INFO", "voice-tail-recap",
                     "解答 / 证明环境末尾 %d 行含回顾性语句, 行 %s; 按 voice §3.2 默认删, "
                     "含实质新信息者移到环境外 (只定位, 不判达标)" %
                     (len(tail_hits), tail_hits[:8]))
        stats["tail-recap"] = len(tail_hits)
        for w in VOICE_DEFENSE_INFO:
            n = self.body.count(w)
            if n:
                self.add("INFO", "voice-defense",
                         "防御性提醒措辞「%s」命中 %d 次; 前提按 voice §4 一次原则处理" % (w, n))
                stats[w] = n
        # 空节检查: \section{...} 到下一个 \section / \chapter / \end{document} 之间仅有空白或 \label
        sec_pat = re.compile(r"\\(?:chapter|section)\{([^}]*)\}|\\end\{document\}")
        sec_matches = list(sec_pat.finditer(self.body))
        empty_secs = []
        for idx, m in enumerate(sec_matches):
            if not m.group(0).startswith(r"\section{"):
                continue
            nxt_start = sec_matches[idx + 1].start() if idx + 1 < len(sec_matches) else len(self.body)
            chunk = self.body[m.end():nxt_start]
            chunk_clean = re.sub(r"\\label\{[^}]*\}", "", chunk).strip()
            if not chunk_clean:
                empty_secs.append((self.bl(m.start()), m.group(1)))
                self.add("WARN", "empty-section",
                         "第 %d 行空节「%s」无任何正文内容 (疑似漏写或仅留注释占位)" %
                         (self.bl(m.start()), m.group(1)), self.body_start + m.start())
        self.stats["empty_sections"] = len(empty_secs)

        # 重点与标准方法检查: 知识点 (keyconclusion) 与解题程序 (method) 并重 (spec §1.2)
        tips = self.stats.get("takeaway", 0) + self.stats.get("examtip", 0)
        key_concls = self.stats.get("env_counts", {}).get("keyconclusion", 0)
        methods = self.stats.get("env_counts", {}).get("method", 0)
        self.stats["key_conclusions"] = key_concls
        self.stats["methods"] = methods
        secs = self.stats.get("section_count", 0)
        ec = self.stats.get("env_counts", {})
        math_theory_anchors = sum(ec.get(k, 0) for k in ("theorem", "defprop", "defthm", "proposition"))
        if secs >= 3 and key_concls == 0 and tips == 0 and not (self.subject == "math" and math_theory_anchors >= 3):
            self.add("INFO", "key-emphasis",
                     r"全篇共 %d 节但未见 keyconclusion 高光框与记忆卡; "
                     r"按 spec §1.2 为每节核心结论配显性标注 (只提示, 不判不达标)" % secs)
        if secs >= 4 and methods == 0:
            self.add("INFO", "method-missing",
                     "全篇共 %d 节但未见 method 标准方法框; "
                     "按 spec §1.2 建议为高频可直接套步骤的题型提炼 method 程序并配变式练习" % secs)
        # 电报体信号: 连续 3 行及以上以 \textbf{短标签}: 开头
        tele_re = re.compile(r"^\s*(?:\\item\s+)?\\textbf\{[^}]{1,20}\}\s*[:：]")
        run_start, run_len = None, 0
        tele_blocks = []
        body_lines = self.body.split("\n")
        for idx, line in enumerate(body_lines):
            if tele_re.match(line):
                if run_len == 0:
                    run_start = idx
                run_len += 1
            else:
                if run_len >= 3:
                    tele_blocks.append((self.line_of(self.body_start) + run_start, run_len))
                run_len = 0
        if run_len >= 3:
            tele_blocks.append((self.line_of(self.body_start) + run_start, run_len))
        if tele_blocks:
            self.add("INFO", "telegraphic-list",
                     "疑似电报体「标签: 内容」连续出现 %d 处 (%s); "
                     "按 spec §3.1 核查是否应改写为完整叙述句" %
                     (len(tele_blocks), ", ".join("L%d(%d行)" % b for b in tele_blocks[:6])))
        self.stats["telegraphic_blocks"] = len(tele_blocks)
        cp = len(re.findall(r"\\clearpage\b", self.body))
        if secs >= 3 and cp >= secs:
            self.add("INFO", "forced-pagebreak",
                     "正文强制分页 %d 处 / 章 %d 个; 按 voice §7 优先连续排版并逐页查孤儿空白页" % (cp, secs))
        # 2026-11-11 裁决: 思路框已从跨科目规范移除; 旧稿残留只定位, 提示删除而非迁移
        leftover = len(re.findall(r"\\idea\s*\{", self.code))
        if leftover:
            self.add("INFO", "idea-residue",
                     "仍有 %d 处 \\idea 思路框残留; 按 2026-11-11 裁决删除 "
                     "(思路写进解答首句或题面之后的自然衔接, 不用独立色块), 不要补回" % leftover)
        self.stats["idea_blocks"] = leftover
        # voice §7.1 双轨矢量图: 位图引用是红线 (允许原生 TikZ/pgfplots 与脚本导出的矢量 PDF)
        for m in RASTER_EXT_RE.finditer(self.code):
            asset = re.search(r"\{([^{}]+)\}\s*$", m.group(0))
            if asset and str((self.path.resolve().parent/asset.group(1)).resolve()) in self.verified_assets:
                self.add("INFO", "verified-source-crop", "Verified original crop: "+asset.group(1),m.start())
                continue
            self.add("WARN", "raster-graphic",
                     "第 %d 行引用位图 %s; 按 voice §7.1 改用原生 TikZ / pgfplots 或脚本导出的矢量 PDF 图" %
                     (self.line_of(m.start()), m.group(0)[:60]), m.start())
        self.stats["vector_figures"] = len(re.findall(r"\\begin\{(?:figure|geofig)\}", self.body))
        self.stats["tikz_pictures"] = len(re.findall(r"\\begin\s*\{tikzpicture\}", self.body))
        self.stats["voice_hits"] = stats

        # 分章密度检查: 防止第 1-2 章精写而后续多子节章退化成轻量草稿
        for idx, m in enumerate(sec_matches):
            if not m.group(0).startswith(r"\section{"):
                continue
            title = m.group(1)
            if re.search(r"必背|手册|目录", title):
                continue
            nxt_start = sec_matches[idx + 1].start() if idx + 1 < len(sec_matches) else len(self.body)
            chunk = self.body[m.end():nxt_start]
            subsecs = len(re.findall(r"\\subsection\{", chunk))
            if subsecs >= 3:
                probs_n = len(re.findall(r"\\begin\{(?:example|exercise)\}", chunk))
                anchor_pat = (
                    r"\\begin\{(?:keyconclusion|theorem|defprop|defthm|proposition)\}"
                    if self.subject == "math"
                    else r"\\begin\{keyconclusion\}"
                )
                kc_n = len(re.findall(anchor_pat, chunk))
                if probs_n < 2 or kc_n == 0:
                    self.add("WARN", "chapter-density",
                             "第 %d 行章「%s」含 %d 个小节但仅 %d 题 / %d 核心结论, 疑似未展开的轻量草稿" %
                             (self.bl(m.start()), title, subsecs, probs_n, kc_n), self.body_start + m.start())

        total_probs = self.stats["env_counts"].get("example", 0) + self.stats["env_counts"].get("exercise", 0)
        if total_probs >= 5 and self.stats["boxed"] == 0:
            self.add("INFO", "boxed-missing",
                     "全书共 %d 题但未见 \\boxed{}, 关键最终答案建议加框突出" % total_probs)
        tasks_n = len(re.findall(r"\\begin\{tasks\}", self.body))
        if self.subject == "cs" and total_probs >= 10 and tasks_n == total_probs:
            self.add("INFO", "cs-problem-mix",
                     "全书 %d 题全部带 tasks 选项, 未见非选择综合应用大题, 请核对大题分值覆盖" % total_probs)

        # 小节闭环检查: 防止在真题驱动下把考频较低的考点节写空心 (缺 keyconclusion/method 或全定性选择题)
        for idx, m in enumerate(sec_matches):
            if not m.group(0).startswith(r"\section{"):
                continue
            title = m.group(1)
            if re.search(r"必背|手册|目录|压轴|拓展|题源|速查|常量|第二定律|可逆性", title):
                continue
            nxt_start = sec_matches[idx + 1].start() if idx + 1 < len(sec_matches) else len(self.body)
            chunk = self.body[m.end():nxt_start]
            sec_probs = len(re.findall(r"\\begin\{(?:example|exercise)\}", chunk))
            sec_anchor_pat = (
                r"\\begin\{(?:keyconclusion|theorem|defprop|defthm|proposition)\}"
                if self.subject == "math"
                else r"\\begin\{keyconclusion\}"
            )
            sec_kc = len(re.findall(sec_anchor_pat, chunk))
            sec_meth = len(re.findall(r"\\begin\{method\}", chunk))
            sec_tasks = len(re.findall(r"\\begin\{tasks\}", chunk))
            if sec_probs >= 2 and sec_kc == 0 and sec_meth == 0:
                self.add("WARN", "section-missing-anchor",
                         "第 %d 行小节「%s」含 %d 题但既无 keyconclusion 也无 method 框, "
                         "按 spec §1.2/§2.1 应补齐核心结论或标准方法锚点" %
                         (self.bl(m.start()), title, sec_probs), self.body_start + m.start())
            if self.subject in ("physics", "math", "chemistry") and sec_probs >= 3 and sec_tasks >= sec_probs and sec_meth == 0:
                self.add("WARN", "section-choice-only",
                         "第 %d 行小节「%s」%d 题全部为选择题且缺少 method 框, "
                         "请对照作业册/习题集核查是否遗漏定量计算题型" %
                         (self.bl(m.start()), title, sec_probs), self.body_start + m.start())

        # 数学/推导英文直译微动词与机翻腔检查 (全科目 WARN; 物理/化学豁免实验常规动词「观察到」)
        calque_hits = 0
        for pat, advice in PROSE_CALQUE_PATTERNS:
            if pat.pattern == "观察到" and self.subject in ("physics", "chemistry"):
                continue
            for m in pat.finditer(self.body):
                calque_hits += 1
                self.add(
                    "WARN",
                    "prose-calque",
                    "疑似英文直译腔 %r (%s)" % (m.group(0), advice),
                    self.body_start + m.start(),
                    self.body[max(0, m.start() - 12): m.end() + 18].replace("\n", " "),
                )
        self.stats["prose_calques"] = calque_hits

        # 外文数学家人名音译检查 (仅数学科目启用; 物理/化学豁免)
        ep_hits = 0
        if self.subject == "math":
            for pat, advice in MATH_EPONYMOUS_PATTERNS:
                for m in pat.finditer(self.body):
                    ep_hits += 1
                    self.add(
                        "WARN",
                        "eponymous-transliteration",
                        "数学专名音译了外文姓氏 %r (%s)" % (m.group(0), advice),
                        self.body_start + m.start(),
                        self.body[max(0, m.start() - 12): m.end() + 18].replace("\n", " "),
                    )
        self.stats["eponymous_transliterations"] = ep_hits

    def check_bookmarks_and_qed(self):
        # PDF 书签检查: 加载 hyperref 时建议搭配 bookmark + \bookmarksetup, 且不在 \hypersetup 重复传 bookmarks=
        has_hyperref = bool(re.search(r"\\usepackage(?:\[[^\]]*\])?\{[^}]*\bhyperref\b[^}]*\}", self.preamble))
        has_bookmark = bool(re.search(r"\\usepackage(?:\[[^\]]*\])?\{[^}]*\bbookmark\b[^}]*\}", self.preamble))
        if has_hyperref and not has_bookmark:
            self.add("WARN", "missing-bookmark",
                     r"导言区已加载 hyperref 但未加载 bookmark; 建议添加 \usepackage{bookmark} "
                     r"与 \bookmarksetup{open=true, openlevel=2, numbered=true} 生成带编号 PDF 书签 (spec §4)")
        if has_bookmark:
            for m in re.finditer(r"\\hypersetup\s*\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}", self.preamble, re.S):
                if re.search(r"\bbookmarks\s*=", m.group(1)):
                    self.add("WARN", "hypersetup-bookmarks-dup",
                             r"已加载 bookmark 宏包时勿在 \hypersetup 内重复设置 bookmarks=... "
                             r"(会触发 hyperref 警告), 改用 \bookmarksetup{open=true, openlevel=2, numbered=true}",
                             m.start())

        # 证毕符号同行收口检查: solution/proof 以行间公式、列表或居中图结尾时须加 \qedhere
        orphan_qed = []
        end_re = re.compile(r"\\end\{(solution|proof)\}")
        closing_tags = (
            r"\]", r"\end{enumerate}", r"\end{itemize}",
            r"\end{align*}", r"\end{aligned}", r"\end{equation*}",
        )
        for m in end_re.finditer(self.body):
            before = self.body[:m.start()].rstrip()
            if not before:
                continue
            prev_lines = before.split("\n")
            prev = prev_lines[-1].strip()
            needs_qedhere = False
            if prev.endswith(r"\]") or prev in closing_tags:
                k = len(prev_lines) - 1
                found_qed = False
                while k >= 0:
                    ln_txt = prev_lines[k].strip()
                    if r"\qedhere" in ln_txt:
                        found_qed = True
                        break
                    if not ln_txt or ln_txt in closing_tags or ln_txt.endswith(r"\]"):
                        k -= 1
                        continue
                    break
                if not found_qed:
                    needs_qedhere = True
            elif prev == r"\end{center}" and r"\qedhere" not in before[-200:]:
                needs_qedhere = True
            if needs_qedhere:
                ln = self.bl(m.start())
                orphan_qed.append(ln)
                self.add("WARN", "orphan-qed",
                         r"第 %d 行 \end{%s} 前以行间公式/列表/居中图结尾但缺少 \qedhere, "
                         r"可能导致证毕符号单独换行或跨页 (spec §4)" % (ln, m.group(1)),
                         self.body_start + m.start())
        self.stats["orphan_qed"] = len(orphan_qed)

    def run(self):
        self.check_encoding()
        self.check_environments()
        self.check_labels()
        self.check_sources()
        self.check_provenance_and_terms()
        self.check_exercise_solutions()
        self.check_language()
        self.check_layout()
        self.check_voice()
        self.check_bookmarks_and_qed()
        return self.issues, self.stats

    def report(self, quiet=False):
        c = Counter(i.level for i in self.issues)
        lines = []
        lines.append("=== 期末复习讲义静态验收 ===")
        lines.append("文件: %s" % self.path)
        lines.append("编码: %s%s | 行尾 %s (%d/%d) | %d bytes" %
                     ("UTF-8 ", "带 BOM" if self.bom else "无 BOM", self.eol,
                      self.stats["crlf"], self.stats["lf"], self.stats["bytes"]))
        ec = self.stats["env_counts"]
        lines.append("结构: 结论型环境 %d (核心结论 %d, 标准方法 %d) | 记忆卡 %d | example %d / solution %d | exercise %d | proof %d | "
                     "tabularx %d | equation %d | boxed %d" %
                     (self.stats["conclusion_total"], ec.get("keyconclusion", 0), ec.get("method", 0),
                      self.stats.get("takeaway", 0) + self.stats.get("examtip", 0),
                      ec["example"], ec["solution"],
                      ec["exercise"], ec["proof"], ec["tabularx"], ec["equation"],
                      self.stats["boxed"]))
        lines.append("科目: %s (%s) | 斜杠误写 %d | 比值记号豁免 %d" %
                     (self.subject,
                      "指定" if (self.subject_arg or "auto") != "auto" else "自动识别",
                      self.stats.get("slash_typos", 0),
                      self.stats.get("slash_ratio_notation", 0)))
        lines.append("引用: label %d | 重复 %d | 引用 %d | 未定义 %d" %
                     (self.stats["labels"], self.stats["label_duplicates"],
                      self.stats["refs"], self.stats["undefined_refs"]))
        lines.append("题源: 环境 %d 中标注 %d | 例题/练习 %d 中标注 %d | 重复出处 %d" %
                     (self.stats["source_envs"], self.stats["source_annotated"],
                      self.stats["source_problems"], self.stats["source_problems_annotated"],
                      self.stats["source_duplicates"]))
        lines.append("练习解答: %d/%d 道 exercise 紧跟 solution/proof | 练习提示段 %d 处 (应为 0)" %
                     (self.stats["exercise_solution_paired"],
                      self.stats["exercise_solution_total"],
                      self.stats["hint_sections"]))
        lines.append("复盘改造: 只标卷别未标教材 %d 处 | definition 未加粗术语 %d/%d" %
                     (self.stats["exam_source_missing"],
                      self.stats["definition_without_bold"],
                      self.stats["definition_total"]))
        lines.append("图示: 思路框残留 %d | 图容器 %d | TikZ 图块 %d | 位图引用警告 %d" %
                     (self.stats.get("idea_blocks", 0),
                      self.stats.get("vector_figures", 0),
                      self.stats.get("tikz_pictures", 0),
                      sum(1 for i in self.issues if i.code == "raster-graphic")))
        lines.append("结论: ERROR %d / WARN %d / INFO %d" %
                     (c["ERROR"], c["WARN"], c["INFO"]))
        lines.append("")
        if not quiet or c["ERROR"] or c["WARN"]:
            for level in ("ERROR", "WARN", "INFO"):
                group = [i for i in self.issues if i.level == level]
                if not group:
                    continue
                if quiet and level == "INFO":
                    continue
                lines.append("--- %s (%d) ---" % (level, len(group)))
                for i in group[:60]:
                    loc = ("L%d " % i.line) if i.line else ""
                    lines.append("  [%s] %s%s%s" %
                                 (i.code, loc, i.message,
                                  ("  | " + i.detail) if i.detail and level != "INFO" else ""))
                if len(group) > 60:
                    lines.append("  ... 另有 %d 条" % (len(group) - 60))
        lines.append("")
        lines.append("语言红线检查范围为 \\begin{document} 之后的正文; "
                     "导言区宏定义中可见的提示框标题以 INFO 列出, 需人工确认.")
        lines.append("本工具不检查编译错误, PDF 断行与数学内容; "
                     "请配合 lecture_notes_build.py 与渲染抽样 (见 lecture_notes_workflow.md §5).")
        return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="期末复习讲义源码层静态验收 (跨科目通用)")
    ap.add_argument("tex", help="待检查的 .tex 文件")
    ap.add_argument("--json", dest="json_out", help="把完整结果写成 JSON")
    ap.add_argument("--strict", action="store_true", help="存在 WARN 时也返回非零退出码")
    ap.add_argument("--ignore", action="append", default=[], metavar="CODE",
                    help="人工复核后放行的检查码, 可重复; 问题仍会出现在报告中")
    ap.add_argument("--quiet", action="store_true", help="只输出汇总与 ERROR/WARN")
    ap.add_argument("--eol", choices=("crlf", "lf", "any"), default="crlf",
                    help="期望的行尾格式 (默认 crlf; Linux 项目可用 lf)")
    ap.add_argument("--subject", choices=("auto", "math", "physics", "chemistry", "cs"),
                    default="auto",
                    help="科目, 决定斜杠比值记号、数学直译微动词与人名音译等规则宽严 (默认 auto 自动识别)")
    ap.add_argument("--figure-ledger", help="Recheck source/target figure evidence; accept exact proven original crops only")
    ap.add_argument("--figure-dpi", type=int, default=220, help="Same DPI as preparation/check")
    args = ap.parse_args()
    if not Path(args.tex).is_file():
        raise SystemExit("文件不存在: %s" % args.tex)
    if "raster-graphic" in args.ignore:
        ap.error("Do not blanket ignore raster-graphic; use --figure-ledger for verified source crops")
    assets=set()
    if args.figure_ledger:
        try:
            from figure_fidelity_audit import verified_crop_assets
            assets=verified_crop_assets(Path(args.figure_ledger),args.figure_dpi)
        except Exception as exc:
            raise SystemExit("Figure ledger failed: "+str(exc))
    a = Auditor(args.tex, args.eol, args.subject, assets)
    issues, stats = a.run()
    print(a.report(args.quiet))
    if args.json_out:
        payload = {"file": str(Path(args.tex).resolve()),
                   "summary": {k: v for k, v in stats.items()
                               if k not in ("env_counts", "chapter_titles", "banned_hits")},
                   "env_counts": stats["env_counts"],
                   "chapter_titles": stats["chapter_titles"],
                   "banned_hits": stats["banned_hits"],
                   "issues": [i.as_dict() for i in issues]}
        Path(args.json_out).write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                                       encoding="utf-8")
        print("JSON 已写入: %s" % args.json_out)
    ignored = set(args.ignore)
    if ignored:
        print("已复核并放行: %s (问题仍列于报告)" % ", ".join(sorted(ignored)))
    active = [i for i in issues if i.code not in ignored]
    c = Counter(i.level for i in active)
    if c["ERROR"] or (args.strict and c["WARN"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
