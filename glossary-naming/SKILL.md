---
name: glossary-naming
description: 基于源码仓库 glossary/words.csv 与 glossary/glossary.csv 为中文业务术语生成标准命名。新增或修改字段、表名、接口名、变量名前使用；需要查询业务术语标准命名、确认术语拆分或遇到词表缺失提示时使用。
---

# Glossary Naming

## Overview

将中文业务术语拆分为基础词，并生成五种标准命名。词表随目标源码仓库版本管理，脚本仅使用 Python 标准库；分词只依赖 `words.csv`，不引入任何第三方分词库。

## Data Files

默认从当前目录向上查找 `glossary/words.csv`，同目录存在 `glossary.csv` 时一并使用，也可用 `--words`、`--glossary` 显式指定。

- `glossary/words.csv`：基础词表，列 `term,en`。
  - `term`：中文基础词，同时作为分词词典。
  - `en`：该词的英文形式，可包含驼峰或下划线。
- `glossary/glossary.csv`：已收录业务术语，列 `term,split_words`。
  - `split_words`：人工确认的分词，多个词用 `|` 分隔。

两个文件均使用 UTF-8（允许 BOM）。不要在本 skill 目录内保存词表副本。

## Workflow

1. 根据任务确定需要命名的中文业务术语。
2. 在目标项目根目录执行：

```bash
python <skill-dir>/scripts/resolve_names.py "指标词条" "查重报告" "预期成果"
```

3. 解析 JSON 输出，并检查退出码：
   - `0`：全部生成命名。
   - `1`：存在缺失词，`names` 为 `null`。
   - `2`：参数或 CSV 数据错误。
4. 若 `missing` 非空，停止命名并告知用户缺失内容，不要自行猜测英文或拆分：
   - 把缺失词补充到 `glossary/words.csv`（含 `en`），或
   - 若只是拆分不符合预期，在 `glossary/glossary.csv` 中为该术语维护 `split_words`。
   - 用户补充后重新执行脚本。
5. 从 `names` 中按场景选择命名：
   - 类型/类名/接口名：`pascal_case`
   - 变量/字段/方法名：`camel_case`
   - URL/路由/样式类：`kebab_case`
   - 数据库列/配置键：`snake_case`
   - 常量/枚举值：`upper_case`

## Preview

预览 `glossary.csv` 中全部业务术语、分词与五种标准命名，按 CSV 顺序输出：

```bash
python <skill-dir>/scripts/preview_glossary.py
```

- 默认输出对齐的表格，`term` 与 `missing` 始终输出（分别在首列与末列）；用 `--columns snake_case,camel_case` 选择中间列，可选 `split_words`、`pascal_case`、`camel_case`、`kebab_case`、`snake_case`、`upper_case`，默认全部输出。
- `--sort <列>` 按指定列升序排序，可选 `term`、任一可选列或 `missing`；默认不排序，保持 `glossary.csv` 物理顺序。
- `--format json` 输出 JSON，`items` 中每项为 `term`、所选列与 `missing`。
- 退出码同 `resolve_names.py`：`0` 全部生成命名，`1` 存在缺失词，`2` 参数、路径或 CSV 数据错误。
- `glossary.csv` 不存在时报错并以 `2` 退出。

## Output

```json
{
  "items": [
    {
      "term": "指标词条",
      "split_words": ["指标", "词条"],
      "missing": [],
      "names": {
        "pascal_case": "MetricCards",
        "camel_case": "metricCards",
        "kebab_case": "metric-cards",
        "snake_case": "metric_cards",
        "upper_case": "METRIC_CARDS"
      }
    }
  ]
}
```

缺失示例：

```json
{
  "term": "项目供应商",
  "split_words": ["项目", "供应商"],
  "missing": ["供应商"],
  "names": null
}
```

- 输出 JSON 的所有键均使用 snake_case。
- `split_words`：术语实际使用的分词；字典分词时包含未识别的连续片段。
- `missing`：不在 `words.csv` 中、或缺少 `en` 的词；缺失时 `names` 为 `null`。
- 也可通过标准输入传入多行术语。

## Rules

1. 先按规范化术语（NFKC、空白折叠、忽略大小写）查询 `glossary.csv`；命中则严格采用其 `split_words`。
2. 未命中时仅用 `words.csv` 的 `term` 作为词典做动态规划分词：优先匹配更多字符，其次使用更少分词（优先较长的复合词，如 `项目编号`）。
3. 连续未识别字符合并为一个缺失片段；只要存在任何缺失词，就不输出命名。
4. 每个分词直接取 `words.csv` 中对应的 `en` 组合英文。
5. 英文按驼峰边界、空白、`_`、`-` 切分为小写 token，再拼出 `pascal_case`、`camel_case`、`kebab_case`、`snake_case`、`upper_case` 五种命名。
6. 脚本为确定性工具，不调用模型、不联网、不自动改写 `words.csv` 或 `glossary.csv`。

## Resources

- 命名脚本：[scripts/resolve_names.py](scripts/resolve_names.py)
- 预览脚本：[scripts/preview_glossary.py](scripts/preview_glossary.py)
