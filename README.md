# 329 Stack Overflow Analysis

Tyson Livadney — COSC 329

[Repository](https://github.com/tysonLivadney/329-StackOverflowAnalysis)

This project studies who answers Python questions on Stack Overflow. It builds a weighted directed network and uses the ACM computing verb table to suggest Bloom levels for questions.

## Status

| Feature from the project plan | Status |
| --- | --- |
| Official API collection and CSV export | Complete for the saved sample |
| Directed answerer-to-asker graph with activity sizes and weighted edges | Complete |
| Approximately 20-user views and individual close-ups | Complete |
| In-degree and out-degree centrality, hub and authority scores | Complete, tested on the full network |
| Bloom keyword classification and separate level graphs | Working baseline; 766 questions remain ambiguous or unclassified |
| Classification evaluation | 40-question contextual AI reference review complete; human review has 5 saved labels |
| Report draft and test evidence | Author discussion pending; in `report/report.md`, `report/report.pdf`, and `outputs/` |

The keyword baseline agrees with the AI reference on an estimated 30.0% of questions it classifies. Its coverage is 69.36%. These are small-sample estimates against AI judgments, not expert-validated accuracy. See the report for precision, recall, F1 and limitations.

## Setup

Use Python 3.12 or newer. The project was tested with Python 3.14.2 on Windows.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Run commands from the repository root.

## Reproduce the saved analysis without the API

Raw API files and the full combined CSV stay local. The repository includes a text-free network snapshot, a code-stripped question snapshot, the original keyword predictions, and the evaluation sample.

```powershell
Copy-Item tests/data/network_snapshot.csv data/processed/questions_and_answers.csv
python src/build_network.py
python src/calculate_metrics.py
python src/show_top_degree.py
python src/show_blooms.py
python src/show_top_activity.py
python src/show_user_roles.py
python src/score_blooms.py
```

The copy command replaces the local combined CSV with the network-only fixture. Back up a full local CSV first if you want to retain its question text. Network and Bloom plotting use IDs from this fixture and the saved classification file.

Most scripts write to `outputs/`. `show_top_degree.py`, `show_network.py`, and `show_top_activity.py` open plot windows. `show_user_roles.py` saves images to the root-level `presentation_outputs/` folder. The report figures can be regenerated with `python src/make_report_figures.py`.

## Collect a new dataset

```powershell
python src/collect_questions.py --limit 2500
python src/collect_answers.py
python src/convert_to_csv.py
```

Set dates in `collect_questions.py`. Without a key, collection stops at 25 pages and saves the questions fetched. Set the `STACK_EXCHANGE_API_KEY` environment variable to use a registered app key. Keep keys out of Git.

The saved 2,500 questions span December 28–31, 2020 UTC. The configured range was the whole of 2020, sorted newest first. Answers to these questions extend through June 20, 2026. A fresh API run may return changed or deleted posts, so use the fixtures for exact reproducibility.

For new questions, run `python src/classify_blooms.py`. It refuses to overwrite existing labels. Back up the old classification and evaluation files before creating a different dataset. Keep IDs consistent across questions, answers and labels.

## Review and evaluate Bloom labels

```powershell
python src/evaluate_blooms.py
python src/review_blooms.py
python src/evaluate_blooms.py
python src/score_blooms.py
```

The first three commands create or resume the seed-42 human review sample and report human-label agreement. In the terminal, choose `1–6`, `s` to skip, or `q` to quit. Decisions save after each question.

`score_blooms.py` evaluates the unchanged predictions against the separate `blooms_ai_reference.csv`. It uses stratum weights, exports a confusion matrix and per-class precision/recall/F1, and leaves human labels unchanged. It also reports exact accuracy across all 40 reviewed questions and a separate exploratory adjacent-level partial-credit score. The 40 reference labels include reasons and alternative interpretations.

## Tests and data

```powershell
python -m unittest discover -s tests -v
```

All 15 tests passed. Five plotting commands also passed headless smoke tests, recorded in outputs/plot_smoke_results.txt. They check known graph examples, excluded interactions, unique-question edge weights, centrality and HITS equations, whole-word matching, HTML code removal, score ties, pagination, backoff and all 2,500 saved keyword outputs. Collection tests use mocked API responses and make no network requests.

Test cases are in `tests/test_project.py`. Fixtures and their hashes are in `tests/data/`. Saved evidence is in `outputs/test_results.txt`, `outputs/data_audit.json`, and `outputs/blooms_evaluation_metrics.json`. Passing implementation tests does not establish classification accuracy.

## Files

| Location | Purpose |
| --- | --- |
| `src/collect_questions.py`, `collect_answers.py` | API collection |
| `src/convert_to_csv.py`, `build_network.py` | Join records and build the directed graph |
| `src/calculate_metrics.py` | Full-network user scores and summary statistics |
| `src/show_*.py` | Network views, role charts and Bloom graphs |
| `src/classify_blooms.py` | Fixed verb-matching classifier, with no training |
| `src/evaluate_blooms.py`, `review_blooms.py`, `score_blooms.py` | Human review and AI-reference evaluation |
| `data/raw/` | Local original API JSON |
| `data/processed/` | Combined CSV, frozen predictions and review labels |
| `tests/` | Repeatable tests and reproducibility fixtures |
| `outputs/` | Metric tables, evaluation results and generated figures |
| `report/` | Editable report, PDF and report figures |

## Known limitations

- Keyword matches can be nouns, code terminology or incidental words. Only base forms match. A large margin is not a calibrated confidence probability.
- Existing Bloom plots use the original predictions. Manual and AI reference corrections do not replace the full dataset's labels.
- Missing user IDs and self-answers are excluded from edges. Node activity still counts identifiable posts, so activity roles can differ from edge-based roles.
- Graph views show only edges among selected users. The top-degree plot's purple color means membership in both top-ten lists; the user-role chart defines both roles using incoming and outgoing edges across the full graph.
- Data collection has no persistent resume checkpoint. Interrupted runs and answer batches that exceed the anonymous cap need a rerun or smaller batches.
- Full question code can contain credentials copied into public posts. Original code is omitted from the shared snapshots. Raw source data is not committed.

## Sources

- [Stack Exchange API](https://api.stackexchange.com/docs)
- [ACM Bloom's for Computing](https://ccecc.acm.org/assessment/blooms-for-computing)
- [NetworkX HITS](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.link_analysis.hits_alg.hits.html)
