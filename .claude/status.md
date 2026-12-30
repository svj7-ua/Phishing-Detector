# Status

_Last updated: 2026-12-30_

## Current goal
Explainable phishing detector for emails and links. Method: [research and starter guide](docs/reference/phishing-detection-research.md). Results: `README.md`.

## Done
- Data prepared, leaks removed, four models trained
- Whole-email check, trusted-sites list, web demo, README
- Final test run with `src/evaluate.py`
- Independent review done; every confirmed problem that affects verdicts was fixed and re-tested

## In progress
- Nothing

## Next
1. Automated tests for the feature files, `detector.py` and `trusted_sites.py`
2. Make the email wording model less dependent on the word "account"
3. Try recent links and emails

## Blockers / notes
- Test results: links 91.4% caught, 24.4% wrongly flagged; whole emails 86.6% caught, 7.1% wrongly flagged as phishing
- The test sets are used up: a changed model needs new data for a fair final score
- After changing `src/url_features.py`, retrain both URL models
- `.eml` reading was checked by hand only; the datasets have no original files
