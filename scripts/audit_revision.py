#!/usr/bin/env python3
"""Audit a Chinese academic revision without claiming detector outcomes."""

from __future__ import annotations

import argparse
import difflib
import re
from pathlib import Path

TOKEN_PATTERNS = {
    "numbers": r"(?<![A-Za-z0-9_.])[-+]?\d+(?:\.\d+)?%?",
    "citations": r"\[[0-9,\-–—\s]+\]|\（[^（）]{0,40}?(?:19|20)\d{2}[^（）]{0,20}?\）",
    "latin_terms": r"\b[A-Za-z][A-Za-z0-9_.+\-/]*\b",
}
LOGIC_TERMS = (
    "因此", "因而", "导致", "由于", "但是", "然而", "尽管", "如果", "只有",
    "可能", "或许", "表明", "提示", "支持", "证明", "相关", "显著",
)


def read_text(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def extract(pattern: str, text: str) -> list[str]:
    return re.findall(pattern, text)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="核对论文润色前后的保护项与修改幅度，不预测任何 AI 检测结果。"
    )
    parser.add_argument("original")
    parser.add_argument("revised")
    args = parser.parse_args()

    original, revised = read_text(args.original), read_text(args.revised)
    ratio = difflib.SequenceMatcher(None, original, revised).ratio()
    print(f"字符相似度: {ratio:.1%}（仅表示文本改动幅度）")

    risks = 0
    for label, pattern in TOKEN_PATTERNS.items():
        before, after = extract(pattern, original), extract(pattern, revised)
        if before != after:
            risks += 1
            print(f"[高风险] {label} 发生变化")
            print(f"  原文: {before}")
            print(f"  修订: {after}")

    changed_logic = [
        term for term in LOGIC_TERMS
        if original.count(term) != revised.count(term)
    ]
    if changed_logic:
        risks += 1
        print("[需复核] 逻辑或证据强度词数量变化: " + "、".join(changed_logic))

    if ratio < 0.65:
        risks += 1
        print("[需复核] 改动幅度较大，建议逐句确认事实与论证关系。")

    if risks == 0:
        print("[通过] 未发现脚本可识别的高风险变化；仍需作者人工复核。")
    else:
        print(f"共发现 {risks} 类风险或待复核项。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
