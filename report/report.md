# Stack Overflow Knowledge Network

Tyson Livadney | COSC 329 | December 10, 2026

Report draft — author discussion pending

## 1 Project overview

I explored who helps whom on Stack Overflow's Python tag by collecting questions and answers, building a directed network, and analyzing user activity and centrality. I then used the ACM computing verb table to suggest Bloom levels for the same questions and visualized those categories within the network.

This report follows that development sequence. It records the implemented features, observed results, evaluation method and tests. Code and reproduction instructions are available at https://github.com/tysonLivadney/329-StackOverflowAnalysis.

## 2 Data collection and CSV export

I collected questions using the official Stack Exchange API, the `python` tag and a newest-first creation-date sort. The configured range was January 1, 2020 to January 1, 2021. The anonymous API limit of 25 pages produced a capped sample of 2,500 questions at 100 questions per page. [1]

The saved questions span December 28–31, 2020 UTC. I fetched their answers in batches of 100 question IDs, following `has_more` within each batch and respecting backoff instructions. Answers extend through June 20, 2026. The dataset therefore represents a cohort of late-2020 questions with later answers, rather than interactions confined to four days.

| Dataset item | Count |
| --- | --- |
| Questions | 2,500 |
| Answers | 3,229 |
| Questions with saved answers | 2,128 |
| Questions without saved answers | 372 |
| Joined CSV rows | 3,601 |

I joined answers to questions using `question_id`. Each answer gets one CSV row, and unanswered questions retain a row with blank answer fields. The CSV includes user IDs and readable question text. Original JSON remains local. Shared fixtures preserve the IDs and classifier inputs while omitting original code examples.

## 3 Building the network

I used NetworkX to create an arrow from each answerer to the corresponding asker. Edge weights count distinct question IDs for each directed pair, so multiple answers to one question do not inflate the weight. Node size reflects distinct questions asked plus distinct answers written in the sample.

I excluded 164 answer rows missing at least one user ID and 240 self-answer rows. Identifiable users remain nodes even when they have no included edges. Node activity retains identifiable posts, so activity and weighted degree can differ.

| Network measure | Result |
| --- | --- |
| Users | 3,686 |
| Directed user pairs | 2,794 |
| Distinct answerer-asker-question interactions | 2,813 |
| Density | 0.0002057 |
| Isolated users | 481 |
| Largest weakly connected component | 1,630 users, 44.22% |
| Pairs interacting on multiple questions | 18, or 0.64% |
| Maximum edge weight | 3 |
| Reciprocity | 0 |

The graph contains 1,706 asker-only users, 1,467 answerer-only users and 32 users with both incoming and outgoing edges. The remaining 481 users have no included edges. These roles describe the saved network, rather than users' complete Stack Overflow histories.

## 4 Refining the visualizations

The full graph was too crowded to inspect individual relationships. I first filtered by activity, then compared the top ten askers by in-degree with the top ten answerers by out-degree. I also added a connected selection and individual asker and answerer close-ups.

![Top askers and answerers](figures/degree_comparison.png)

Figure 1. Selected users ranked by their degree on the full network. The two horizontal axes use different ranges.

Filtering retains only interactions among displayed users, so active users can appear disconnected when their partners fall outside the selection. Close-ups retain the selected user's interaction partners. In category comparisons, I keep positions and node sizes fixed across panels to make changes in edges visible.

## 5 Calculating the required metrics

I calculated in-degree centrality, out-degree centrality, hub scores and authority scores on the full graph before filtering. HITS uses question-count edge weights and sum-normalized scores. [2] Appendix A reports all four scores for the top-degree selection.

User 5237560 has out-degree 25 and out-degree centrality 0.006784. User 4806357 has out-degree 23 but a higher hub score, 0.110389 compared with 0.025843. The ranking therefore changes when connection structure is considered. Because arrows point toward askers, authority describes their position as recipients of answers in this network.

## 6 Adding Bloom classifications

I implemented a keyword baseline using the six levels in the ACM CCECC Bloom's for Computing table. [3] The classifier removes HTML code examples, lowercases prose, tokenizes alphabetic words and matches complete base-form verbs or listed phrases. It uses twice the number of distinct title matches plus the number of distinct body matches as each level's score.

A unique highest score produces a suggested level. Ties become Ambiguous, and no matches become Unclassified. The score margin is the difference between the two highest scores divided by the sum of all scores. No training or parameter fitting was involved.

![Original keyword suggestions](figures/blooms_counts.png)

Figure 2. Original predictions for all 2,500 questions. The classifier assigns a definite level to 1,734 questions, giving 69.36% coverage. The other 766 questions remain unresolved.

Each question receives one classification regardless of answer count. I then attach its level to the associated interactions and count distinct questions within each level and user pair. Separate graphs implement the assignment's permitted alternative to parallel edges.

![Asker and Bloom networks](figures/network_blooms_example.png)

Figure 3. Asker 14629724 and the ten users who answered them. The selected Bloom panels retain the same users, positions and activity sizes. Arrow widths count distinct questions. Panels show original keyword predictions.

## 7 Reviewing and evaluating the classifier

I created a seed-42 evaluation sample with 15 questions from the lower-margin half of definite predictions, 15 from the higher-margin half, and 10 unresolved questions. Each margin half contains 867 questions. This evaluates both confidence groups and the classifier's abstentions.

An AI assistant contextually reviewed all 40 sampled questions using their titles, prose and available code. Reference labels include reasons, review confidence and alternative interpretations. The five existing user labels remain separate. The assistant had previously helped implement the classifier and discuss some sampled questions, so the reference is not independent expert ground truth. These results measure agreement with the AI judgments.

The review convention distinguishes prescribed implementation, conceptual explanation, mechanism comparison, debugging or optimization, and open design tasks. Some questions combine these tasks. The original predictions and reference labels remain unchanged during evaluation.

| Reviewed group | Population | Sample | Exact matches | Agreement |
| --- | --- | --- | --- | --- |
| Lower margin | 867 | 15 | 6 | 40.0% |
| Higher margin | 867 | 15 | 3 | 20.0% |
| Unresolved | 766 | 10 | 0 | 0.0% definite matches |

Across the entire reviewed sample, 9 of 40 predictions exactly match the reference, giving 22.50% accuracy. Excluding unresolved predictions gives 9/30, or 30.00%, across both confidence groups. To estimate agreement over the full 2,500-question dataset, I weight each sampled row by its group population divided by its sample size. This gives 20.81% overall accuracy when abstentions count as misses.

| Evaluation measure | Result |
| --- | --- |
| Exact accuracy across all 40 reviewed questions | 22.50% |
| Exact accuracy across the 30 definite predictions | 30.00% |
| Estimated exact accuracy across all 2,500 questions | 20.81% |
| Classification coverage across all 2,500 questions | 69.36% |
| Estimated support-weighted precision | 41.80% |
| Estimated support-weighted recall | 20.81% |
| Estimated support-weighted F1 | 21.63% |

Precision, recall and F1 use the same population weights and include abstentions as missed reference cases. Per-class results are in Appendix B. The small sample has limited coverage of some reference levels, so these estimates cannot establish reliable performance for every class.

### Partial credit sensitivity

At the reporting stage, I added an exploratory score giving 1 point for an exact match, 0.5 for an adjacent Bloom level, and 0 for a more distant prediction or abstention. This rule follows the listed order from Remembering through Creating. Bloom levels do not have a validated equal-distance scale, and this rule was chosen after reviewing the results. It is reported separately from exact accuracy and does not change precision, recall or F1.

| Partial credit measure | Result |
| --- | --- |
| Mean score across all 40 reviewed questions | 28.75% |
| Mean score across the 30 definite predictions | 38.33% |
| Population-weighted score across all 2,500 questions | 26.59% |

![Confusion counts](figures/confusion_matrix.png)

Figure 4. Unweighted counts for all 40 reviewed questions, with reference judgments on rows and keyword predictions on columns. Ambiguous and Unclassified remain explicit prediction outcomes.

## 8 Testing and reproduction

All 15 automated tests passed. Five plotting entry points also passed headless smoke tests using the saved data. The report figures and PDF were visually checked. The tests use unittest, mocked API responses and fixed fixtures, so no live API calls are needed.

| Test area | Acceptance criteria |
| --- | --- |
| API collection | Correct total limits, anonymous cap, keyed continuation, answer batching and backoff |
| CSV and graph | Expected direction, activity, unique-question weights, exclusions and isolated users |
| Text and classification | Code removal, word boundaries, phrase matching, title weighting, ties and no matches |
| Saved results | Reproduce all 2,500 labels and six scores, plus full-network counts |
| Network metrics | Known-graph centralities and HITS values; saved HITS update residual below 0.000001 and score sums equal one |
| Evaluation | Known weighted precision, recall, accuracy and abstention behavior; exact and adjacent partial-credit cases |

The data audit confirms unique question and answer IDs, zero unmatched answers and 3,601 CSV rows. The network snapshot independently reproduces 3,686 nodes, 2,794 edges and 2,813 question interactions. Test code, fixture hashes and evidence are included in `tests/`, `outputs/test_results.txt`, `outputs/plot_smoke_results.txt` and `outputs/data_audit.json`.

The README documents commands to reproduce the analysis from saved fixtures. Original raw data stays local, and a live recollection may change after edits or deletions. The 40 reference labels, rationales, confusion matrix and calculated metrics are saved under `data/processed/` and `outputs/`.

## 9 Feature status

| Original requirement | Status and evidence |
| --- | --- |
| Official API data and CSV export | Implemented; audited saved records and collector tests |
| Directed graph with activity and edge weights | Implemented; known-graph and full-snapshot tests |
| Approximately 20-node frequency views | Implemented; top-degree and activity-based plots |
| Four required user metrics | Implemented; full-network values in Appendix A |
| Bloom labels and separate level graphs | Implemented baseline; 766 questions remain unresolved |
| Classification evaluation | 40 contextual AI reference labels, exact metrics and exploratory partial credit |
| Fully reviewed labels applied to every question | Incomplete; graphs retain original predictions |

AI assistance contributed implementation, reference review, testing and report preparation. The labeling evidence remains auditable through question IDs and explanations. The final interpretation and discussion are reserved for the author.

## 10 Discussion

Author discussion pending. Before submission, replace this paragraph with your interpretation of the network and classifier results, links to relevant course concepts, and justified improvements. Supporting questions and evidence are in `discussion_notes.md`.

## References

[1] Stack Exchange API documentation. https://api.stackexchange.com/docs

[2] NetworkX HITS documentation. https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.link_analysis.hits_alg.hits.html

[3] ACM CCECC. Bloom's for Computing. https://ccecc.acm.org/assessment/blooms-for-computing

## Appendix A Selected user scores

The top ten askers by in-degree and top ten answerers by out-degree. Scores use the full network. Centralities are fractions.

| User ID | In centrality | Out centrality | Hub | Authority |
| --- | --- | --- | --- | --- |
| 10953592 | 0 | 0.00379919 | 0.00309928 | 0 |
| 13903942 | 0 | 0.00407056 | 0.0058955 | 0 |
| 14255282 | 0.00217096 | 0 | 0 | 0.00368082 |
| 14516016 | 0.00189959 | 0 | 0 | 1.89401e-06 |
| 14629724 | 0.0027137 | 0 | 0 | 0.0396075 |
| 14779296 | 0.00189959 | 0 | 0 | 0.0026591 |
| 14888814 | 0.0027137 | 0 | 0 | 0.0263105 |
| 14899604 | 0.00217096 | 0 | 0 | 0.0171243 |
| 1832058 | 0 | 0.00569878 | 0.0191529 | 0 |
| 2229945 | 0 | 0.00542741 | 5.37843e-05 | 0 |
| 2324659 | 0.00244233 | 0 | 0 | 0.000211766 |
| 4806357 | 0 | 0.00624152 | 0.110389 | 0 |
| 5237560 | 0 | 0.00678426 | 0.0258427 | 0 |
| 6006383 | 0 | 0.00651289 | 0.0482499 | 0 |
| 67579 | 0 | 0.00597015 | 6.65301e-06 | 0 |
| 758174 | 0 | 0.00434193 | 0.0156018 | 0 |
| 8106583 | 0 | 0.00597015 | 0.0594988 | 0 |
| 8124392 | 0.0027137 | 0 | 0 | 0.0115532 |
| 8439278 | 0.00217096 | 0 | 0 | 0 |
| 9816518 | 0.00217096 | 0 | 0 | 0.00152278 |

## Appendix B Per class evaluation

Metrics use population weights. Sample support is an unweighted count. Undefined values remain explicit. Weighted F1 is 21.63%, and macro F1 over reference-supported classes is 16.42%.

| Reference level | Sample support | Precision | Recall | F1 |
| --- | --- | --- | --- | --- |
| Remembering | 0 | 0.0% | Not estimable | 0.0% |
| Understanding | 2 | Not estimable | 0.0% | 0.0% |
| Applying | 17 | 41.2% | 38.9% | 40.0% |
| Analyzing | 1 | 0.0% | 0.0% | 0.0% |
| Evaluating | 19 | 50.0% | 4.8% | 8.7% |
| Creating | 1 | 20.0% | 100.0% | 33.3% |

Creating's recall depends on one reference case. No reference question was Remembering, and no definite prediction was Understanding. Aggregate precision/F1 use zero contribution for undefined class values. These limitations prevent strong per-class conclusions.
