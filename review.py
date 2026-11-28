#!/usr/bin/env python3
"""Combine discovery reports into an offline CSV for human community review."""

import argparse
import csv
import json
from pathlib import Path
from urllib.parse import urlsplit

from discover import community_name, demo_report, reddit_thread

COLUMNS = (
    "mode", "keywords", "reference_ids", "candidate_type", "subreddit", "title", "source_url",
    "rules_url", "locked", "reported_relevance", "reported_risk", "decision", "reviewer", "review_notes",
)

def community_url(name):
    return f"https://www.reddit.com/r/{name}/"

def candidate(row):
    if row.get("thread_url"):
        url = reddit_thread({"permalink": row["thread_url"]})
        if not url:
            raise ValueError("Invalid Reddit thread URL in input")
        path = urlsplit(url).path.strip("/").split("/")
        name = community_name(path[1])
        if not name:
            raise ValueError("Invalid Reddit community in thread URL")
        return ("thread", path[3].casefold()), name, url
    name = community_name(row.get("subreddit"))
    if not name or row.get("community_url") != community_url(name):
        raise ValueError("Invalid Reddit community URL in input")
    return ("community", name.casefold()), name, community_url(name)

def worksheet(reports):
    by_candidate = {}
    modes = set()
    for report in reports:
        if not isinstance(report, dict) or report.get("mode") not in ("live", "synthetic"):
            raise ValueError("Expected GoGlobal discovery report with live or synthetic mode")
        rows = report.get("review_shortlist")
        keyword = report.get("keyword")
        reference = report.get("reference_id")
        if not isinstance(rows, list) or not isinstance(keyword, str) or not keyword.strip():
            raise ValueError("Expected a keyword and review_shortlist in every report")
        if reference is not None and not isinstance(reference, str):
            raise ValueError("Expected a text reference ID")
        modes.add(report["mode"])
        if len(modes) != 1:
            raise ValueError("Keep live and synthetic review sheets separate")
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError("Invalid candidate in review_shortlist")
            key, name, link = candidate(row)
            entry = by_candidate.setdefault(key, {
                "mode": report["mode"], "keywords": {}, "reference_ids": {},
                "candidate_type": key[0], "subreddit": name, "title": row.get("title"),
                "source_url": link, "rules_url": community_url(name) + "about/rules/",
                "locked": row.get("locked"), "reported_relevance": row.get("reported_relevance"),
                "reported_risk": row.get("reported_risk"), "decision": "needs review",
            })
            entry["keywords"][keyword] = None
            if reference:
                entry["reference_ids"][reference] = None
    return [
        {**entry, "keywords": json.dumps(list(entry["keywords"]), ensure_ascii=False),
         "reference_ids": json.dumps(list(entry["reference_ids"]), ensure_ascii=False)}
        for entry in by_candidate.values()
    ]

def spreadsheet_cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", action="append", type=Path, help="Repeat for every discovery report.")
    parser.add_argument("--output", type=Path, required=True, help="Write a fresh worksheet.")
    args = parser.parse_args()
    try:
        reports = [demo_report("posts"), demo_report("subreddits")] if args.demo else [
            json.loads(path.read_text(encoding="utf-8")) for path in args.input
        ]
        rows = worksheet(reports)
        with args.output.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n", quoting=csv.QUOTE_ALL)
            writer.writerow(COLUMNS)
            writer.writerows([spreadsheet_cell(row.get(column)) for column in COLUMNS] for row in rows)
        print(f"Wrote {len(rows)} review candidates to {args.output}")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")

if __name__ == "__main__":
    main()
