# Discussion planning notes

These prompts are for Tyson to write the discussion. They are not a finished discussion section.

## Results worth interpreting

- Only 18 of 2,794 directed pairs involved multiple questions. Was this what you expected? How could limiting the question cohort affect the number of repeated ties?
- There are 1,706 asker-only users, 1,467 answerer-only users, 32 users with both graph roles and 481 isolated users. What can these roles tell you, and what relationships might the sample miss?
- The top out-degree is 25 and top in-degree is 10. Does this support a pattern of some answerers helping many occasional askers? Avoid treating degree as a post count or expertise score.
- User 4806357 has a higher hub score than user 5237560 despite a lower out-degree. Explain what this changes about your interpretation of user importance.
- The questions come from December 28–31, 2020, but answers extend to June 2026. Explain this cohort design rather than calling the whole graph four days of activity.

## Classification findings

- Exact agreement is 9/40 (22.50%) across the complete reviewed sample, including abstentions, and 9/30 (30.00%) on definite predictions.
- The population-weighted estimate is 20.81% overall with 69.36% coverage. This accounts for sampling 15 from each definite group and 10 unresolved questions.
- Low-margin agreement is 6/15 and high-margin agreement is 3/15. Does this support using the margin as confidence? The sample is too small to claim a general inverse relationship.
- Adjacent-level partial credit increases the whole-sample score to 28.75%, and the population-weighted score to 26.59%. Explain why this does not turn a weak baseline into a reliable model.
- Consider examples involving 'list', 'model', 'create' and debugging. What context does verb matching lose?
- Does removing code help prevent incidental matches? What necessary context can it also remove?
- AI supplied the 40 contextual reference judgments and previously helped with some examples. Explain why this is limited evaluation evidence and why independent reviewers could disagree.

## Course concepts and improvements

- Connect observed errors to tokenization, document representations and the loss of word meaning in simple lexical features.
- Would lemmatization improve recall? Could it also create additional false matches?
- What would you change about title weighting, request detection or debugging rules?
- How could document vectors and Naive Bayes provide a comparison? What labels, held-out data and baseline would be needed?
- Could a larger or more evenly sampled question cohort change the network? The collaborative-filtering material discusses sparse interactions, but this project does not implement recommendation or rating prediction.

## Rubric checklist before submitting

- Explain what you expected, what surprised you and which results support your interpretation.
- Propose specific changes and explain how you would test whether they improve results.
- Replace the placeholder discussion in report.md with your own prose, then refresh the PDF.
- Check that the final feature-status table honestly states the unresolved labels and original-label graphs.
- Commit the code, tests, fixtures, README, report and required outputs. Do not include API keys or original posted code containing credentials.
