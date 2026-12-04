# AIGC Runner 团队灵感上传 Skill

把想法、文档、图片、视频或 Three.js 草案交给 Codex。它会按适合汇报的顺序整理内容，再用你的聚合平台账号发布到 AIGC Runner 的「团队灵感」。发布后，你可以继续在网页或 Codex 里修改。

需要 Python 3.9 或以上版本，以及已经开放「团队灵感」的 AIGC Runner 网站。发布脚本只用 Python 标准库。

## 1. 安装 Skill

把 [`skills/aigc-runner-inspiration`](skills/aigc-runner-inspiration) 整个文件夹复制到 `~/.agents/skills/`，再次打开 Codex。如果用终端，可以复制下面三条命令。

```sh
git clone https://github.com/Zhuangvictor0/aigc-runner-inspiration-skill.git
mkdir -p ~/.agents/skills/aigc-runner-inspiration
cp -R aigc-runner-inspiration-skill/skills/aigc-runner-inspiration/. ~/.agents/skills/aigc-runner-inspiration/
```

## 2. 填写自己的本地账号文件

把[空白账号模板](templates/聚合平台账号密码与鉴权名称.txt.example)保存为 `~/Downloads/聚合平台账号密码与鉴权名称.txt`，打开填好前 3 项。

```text
runner-url: https://runner.example.com
username:
password:
mavl-demo-key:
```

- `runner-url` 填你打开 AIGC Runner 时浏览器里的站点地址，保留协议、域名和端口。若地址后有 `/?section=...`，从这个位置起删掉。
- `username` 和 `password` 填你平时登录 AIGC Runner 用的聚合平台账号。原来的模板已经有这两项时，补一行 `runner-url` 就可以用。
- `mavl-demo-key` 是旧模板的鉴权名称，可留空。Runner 会用账号换取自己的登录会话。

账号文件留在本机。可以用 `chmod 600 ~/Downloads/聚合平台账号密码与鉴权名称.txt` 限制其他本机用户读取。公司内网部署如果只提供 HTTP，在确认是自己的 Runner 地址后，可在文件里加 `allow-http: true`。本机 `localhost` 或 `127.0.0.1` 无需这一行。

## 3. 在 Codex 里发布

把素材交给 Codex，然后发一句话。

> $aigc-runner-inspiration 把我提供的文档和图片整理成一条团队灵感并发布。帮我选合适的封面，完成后把链接给我。

只要排版草稿时，把「并发布」改成「先给我看草稿」。更新时，把原灵感链接附上，并说清要改什么。可以让 Codex 制作封面再上传。没有封面时，Runner 优先选正文第一张图，正文没有图片就用平台「通用需求」配图。

只想换封面时，把新图片或封面要求和原灵感链接一起发给 Codex。

企微文档里的编号表格有时在导出时会变成一串换行。Skill 可以恢复能识别行列的表格，再按表格发布。

## 文件位置

- [Codex Skill 入口](skills/aigc-runner-inspiration/SKILL.md)
- [独立发布脚本](skills/aigc-runner-inspiration/scripts/team_inspirations.py)
- [内容格式与直接调用](skills/aigc-runner-inspiration/references/manifest.md)
- [可编辑的内容示例](examples/idea.json)
