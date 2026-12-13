---
name: 视频提示词-seedance-ye4wzp
description: 按 ye4wzp 项目的双版本流程编写 Seedance 2.0 和 2.5 中文视频提示词。适用于即梦版本切换、图生视频、时间戳分镜、30 秒单段规划和长视频分段。
license: MIT
metadata:
  skill_id: "2c7d60d2-2be3-4bf8-9fce-644cddd0f05f"
  version: "1.0.2"
  display_name: "SD分镜（ye4wzp）"
  category: "视频/提示词"
  capability: reference
  output: video_prompt
  references:
    - references/sequence-planning.md
  source:
    repo: "https://github.com/ye4wzp/seedance2.5-prompt-skill"
    path: "SKILL.md"
    commit: "b093438a133ebc3fe81cd1be214271a222516919"
    license: "MIT"
    author: "Seedance Prompt Skill Contributors"
---
# SD分镜（ye4wzp）

## 适用场景

为 Seedance 2.0 或 2.5 生成适配版本的中文视频提示词和分段方案。保留 ye4wzp 和 MapleShaw 的版本判断、图生视频和镜头编排思路。用户负责在所选渠道提交成片任务。[来源与版本](SOURCE.json)

## 需要用户提供

说明主体、动作、成片用途与时长；有参考素材时注明编号和各自用途。

## 工作流程

### 判定版本和生成方式

1. 从用户给出的模型、渠道和素材判断版本。时长或能力受版本影响且用户未指定时，再确认版本。简短需求可以先提供适配两个版本的文本方案，并注明需要选择的设置。
2. Seedance 2.0 普通生成按单段最长 15 秒规划。较长需求先拆成有因果关系的小段，具体时长和参考槽位以渠道为准。[官方 2.0 教程](https://console.volcengine.com/ark/region:cn-beijing/docs/seedance-2-0)
3. Seedance 2.5 普通生成可按最长 30 秒的单段安排完整故事。超过单段时长时，按目标渠道是否支持延长设计续接或分段，明确各段要交付的文字提示词。[官方 2.5 指南](https://console.volcengine.com/ark/region:cn-beijing/docs/seedance-2-5-prompt-guide)
4. 判断是纯文字、参考图驱动，还是原片编辑或延长。参考图已经交代画面和人物外观时，先写如何开始、发生何事和如何收束。需要复杂情绪或动作因果时才补关键节点。

## 规则

- 单场短片用一段自然语言交代主体、行动、画面和声音。分镜以景别、机位、方位和焦段或景深构成，用明确的开场机位、运动路径与结束位置写成自然语言。
- 需要精确分镜时，给出连续区间，每段只安排一个观众注意的变化。动作结果进入下一段，角色站位、道具和光线按同一时间顺序衔接。
- 多段任务先给一份共用的角色、场景和声音说明，再分别写每段。延长明确原片素材、延长方向和承接姿态。分段计划标明保留哪一帧作为下一段的输入。[分段与镜头参考](references/sequence-planning.md)
- 编辑写清视频、区间、目标与修改结果。只引用当前任务可用的图片、视频、音频编号，逐项标明用途。

## 输出格式

正文前可列出必要的版本、模式、上传顺序和时长建议。给出一份可粘贴的中文提示词。多段方案为每段提供可以单独提交的正文，并在正文外注明待由用户提供的素材或上一段产物。核对总时长、衔接状态和每个引用的编号。

## 示例

需要衔接两段时，第一段结尾写「男孩左手扶住红门，门开一条缝」；第二段沿用上一段末帧，开头写「男孩左手继续推门，门外的日光扫过地板」。
