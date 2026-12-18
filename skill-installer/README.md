# 通用技能安装与生命周期管理 / skill-installer

一个 **Agent 无关**的 GitHub 技能安装、检查、安全更新与回滚工具：兼容 Codex、Claude Code、Antigravity 及任何使用 `SKILL.md` 目录结构的 Agent 运行时。基于 OpenAI Apache-2.0 版 `skill-installer` 改造。

## 目标目录解析优先级

未显式指定 `--dest` 时，`scripts/paths.py` 按以下顺序选择技能根目录：

1. 环境变量 `SKILLS_HOME`
2. 环境变量 `CODEX_HOME/skills`（兼容 Codex）
3. `~/.agents/skills`（通用多 Agent 共享目录）

## 常用命令

```bash
# 列出仓库中的技能（默认 openai/skills 的 skills/.curated，可自定义任意仓库）
python scripts/list-skills.py --repo VesperaZephyr/agent-skills --path .

# 安装技能
python scripts/install-skill-from-github.py --repo owner/repo --path path/to/skill

# 检查远端更新与本地改动（不写盘）
python scripts/install-skill-from-github.py check --name skill-name --ref HEAD

# 安全更新（本地有改动时需加 --backup；默认不运行远端测试）
python scripts/install-skill-from-github.py update --name skill-name --backup

# 回滚到备份目录
python scripts/install-skill-from-github.py rollback --name skill-name --restore <backup-dir>
```

## 目录结构

```text
skill-installer/
├── SKILL.md                           技能主入口
├── README.md                          中文说明
├── NOTICE.md                          来源与改造说明
├── LICENSE.txt                        Apache-2.0 原文许可
├── agents/
│   └── openai.yaml                    可选：OpenAI/Codex UI 元数据
├── assets/
│   ├── skill-installer-small.svg      可选 UI 图标
│   └── skill-installer.png            可选 UI 图标
├── scripts/
│   ├── paths.py                       跨 Agent 默认技能目录解析
│   ├── github_utils.py                GitHub API 与认证令牌辅助
│   ├── list-skills.py                 列出远端技能并标注本地已安装项
│   ├── lifecycle.py                   暂存、.skill-source.json 溯源、备份/回滚、自检钩子
│   └── install-skill-from-github.py   安装 / check / update / rollback 主入口
└── tests/
    ├── test_lifecycle.py              生命周期与缓存隔离单元测试
    └── test_paths.py                  跨 Agent 目录解析与列表参数测试
```

## 运行单元测试

```bash
python -m unittest discover -s tests -v
```

## 许可

基于 Apache License 2.0（详见 `LICENSE.txt` 与 `NOTICE.md`）。
