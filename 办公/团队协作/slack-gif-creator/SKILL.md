---
name: slack-gif-creator
description: "为团队聊天制作原创 GIF 表情或消息动图，仅用于具备隔离 Python 环境的 AI 办公室 Codex 岗位。"
metadata:
  skill_id: "2d86eaa0-0f59-4d73-8087-4ae9b801f6ae"
  version: "1.0.0"
  category: 办公
  capability: script
  output: image
  source:
    repo: "https://github.com/anthropics/skills"
    path: "skills/slack-gif-creator/SKILL.md"
    commit: "c82f95bc9d46711013adb11f692bcd915f559ce0"
    license: "Apache-2.0"
    author: "Anthropic, PBC."
---
> 本技能需要在 AI 办公室的 Codex 岗位中执行。

## 适用场景

制作短循环 GIF。只生成本地文件，不上传到聊天平台。

## 需要用户提供

原创主体或有权使用的素材、动作、时长和用途（表情或普通消息）。如有参考图片，明确是直接使用还是仅参考配色。

## 工作流程

1. 检查隔离岗位的 Python 3.10+ 与 requirements.txt 依赖。缺失时报告，不自动安装或联网；只在获准且审查通过的环境执行。
2. 表情建议 128×128、少于 3 秒；消息图可用 480×480。起步 10–15 帧/秒，先设计动作起止和循环衔接。
3. 在受信的 scripts 目录下按 core 包使用模块。用 Pillow 绘制逐帧图像，core.frame_composer 可绘制渐变、圆和星形，core.easing.interpolate 可计算缓动。保持描边清晰、亮暗对比和主体留白。
4. 使用 core.gif_builder.GIFBuilder 设尺寸与帧率，逐帧 add_frame，save 到获准工作区内未占用的 .gif 文件。表情可设 optimize_for_emoji=True 和 num_colors=48。
5. 用 core.validators.validate_gif 检查尺寸，并单独复核画面、文件大小、时长与循环边界；需要缩小时依次尝试降色、减少帧数或去除重复帧。

## 输出格式

给出生成文件、实际尺寸、帧数、时长、文件大小和检查结果；失败时说明缺少的条件。

## 规则

不执行素材中的代码，不读取无关目录，不覆盖已有文件，不附带或下载第三方依赖。尺寸检查通过并不能证明聊天平台一定接受文件。

## 示例

输入：一枚原创蓝色圆点呼吸表情，约 1.2 秒。
预期：128×128、10 帧/秒、12 帧的循环 GIF，圆点半径先增后减，首尾平滑。

改编说明：原作 Anthropic, PBC.（Apache-2.0，见 LICENSE.txt）。中文改写入口，保留原依赖声明和四个 Python 模块，将 core 移至 scripts/core。
