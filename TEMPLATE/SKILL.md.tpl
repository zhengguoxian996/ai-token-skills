---
name: <skill-name>
description: "<做什么；何时使用>"
metadata:
  skill_id: "<新 UUID v4 或沿用旧 ID>"
  version: "1.0.0"
  category: 基础
  capability: prompt
  output: text
  # L2 改为 reference，并声明资料：
  # references:
  #   - references/example.md
  # 外部导入需取消以下注释并补齐：
  # source:
  #   repo: "<https://...>"
  #   path: "<SKILL.md>"
  #   commit: "<40 位 Git SHA>"
  #   license: "<SPDX>"
  #   author: "<作者>"
---
## 适用场景

<适用范围与不适用范围；L3 须先在正文第一行添加 SPEC.md 中的岗位提示>

## 需要用户提供

<必需输入及可选设置>

## 工作流程

<分步骤说明，正文独立包含核心逻辑>

## 输出格式

<交付物与格式>

## 规则

<约束与错误处理>

## 示例

<一组输入与预期输出>
