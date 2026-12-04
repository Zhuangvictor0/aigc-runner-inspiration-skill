# 内容格式与直接调用

按演示顺序安排 `blocks`。只上传一次的图片也可以同时用作封面和正文。下面的示例引用与 JSON 同目录的图片和视频。

```json
{
  "title": "五秒看懂产品结构",
  "summary": "用静帧和旋转演示比较两种展示方式。",
  "coverFile": "cover.png",
  "blocks": [
    {"type": "text", "text": "## 想验证什么\n在五秒内看清产品的厚度和轮廓。"},
    {"type": "richText", "html": "<p><strong>展示顺序</strong> 先看对照图，再看片段。</p>"},
    {"type": "image", "file": "cover.png", "caption": "效果图"},
    {"type": "video", "file": "demo.mp4", "caption": "旋转演示"}
  ]
}
```

用 `python3 -c 'import uuid; print(uuid.uuid4().hex)'` 得到发布用的编号。把结果写到 `clientRequestId`，每个新灵感使用新编号。

| 类型 | 字段 |
| --- | --- |
| 文字 `text` | `text`，支持 Markdown |
| 富文本 `richText` | `html` 或同目录的 UTF-8 HTML `file`。用图片块呈现单独的文档配图 |
| 图片 `image` | `file` 或已有 `mediaId`，可附 `caption`。支持 JPG、PNG、GIF、WebP、AVIF，单张最多 20 MiB |
| 视频 `video` | `file` 或已有 `mediaId`，可附 `caption`。支持 MP4、WebM，单个最多 200 MiB |
| 三维 `three` | `source` 或 UTF-8 的 JS `file`，源码最多 24,000 字符。预览可使用 `THREE`、`scene`、`camera` 和 `animate(fn)`，不联网 |

标题最多 120 字符，简介和说明各最多 500 字符。正文需要 1 至 24 个内容块，共 192 KiB。更新时保留从 `get` 导出的 `coverId`，指定 `coverFile` 可以覆盖它。需要调整共创时提交真实的 `coauthorIds`，省略这个字段会保留旧名单。

## 企微表格

企微有时把一张表导出成一行，用 `<br>` 分隔所有单元格。对有加粗列标题和连续编号行标题的表格，`scripts/restore_wecom_tables.py` 会按顺序恢复列和行。脚本保留原有的 Markdown 表格和 HTML 表格。

发布时用支持表格的 Markdown 渲染器把恢复后的内容转为富文本 HTML，确认生成了 `<table>`、`<th>` 和 `<td>`，再作为 `richText` 块提交。用户提供原始 HTML 表格时，可直接把表格放进 `richText`。若导出无法确定行列，优先使用原始表格或带格式的复制内容。

```json
{"type":"richText","html":"<table><thead><tr><th>阶段</th><th>产物</th></tr></thead><tbody><tr><td>验证</td><td>对照结果</td></tr></tbody></table>"}
```

```sh
PUBLISHER=~/.agents/skills/aigc-runner-inspiration/scripts/team_inspirations.py
python3 "$PUBLISHER" list --query '产品展示'
python3 "$PUBLISHER" create ./idea.json
python3 "$PUBLISHER" get "$INSPIRATION_ID" > ./existing.json
python3 "$PUBLISHER" update "$INSPIRATION_ID" ./existing.json
python3 "$PUBLISHER" cover "$INSPIRATION_ID" --file ./new-cover.png
python3 "$PUBLISHER" cover "$INSPIRATION_ID" --automatic
```

把 `INSPIRATION_ID` 设为已发布灵感的 32 位 ID。使用其他凭据文件时，把 `--credentials /path/to/local-account.txt` 放在子命令之前。也可用 `--url` 指定 Runner 根地址，或通过环境变量 `RUNNER_INSPIRATION_URL`、`RUNNER_INSPIRATION_TOKEN` 提供已有设置和授权。
