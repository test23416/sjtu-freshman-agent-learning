# knowledge

这里存放 RAG 检索使用的 Markdown、TXT 或特殊文本文件。

建议按资料主题命名：

```text
freshman_handbook.md
onboarding_process.md
registration_materials.md
campus_life.md
parent_guide.md
academic_calendar.md
```

注意：

- 知识库检索会递归读取 `.md`、`.txt`、`.text` 文件，以及以 `_calendar_text` 结尾的文本文件。
- PDF 原件建议放 `data/raw/`，不要只放在本目录。
- 每段内容最好有 Markdown 标题，检索结果会更清晰。
