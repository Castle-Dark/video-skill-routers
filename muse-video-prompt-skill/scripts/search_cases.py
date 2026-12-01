#!/usr/bin/env python3
"""Search the local apimodels Muse prompt library without network or generation."""

import argparse
import json
from collections import Counter
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", default="", help="Space-separated search terms (OR)")
    parser.add_argument("--id", help="Exact case ID, such as MV085")
    parser.add_argument("--seconds", type=float, help="Declared duration, not measured duration")
    parser.add_argument("--category")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--with-video-link", action="store_true")
    parser.add_argument("--full", action="store_true", help="Include prompt text")
    parser.add_argument("--stats", action="store_true")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    dataset = Path(__file__).resolve().parents[3] / "tools/muse-video-prompts/data/prompts.json"
    if not dataset.is_file():
        parser.error(f"Local library is missing: {dataset}")
    data = json.loads(dataset.read_text(encoding="utf-8-sig"))
    if args.stats:
        print(json.dumps({"total": len(data), "with_video_link": sum(bool(x.get("video_url")) for x in data),
                          "categories": dict(Counter(x.get("category") for x in data))}, ensure_ascii=False, indent=2))
        return
    terms = args.query.casefold().split()
    ranked = []
    for case in data:
        if args.id and case["id"].casefold() != args.id.casefold():
            continue
        if args.seconds is not None and case.get("seconds") != args.seconds:
            continue
        if args.category and case.get("category") != args.category:
            continue
        if args.with_video_link and not case.get("video_url"):
            continue
        title = " ".join(str(case.get(k) or "") for k in ("id", "title_zh", "title_en", "category_zh", "category_en")).casefold()
        body = (title + " " + str(case.get("text") or "")).casefold()
        if terms and not any(term in body for term in terms):
            continue
        score = sum(4 * (term in title) + (term in body) for term in terms)
        ranked.append((score, case))
    ranked.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    results = []
    keys = ("id", "title_zh", "title_en", "category", "language", "author", "url", "seconds", "aspect", "needs_reference", "video_url", "usage_note", "structure")
    for _, case in ranked[:args.limit]:
        item = {key: case.get(key) for key in keys}
        item["page_url"] = "https://github.com/apimodels/muse-video-prompts/blob/main/" + case["page"]
        item["local_page"] = str(dataset.parents[1] / case["page"])
        item["evidence"] = "Library entry; original post and video outcome not verified by this search."
        if args.full:
            item.update({"text": case.get("text"), "text_alt": case.get("text_alt")})
        results.append(item)
    print(json.dumps({"source": "https://github.com/apimodels/muse-video-prompts", "matches": len(ranked), "results": results}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
