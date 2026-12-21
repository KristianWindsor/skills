#!/usr/bin/env python3
"""Count what the preview banners show.

Usage: count.py FILE [FILE ...]

For a description (.md), prints the visible word count: link targets, bare URLs, HTML tags
and tracker link-definition lines aren't counted. For a titles file (one title per line),
prints each title's character count.
"""
import re
import sys


def visible_words(text):
    text = re.sub(r"(?ms)^(```|~~~).*?^\1\s*$", " ", text)  # fenced code blocks
    text = re.sub(r"(?m)^\[[^\]]+\]:\s+\S+.*$", " ", text)  # link-definition lines
    text = re.sub(r"\]\([^)]*\)", "]", text)
    text = re.sub(r"<[^>]+>|https?://\S+", " ", text)
    return sum(1 for w in text.split() if re.search(r"[A-Za-z0-9]", w))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for path in sys.argv[1:]:
        text = open(path, encoding="utf-8").read()
        if path.endswith(".txt"):
            for i, line in enumerate((l.strip() for l in text.splitlines()), 1):
                if line:
                    print(f"{path} title {i}: {len(line)} chars  {line}")
        else:
            print(f"{path}: {visible_words(text)} words")


if __name__ == "__main__":
    main()
