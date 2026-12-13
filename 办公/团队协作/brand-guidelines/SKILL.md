---
name: brand-guidelines
description: "将页面或演示文稿需求转为 Anthropic 风格的配色与字体建议，适用于撰写设计说明。"
metadata:
  skill_id: "428ff5d0-3a03-4253-9606-05c0f0a8f230"
  version: "1.0.0"
  category: 办公
  capability: prompt
  output: text
  source:
    repo: "https://github.com/anthropics/skills"
    path: "skills/brand-guidelines/SKILL.md"
    commit: "c82f95bc9d46711013adb11f692bcd915f559ce0"
    license: "Apache-2.0"
    author: "Anthropic, PBC."
---
## 适用场景

为页面、演示稿或图表给出配色与文字层级说明。不生成文件，不代表品牌方审批。

## 需要用户提供

给出载体、深浅背景、内容层级和必须保留的视觉元素。字体条件未知时同时列出回退方案。

## 工作流程

1. 先选背景和主文字：浅底 #faf9f5 配深字 #141413，深底反向。辅助元素用 #b0aea5，浅色分区底用 #e8e6dc。
2. 演示稿大标题（24 pt 及以上）优先 Poppins，缺失改 Arial；正文优先 Lora，缺失改 Georgia。中文字符缺字时使用读者设备已有的中文字体。
3. 给图形分配橙 #d97757、蓝 #6a9bcc、绿 #788c5d，保持同一含义同色。最后检查文字可读性和信息层级。

## 输出格式

分背景与文字、标题与正文、图形强调三部分列出用途、具体值、回退与理由。

## 规则

保留原文结构。不要只靠颜色区分系列；不安装字体或声称已修改原文件。

## 示例

输入：浅色周报封面，强调一个完成率。
输出：#faf9f5 底搭配 #141413 标题；标题 28 pt Poppins（回退 Arial），正文 Lora（回退 Georgia）。用橙色进度环突出完成率，环心以深字标数值。

改编说明：原作 Anthropic, PBC.（Apache-2.0，见 LICENSE.txt）。中文重写入口，限定为输出文字设计说明，不执行排版脚本。
