# 通用技能创建与审计 / skill-creator

一个 **Agent 无关**的技能创建、维护与工程门禁工具：兼容 Codex、Claude Code、Antigravity 以及任何支持 `SKILL.md` 的 Agent 运行时。它基于 OpenAI Apache-2.0 版 `skill-creator` 改造，将默认目录解析、`agents/openai.yaml` 与文案去绑定，并内置严格静态校验与多技能套件漂移检查。

## 目录解析优先级

未显式指定 `--path` 时，`scripts/init_skill.py` 按以下顺序选择目标目录：

1. 环境变量 `SKILLS_HOME`
2. 环境变量 `CODEX_HOME/skills`（兼容 Codex）
3. `~/.agents/skills`（通用多 Agent 共享目录）

## 常用命令

```bash
# 初始化通用技能（默认不生成 agents/openai.yaml，仅在需要时加 --with-openai-yaml）
python scripts/init_skill.py my-skill --resources scripts,references

# 基础校验（仅需 PyYAML）
python scripts/quick_validate.py <skill-dir>

# 严格工程校验（另需 markdown-it-py）
python scripts/quick_validate.py --strict <skill-dir>

# 多技能套件检查（跨技能重复/漂移、废弃名、可选信任测试）
python scripts/audit_skill_suite.py --suite <skills-root> --only skill-a skill-b --run-tests
```

## 目录结构

```text
skill-creator/
├── SKILL.md                           技能主入口
├── README.md                          中文说明
├── NOTICE.md                          来源与改造说明
├── license.txt                        Apache-2.0 原文许可
├── agents/
│   └── openai.yaml                    可选：OpenAI/Codex UI 元数据
├── assets/
│   ├── skill-creator-small.svg        可选 UI 图标
│   └── skill-creator.png              可选 UI 图标
├── references/
│   └── openai_yaml.md                 可选：openai.yaml 字段参考
├── scripts/
│   ├── init_skill.py                  初始化技能骨架（UTF-8 + LF）
│   ├── generate_openai_yaml.py        可选：生成 agents/openai.yaml
│   ├── quick_validate.py              基础校验与 --strict 入口
│   ├── skill_audit.py                 严格静态检查（断链/EOL/YAML 控制字符/本机路径/遗留资源）
│   └── audit_skill_suite.py           跨技能套件审计（SHA-256 漂移/废弃引用/可选 unittest）
└── tests/
    ├── test_audit.py                  校验与套件审计单元测试
    └── test_init_skill.py             初始化器与默认目录解析单元测试
```

## 运行单元测试

```bash
python -m unittest discover -s tests -v
```

## 许可

基于 Apache License 2.0（详见 `license.txt` 与 `NOTICE.md`）。
