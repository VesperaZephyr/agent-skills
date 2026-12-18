<!-- local-appendix: historical Windows client and shell observations only -->
# Windows build environment observations

These paths and shell behaviors describe one installation. Discover tools in the
current environment before applying a workaround. For portable steps see
[build-verify.md](build-verify.md).

## Windows example environment

Use [project-workflow.md](project-workflow.md) for current commands and acceptance. The observations below describe a particular WorkBuddy installation. Check the actual shell, paths, encoding and backends before applying workarounds. Respect the selected template build. The bundled v3.3 starter uses its own tools/build.sh full sequence.


- **bash coreutils availability is environment-dependent — PROBE, don't assume.** In some sessions
  the bundled Git Bash cannot run `ls`, `grep`, `head`, `od`, `tail`, `dirname` (`command not found`;
  shim prints `cd: null directory`). In others (observed repeatedly in this project, 2026-09) they all
  work, along with `wc`, `sort`, `uniq`, `date`, `time`, `cp`, `mv` and shell redirection.
  Probe once at the start with `date && ls -1 | head -1`; if it prints, the coreutils are usable —
  do **not** route work to PowerShell merely because the shim "might" be broken. Bash can always
  launch executables by absolute path (see "Running the pipeline from a script" below), which is
  often more reliable than PowerShell. Use the PowerShell tool only for genuine cmdlets /
  Windows-specific work.
- **PowerShell tool: stdout *does* work — two things garble it.** Re-tested 2026-09-30 on PS 5.1
  Desktop: `echo`, `Get-ChildItem`, `Test-Path`, `Get-Content -Encoding UTF8`, `-replace`,
  `Select-String`, `ConvertTo-Json`, `Get-Volume` (7), `Get-CimInstance`, `Get-WinEvent` and
  `Invoke-WebRequest` (HTTP 200) all returned correct output, reproducibly. What breaks a transcript:
  (a) `Invoke-WebRequest`'s **progress stream interleaves with stdout** and mangles it — set
  `$ProgressPreference='SilentlyContinue'` first; (b) any cmdlet that draws a progress bar does the
  same. If output still looks empty, fall back to
  `[System.IO.File]::WriteAllLines($path, $lines)` and read the file with the **Read** tool.
  Also: `cmd /c` is refused *by the PowerShell tool as well* ("cmd.exe cannot be used from the
  PowerShell tool"), so `2>nul` / `%VAR%` are unavailable in both shells.
- **PowerShell must never write this project's text files.** `[Console]::OutputEncoding` is `gb2312`;
  `Set-Content -Encoding Default` writes **GB2312 bytes** and `-Encoding UTF8` writes a **BOM**
  (`EF BB BF`) — either corrupts a UTF-8 `.tex`. The only safe form is
  `[IO.File]::WriteAllText($p, $s, [Text.UTF8Encoding]::new($false))` (no BOM; CRLF survives if `$s`
  contains it). Simplest rule: write text with the **Write/Edit** tool or with Python.
- Toolchains (TeX Live 2026): `D:\texlive\2026\bin\windows\xelatex.exe`, `...\biber.exe`.
- Managed Python `C:\Users\asus\.workbuddy\binaries\python\versions\3.13.12\python.exe` already has
  **PyMuPDF** (`import pymupdf`). Use it for precise page rendering + text extraction —
  for large 600+ page book PDFs, extracting/rendering specific target pages to PNG is vastly faster
  and avoids context limits.
- **Model vision capability branching (Read PNG vs text fallback)**:
  An outdated note in early logs claimed "Read cannot render PNGs". That was an artifact of the
  **authoring model being text-only**, which misdiagnosed its own lack of vision as a tool limitation.
  In reality, image viewing is a property of the **running model** (multimodal vs text-only):
  - **Multimodal vision model**: `Read` displays PNGs directly into the model's visual context.
    Use it for real visual verification of layouts, diagram arrows, and line-breaks.
  - **Text-only model**: `Read` returns `Content filtered` or `当前模型不支持图片`. In this case,
    fall back to geometry/text measurements and **clearly state to the user that direct visual
    verification was bypassed due to model modality limitations**.
- PowerShell 5.1: **no `&&`, no `||`, no ternary**. Chain with `;`.
- **Inline PowerShell commands containing `%` are refused by the security filter**, with
  `Error: Command blocked for security: cmd.exe %VAR% environment variable syntax is not PowerShell
  syntax`. It also trips on harmless Python string formatting like `"page%02d.png" % i`. Fix: write
  the script to a file with the **Write** tool, then run `& $py "$d\_script.py"` — do not inline it.
- TeX logs are not clean UTF-8. Decode for inspection with
  `[System.Text.Encoding]::GetEncoding(28591)`. Mojibake for CJK is expected and harmless —
  judge correctness from the rendered page image, not from log text. When *parsing* a log in Python,
  detect the encoding instead of hardcoding it: `raw[:2] in (b"\xff\xfe", b"\xfe\xff")` → `utf-16`,
  else `utf-8` (the log may be written by either PowerShell `Out-File -Encoding unicode` or a Python
  driver).
- **`cmd.exe` / `.bat` are hard-blocked** by the security filter (`Command blocked for security:
  cmd.exe cannot be used`), and a `.ps1` invoked as `& script.ps1` silently does nothing. A project's
  `latex.bat` is therefore unusable here — drive the build with a **Python script** (see below).
- **A background PowerShell task does not reliably honour `Set-Location`/`cd`.** Compute every path
  absolutely and pass `cwd=` to `subprocess.run`; never rely on the inherited working directory
  (symptom: the log file is deleted-then-never-rewritten and the build "fails" instantly).

### Do NOT pass `-output-directory` when the project path is non-ASCII

`xelatex -output-directory="D:\…\中文目录"` fails fatally before doing any work:

```
! I can't write on file `main.log'.
... putenv(TEXMF_OUTPUT_DIRECTORY=…) …
```

and returns non-zero with no PDF. TeX cannot handle the non-ASCII value in the environment
variable. **Fix: don't pass the flag at all.** Change the *working directory* instead
(`Set-Location $d` / `subprocess.run(..., cwd=$d)`); every tool then writes to cwd by default.

Independently of the non-ASCII failure, `-output-directory` is also a **silent-staleness trap**:
it redirects the PDF/aux/TOC to the given directory while the `bookmark`/`.out` write can land
elsewhere (or not happen), so the freshly written PDF embeds an **old bookmark tree** — the PDF and
`.aux` get new mtimes and only `.out` stays stale. Always build with cwd = project dir and no
`-output-directory` flag.

### Running the pipeline from a script: prefer the Bash tool over PowerShell

The claim "use PowerShell for every shell step" is too strong. The Bash tool *can* launch
executables by absolute path perfectly well — and in many sessions the **coreutils work too** (probe
first, as in the environment notes). A Python driver invoked as

```
"C:/Users/asus/.workbuddy/binaries/python/versions/3.13.12/python.exe" "D:/.../build_and_check.py"
```

is a **more reliable channel than PowerShell** for anything that touches text encoding.

**Which shell for what — decided by probe on 2026-09-30; the criteria are the encoding guarantees,
not taste:**

| task | use | why |
|---|---|---|
| the LaTeX toolchain (`xelatex` / `biber` / `texindy` / `splitindex`) | **Bash** | the project's `_build.sh` already pins PATH and the UTF-8 locale; `set -e` semantics |
| file enumeration / move / archive / bulk rename | **Bash** or **Python** | `os.replace()` is instant and reversible; `rm` hits a per-turn quota |
| reading & writing `.tex` / `.md` text | **Python**, or the **Write/Edit** tool | the *only* way to guarantee UTF-8-no-BOM **and** CRLF at once |
| wide regex sweeps over many files | **Bash `grep`** with the pattern **in a file**, or the **Grep** tool | inline patterns lose a backslash level to the shim |
| `.NET`, COM, Win32 object queries | **PowerShell** | its one genuinely irreplaceable niche |
| registry read/write | **Python `winreg`** — *not* PowerShell | can be JSON-dumped and replayed; `reg.exe` is blacklisted |
| event log | Bash `wevtutil`, or PowerShell `Get-WinEvent` | both verified working; `wevtutil` output is cleaner |
| disk / system inventory | **PowerShell** | `Get-Volume` / `Get-CimInstance` verified working (an older note claiming they silently return empty is **wrong**) |
| HTTP fetch | the **WebFetch** tool, then `curl` in Bash, then PowerShell | PS needs `$ProgressPreference='SilentlyContinue'` first |
| a script the user double-clicks | `.cmd` (CRLF) or `.ps1` (pure ASCII) | it is executed by *them*, not by a tool |

**Three hard rules that follow:**

1. **Never invoke `powershell.exe` from Bash** — the security filter refuses it
   ("Invoking PowerShell from Bash bypasses PowerShell security checks").
2. **Never write project text from PowerShell** (GB2312 / BOM, see "Environment facts").
3. **Re-probe capability instead of trusting a note.** Shell abilities in this sandbox have changed
   between sessions in *both* directions — `Get-Volume` used to return nothing and now works; the
   Bash shim used to lose coreutils and now usually has them. One probe line
   (`date && ls -1 | head -1` in Bash; `"$($PSVersionTable.PSVersion)"` plus one file listing in
   PowerShell) settles it in a second, and either can change *within* a session.
   And when a Bash command fails with **no output at all**, suspect an unset PATH first: without
   `export PATH=...` the shim's `ls`/`dirname` fail silently, so only the downstream `head` reports
   an error and the real cause is easy to miss.

**A ready-made driver ships with this skill: `scripts/build_and_check.py`.** Run
`python scripts/build_and_check.py <project_dir>` (defaults to cwd). Use [project-workflow.md](project-workflow.md) for current options. It runs three XeLaTeX passes and applicable backends, applies
the C locale to `texindy` only, counts every counter below (including both error patterns) and prints
the verdict, also writing `_build_report.txt`; it exits non-zero if anything is non-zero.

Writing your own instead: use the **Write** tool (never inline a `%`-containing command) and have it
call `subprocess.run([...], cwd=WD, capture_output=True)`. Decode output with
`(p.stdout or b"").decode("utf-8","replace")` — `texindy`'s output is not valid UTF-8 and a plain
`.decode()` raises `UnicodeDecodeError`, and `p.stdout is None` crashes naive code.

> **TRAP — a heredoc is `bash -c` in disguise: `python - <<'PY' … PY` also eats backslashes.**
> Quoting the delimiter (`<<'PY'`) stops *shell expansion*, but the Bash tool's own wrapper still
> strips a backslash level before python sees it, so a regex like `re.finditer(r'\\hypertarget\{…\}')`
> dies with `re.PatternError: bad escape \h at position 0`. The same heredoc run through a *script
> file* is fine. **Rule: anything containing a regex, a LaTeX macro, or a Windows path goes into a
> `.py` file written with the Write tool — never into `python -c` and never into a heredoc.**
>
> The same stripping makes a *correct* pattern test as broken: `printf '%s\n' 'X:^\\item'` echoes
> back `X:^\item`. If a grep you just proved right on disk returns 0 inline, this is why — put it in
> a file and re-run before changing the pattern. (Conversely, a pattern sitting in a real script file
> is delivered verbatim, which is how `grep -c '^ *\\item'` correctly counts 546 xindy entries whose
> `\item` lines are *indented*. A summary grep that silently reports `0` is worse than no summary at
> all.)


- `dirname`/`head`/`ls`/`wc`/`tail` are **broken** in the Bash tool. Use Python for all file work:
  `C:/Users/asus/.workbuddy/binaries/python/versions/3.13.12/python.exe`.
- TeX binaries live in `D:\texlive\2026\bin\windows\`.
- Preserve each source file's original line endings (many are CRLF); do not let an editor flip them.
- Deleting many temp files (`_cltest*`) can trip `SAFE_DELETE_BULK_CONFIRM_REQUIRED`; just re-issue
  the build instead of chaining a big delete.
