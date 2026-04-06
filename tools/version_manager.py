#!/usr/bin/env python3
"""
version_manager.py — 账号 Skill 版本管理工具

操作：
  backup   — 备份当前版本到 .versions/ 目录
  rollback — 回滚到指定版本
  list     — 列出所有历史版本
"""

import argparse
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path


def get_versions_dir(skill_dir: str) -> str:
    return os.path.join(skill_dir, ".versions")


def action_backup(args):
    slug = args.slug
    base_dir = args.base_dir
    skill_dir = os.path.join(base_dir, slug)

    if not os.path.isdir(skill_dir):
        print(f"[ERROR] Skill 目录不存在：{skill_dir}", file=sys.stderr)
        sys.exit(1)

    # 读取当前版本号
    meta_path = os.path.join(skill_dir, "meta.json")
    version = "v1"
    if os.path.exists(meta_path):
        with open(meta_path, "r", encoding="utf-8") as f:
            meta = json.load(f)
        version = meta.get("version", "v1")

    # 创建版本目录
    versions_dir = get_versions_dir(skill_dir)
    os.makedirs(versions_dir, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_name = f"{version}_{timestamp}"
    backup_dir = os.path.join(versions_dir, backup_name)
    os.makedirs(backup_dir, exist_ok=True)

    # 备份核心文件
    files_to_backup = ["account.md", "voice.md", "meta.json", "SKILL.md"]
    backed_up = []
    for fname in files_to_backup:
        src = os.path.join(skill_dir, fname)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(backup_dir, fname))
            backed_up.append(fname)

    print(f"[OK] 版本备份成功：{backup_name}")
    print(f"  备份路径：{backup_dir}")
    print(f"  备份文件：{', '.join(backed_up)}")
    return backup_name


def action_rollback(args):
    slug = args.slug
    version = args.version
    base_dir = args.base_dir
    skill_dir = os.path.join(base_dir, slug)
    versions_dir = get_versions_dir(skill_dir)

    if not os.path.isdir(versions_dir):
        print(f"[ERROR] 没有找到版本记录：{versions_dir}", file=sys.stderr)
        sys.exit(1)

    # 查找匹配的版本目录
    matching = [
        d for d in os.listdir(versions_dir)
        if d.startswith(version) or d == version
    ]

    if not matching:
        print(f"[ERROR] 未找到版本 {version}，可用版本：", file=sys.stderr)
        for d in sorted(os.listdir(versions_dir)):
            print(f"  {d}", file=sys.stderr)
        sys.exit(1)

    if len(matching) > 1:
        matching_sorted = sorted(matching)
        print(f"[WARN] 找到多个匹配版本，使用最新的：{matching_sorted[-1]}")
        backup_name = matching_sorted[-1]
    else:
        backup_name = matching[0]

    backup_dir = os.path.join(versions_dir, backup_name)

    # 先备份当前版本
    print(f"[INFO] 先备份当前版本...")
    action_backup(args)

    # 恢复文件
    files_to_restore = ["account.md", "voice.md", "meta.json", "SKILL.md"]
    restored = []
    for fname in files_to_restore:
        src = os.path.join(backup_dir, fname)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(skill_dir, fname))
            restored.append(fname)

    print(f"[OK] 已回滚到版本：{backup_name}")
    print(f"  恢复文件：{', '.join(restored)}")


def action_list(args):
    slug = args.slug
    base_dir = args.base_dir
    skill_dir = os.path.join(base_dir, slug)
    versions_dir = get_versions_dir(skill_dir)

    if not os.path.isdir(versions_dir):
        print(f"/{slug} 暂无历史版本")
        return

    versions = sorted(os.listdir(versions_dir), reverse=True)
    if not versions:
        print(f"/{slug} 暂无历史版本")
        return

    print(f"/{slug} 的历史版本（共 {len(versions)} 个）：\n")
    for v in versions:
        vdir = os.path.join(versions_dir, v)
        meta_path = os.path.join(vdir, "meta.json")
        article_count = "?"
        if os.path.exists(meta_path):
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
            article_count = meta.get("article_count", "?")
        print(f"  {v}（文章数：{article_count}）")
        print(f"    回滚命令：/blog-rollback {slug} {v}")
    print()


def main():
    parser = argparse.ArgumentParser(description="账号 Skill 版本管理工具")
    parser.add_argument("--action", required=True, choices=["backup", "rollback", "list"])
    parser.add_argument("--slug", required=True, help="账号代号")
    parser.add_argument("--base-dir", default="./.claude/skills", help="Skill 根目录")
    parser.add_argument("--version", help="目标版本（rollback 用）")
    args = parser.parse_args()

    if args.action == "backup":
        action_backup(args)
    elif args.action == "rollback":
        if not args.version:
            print("[ERROR] rollback 操作需要 --version", file=sys.stderr)
            sys.exit(1)
        action_rollback(args)
    elif args.action == "list":
        action_list(args)


if __name__ == "__main__":
    main()
