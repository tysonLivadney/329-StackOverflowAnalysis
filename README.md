# Stack Overflow Knowledge Network

Tyson Livadney — COSC 329

This project looks at who answers Python questions on Stack Overflow. It builds a directed network, calculates user metrics, and uses the ACM verb table to suggest Bloom levels for questions.

[Repository](https://github.com/tysonLivadney/329-StackOverflowAnalysis) | [Report in Google Docs](https://docs.google.com/document/d/1CknLy0h850kVrvJSSN2h_SVCb9MLYGPg/edit)

## Setup

Tested with Python 3.14 on Windows. Run these from the project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run the saved analysis

```powershell
python src/calculate_metrics.py
python src/make_report_figures.py
python src/make_evaluation_figures.py
```

These recreate the metric files in `outputs/` and the six report figures in `report/figures/`. The network uses the combined CSV if it exists, otherwise it uses the included snapshot. No API key is needed for the saved analysis.

For the network views:

```powershell
python src/show_network.py
python src/show_top_degree.py
python src/show_blooms.py
```

The full Bloom comparison is included in Appendix C of the PDF and [saved here](report/figures/blooms_networks.png). Regenerate it with `show_blooms.py` (saved as `outputs/blooms_networks.png`).

`show_top_activity.py` and `show_user_roles.py` provide the activity and role views used during development.

## Collect new data

```powershell
python src/collect_questions.py --limit 2500
python src/collect_answers.py
python src/convert_to_csv.py
```

Set the tag and dates in `collect_questions.py`. Without an API key, collection stops at 25 pages. To use a key, set `STACK_EXCHANGE_API_KEY` as an environment variable.

Run `python src/classify_blooms.py` for a new dataset. It will not overwrite an existing label file, so back up the old data and labels first.

## Results and status

The saved dataset contains 2,500 questions from December 28–31, 2020, with answers extending to June 2026. The network has 3,686 users and 2,794 directed edges.

Collection, CSV export, network views, the four required user metrics, and Bloom-level graphs are implemented. The keyword classifier leaves 766 questions ambiguous or unclassified.

The report's evaluation uses a **random sample of 100 questions**, not all 2,500. Agreement with the AI labels is **28% overall** and **37.33% among definite predictions**. These labels are subjective, so this is not expert-verified accuracy. The graphs still use the original keyword predictions.

Run `python src/score_sample_review.py` to reproduce the evaluation numbers. `python src/review_blooms.py` lets you check the sample yourself; your labels are saved separately.

## Tests

```powershell
python -m unittest discover -s tests -v
```

All 16 tests pass. They cover collection, graph construction, centrality/HITS, text processing, saved classifications, and evaluation calculations. Tests use fixed data and mocked API responses. Fresh Python 3.14 setup and README commands also pass; details are in `outputs/fresh_environment_results.txt`. Other test evidence is saved in `outputs/test_results.txt` and `outputs/plot_smoke_results.txt`.

## Files

| Folder | Contents |
| --- | --- |
| `src/` | Collection, network analysis, classification, review and plotting scripts |
| `data/processed/` | Original predictions, the final 100-question AI review and separate human labels |
| `data/archive/` | The earlier full-dataset AI review, kept for reference |
| `tests/data/` | Shared question and network snapshots used to reproduce the analysis |
| `outputs/` | Dataset counts, user/network metrics and sample evaluation results |
| `report/` | Report exports and generated figures |

Dataset counts, network statistics and Appendix A come from `calculate_metrics.py`. Evaluation figures and Appendix B come from `score_sample_review.py` and `make_evaluation_figures.py`. The reference labels are saved judgments; the scripts reproduce the calculations from those labels.

Raw API files stay local. Missing user IDs and self-answers are excluded from graph edges. Collection does not resume automatically after an interruption. Common coding words can cause incorrect Bloom labels.

Sources: [Stack Exchange API](https://api.stackexchange.com/docs), [ACM Bloom's for Computing](https://ccecc.acm.org/assessment/blooms-for-computing), [NetworkX](https://networkx.org/).
