import gzip
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen


QUESTIONS_URL = "https://api.stackexchange.com/2.3/questions"
SAMPLE_PATH = Path(__file__).resolve().parents[1] / "data" / "raw" / "questions_sample.json"
NUM_QUESTIONS = 10


def fetch_questions():
    params = {
        "site": "stackoverflow",
        "tagged": "python",
        "sort": "creation",
        "order": "desc",
        "pagesize": NUM_QUESTIONS,
        "filter": "withbody",
    }
    url = f"{QUESTIONS_URL}?{urlencode(params)}"
    with urlopen(url, timeout=30) as response:
        body = response.read()
        if response.headers.get("Content-Encoding") == "gzip":
            body = gzip.decompress(body)
    return json.loads(body)


def main():
    result = fetch_questions()
    SAMPLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    SAMPLE_PATH.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {len(result['items'])} questions to {SAMPLE_PATH}")


if __name__ == "__main__":
    main()
