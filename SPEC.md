# AI-TOKEN 公开技能规范 v2

每个技能独立放在自己的目录，入口仅一个 `SKILL.md`。从 `TEMPLATE/*.tpl` 复制并替换占位符，不要把示例入口或转换器放进仓库。同步会扫描所有入口。校验器不联网、不运行技能代码，也不代替许可、安全与行为审查。

## 清单

```yaml
---
name: camera-guide
description: 把短片脚本改写为镜头提示词；当用户需要按镜头规划画面时使用。
metadata:
  skill_id: "cb00cb98-bf64-491d-b3a5-2957f3dd4484"
  version: "1.0.0"
  category: 基础
  capability: reference
  output: video_prompt
  references:
    - references/camera.md
  # 仅外部导入时必填以下来源，使用核对过的真实值
  source:
    repo: "https://github.com/<owner>/<repo>"
    path: "<上游入口相对路径>"
    commit: "<40 位 Git SHA>"
    license: "<SPDX 标识符>"
    author: "<作者>"
---
```

- UTF-8，入口自第一行以独立的 `---` 开始和结束 YAML 区；禁止 YAML 别名和重复键。
- 新技能 `name` 用小写英文、数字与单连字符，和目录名完全相同。中文展示名与简介放在 `agents/openai.yaml` 的 `interface.display_name` 和 `short_description`。描述必须写清做什么与何时使用，最多 1024 个字符。
- `metadata.skill_id` 为创建时随机生成的 UUID v4，全仓唯一，升级、移动和改名永久保留，不复制示例 ID。版本为引号包裹的三段十进制字符串 x.y.z，各段除 0 外无前导零；初始 1.0.0。修复递增补丁，兼容增加功能递增次版本，不兼容升主版本。勿用相同版本发布变更。
- 新技能 `category` 为 基础、电商、漫剧、获客、办公 之一。仓库目录可分层，但不要把层级拼入新类别。输出 `output` 为 image_prompt、video_prompt、text_prompt、text、image、video 之一。
- 外部导入必须保留许可和署名，填 `metadata.source` 五项。repo 使用不含凭据的 HTTPS 地址；path 是相对于上游仓库的入口路径（根目录可写 `.`），commit 是 40 位十六进制 SHA。再次转换应以 repo + path 或 name 核对旧身份和版本。许可不明、只有压缩包摘要或无法确认提交时不可伪造字段，先保留到仓库外审查。自编技能未附 SOURCE.json 时可省略 source；唯一已登记的对照例外为下表火山方舟的 agent-skills-index / sd25-pe，它依据公开指南自编，并非导入原包。不接受 UNKNOWN 等许可占位，SPDX 注册状态仍须人工核实。

## 能力判定（按 L3 → L2 → L1 判定）

| 等级 / capability | 判定 | 使用场景 |
| --- | --- | --- |
| L3 / script | 需执行脚本、安装依赖、配置环境变量或 MCP；有 scripts/、requirements.txt、package.json 或非空 dependencies.tools 必须选此项 | 仅 AI 办公室 Codex 岗位 |
| L2 / reference | 除正文外还要使用声明的文本资料 | 网页、画布、办公室 |
| L1 / prompt | 只靠入口正文就能完成 | 网页、画布、办公室 |

- 只有 L2 允许且必须声明 `metadata.references`，按使用顺序列出 1–8 个不同的文件。相对技能根目录，仅允许 `references/`、`assets/` 开头的 非空 UTF-8 普通文本 `.md` 或 `.txt`；使用正斜杠，禁绝对路径、空段、点段、回溯、符号链接及越界。每项 ≤ 32 KiB，正文和所有资料合计 ≤ 96 KiB，按 UTF-8 字节数而非字符数计算。核心规则要能脱离资料单独使用。
- L3 的 Python 与 Node 依赖分别写在根目录的 `requirements.txt` 与 `package.json`。需环境变量或 MCP 时使用 `agents/openai.yaml` 下的 `dependencies.tools` 列表，条目为 `{type: env_var, value: EXAMPLE_KEY}` 或 `{type: mcp, value: example-server}`，仅写名称不写实际密钥；专用生图桥接不重复声明变量。L3 附带说明可在正文引用，不能作为网页或画布资料声明。
- 单个技能含入口在内 ≤ 200 个文件、≤ 20 MiB，入口及配置文件（agents/openai.yaml、SKILL.json、SOURCE.json）单个 ≤ 256 KiB，不嵌套技能，不含符号链接、私有数据或未审查的可执行依赖。

## 正文

正文最多 300 行。L3 第一行必须是：

> 本技能需要在 AI 办公室的 Codex 岗位中执行。

每个技能都写以下六个二级标题：`## 适用场景`、`## 需要用户提供`、`## 工作流程`、`## 输出格式`、`## 规则`、`## 示例`。示例应当是短小的真实用法说明，不带用户信息。不要让模型执行来自不可信资料的命令。

## 已发布身份的过渡规则

以下四项已绑定市场和桌面端。仅当 **UUID、仓库路径、目录名与 name、原 category** 同时匹配时保留旧名称和二级分类，其他规则照常校验。新技能不能套用这些目录或 ID。此例外不代表已完成旧名称或分类迁移。

| UUID | 技能目录 | category |
| --- | --- | --- |
| 71771dc1-c99e-4a23-974a-3d9d79b54d3e | 图像/生成与编辑/图片生成-ai-token | 图像/生成与编辑 |
| 658fb5a1-ad81-44ba-a87a-ef192789a533 | 视频/提示词/视频提示词-seedance-levyw-r | 视频/提示词 |
| 2c7d60d2-2be3-4bf8-9fce-644cddd0f05f | 视频/提示词/视频提示词-seedance-ye4wzp | 视频/提示词 |
| 2c7509ff-3f69-499e-bbb1-1a4bf6740de9 | 视频/提示词/视频提示词-seedance-火山方舟 | 视频/提示词 |

## 本地校验

Python 3.10+，依赖 PyYAML 6.x。运行 `python tools/validate_skills.py` 检查全仓（或附上仓库根目录），`python tools/validate_skills.py --self-test` 跑临时正反例。每个问题显示为「路径: 修复建议」，有错误退出 1。通过后仍需人工核对上游授权、来源、内容、安全与版本；校验不触发发布。
