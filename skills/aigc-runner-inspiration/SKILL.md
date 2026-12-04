---
name: aigc-runner-inspiration
description: Use when someone wants Codex to format, publish, or update a Team Inspiration (团队灵感) on AIGC Runner from notes, documents, images, video, or Three.js, or to replace an inspiration card cover.
---

# AIGC Runner 团队灵感

以用户自己的聚合平台账号整理并发布团队灵感。命令中的 `SKILL_DIR` 指包含本文件的目录。使用[内容格式与直接调用](references/manifest.md)生成稿件。

1. 按用户给的内容整理成汇报稿。用一句简介说明是什么，正文保留重点、来源和必要的格式，把图片、视频和 Three.js 放到相应位置。只有在用户要求或授权发布时才上传。用户只要草稿时，在本地准备并给出预览。
   从企微导入时，先核对表格。用 `python3 "$SKILL_DIR/scripts/restore_wecom_tables.py" source.md > restored.md` 还原导出时被压成连续换行的编号表格。参见[表格导入](references/manifest.md#企微表格)。发布前把表格转成 HTML 的 `<table>` 放入 `richText` 内容块。
2. 将要上传的文件放到本次稿件目录，用相对路径写入 `idea.json`。首次发布时生成一个 32 位小写十六进制 `clientRequestId` 并保存在 JSON 中，此后重试同一次发布复用它。需要自定义封面时，优先使用用户提供的图。用户要求制作且有可用的图像工具时，可生成封面并设置 `coverFile`。留空时使用 Runner 的自动封面。
3. 运行随 Skill 提供的脚本。它会自行读取本机账号文件，使用 Runner 登录。默认路径为 `~/Downloads/聚合平台账号密码与鉴权名称.txt`。用户已有命名不同的文件时，使用 `--credentials` 指定路径。只需传路径，让脚本读取文件。别把文件内容读到对话或命令输出里。
4. 发布使用 `python3 "$SKILL_DIR/scripts/team_inspirations.py" create ./idea.json`。从成功输出取得 `id` 和 `openUrl`，把浏览链接给用户。发布请求结果不明时用同一份 JSON 重试，避免重复卡片。
5. 修改已有灵感时，从用户提供的链接取得卡片 ID，或用 `list --query` 查找。用 `get <id>` 导出，按要求修改后用 `update <id> ./idea.json`。保留导出的 `revision`、未改动的内容块、`mediaId`、共创人和封面。遇到 HTTP 409 时重新获取并合并修改。只换封面时用 `cover <id> --file ./cover.png`，恢复自动选择时用 `cover <id> --automatic`。

Runner 地址以用户配置为准。命令报找不到凭据或认证失败时，请用户更新本机文件，凭据无需发到对话里。对仅有网页链接的资料，如果可在当前会话中授权读取，可以整理已读到的内容。需要附件或文档导出时，请用户提供；未读取到的部分不要编入稿件。
