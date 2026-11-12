import argparse
import gzip
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen


QUESTIONS_URL = "https://api.stackexchange.com/2.3/questions"
SAMPLE_PATH = Path(__file__).resolve().parents[1] / "data" / "raw" / "questions_sample.json"
PAGE_SIZE = 100
ANONYMOUS_PAGE_LIMIT = 25
DEFAULT_LIMIT = 10
FROM_DATE = "2020-01-01"
TO_DATE = "2021-01-01"


def utc_timestamp(date):
    return int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp())


def fetch_questions_page(page, api_key):
    params = {
        "site": "stackoverflow",
        "tagged": "python",
        "sort": "creation",
        "order": "desc",
        "page": page,
        "pagesize": PAGE_SIZE,
        "filter": "withbody",
        "fromdate": utc_timestamp(FROM_DATE),
        "todate": utc_timestamp(TO_DATE),
    }
    if api_key:
        params["key"] = api_key
    return fetch_json(QUESTIONS_URL, params)


def fetch_json(endpoint, params):
    url = f"{endpoint}?{urlencode(params)}"
    with urlopen(url, timeout=30) as response:
        body = response.read()
        if response.headers.get("Content-Encoding") == "gzip":
            body = gzip.decompress(body)
    return json.loads(body)


def fetch_questions(limit, api_key=None):
    questions = []
    page = 1

    while True:
        result = fetch_questions_page(page, api_key)
        questions.extend(result["items"])
        print(f"Fetched page {page}: {len(result['items'])} questions")

        if limit is not None and len(questions) >= limit:
            return questions[:limit]
        if not result["has_more"]:
            return questions
        if not api_key and page == ANONYMOUS_PAGE_LIMIT:
            print("Reached the 25-page limit without an API key. Saving the questions fetched so far.")
            return questions
        if result["quota_remaining"] == 0:
            raise RuntimeError("Stack Exchange API quota ran out before collection finished.")

        time.sleep(result.get("backoff", 0))
        page += 1


def main():
    parser = argparse.ArgumentParser(description="Collect Stack Overflow Python questions.")
    size = parser.add_mutually_exclusive_group()
    size.add_argument("--limit", type=int, default=DEFAULT_LIMIT, help="Maximum questions to save (default: 10).")
    size.add_argument("--all", action="store_true", help="Continue until the API has no more results.")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be a positive integer")

    try:
        questions = fetch_questions(
            None if args.all else args.limit,
            os.environ.get("STACK_EXCHANGE_API_KEY"),
        )
    except RuntimeError as error:
        parser.exit(1, f"{error}\n")
    SAMPLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    result = {"items": questions}
    SAMPLE_PATH.write_text(json.dumps(result, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"Saved {len(questions)} questions to {SAMPLE_PATH}")


if __name__ == "__main__":
    main()
