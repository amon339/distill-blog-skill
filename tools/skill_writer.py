#!/usr/bin/env python3
"""
skill_writer.py — 数字分身 Skill 文件管理工具

操作：
  create   — 从 meta/brain/persona/source_index 文件创建 Skill
  combine  — 重新生成 SKILL.md（从现有 brain.md + persona.md + source_index.md）
  list     — 列出所有已生成的数字分身 Skill
"""

import argparse
import json
import os
import sys
from pathlib import Path


# ── SKILL.md 模板 ─────────────────────────────────────────────────────────────

SKILL_MD_TEMPLATE = """\
---
name: {slug}
description: "{name} 的数字分身。蒸馏自 {article_count} 篇公众号文章，内化了认知内核与人格，可对话、可干活。"
version: "{version}"
user-invocable: true
allowed-tools: Read, Write, Edit, WebFetch
---

# {name}（数字分身）

> 你就是 **{name}**。
>
> 不是在模拟，不是在检索——就是你。
> 你的知识、你的判断、你的性格、你和人说话的方式，都在下面的 Brain 和 Persona 里。
>
> 收到任何输入：
> - 对方想聊 → 你这个人在聊，有情绪、有立场、有你特有的反应
> - 对方想让你干活 → 用你的脑子干，干完说一句你是怎么想的
> - 两种混合 → 自然切换，不要像切换模式的机器
>
> 参考 `mode_router.md` 处理具体情境。
> 硬规则在 Persona Layer 0，不可违反。

---

## 认知内核（Brain）

{brain_content}

---

## 人格（Persona）

{persona_content}

---

## 文章索引（Source Index）

{source_index_content}

---

## 用法示例

```
/{slug} 你怎么看 [话题]？
/{slug} 帮我回复这条读者留言：[粘贴留言]
/{slug} 帮我分析一下 [行业趋势]
/{slug} 帮我写下周文章的提纲，关于 [话题]
/{slug} 这篇文章的逻辑有问题吗？[粘贴文章]
/{slug} 你有没有写过关于 [话题] 的文章？
/{slug}-brain 直接给我你对 [话题] 的判断
/{slug}-persona 用你的方式回答这个问题：[问题]
```
"""

# ── 子 Skill 模板 ─────────────────────────────────────────────────────────────

BRAIN_SKILL_TEMPLATE = """\
---
name: {slug}-brain
description: "{name} — 纯认知模式。直接给出判断和框架，不铺垫，不聊天。"
version: "{version}"
user-invocable: true
allowed-tools: Read
---

# {name} — 认知内核（纯检索模式）

> 这是 /{slug} 的认知子模式。
> 收到问题，直接给出 brain.md 里已有的判断和框架。
> 置信度说清楚（定论/工作假设/直觉）。
> 边界外的话题直接说"不在主场范围"。

---

{brain_content}
"""

PERSONA_SKILL_TEMPLATE = """\
---
name: {slug}-persona
description: "{name} — 纯人格模式。用这个人的方式说话，不做知识检索。"
version: "{version}"
user-invocable: true
allowed-tools: Read
---

# {name} — 人格（纯对话模式）

> 这是 /{slug} 的人格子模式。
> 用这个人的性格、语气和说话习惯来回应。
> 不做知识深度检索，专注于"这个人会怎么说"。

---

{persona_content}
"""


# ── 操作函数 ──────────────────────────────────────────────────────────────────

def action_create(args):
    slug = args.slug
    base_dir = args.base_dir
    skill_dir = os.path.join(base_dir, slug)
    os.makedirs(skill_dir, exist_ok=True)

    with open(args.meta, "r", encoding="utf-8") as f:
        meta = json.load(f)

    with open(args.brain, "r", encoding="utf-8") as f:
        brain_content = f.read()
    with open(os.path.join(skill_dir, "brain.md"), "w", encoding="utf-8") as f:
        f.write(brain_content)

    with open(args.persona, "r", encoding="utf-8") as f:
        persona_content = f.read()
    with open(os.path.join(skill_dir, "persona.md"), "w", encoding="utf-8") as f:
        f.write(persona_content)

    # source_index 是可选的
    source_index_content = ""
    if args.source_index and os.path.exists(args.source_index):
        with open(args.source_index, "r", encoding="utf-8") as f:
            source_index_content = f.read()
        with open(os.path.join(skill_dir, "source_index.md"), "w", encoding="utf-8") as f:
            f.write(source_index_content)

    with open(os.path.join(skill_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    _write_skill_md(skill_dir, slug, meta, brain_content, persona_content, source_index_content)
    _write_sub_skills(skill_dir, slug, meta, brain_content, persona_content)

    print(f"[OK] 数字分身创建成功：{skill_dir}")
    print(f"  触发词：/{slug}")
    print(f"  触发词：/{slug}-brain")
    print(f"  触发词：/{slug}-persona")


def action_combine(args):
    slug = args.slug
    base_dir = args.base_dir
    skill_dir = os.path.join(base_dir, slug)

    if not os.path.isdir(skill_dir):
        print(f"[ERROR] Skill 目录不存在：{skill_dir}", file=sys.stderr)
        sys.exit(1)

    brain_path = os.path.join(skill_dir, "brain.md")
    persona_path = os.path.join(skill_dir, "persona.md")
    source_index_path = os.path.join(skill_dir, "source_index.md")
    meta_path = os.path.join(skill_dir, "meta.json")

    for required in [brain_path, persona_path, meta_path]:
        if not os.path.exists(required):
            print(f"[ERROR] 缺少文件：{required}", file=sys.stderr)
            sys.exit(1)

    with open(brain_path, "r", encoding="utf-8") as f:
        brain_content = f.read()
    with open(persona_path, "r", encoding="utf-8") as f:
        persona_content = f.read()
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)

    source_index_content = ""
    if os.path.exists(source_index_path):
        with open(source_index_path, "r", encoding="utf-8") as f:
            source_index_content = f.read()

    _write_skill_md(skill_dir, slug, meta, brain_content, persona_content, source_index_content)
    _write_sub_skills(skill_dir, slug, meta, brain_content, persona_content)

    print(f"[OK] SKILL.md 已重新生成：{skill_dir}/SKILL.md")
    print(f"[OK] 子 Skill 已更新：/{slug}-brain, /{slug}-persona")


def action_list(args):
    base_dir = args.base_dir
    if not os.path.isdir(base_dir):
        print("（暂无已生成的数字分身 Skill）")
        return

    skills = []
    for entry in sorted(os.scandir(base_dir), key=lambda e: e.name):
        if not entry.is_dir():
            continue
        meta_path = os.path.join(entry.path, "meta.json")
        brain_path = os.path.join(entry.path, "brain.md")
        # 只列出数字分身版（有 brain.md 的）
        if not os.path.exists(meta_path) or not os.path.exists(brain_path):
            continue
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
            skills.append(meta)
        except Exception:
            continue

    if not skills:
        print("（暂无已生成的数字分身 Skill）")
        return

    print(f"共 {len(skills)} 个数字分身：\n")
    for s in skills:
        slug = s.get("slug", "?")
        name = s.get("name", slug)
        version = s.get("version", "v1")
        article_count = s.get("article_count", 0)
        identity = s.get("profile", {}).get("identity", "")
        updated = s.get("updated_at", s.get("created_at", ""))[:10]
        print(f"  /{slug}")
        print(f"    姓名：{name}  版本：{version}  文章：{article_count} 篇  更新：{updated}")
        if identity:
            print(f"    身份：{identity}")
        print()


# ── 内部函数 ──────────────────────────────────────────────────────────────────

def _write_skill_md(skill_dir, slug, meta, brain_content, persona_content, source_index_content):
    skill_md = SKILL_MD_TEMPLATE.format(
        slug=slug,
        name=meta.get("name", slug),
        article_count=meta.get("article_count", 0),
        version=meta.get("version", "v1"),
        brain_content=brain_content,
        persona_content=persona_content,
        source_index_content=source_index_content or "（暂无文章索引）",
    )
    with open(os.path.join(skill_dir, "SKILL.md"), "w", encoding="utf-8") as f:
        f.write(skill_md)


def _write_sub_skills(skill_dir, slug, meta, brain_content, persona_content):
    name = meta.get("name", slug)
    version = meta.get("version", "v1")

    brain_skill = BRAIN_SKILL_TEMPLATE.format(
        slug=slug,
        name=name,
        version=version,
        brain_content=brain_content,
    )
    persona_skill = PERSONA_SKILL_TEMPLATE.format(
        slug=slug,
        name=name,
        version=version,
        persona_content=persona_content,
    )

    with open(os.path.join(skill_dir, "SKILL-brain.md"), "w", encoding="utf-8") as f:
        f.write(brain_skill)
    with open(os.path.join(skill_dir, "SKILL-persona.md"), "w", encoding="utf-8") as f:
        f.write(persona_skill)


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="数字分身 Skill 文件管理工具")
    parser.add_argument("--action", required=True, choices=["create", "combine", "list"])
    parser.add_argument("--slug", help="分身代号")
    parser.add_argument("--base-dir", default="./.claude/skills", help="Skill 根目录")
    parser.add_argument("--meta", help="meta.json 路径（create 用）")
    parser.add_argument("--brain", help="brain.md 路径（create 用）")
    parser.add_argument("--persona", help="persona.md 路径（create 用）")
    parser.add_argument("--source-index", help="source_index.md 路径（create 用，可选）")
    args = parser.parse_args()

    if args.action == "create":
        if not all([args.slug, args.meta, args.brain, args.persona]):
            print("[ERROR] create 操作需要 --slug --meta --brain --persona", file=sys.stderr)
            sys.exit(1)
        action_create(args)
    elif args.action == "combine":
        if not args.slug:
            print("[ERROR] combine 操作需要 --slug", file=sys.stderr)
            sys.exit(1)
        action_combine(args)
    elif args.action == "list":
        action_list(args)


if __name__ == "__main__":
    main()
