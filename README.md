# 329-StackOverflowAnalysis

Analyze how users ask and answer Python questions on Stack Overflow, using a directed network and preliminary Bloom's taxonomy labels.

## Setup

Create and activate a virtual environment, then install the dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Collect data

```powershell
python src/collect_questions.py --limit 2500
python src/collect_answers.py
python src/convert_to_csv.py
```

Set the date range in `collect_questions.py`. Without an API key, collection stops after 25 pages. Raw data goes in `data/raw/` and the combined CSV goes in `data/processed/`.

## Analyze and plot

```powershell
python src/calculate_metrics.py
python src/show_top_degree.py
python src/classify_blooms.py
python src/show_blooms.py
python src/presentation_figures.py
```

Metrics and saved figures go in `outputs/`. Bloom labels are keyword-based suggestions. The classifier preserves existing label files by refusing to overwrite them.

Optional manual evaluation:

```powershell
python src/evaluate_blooms.py
python src/review_blooms.py
python src/evaluate_blooms.py
```
