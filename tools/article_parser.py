#!/usr/bin/env python3
"""
article_parser.py — 公众号文章解析器

支持格式：TXT、MD、HTML（微信文章导出）、PDF 文本层、DOCX、ZIP 批量包
输出：清洗后的纯文本，按文章分割，附元信息
"""

import argparse
import os
import sys
import json
import zipfile
import re
from pathlib import Path

# ── 格式检测 ──────────────────────────────────────────────────────────────────

def detect_format(filepath: str) -> str:
    ext = Path(filepath).suffix.lower()
    format_map = {
        ".txt": "txt",
        ".md": "md",
        ".html": "html",
        ".htm": "html",
        ".pdf": "pdf",
        ".docx": "docx",
        ".zip": "zip",
    }
    return format_map.get(ext, "txt")


# ── 各格式解析器 ──────────────────────────────────────────────────────────────

def parse_txt(filepath: str) -> list[dict]:
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        content = f.read().strip()
    return [{"title": Path(filepath).stem, "content": content, "source": filepath}]


def parse_md(filepath: str) -> list[dict]:
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        content = f.read().strip()
    # 提取第一个 H1 作为标题
    title_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
    title = title_match.group(1) if title_match else Path(filepath).stem
    return [{"title": title, "content": content, "source": filepath}]


def parse_html(filepath: str) -> list[dict]:
    try:
        from html.parser import HTMLParser

        class ArticleExtractor(HTMLParser):
            def __init__(self):
                super().__init__()
                self.in_body = False
                self.skip_tags = {"script", "style", "nav", "header", "footer", "aside"}
                self.current_tag = None
                self.skip_depth = 0
                self.text_parts = []

            def handle_starttag(self, tag, attrs):
                self.current_tag = tag
                if tag in self.skip_tags:
                    self.skip_depth += 1

            def handle_endtag(self, tag):
                if tag in self.skip_tags and self.skip_depth > 0:
                    self.skip_depth -= 1

            def handle_data(self, data):
                if self.skip_depth == 0:
                    stripped = data.strip()
                    if stripped:
                        self.text_parts.append(stripped)

        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            html_content = f.read()

        # 提取 title 标签
        title_match = re.search(r"<title[^>]*>([^<]+)</title>", html_content, re.IGNORECASE)
        title = title_match.group(1).strip() if title_match else Path(filepath).stem

        extractor = ArticleExtractor()
        extractor.feed(html_content)
        content = "\n".join(extractor.text_parts)

        # 清理多余空行
        content = re.sub(r"\n{3,}", "\n\n", content)

        return [{"title": title, "content": content.strip(), "source": filepath}]

    except Exception as e:
        print(f"[WARN] HTML 解析失败，回退到纯文本: {e}", file=sys.stderr)
        return parse_txt(filepath)


def parse_pdf(filepath: str) -> list[dict]:
    try:
        import subprocess
        result = subprocess.run(
            ["python3", "-c", f"""
import sys
try:
    import pdfminer.high_level as pdfminer
    text = pdfminer.extract_text('{filepath}')
    print(text)
except ImportError:
    try:
        import pypdf
        reader = pypdf.PdfReader('{filepath}')
        pages = [page.extract_text() or '' for page in reader.pages]
        print('\\n'.join(pages))
    except ImportError:
        print('NO_PDF_LIB', file=sys.stderr)
        sys.exit(1)
"""],
            capture_output=True, text=True, timeout=60
        )
        if result.returncode == 0 and result.stdout.strip():
            content = result.stdout.strip()
            return [{"title": Path(filepath).stem, "content": content, "source": filepath}]
    except Exception:
        pass

    print(f"[WARN] PDF 解析需要 pdfminer.six 或 pypdf 库。请运行: pip install pdfminer.six", file=sys.stderr)
    return [{"title": Path(filepath).stem, "content": f"[PDF 文件，请手动提取文本：{filepath}]", "source": filepath}]


def parse_docx(filepath: str) -> list[dict]:
    try:
        import subprocess
        result = subprocess.run(
            ["python3", "-c", f"""
import sys
try:
    from docx import Document
    doc = Document('{filepath}')
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    print('\\n'.join(paragraphs))
except ImportError:
    print('NO_DOCX_LIB', file=sys.stderr)
    sys.exit(1)
"""],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0 and result.stdout.strip():
            content = result.stdout.strip()
            return [{"title": Path(filepath).stem, "content": content, "source": filepath}]
    except Exception:
        pass

    print(f"[WARN] DOCX 解析需要 python-docx 库。请运行: pip install python-docx", file=sys.stderr)
    return [{"title": Path(filepath).stem, "content": f"[DOCX 文件，请手动提取文本：{filepath}]", "source": filepath}]


def parse_zip(filepath: str, output_dir: str = "/tmp") -> list[dict]:
    articles = []
    extract_dir = os.path.join(output_dir, f"zip_extract_{Path(filepath).stem}")
    os.makedirs(extract_dir, exist_ok=True)

    with zipfile.ZipFile(filepath, "r") as zf:
        zf.extractall(extract_dir)

    for root, dirs, files in os.walk(extract_dir):
        # 跳过 macOS 生成的 __MACOSX 目录
        dirs[:] = [d for d in dirs if d != "__MACOSX"]
        for fname in sorted(files):
            fpath = os.path.join(root, fname)
            fmt = detect_format(fpath)
            if fmt == "zip":
                continue  # 不递归处理嵌套 zip
            try:
                parsed = parse_file(fpath, fmt)
                articles.extend(parsed)
            except Exception as e:
                print(f"[WARN] 跳过 {fpath}: {e}", file=sys.stderr)

    return articles


# ── 统一入口 ──────────────────────────────────────────────────────────────────

def parse_file(filepath: str, fmt: str = "auto") -> list[dict]:
    if fmt == "auto":
        fmt = detect_format(filepath)

    parsers = {
        "txt": parse_txt,
        "md": parse_md,
        "html": parse_html,
        "pdf": parse_pdf,
        "docx": parse_docx,
    }

    if fmt == "zip":
        return parse_zip(filepath)

    parser = parsers.get(fmt, parse_txt)
    return parser(filepath)


# ── 输出格式化 ────────────────────────────────────────────────────────────────

def format_output(articles: list[dict]) -> str:
    parts = []
    for i, article in enumerate(articles, 1):
        header = f"{'='*60}\n【文章 {i}】{article['title']}\n来源：{article['source']}\n{'='*60}"
        parts.append(header)
        parts.append(article["content"])
        parts.append("")
    return "\n".join(parts)


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="公众号文章解析器")
    parser.add_argument("--file", required=True, help="输入文件路径")
    parser.add_argument("--output", default="/tmp/blog_articles.txt", help="输出文件路径")
    parser.add_argument("--format", default="auto", help="文件格式（auto/txt/md/html/pdf/docx/zip）")
    parser.add_argument("--json", action="store_true", help="输出 JSON 格式")
    args = parser.parse_args()

    if not os.path.exists(args.file):
        print(f"[ERROR] 文件不存在：{args.file}", file=sys.stderr)
        sys.exit(1)

    articles = parse_file(args.file, args.format)

    if not articles:
        print("[WARN] 未解析到任何文章内容", file=sys.stderr)
        sys.exit(1)

    if args.json:
        output = json.dumps(articles, ensure_ascii=False, indent=2)
    else:
        output = format_output(articles)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(output)

    print(f"[OK] 解析完成：共 {len(articles)} 篇文章 → {args.output}")
    for a in articles:
        title = a["title"][:40] + ("..." if len(a["title"]) > 40 else "")
        word_count = len(a["content"])
        print(f"  · {title}（{word_count} 字符）")


if __name__ == "__main__":
    main()
