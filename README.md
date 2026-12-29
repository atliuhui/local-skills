# local-skills

本地维护的 Qoder Skill 仓库。每个子目录是一个独立 Skill，目录名与 `SKILL.md` frontmatter 中的 `name` 一致；说明文档随目录存放，脚本只使用 Python 标准库，不引入第三方依赖。

## Skills

| Skill | 用途 | 入口 |
|-------|------|------|
| [qoder-skill-installer](qoder-skill-installer/SKILL.md) | 查看本地 Skill，并将 Skill 安装、覆盖或卸载到项目级或用户级目录 | `scripts/install_skill.py` |
| [obsidian-excalidraw](obsidian-excalidraw/SKILL.md) | 生成扁平化商务信息图风格的 Obsidian Excalidraw 图 | `scripts/excalidraw_kit.py`、`configs/style.ini` |
| [glossary-naming](glossary-naming/SKILL.md) | 基于目标项目的 `glossary/words.csv` 与 `glossary/glossary.csv`，将中文业务术语拆词并生成五种标准命名 | `scripts/resolve_names.py`、`scripts/preview_glossary.py` |

### qoder-skill-installer

默认安装范围为项目级 `<项目根目录>/.qoder/skills/<skill-name>`，安装方式默认为 `copy`；`--mode link` 创建目录联接，源目录修改实时生效。卸载只删除安装目录，不改本仓库。

```bash
python qoder-skill-installer/scripts/install_skill.py --list --scope project --project "<项目根目录>"
python qoder-skill-installer/scripts/install_skill.py obsidian-excalidraw --scope project --project "<项目根目录>"
python qoder-skill-installer/scripts/install_skill.py obsidian-excalidraw --scope project --project "<项目根目录>" --mode link
python qoder-skill-installer/scripts/install_skill.py obsidian-excalidraw --uninstall --scope project --project "<项目根目录>"
```

### obsidian-excalidraw

样式数值与说明都放在 [obsidian-excalidraw/configs/style.ini](obsidian-excalidraw/configs/style.ini)，每个值上方用 `#` 注释说明含义，`excalidraw_kit.py` 通过标准库 `configparser` 读取。默认输出 Obsidian `.md`，也支持标准 `.excalidraw` 文件，并在保存前运行 `validate()` 校验。详细用法见 [obsidian-excalidraw/SKILL.md](obsidian-excalidraw/SKILL.md)。

### glossary-naming

在目标项目根目录执行，词表随目标项目版本管理，不存放在 skill 目录内：

```bash
python <skill-dir>/scripts/resolve_names.py "指标词条" "查重报告" "预期成果"
python <skill-dir>/scripts/preview_glossary.py
python <skill-dir>/scripts/preview_glossary.py --columns snake_case,camel_case --sort snake_case
```

`resolve_names.py` 输出 JSON 格式的五种命名；`preview_glossary.py` 默认输出对齐表格，可用 `--columns` 选择中间列（`term`、`missing` 固定输出）、`--sort` 指定排序列、`--format json` 输出 JSON。退出码：`0` 正常，`1` 存在缺失词，`2` 参数、路径或 CSV 错误。详细规则见 [glossary-naming/SKILL.md](glossary-naming/SKILL.md)。

## 新增 Skill

1. 在本仓库根目录新建与 Skill 同名的目录，放入 `SKILL.md`，并保证 frontmatter 中的 `name` 与目录名一致。
2. 脚本放到 `scripts/`，运行时配置放到 `configs/`，仅使用 Python 标准库。
3. 用 `qoder-skill-installer` 的 `--dry-run` 预览安装，再按需安装到目标项目或用户级目录。
