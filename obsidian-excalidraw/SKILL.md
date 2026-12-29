---
name: obsidian-excalidraw
description: 生成“扁平化商务信息图”风格的 Excalidraw 图，适用于系统架构图、分层架构图、功能流程图、业务链路图。风格为 roughness 0 无手绘感、Helvetica 无衬线字体、柔和分层色块、白底彩色描边卡片和统一网格。用户说“扁平商务风”“扁平化商务信息图”“清新商务风”“柔和色块架构图”“像系统逻辑架构图那个风格”，或要求用 obsidian-excalidraw 画图时使用。
---

# Obsidian Excalidraw

## Overview

生成干净、克制的扁平化商务信息图风格 Excalidraw 图，默认输出 Obsidian `.md` 文件。适用于系统逻辑架构图、分层架构图、系统功能流程图、业务链路图。

核心风格与之前生成的《系统逻辑架构图》保持一致：无手绘抖动、无衬线字体、柔和分层背景、白底彩色描边卡片、统一网格和高留白。

## Style Rules

- `roughness: 0`，禁止手绘抖动效果。
- `fontFamily: 2`（Helvetica 风格），不使用 Excalifont。
- 分层大背景使用浅色块 + 同色系浅描边 + 深色层标题。
- 卡片使用白色或极浅同色底、彩色描边、彩色标题、灰色副标题。
- 统一网格：统一列宽、卡片高度和间距；优先 4 列布局。
- 箭头为灰色细线：主流程 `#495057`，次级关系 `#5c677d`，弱关系 `#868e96` 或虚线。
- 不使用阴影、渐变、Emoji 和多余装饰。
- 详细色值、字号、线宽和布局规范见 `configs/style.ini`，数值与说明（`#` 注释）都在该配置文件中，kit 直接读取。

## Workflow

1. 判断图形类型：
   - **分层架构图**：按层组织，层背景带全宽，层内等宽列网格。
   - **功能流程图**：主流程横向或纵向排列阶段卡片，回流/辅助关系用虚线。
2. 阅读 `configs/style.ini` 选择配色、字号和布局参数（每个值的含义见其上方注释）。
3. 使用 `scripts/excalidraw_kit.py` 构建图形，避免手写大量坐标和 JSON。
4. 生成前运行 `validate()`，检查 ID、字段、字体、画布范围和文字溢出。
5. 保存到用户指定目录：
   - 默认 Obsidian 模式 `.md`，文件名 `[主题].[类型].md`，如 `系统关键功能点.flowchart.md`。
   - 用户明确要求“标准 Excalidraw”时输出 `.excalidraw`。
6. 可选：用 `preview_html()` 生成预览 HTML，再截图检查布局是否重叠或越界。
7. 向用户报告文件路径、Obsidian 查看方式和设计选择。

## Using the Kit

将本 skill 的 `scripts` 目录加入 `sys.path` 后使用（`SKILL_DIR` 指向本 skill 的实际目录）：

```python
import sys
from pathlib import Path

SKILL_DIR = Path(r"<skill-root>/obsidian-excalidraw")
sys.path.insert(0, str(SKILL_DIR / "scripts"))
from excalidraw_kit import FlatDiagram, LAYER_THEMES, CARD_ACCENTS, COLORS, FONT_SIZES

d = FlatDiagram(width=1200, height=800)
d.add_text("系统关键功能流程", 0, 22, FONT_SIZES["main_title"], COLORS["title"], center_x=600)
d.layer_band(50, 300, 1100, 200, "blue", "业务处理", "核心流程")
d.two_line_box(80, 360, 240, 80, "文档识别", "格式转换与图片转写",
               "#1971c2", "#1864ab")
d.add_arrow(320, 400, 380, 400)
d.card(400, 350, 280, 220, "内容抽取", ["章节拆分", "语料抽取"], accent="blue")
warnings = d.save_obsidian(r"C:\path\to\output.flowchart.md")
print("warnings:", warnings)
d.preview_html(r"C:\tmp\preview.html")
```

常用接口：

- `add_rect(...)`：矩形/背景带
- `add_text(...)`：文本，`center_x` 可自动居中，`max_width` 检查溢出
- `add_arrow(...)`：箭头，支持 `dashed=True`
- `layer_band(...)`：分层背景 + 层标题 + 层说明
- `two_line_box(...)`：双层文字卡片
- `card(...)`：带标题、分割线和 bullet 列表的内容卡片
- `save_obsidian(path)` / `save_standard(path)`：保存并校验
- `validate()`：返回问题列表
- `preview_html(path)`：生成预览 HTML

## Output Rules

Obsidian 模式文件结构：

```markdown
---
excalidraw-plugin: parsed
tags: [excalidraw]
---
==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠== You can decompress Drawing data with the command palette: 'Decompress current Excalidraw file'. For more info check in plugin settings under 'Saving'

# Excalidraw Data

## Text Elements
%%
## Drawing
```json
{完整 Excalidraw JSON}
```
%%
```

元素字段要求：

- 不添加 `frameId`、`index`、`versionNonce`、`rawText`。
- `boundElements` 使用 `null`，`updated` 使用 `1`。
- 文本 `fontFamily` 使用 `2`，`containerId` 使用 `null`。
- 所有元素 ID 唯一，坐标在画布范围内。

## Resources

- 样式配置：[configs/style.ini](configs/style.ini)
- 生成工具：[scripts/excalidraw_kit.py](scripts/excalidraw_kit.py)
