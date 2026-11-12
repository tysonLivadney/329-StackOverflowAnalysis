# 329-StackOverflowAnalysis

A project exploring how users ask and answer Python questions on Stack Overflow.

To collect up to 500 questions, run:

```powershell
python src/collect_data.py --limit 500
```

Use --all to collect all from a given date range.
More than 25 pages requires an api key. The response will still save the first 25 pages if no key is present.

Results are saved to `data/raw/questions_sample.json`.

To collect answers for the saved questions, run `python src/collect_answers.py`. Results are saved to `data/raw/answers_sample.json`.
