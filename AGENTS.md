# AI-TOKEN Public Skills Repository Rules

## Repository Scope

This repository contains only AI-TOKEN Agent Skills that are intended for external users and cross-tool distribution.

- Keep every published skill self-contained in its own directory with a required `SKILL.md`.
- Keep every private or developer-only Skill library outside this repository.
- Never copy a developer-only skill into this repository until it has passed an explicit public-release review.
- Do not add local project history, internal issue archives, deployment records, production configuration, or private workflow payloads.

## AI 办公室的技能部署与调用

在本项目开发、更新或同步供 AI 办公室使用的技能时，按以下流程设计。README 中复制完整技能目录的安装方式适用于自行从本地目录加载技能的其他宿主。

1. **在仓库维护，在网页后台同步。** 官方技能的正式来源是本仓库。开发者在技能目录维护 `SKILL.md` 和随附文件，按下文约定保留 `metadata.skill_id`、维护 `metadata.version`，再通过网页后台「技能市场管理」同步供岗位使用的版本。
2. **同步后直接分配。** 官方技能同步后，用户在 AI 办公室的岗位配置中勾选并保存，岗位记录对该官方技能的引用。用户无需安装官方技能包或直连 GitHub。用户自行保存在电脑上的技能属于本地技能，岗位从用户的本地技能目录读取。
3. **使用时经服务器读取。** 岗位用到官方技能时，通过 AI-TOKEN 服务器读取仓库中的 `SKILL.md`。说明引用脚本、模板或其他资料时，按需通过同一服务读取同一版本的对应文件。文档中的文件引用使用相对于技能根目录的路径。
4. **需要脚本时在用户本机准备和验证。** 在 `SKILL.md` 中写明需要创建或参考的脚本、输入输出、运行环境和验证方法。岗位模型可参考 `scripts/` 中的实现，调用已授权的本地工具，在任务工作目录中创建、适配、调试和执行所需脚本。只有说明文档的技能直接按正文使用。

新版对已分配岗位的具体生效时点、任务脚本的留存方式和 AI 办公室全局执行规则留待后续确定。

## 制作前确认与命名分类

批量更新技能前，先核对远端和分支，在授权范围内同步远端仓库到本地，保留未提交修改。再按 skill_id 与后台当前清单或用户确认的范围核对，列出待更新和跳过项后再编辑。默认跳过已删除、已下架的技能。同步受阻或状态不明时，先说明差异，暂缓受影响项。不得仅凭本地目录决定范围，也不得借此自动删除文件、推送或从仓库重新导入后台。

制作或升级技能时，如需变更标准目录结构，先向用户说明拟改动的路径、原因和影响，获得明确确认后再修改。按现行规范选用可选目录或文件无需另行确认。

- 以 SPEC.md、TEMPLATE/ 和 tools/validate_skills.py 为准。制作或升级前确认网页/画布、AI 办公室或两端共用。已有明确要求时沿用。脚本必需而目标含网页/画布时，先确认范围或拆分。
- 所有技能的末级目录名与 SKILL.md 的 name 必须完全一致，使用小写英文、数字及单连字符。中文展示名与简介写入 agents/openai.yaml。改名前先用原名和来源核对身份，验证后台按 ID 更新原记录、办公室按 ID 读取新版和历史快照。保留原 skill_id、中文展示名与分类，递增版本，同步修改调用名和链接。需要说明归属时用「技能名称（归属）」。
- 目录按用途组织，metadata.category 使用 SPEC.md 的单一类别。四个已登记身份仅保留原分类例外。不要按旧规则批量改名或迁移。

## Stable Skill Identity

- 每个发布技能在 `SKILL.md` 的 `metadata.skill_id` 中声明一个创建时生成的 UUID，并在更新、改名和移动目录时永久保留。
- 技能 ID 与名称、目录、版本号、Git 提交和内容摘要分别维护；不得从这些可变信息重新生成身份 ID。
- 新建独立技能必须使用新 ID，不得复制其他技能的 ID。发布前检查 ID 格式及仓库内唯一性。
- 已发布的旧技能首次补 ID 时，应明确绑定原市场记录；不得按相似名称自动合并技能或转移用户权益。

## Skill Versions

- 后续创建和发布的技能必须在 `SKILL.md` 的 `metadata.version` 中声明带引号的三段式正式版本号 `主版本.次版本.修订号`，首次版本为 `"1.0.0"`；每段使用不带前导零的非负整数。
- 修复递增修订号，兼容功能增加递增次版本号，不兼容变更递增主版本号。发布内容发生变化时必须提高版本号，同一版本号不对应不同发布内容。
- 升级时保留 `metadata.skill_id`，只更新版本和内容。同步以固定 ID 绑定原技能，版本按数值段识别升级，结合发布记录、内容摘要和本地修改状态判断覆盖，并保留用户配置与任务日志。
- 不得使用 Git 提交、文件夹名或修改日期替代技能版本号；发布前校验缺失和非法版本。

## Upstream Sources

- 迁移的技能在技能根目录用 `SOURCE.json` 记录上游地址、跟踪分支或发布索引、当前采用的修订，以及适配说明。再分发时保留上游的许可证和署名。
- 更新前核对上游修订。获准联网后才运行 `python scripts/check_skill_sources.py`。审查新内容和许可后更新源码及来源记录，保留本仓库的技能 ID，按本仓库版本规则发布。

## Commit and Push Rules

- Files inside this repository may be committed only after public-release review and validation.
- A task must explicitly authorize the commit before creating it.
- A task must explicitly authorize the push and identify the remote before pushing.
- Do not initialize Git in the developer skills directory and do not move that directory under this repository.

## Public-Release Checks

Before committing a skill:

1. Run `python tools/validate_skills.py --self-test` and `python tools/validate_skills.py`. Follow SPEC.md for target checks. The scripts/ entry point delegates to the same validator.
2. Confirm that all required references, scripts, and assets are included.
3. Remove developer-specific absolute paths, server details, secrets, credentials, cookies, dynamic service addresses, user content, and internal knowledge-base references.
4. Confirm that the core `SKILL.md` workflow does not require Codex-only metadata or one specific agent tool.
5. Review `git diff --check`, the staged diff, and the complete staged file list.

## Authorization Boundary

Repository membership means a skill is eligible for publication; it does not authorize an automatic commit, push, release, network request, paid execution, or external mutation.
