"""Simulate a flat main.tex input list with configurable chapter and section counters."""
import argparse
from pathlib import Path
import json
import os
import re
import sys
import collections
from aux_labels import labels as aux_labels,plain_number

NUMBERED = {'equation', 'align', 'alignat', 'gather', 'multline',
            'eqnarray', 'flalign'}

# 「显示数学」环境：只有嵌套在它们里面才意味着“内层、不产生编号”。
# 注意 proof/theorem/definition 等是文本外壳，其内部的 equation 照常编号。
DISPLAY = NUMBERED | {
    'equation*', 'align*', 'alignat*', 'gather*', 'multline*', 'flalign*',
    'eqnarray*', 'displaylines', 'aligned', 'gathered', 'split', 'lines',
    'array', 'matrix', 'pmatrix', 'bmatrix', 'vmatrix', 'Vmatrix',
    'cases', 'smallmatrix', 'subarray',
} | {'['}

# 只关心这些命令的先后顺序。`\[` / `\]` 当做一个名叫 '[' 的伪环境（无编号）。
CMD = re.compile(r'\\chapterstar|\\chapter\*?|\\section|(?<!\\)\\\[|(?<!\\)\\\]|'
                 r'\\(begin|end)\s*\{([A-Za-z*]+)\}|'
                 r'\\setcounter\s*\{equation\}\s*\{(\d+)\}|'
                 r'\\refstepcounter\s*\{equation\}|'
                 r'\\paragraphtag\{([^}]+)\}')
CHAPLABEL = re.compile(r'\\label\s*\{chap:([^}]*)\}')
CHAPTER = re.compile(r'\\chapter\*?\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}')
SECTION = re.compile(r'\\section\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}')
LABEL = re.compile(r'\\label\{([^}]*)\}')
NOTAG = re.compile(r'\\(?:notag|nonumber)\b')
TAGRE = re.compile(r'\\tag\*?\s*\{')
# 手工编号：`\notag` 关闭自动编号后，用 \refstepcounter{equation} 步进计数器，
# 再用 \hfill(\theequation) 把编号推到末行右端（本项目对"段落式"公式的惯用手法）。
REFSTEP = re.compile(r'\\refstepcounter\s*\{\s*equation\s*\}')


BEGIN_PAT = re.compile(r'\\begin\s*\{[A-Za-z*]+\}')


def split_rows(body):
    """按**顶层** \\\\ 切分环境体。

    必须同时忽略：
      * {} 内部的 \\\\（如 \\text{a \\\\ b} 这种一般不会出现，但安全起见）
      * 嵌套环境（gathered/aligned/cases/...）内部的 \\\\
    典型反例：
        \\begin{equation}\\begin{gathered} A \\\\ B \\end{gathered}\\end{equation}
    这是**一个**编号公式，而不是两个。
    """
    rows, bdepth, edepth, cur, i = [], 0, 0, [], 0
    n = len(body)
    while i < n:
        c = body[i]
        if c == '\\':
            rest = body[i:i + 12]
            mb = re.match(r'\\begin\s*\{[A-Za-z*]+\}', body[i:])
            me = re.match(r'\\end\s*\{[A-Za-z*]+\}', body[i:])
            if mb:
                edepth += 1
                cur.append(mb.group(0))
                i += len(mb.group(0))
                continue
            if me:
                edepth -= 1
                cur.append(me.group(0))
                i += len(me.group(0))
                continue
            if i + 1 < n and body[i + 1] == '\\':
                if bdepth == 0 and edepth == 0:
                    rows.append(''.join(cur))
                    cur = []
                    i += 2
                    # 跳过可选的 \\[2pt] 之类
                    continue
                cur.append('\\\\')
                i += 2
                continue
            cur.append(body[i:i + 2])
            i += 2
            continue
        if c == '{':
            bdepth += 1
        elif c == '}':
            bdepth -= 1
        cur.append(c)
        i += 1
    if cur:
        rows.append(''.join(cur))
    return rows


def find_tag(row):
    """在行内找 \\tag{...}，支持一层嵌套花括号。"""
    m = TAGRE.search(row)
    if not m:
        return None
    i = m.end()
    depth = 1
    start = i
    while i < len(row) and depth:
        if row[i] == '{':
            depth += 1
        elif row[i] == '}':
            depth -= 1
        i += 1
    return row[start:i - 1].strip()


def row_kind(row):
    """判定一行的编号种类: 'skip' | ('tag', s) | 'auto'"""
    st = row.strip()
    if not st:
        return 'skip'
    if st.startswith('\\intertext'):
        return 'skip'
    if NOTAG.search(row):
        # \notag 但手工步进计数器 → 仍然消耗一个编号
        if REFSTEP.search(row):
            return 'auto'
        return 'skip'
    t = find_tag(row)
    if t is not None:
        return ('tag', t)
    return 'auto'


def main():
    global ROOT, STRUCT
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', type=Path, default=Path.cwd())
    ap.add_argument('--profile', type=Path, help='JSON macro aliases and reset policy')
    modes = ap.add_mutually_exclusive_group()
    modes.add_argument('--section')
    modes.add_argument('--displays')
    modes.add_argument('--compare', action='store_true')
    modes.add_argument('--check-aux', action='store_true')
    args = ap.parse_args()
    ROOT = args.root.resolve()
    MAIN = ROOT / 'main.tex'
    STRUCT = ROOT / '_orig_struct.json'
    config = json.loads(args.profile.read_text('utf-8-sig')) if args.profile else {}
    aliases = config.get('aliases', {})
    if any(not re.fullmatch('[A-Za-z]+', k) or v not in ('chapter','chapterstar','section','paragraphtag','lines')
           for k,v in aliases.items()):
        ap.error('invalid macro aliases')
    resets = set(config.get('reset', []))
    if not resets <= {'chapter', 'chapterstar', 'section'}:
        ap.error('unknown reset boundary')
    def normalize(text):
        text = re.sub(r'(?<!\\)%[^\n]*', '', text)
        return re.sub(r'\\([A-Za-z]+)|(?<=\{)([A-Za-z]+)(?=\})',
                      lambda m: ('\\'+aliases.get(m[1], m[1])) if m[1] else
                      ('lines' if aliases.get(m[2])=='lines' else m[2]), text)

    src = MAIN.read_text(encoding='utf-8-sig')
    src = normalize(src)
    files = re.findall(r'\\input\{([^}]*)\}', src)

    seq = []
    displays = []
    counter = 0
    chap = None
    sec = None

    for rel in files:
        path = rel if rel.endswith('.tex') else rel + '.tex'
        full = os.path.join(ROOT, path)
        if not os.path.isfile(full):
            ap.error(f"missing input: {full}")
        text = Path(full).read_text(encoding='utf-8-sig')

        text = normalize(text)
        stack = []          # [(env, body_start_pos, start_offset_in_text)]
        pos = 0
        for m in CMD.finditer(text):
            tok = m.group(0)
            if tok.startswith('\\paragraphtag'):
                record={'chap':chap,'sec':sec,'num':m.group(4),'kind':'tag',
                        'file':path,'line':text.count('\n',0,m.start())+1}
                lab=LABEL.match(text,m.end())
                if lab:record['label']=lab.group(1)
                seq.append(record)
                continue
            if tok.startswith('\\setcounter'):
                counter = int(m.group(3))
                continue
            if tok.startswith('\\refstepcounter'):
                if not stack:
                    counter += 1
                    record = {'chap':chap,'sec':sec,'num':str(counter),'kind':'auto',
                              'file':path,'line':text.count('\n',0,m.start())+1}
                    lab=LABEL.match(text,m.end())
                    if lab: record['label']=lab.group(1)
                    seq.append(record)
                continue
            if tok.startswith('\\chapterstar'):
                # 附录：自成一套编号域，标识取其后的 \label{chap:XXX}
                tail = text[m.start():m.end() + 300]
                mm = CHAPLABEL.search(tail)
                chap = mm.group(1) if mm else 'APPENDIX'
                sec = None
                counter = 0 if 'chapterstar' in resets else counter
                continue
            if tok.startswith('\\chapter'):
                # 按配置决定是否重置 equation 计数器
                mm = CHAPTER.search(text[m.start():m.end() + 200])
                if mm:
                    chap = mm.group(1).strip()
                    sec = None
                    counter = 0 if 'chapter' in resets else counter
                continue
            if tok.startswith('\\section'):
                mm = SECTION.search(text[m.start():m.end() + 200])
                if mm:
                    sec = mm.group(1).strip()
                    counter = 0 if 'section' in resets else counter
                continue
            kind, env = m.group(1), m.group(2)
            tok = m.group(0)
            if tok == '\\[':
                stack.append(('[', m.end()))
                continue
            if tok == '\\]':
                env, kind = '[', 'end'
            if kind == 'begin':
                if env in DISPLAY:
                    stack.append((env, m.end()))
            else:
                if env not in DISPLAY:
                    continue
                if not stack:
                    continue
                eenv, bstart = stack.pop()
                if eenv != env:
                    continue
                if not stack:
                    body = text[bstart:m.start()]
                    line = text.count('\n', 0, m.end()) + 1
                    if env in NUMBERED:
                        labs = LABEL.findall(body)
                        rows = split_rows(body)
                        kinds = [row_kind(r) for r in rows]
                        countable = [k for k in kinds if k != 'skip']
                        anynum = False
                        for idx, (r, k) in enumerate(zip(rows, kinds)):
                            if k == 'skip':
                                continue
                            anynum = True
                            if isinstance(k, tuple):
                                seq.append({'chap': chap, 'sec': sec,
                                            'num': k[1], 'kind': 'tag',
                                            'file': path, 'line': line})
                            else:
                                counter += 1
                                seq.append({'chap': chap, 'sec': sec,
                                            'num': str(counter), 'kind': 'auto',
                                            'file': path, 'line': line})
                            rl = LABEL.findall(r)
                            if rl:
                                seq[-1]['label'] = rl[0]
                            elif len(labs) == 1 and len(countable) == 1:
                                seq[-1]['label'] = labs[0]
                        displays.append({'chap': chap, 'sec': sec, 'file': path,
                                         'line': line, 'env': env,
                                         'numbered': anynum,
                                         'tex': ' '.join(body.split())[:90]})
                    else:
                        # 无编号显示式（\[..\]、 starred 环境、内层 aligned 等）
                        if env != '[' and env in {
                                'aligned', 'gathered', 'split', 'lines',
                                'array', 'matrix', 'pmatrix', 'bmatrix',
                                'vmatrix', 'Vmatrix', 'cases',
                                'smallmatrix', 'subarray'}:
                            continue
                        displays.append({'chap': chap, 'sec': sec, 'file': path,
                                         'line': line, 'env': env,
                                         'numbered': False,
                                         'tex': ' '.join(body.split())[:90]})

    with open(os.path.join(ROOT, '_ours_eqseq.json'), 'w', encoding='utf-8') as f:
        json.dump(seq, f, ensure_ascii=False, indent=1)
    with open(os.path.join(ROOT, '_ours_displays.json'), 'w', encoding='utf-8') as f:
        json.dump(displays, f, ensure_ascii=False, indent=1)

    fam = collections.OrderedDict()
    for s in seq:
        # 章首导言（尚无 \section）记为 <CHAP>.0
        k = '%s.%s' % (s['chap'], '0' if s['sec'] is None else s['sec'])
        fam.setdefault(k, []).append(s['num'])

    print('numbered equations simulated:', len(seq))
    print('display units simulated:', len(displays))
    print('sections:', len(fam))
    print()

    if args.displays:
        key = args.displays
        print('===== OUR displays in section %s =====' % key)
        for d in displays:
            k = '%s.%s' % (d['chap'], '0' if d['sec'] is None else d['sec'])
            if k == key:
                print('  %-4s %-12s %s:%-5d %s' %
                      ('NUM' if d['numbered'] else 'unn', d['env'],
                       os.path.basename(d['file']), d['line'], d['tex'][:80]))
        return

    if args.section:
        key = args.section
        for s in seq:
            k = '%s.%s' % (s['chap'], '0' if s['sec'] is None else s['sec'])
            if k == key:
                print('  %-6s %-30s %s:%d  %s' %
                      (s['num'], s.get('label', '-'),
                       os.path.basename(s['file']), s['line'], s['kind']))
        return

    if args.check_aux:
        check_aux(seq)
        return

    if args.compare:
        compare(fam)
        return

    for k, v in fam.items():
        print('  %-8s n=%-4d %s' % (k, len(v), v[:14]))


FW = str.maketrans('（）', '()')
JUNK = re.compile(r'[^\d\'ivxlcdm()]', re.I)
DIGITS = re.compile(r'^\d+$')
PRIMED = re.compile(r'^(\d+)(\'\'*|\'*)$')


def clean_orig(tags):
    """清洗原书 OCR 标签：全角括号、噪声、连写。"""
    out = []
    for t in tags:
        s = t.translate(FW).strip()
        s = s.strip('()').strip()
        s = JUNK.sub('', s)
        if not s:
            continue
        out.append(s)
    return out


def arabic(seq):
    return [x for x in seq if DIGITS.match(x)]


def compare(fam):
    with open(STRUCT, encoding='utf-8') as f:
        d = json.load(f)
    orig = collections.OrderedDict()
    for s in d['sections']:
        orig.setdefault(s['key'], [])
        orig[s['key']] += [t['num'] for t in s['tags']]

    rows = []
    for k, ours in fam.items():
        raw = orig.get(k)
        if raw is None:
            continue
        o = clean_orig(raw)
        oa, ou = arabic(o), arabic(ours)
        omax = max((int(x) for x in oa), default=0)
        umax = max((int(x) for x in ou), default=0)
        romans = [x for x in o if not DIGITS.match(x)]
        verdicts = []
        if romans:
            verdicts.append('ORIG-ROMAN %s' % romans)
        if omax > umax:
            verdicts.append('MISSING %d' % (omax - umax))
        elif umax > omax:
            verdicts.append('EXTRA %d' % (umax - omax))
        if not verdicts:
            # 数量若有差，多半是 OCR 漏检
            if len(oa) != len(ou):
                verdicts.append('OCR-HOLE? o=%d u=%d' % (len(oa), len(ou)))
            else:
                verdicts.append('OK')
        rows.append((k, len(o), omax, len(ours), umax, '; '.join(verdicts)))

    bad = [r for r in rows if r[5] != 'OK']
    print('%-9s %-6s %-6s %-6s %-6s %s' %
          ('key', 'o_n', 'o_max', 'u_n', 'u_max', 'verdict'))
    for r in bad:
        print('%-9s %-6d %-6d %-6d %-6d %s' % r)
    print()
    print('divergent:', len(bad), ' / compared:', len(rows))
    ok = len(rows) - len(bad)
    print('clean sections:', ok)


def check_aux(seq):
    r"""自检：把模拟出的 (label -> 编号) 与 main.aux 的渲染值逐一对照。

    只比较模拟结果中具有标签的公式；未标号或未解析的环境需要另行检查。
    """
    real={k:plain_number(v[0]) for k,v in aux_labels(os.path.join(ROOT,'main.aux')).items()}
    bad, checked = [], 0
    for s in seq:
        lb = s.get('label')
        if not lb:
            continue
        checked += 1
        want = s['num']
        got = real.get(lb, '<missing>')
        if want != got:
            bad.append((lb, want, got, os.path.basename(s['file']), s['line']))
    print('=== SELF-CHECK: simulated number vs main.aux ===')
    print('labelled equations checked:', checked)
    print('mismatches:', len(bad))
    for lb, want, got, f, ln in bad[:40]:
        print('   %-22s sim=%-6s aux=%-6s  %s:%d' % (lb, want, got, f, ln))
    if not checked:
        raise SystemExit('no labelled equations checked')
    if bad:
        sys.exit(1)


if __name__ == '__main__':
    main()
