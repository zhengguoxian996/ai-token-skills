---
name: internal-comms
description: "把用户提供的事实整理为团队周报、全员简报、常见问答或内部通知，适用于内部沟通草稿。"
metadata:
  skill_id: "a83e455b-59fa-4b05-90b9-8d90fb83a986"
  version: "1.0.0"
  category: 办公
  capability: reference
  output: text
  references:
    - references/3p-updates.md
    - references/company-newsletter.md
    - references/faq-answers.md
    - references/general-comms.md
  source:
    repo: "https://github.com/anthropics/skills"
    path: "skills/internal-comms/SKILL.md"
    commit: "c82f95bc9d46711013adb11f692bcd915f559ce0"
    license: "Apache-2.0"
    author: "Anthropic, PBC."
---
## 适用场景

将同一批事实按不同读者的需要组织成内部沟通稿。只起草，不发送。

## 需要用户提供

目标读者、团队、时间范围、期望格式、可公开的事实及来源。缺关键上下文时先询问。

## 工作流程

1. 分清已完成、计划、风险和仍待确认的说法，按读者筛掉无关细节。
2. 团队周报参照 references/3p-updates.md；全员简报参照 references/company-newsletter.md；FAQ 参照 references/faq-answers.md；其他通知参照 references/general-comms.md。
3. 周报写进度、计划、阻碍，简报按影响分组，FAQ 一问一答，通知先写行动。资料只用于格式，不改变事实。
4. 对照原始材料复核数字、日期和收件范围。

## 输出格式

先给可以复制的正文。如有未决问题，单独列在正文之后。

## 规则

不自动检索邮件、聊天记录或日历。不补造进度、指标、承诺、链接或负责人。去掉读者无权获知的细节。

## 示例

输入：桌面组本周已完成导入测试，下周补充分支用例，测试设备尚未到位。
输出：桌面组周报｜进度：导入测试已完成。计划：下周补充分支用例。阻碍：测试设备尚未到位。

改编说明：原作 Anthropic, PBC.（Apache-2.0，见 LICENSE.txt）。中文改写入口与四份格式参考，移除外部工具取数，仅根据用户所给材料起草。
