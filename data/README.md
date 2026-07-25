# data 目录说明

`data/` 保存项目的本地资料和结构化配置。Markdown 知识库仍然是 RAG 检索的来源，数据库只保存用户画像、会话、清单进度和反馈。

推荐结构：

```text
data/
  raw/          原始 PDF 或官方下载文件
  knowledge/    转换后的 Markdown/TXT，用于知识库检索
  official/     校历、食堂等官方结构化配置
  checklists/   新生/家长 checklist JSON
  places/       地点坐标、别名、校区
  dining/       食堂静态资料
  tours/        校园参观路线配置
```

维护建议：

- PDF 原件放 `raw/`。
- 可检索文本放 `knowledge/`，优先使用 `.md`。
- 低频结构化资料放 `official/` 或对应业务目录。
- 老师通过 `/admin` 上传的资料会写入 `raw/`、`knowledge/` 和 `official/knowledge_manifest.json`。
- 云托管容器文件系统不一定持久，线上上传后请用后台“导出资料包”备份回本地仓库。
