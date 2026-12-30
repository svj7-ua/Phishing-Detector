# Status

_Last updated: 2026-12-30_

## Current goal
Build an explainable phishing detector for emails and links with decision trees. Governing document: [research and starter guide](docs/reference/phishing-detection-research.md).

## Done
- Research guide written; its code was run as written
- Datasets downloaded, checked for leakage, cleaned and split; encoded email subjects now decoded
- URL model scripts added and `models/url_tree.joblib` trained (Steps 1-3)
- URL recall raised to 90.2% on the test set (was 85.5%) with six new features and a chosen alarm level
- Three more URL features cut cross-validation false alarms to 20% at 90% recall; not yet run on the test sets
- URL random forest added beside the tree: the forest decides, the tree explains
- Both email models trained; second one added: `src/email_features.py` and `src/train_email_features.py`
- `src/explain_email.py` explains both email models

## In progress
- Combining the text and link checks in one command (guide, Step 7)

## Next
1. Trusted-sites list
2. Final test of all models
3. Web demo and README

## Blockers / notes
- URL cross-validation at 90% recall: forest 14% false alarms, tree 20% (starting features: 37%)
- After changing `src/url_features.py`, retrain both URL models
- Starting cross-validation F1: email words 0.950, email features 0.877
- Tune with cross-validation only; the test sets are for final scores
- PhiUSIIL is test-only: its legitimate links are all bare `https://www.` homepages
