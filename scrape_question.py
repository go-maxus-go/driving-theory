#!/usr/bin/env python3
"""Scrape a single question from clickclickdrive.de (English or German)."""

import argparse
import json
import re
import sys
from typing import Dict, Tuple
from urllib.parse import urlparse, urlunparse


def parse_question_url(url: str) -> Tuple[str, bool, Dict[str, str], Dict[str, str], str]:
    """Parse a clickclickdrive.de question URL into metadata expected by the scraper."""
    parsed = urlparse(url)
    clean_path = parsed.path.rstrip("/")
    clean_url = urlunparse((parsed.scheme, parsed.netloc, clean_path, "", "", ""))

    parts = [p for p in clean_path.split("/") if p]
    if len(parts) < 4 or parts[0] != "fragenkatalog":
        raise ValueError(f"Unrecognized question URL format: {url}")

    if parts[1] == "en":
        if len(parts) != 5:
            raise ValueError(f"Expected /fragenkatalog/en/<theme>/<chapter>/<id>, got: {clean_path}")
        is_english = True
        theme_slug, chapter_slug, question_id = parts[2], parts[3], parts[4]
    else:
        if len(parts) != 4:
            raise ValueError(f"Expected /fragenkatalog/<theme>/<chapter>/<id>, got: {clean_path}")
        is_english = False
        theme_slug, chapter_slug, question_id = parts[1], parts[2], parts[3]

    theme_match = re.match(r"^([\d\.]+)-(.*)$", theme_slug)
    theme_num = theme_match.group(1) if theme_match else ""
    theme_name = (theme_match.group(2) if theme_match else theme_slug).replace("-", " ").title()
    theme_prefix = "Theme" if is_english else "Thema"
    theme = {
        "number": f"{theme_prefix} {theme_num}".strip(),
        "name": theme_name,
    }

    chapter_match = re.match(r"^([\d\.]+)-(.*)$", chapter_slug)
    chapter_num = chapter_match.group(1) if chapter_match else ""
    chapter_name = (chapter_match.group(2) if chapter_match else chapter_slug).replace("-", " ").title()
    chapter_suffix = "Chapter" if is_english else "Kapitel"
    chapter = {
        "number": f"{chapter_num} {chapter_suffix}".strip(),
        "name": chapter_name,
    }

    return clean_url, is_english, theme, chapter, question_id


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scrape a single driving theory question from clickclickdrive.de."
    )
    parser.add_argument(
        "url",
        help="Full clickclickdrive.de question URL (English or German)",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Write scraped JSON to this file instead of stdout",
    )
    args = parser.parse_args()

    try:
        clean_url, is_english, theme, chapter, question_id = parse_question_url(args.url)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if is_english:
        from scraper import DrivingTheoryScraper
        scraper = DrivingTheoryScraper(delay=0)
    else:
        from scraper_de import DrivingTheoryScraperDE
        scraper = DrivingTheoryScraperDE(delay=0)
    data = scraper.scrape_question_details(clean_url, theme, chapter, question_id)
    if not data:
        print(f"Error: failed to scrape {clean_url}", file=sys.stderr)
        return 1

    output_json = json.dumps(data, indent=2, ensure_ascii=False)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output_json + "\n")
        print(f"Saved to {args.output}")
    else:
        print(output_json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
