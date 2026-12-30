# Status

_Last updated: 2026-12-30_

## Current goal
Build an explainable phishing detector for emails and links with decision trees. Governing document: [research and starter guide](docs/reference/phishing-detection-research.md).

## Done
- Research guide written; its code was run as written
- Datasets downloaded, checked for leakage, cleaned and split

## In progress
- Nothing

## Next
1. Explore the training data (guide, Step 1)
2. Build `src/url_features.py` and `src/train_url.py` (Steps 2-3)
3. Build `src/train_email.py` (Step 4)

## Blockers / notes
- Starting cross-validation F1: URL 0.799, email 0.955
- Tune with cross-validation only; the test sets are for final scores
- PhiUSIIL is test-only: its legitimate links are all bare `https://www.` homepages
- No model code is in the project yet
