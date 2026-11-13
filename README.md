# 329-StackOverflowAnalysis

A project exploring how users ask and answer Python questions on Stack Overflow.

To collect up to 500 questions, run:

```powershell
python src/collect_questions.py --limit 500
```

Use --all to collect all from a given date range.
More than 25 pages requires an api key. The response will still save the first 25 pages (100 questions each) if no key is present.

Results are saved to `data/raw/questions_sample.json`.

To collect answers for the saved questions, run `python src/collect_answers.py`. Results are saved to `data/raw/answers_sample.json`.

Run `python src/convert_to_csv.py` to join the saved questions and answers in `data/processed/questions_and_answers.csv`.
