#!/usr/bin/env python3
"""Turn GoGlobal Reddit search or subreddit recommendations into a review shortlist."""

import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from goglobal_http import APIError, data_from, request

COMMANDS = {
    "posts": ("search-posts", "posts", 25),
    "subreddits": ("recommend-subreddits", "subreddits", 10),
}

def reddit_thread(row):
    for field in ("permalink", "url"):
        url = row.get(field)
        if not isinstance(url, str):
            continue
        if url.startswith("/r/"):
            url = "https://www.reddit.com" + url
        try:
            parts = urlsplit(url)
        except ValueError:
            continue
        if parts.scheme == "https" and parts.netloc in {"reddit.com", "www.reddit.com", "old.reddit.com"}:
            segments = parts.path.strip("/").split("/")
            if (len(segments) >= 4 and segments[0] == "r" and segments[2] == "comments"
                    and segments[3].isascii() and segments[3].isalnum()):
                return "https://www.reddit.com/" + "/".join(segments[:4]) + "/"
    return None

def community_name(value):
    if not isinstance(value, str):
        return ""
    name = value.strip().removeprefix("r/")
    if name.isascii() and name.replace("_", "").isalnum():
        return name
    return ""

def shortlist(command, rows, limit):
    result = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise APIError("Unexpected candidate row")
        if command == "posts":
            url = reddit_thread(row)
            key = url.rstrip("/").rsplit("/", 1)[-1].casefold() if url else None
            item = {"title": row.get("title"), "subreddit": row.get("subreddit"),
                    "thread_url": url, "locked": row.get("locked")}
        else:
            name = community_name(row.get("name"))
            key = name.casefold() or None
            item = {"subreddit": name, "community_url": f"https://www.reddit.com/r/{name}/",
                    "reported_relevance": row.get("relevanceScore"), "reported_risk": row.get("promotionRisk")}
        if key and key not in seen:
            seen.add(key)
            result.append({**item, "decision": "needs review"})
            if len(result) == limit:
                break
    return result

def make_report(command, data, keyword, limit, live):
    _, field, _ = COMMANDS[command]
    if not isinstance(data, dict) or not isinstance(data.get(field), list):
        raise APIError(f"Expected data.{field} from GoGlobal")
    return {
        "mode": "live" if live else "synthetic",
        "keyword": keyword if live else "late freelance invoices",
        "credits_charged": data.get("creditsCharged") if live else 0,
        "reference_id": data.get("referenceId") if live else None,
        "review_shortlist": shortlist(command, data[field], limit),
    }

def demo_report(command, limit=5):
    sample = Path(__file__).with_name("demo.json")
    data = data_from(json.loads(sample.read_text(encoding="utf-8"))[command])
    return make_report(command, data, "", limit, live=False)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("--keyword", required=True)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--reference-id", help="Reuse the same value for retries of one request.")
    parser.add_argument("--live", action="store_true", help="Run a billable request instead of the synthetic demo.")
    args = parser.parse_args()
    route, _, maximum = COMMANDS[args.command]
    if not args.keyword.strip() or not 1 <= args.limit <= maximum:
        parser.error(f"Use a non-empty keyword and a limit between 1 and {maximum}.")
    try:
        if args.live:
            key = os.environ.get("GOGLOBAL_API_KEY")
            if not key:
                parser.error("Set GOGLOBAL_API_KEY for live mode.")
            body = {"keyword": args.keyword.strip(), ("limit" if args.command == "posts" else "maxSubreddits"): args.limit}
            if not args.reference_id or not args.reference_id.strip():
                parser.error("Give this live request a unique --reference-id.")
            body["referenceId"] = args.reference_id
            data = request(f"/api/v1/geo/{route}", key, body)
            report = make_report(args.command, data, args.keyword.strip(), args.limit, live=True)
        else:
            report = demo_report(args.command, args.limit)
        print(json.dumps(report, indent=2))
    except (APIError, ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")

if __name__ == "__main__":
    main()
