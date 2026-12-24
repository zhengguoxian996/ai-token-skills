# AI-TOKEN Public Skills

本目录只维护可供用户下载和安装的 AI-TOKEN Agent Skills。

## 发布边界

- 显示名称使用中文；末级目录与 name 统一使用 [v2.1 规范](SPEC.md) 的英文标识。保留规范文件名 `SKILL.md`。
- 技能必须自包含、可移植，并通过结构校验和行为测试。
- 不得包含开发者本地绝对路径、服务器配置、内部知识库、密钥或用户私有数据。
- Codex 专属的 `agents/openai.yaml` 为可选适配，核心流程不依赖单一 Agent 工具。
- 完成公开化审查后才能提交；提交与推送仍需用户明确授权。

## 当前技能

分类目录见[仓库首页](README.md#分类目录)。

### 图像 / 生成与编辑

#### [图片生成（Ai-Token）](图像/生成与编辑/ai-token-image-generation/SKILL.md)

- 仓库路径为 `图像/生成与编辑/ai-token-image-generation`，技能标识为 `ai-token-image-generation`。
- 固定技能 ID：`71771dc1-c99e-4a23-974a-3d9d79b54d3e`；升级与更名保持不变。
- 当前声明版本为 `1.0.6`（script），后续发布内容变化时递增版本号。
- 通过 AI-TOKEN API 使用图片生成和参考图编辑，编辑支持 1–4 张素材，受所选模型能力约束。
- 用户选择保存目录、线路模型、高清档位、比例和画质，按当前有效组合展示积分。
- 使用显式图片参数，支持模型列出的多画质、4K 非方图和 A+ 等组合。
- 凭据、提示词、参考图摘要和任务日志仅存于当前用户的 `.local/`，发布包排除该目录。
- 持久日志防止成功或未知结果后重复生成，明确失败最多 4 次提交。
- 使用原幂等键查询异步结果，按 `can_resume` 恢复原任务；下载失败只补下载，不重新生成。

### 视频 / 提示词

| 技能 | 能力 | 来源 |
| --- | --- | --- |
| [SD分镜（火山方舟）](视频/提示词/seedance-volcengine/SKILL.md) | 依据官方指南独立编写，支持 2.5 的参考生成、关键帧、编辑和延长 | [官方来源记录](视频/提示词/seedance-volcengine/SOURCE.json) |
| [SD分镜（LevyW-R）](视频/提示词/seedance-levyw-r/SKILL.md) | 侧重 2.5 中文镜头编排、角色一致性与提示词返工 | [GitHub 来源记录](视频/提示词/seedance-levyw-r/SOURCE.json) |
| [SD分镜（ye4wzp）](视频/提示词/seedance-ye4wzp/SKILL.md) | 覆盖 2.0 和 2.5 的版本选择、时间戳分镜及跨段续接 | [GitHub 来源记录](视频/提示词/seedance-ye4wzp/SOURCE.json) |

三套提示词技能均为 `1.0.4`。火山方舟为 prompt，LevyW-R 和 ye4wzp 为 reference。维护上游修订的方法见[上游来源与更新](README.md#上游来源与更新)。

当前清单只列出仓库中实际存在的技能。
