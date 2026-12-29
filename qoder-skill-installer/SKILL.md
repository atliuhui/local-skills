---
name: qoder-skill-installer
description: 管理本地 local-skills 仓库并将指定 Skill 安装到 Qoder 项目级 .qoder/skills 或用户级 ~/.qoder/skills，支持复制安装、目录联接、覆盖重装、卸载和列表查看。用户要求“把 skill 安装到 Qoder/当前项目/全局”“安装 obsidian-excalidraw”“卸载 Qoder skill”“查看本地 skills”时使用。
---

# Qoder Skill Installer

## Overview

把本地 Skill 仓库中的 Skill 安装到 Qoder 可识别的目录，避免手工复制或维护链接。

默认本地 Skill 仓库：

```text
C:\Users\atliu\spaces\Codespaces\local-skills
```

## Install Targets

| Scope | Target | 适用场景 |
|-------|--------|----------|
| `project`（默认） | `<项目根目录>/.qoder/skills/<skill-name>` | 仅当前项目使用 |
| `user` | `C:\Users\atliu\.qoder\skills\<skill-name>` | 所有项目可用 |

安装方式：

- `copy`（默认）：复制文件，适合共享或提交到项目仓库。
- `link`：Windows 下创建目录联接（junction），源目录修改实时生效；不适合提交到 Git 或跨机器共享。

## Workflow

1. 确认要安装的 Skill 名称。名称不明确时，先用 `--list` 查看本地仓库和已安装列表，不要猜测。
2. 确认安装范围：
   - 用户说“当前项目、项目目录、工作区”或未特别说明 → `--scope project`，并显式传入 `--project` 指向工作区根目录。
   - 用户说“全局、所有项目、用户级” → `--scope user`。
3. 确认安装方式：
   - 未特别说明 → 默认 `--mode copy`。
   - 用户要求“联动、同步修改、目录联接” → `--mode link`。提醒：`link` 安装不适合提交到 Git 或分享给他人。
4. 执行安装脚本。脚本会校验 `SKILL.md` 存在、frontmatter 中的 `name` 与目录名一致。
5. 向用户报告安装目标、安装方式和调用方式；提示刷新/重开会话后使用 `/<skill-name>` 调用。
6. 只有在用户明确要求时才卸载；卸载只删除目标安装目录，不会改本地 Skill 仓库。

## Commands

将 `<skill-dir>` 替换为本 skill 所在目录（本地仓库中即 `C:\Users\atliu\spaces\Codespaces\local-skills\qoder-skill-installer`）：

```bash
# 查看本地可用 Skill 与当前项目已安装 Skill
python "<skill-dir>/scripts/install_skill.py" --list --scope project --project "C:\Users\atliu\spaces\Workspaces\PetroChina\TechNext\labs\TechIntel"

# 安装到当前项目（默认 copy）
python "<skill-dir>/scripts/install_skill.py" obsidian-excalidraw --scope project --project "C:\Users\atliu\spaces\Workspaces\PetroChina\TechNext\labs\TechIntel"

# 以目录联接方式安装到当前项目
python "<skill-dir>/scripts/install_skill.py" obsidian-excalidraw --scope project --project "C:\Users\atliu\spaces\Workspaces\PetroChina\TechNext\labs\TechIntel" --mode link

# 安装到用户级目录（所有项目可用）
python "<skill-dir>/scripts/install_skill.py" obsidian-excalidraw --scope user

# 覆盖重装已有安装
python "<skill-dir>/scripts/install_skill.py" obsidian-excalidraw --scope project --project "C:\Users\atliu\spaces\Workspaces\PetroChina\TechNext\labs\TechIntel" --force

# 卸载
python "<skill-dir>/scripts/install_skill.py" obsidian-excalidraw --uninstall --scope project --project "C:\Users\atliu\spaces\Workspaces\PetroChina\TechNext\labs\TechIntel"

# 预览操作，不实际修改
python "<skill-dir>/scripts/install_skill.py" obsidian-excalidraw --scope project --project "C:\Users\atliu\spaces\Workspaces\PetroChina\TechNext\labs\TechIntel" --dry-run
```

如果本地 Skill 仓库路径不同，可通过 `--source "<path>"` 或环境变量 `LOCAL_SKILLS_ROOT` 指定。

## Safety Rules

- 安装源始终位于 `local-skills` 仓库；安装过程不会修改源目录。
- 默认不覆盖已有安装；覆盖必须由用户要求并显式使用 `--force`。
- 安装/卸载只允许操作目标 skills 根目录下的子目录，拒绝根目录本身和越界路径。
- 项目级安装时如果用户级存在同名 Skill，脚本会提示重复，避免混淆。
- 复制安装会忽略 `__pycache__`、`*.pyc` 和 `.git`。

## Resources

- 安装脚本：[scripts/install_skill.py](scripts/install_skill.py)
