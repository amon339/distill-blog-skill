# 公众号蒸馏工具 — distill-blog-skill

> 把任何人的公众号文章，蒸馏成一个能像他一样思考、对话、干活的 Claude Code Skill。

## 原理

```
你的公众号文章
       ↓
  三线并行提取
       ↓
brain.md（认知内核）+ persona.md（人格）+ source_index.md（文章索引）
       ↓
  自动生成 SKILL.md
       ↓
/你的名字  ←  可以直接在 Claude Code 里调用的数字分身
```

## 快速开始

**1. 安装到 Claude Code**

```bash
cp -r . ~/.claude/skills/distill-blog-knowledge
```

**2. 准备你的文章**

支持格式：`.txt` / `.md` / `.html` / `.zip`（批量打包）

**3. 启动蒸馏**

```
/distill-blog-knowledge
```

按引导完成 5 个身份问题 + 文章导入，自动生成专属数字分身。

## 文件说明

```
distill-blog-skill/
├── SKILL.md                    ← Skill 入口
├── prompts/
│   ├── intake.md               ← 5个身份问题（了解你是谁）
│   ├── brain_extractor.md      ← 从文章提取认知内核
│   ├── brain_builder.md        ← 生成 brain.md 的模板
│   ├── persona_builder.md      ← 生成 persona.md 的模板
│   ├── source_index_builder.md ← 生成文章索引的模板
│   ├── mode_router.md          ← 对话/干活模式路由
│   ├── merger.md               ← 新文章增量合并
│   └── correction_handler.md  ← 校正处理
└── tools/
    ├── skill_writer.py         ← 生成 SKILL.md 的脚本
    ├── article_parser.py       ← 文章解析
    └── version_manager.py      ← 版本管理
```

## 示例

👉 [林少楠GCP 数字分身](https://github.com/amon339/linshaonan-GCP-skill) — 用本工具蒸馏的真实案例

## License

MIT — 欢迎 fork，蒸馏自己的数字分身。
