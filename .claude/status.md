# Status

_Last updated: 2026-12-30_

## Current goal
Explainable phishing detector for emails and links. Method: [research and starter guide](docs/reference/phishing-detection-research.md). Results: `README.md`.

## Done
- Data prepared, leaks removed, four models trained
- Whole-email check, trusted-sites list, web demo, README
- Final test run with `src/evaluate.py`
- Independent review done; every confirmed problem that affects verdicts was fixed and re-tested
- Demo prepared for Streamlit Community Cloud (steps in `README.md`)

## In progress
- Publishing the demo: the user creates the GitHub repository and the Streamlit app
- False alarms on links with tracking codes: the user is writing the fix, Claude guides and reviews. Plan: `scripts/prepare_data.py` adds a copy of every training link, both classes, with random tracking codes; retrain both URL models; build a new test set of real recent links. Never add codes to legitimate links only: phishing with a code was then caught 52% of the time instead of 90%

## Next
1. Automated tests for the feature files, `detector.py` and `trusted_sites.py`
2. Make the email wording model less dependent on the word "account"
3. Try recent links and emails

## Blockers / notes
- Test results: links 91.4% caught, 24.4% wrongly flagged; whole emails 86.6% caught, 7.1% wrongly flagged as phishing
- The test sets are used up: a changed model needs new data for a fair final score
- `pyarrow` stays below 27 because Streamlit 1.69.0 requires it
- The demo has not been run on Linux yet; packages for it were only resolved
- Locally, start the demo with `--server.address localhost` so other devices cannot reach it
- After changing `src/url_features.py`, retrain both URL models
- `.eml` reading was checked by hand only; the datasets have no original files
