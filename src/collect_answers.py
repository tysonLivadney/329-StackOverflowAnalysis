"""Collect answers for the questions already saved by collect_questions.py."""

import json
import os
import time
from itertools import batched
from urllib.error import URLError

from collect_questions import ANONYMOUS_PAGE_LIMIT, PAGE_SIZE, SAMPLE_PATH, fetch_json


ANSWERS_URL = "https://api.stackexchange.com/2.3/questions/{ids}/answers"
ANSWERS_PATH = SAMPLE_PATH.with_name("answers_sample.json")
QUESTION_BATCH_SIZE = 100


def fetch_answers(question_ids, api_key=None):
    answers = []
    previous_page = None

    for batch_number, batch in enumerate(batched(question_ids, QUESTION_BATCH_SIZE), start=1):
        ids = ";".join(str(question_id) for question_id in batch)
        endpoint = ANSWERS_URL.format(ids=ids)
        params = {"site": "stackoverflow", "sort": "creation", "order": "asc", "pagesize": PAGE_SIZE}
        if api_key:
            params["key"] = api_key

        page = 1
        while True:
            # The API's backoff applies to the endpoint, including across batches.
            if previous_page is not None:
                if previous_page["quota_remaining"] == 0:
                    raise RuntimeError("API quota ran out before answer collection finished.")
                time.sleep(previous_page.get("backoff", 0))

            params["page"] = page
            result = fetch_json(endpoint, params)
            answers.extend(result["items"])
            print(f"Batch {batch_number}, page {page}: {len(result['items'])} answers", flush=True)
            previous_page = result

            if not result["has_more"]:
                break
            if not api_key and page == ANONYMOUS_PAGE_LIMIT:
                raise RuntimeError(
                    f"Batch {batch_number} has more than 25 pages of answers. "
                    "Use a smaller QUESTION_BATCH_SIZE or set STACK_EXCHANGE_API_KEY."
                )
            page += 1

    return answers


def main():
    try:
        questions = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))["items"]
        question_ids = list(dict.fromkeys(question["question_id"] for question in questions))
        answers = fetch_answers(question_ids, os.environ.get("STACK_EXCHANGE_API_KEY"))
    except FileNotFoundError:
        raise SystemExit("Run collect_questions.py first to save the questions.") from None
    except (RuntimeError, URLError) as error:
        raise SystemExit(f"Could not finish collecting answers: {error}") from None

    ANSWERS_PATH.write_text(json.dumps({"items": answers}, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(answers)} answers for {len(question_ids)} questions to {ANSWERS_PATH}")


if __name__ == "__main__":
    main()
