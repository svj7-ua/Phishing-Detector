# Status

_Last updated: 2027-01-02_

## Current goal
Explainable phishing detector for emails and links. Method: [research and starter guide](docs/reference/phishing-detection-research.md). Results: `README.md`. It is also the planned hand-in for Practice 1 of the master's (due 2027-01-31).

## Done
- Data prepared, leaks removed, four models trained
- Whole-email check, trusted-sites list, web demo, README
- Tracking codes: every training link, both classes, has a copy with random codes (`add_tracking`, written by the user)
- Recent links from live feeds added and both link models retrained ([ADR-001](docs/adr/ADR-001-modern-link-data.md))
- Site popularity feature added and both link models retrained ([ADR-003](docs/adr/ADR-003-open-services-only-when-checking.md)). `TARGET_RECALL` stays at 0.90
- New test set `urls_modern_test.csv`, scored by `src/evaluate.py`

- Hand-in gaps closed on 2027-01-02: 125 tests (`tests/`), CI for Linux and Windows, MIT licence, README section on AI use

## In progress
- First CI run, above all on Linux. The user confirmed "How AI was used" on 2027-01-02
- Publishing the demo: the user creates the GitHub repository and the Streamlit app

## Next
1. After the first push: check that CI passes, above all on Linux
2. Practice report, video and ZIP (`git archive`)
3. Fewer false alarms on legitimate links to form, file and link-page services: nearly all are flagged
4. Make the email wording model less dependent on the word "account"

## Blockers / notes
- Back up `Data/Raw/modern/`: it is not in git and a new download gives different links
- `urls_modern_test.csv` was looked at while choosing the training data, so its scores are slightly optimistic. The older test sets are used up too
- Wikipedia allows few requests per minute; collecting from it takes several minutes
- `pyarrow` stays below 27 because Streamlit 1.69.0 requires it
- The demo has not been run on Linux yet. CI will do it (`tests/test_app.py`)
- Locally, start the demo with `--server.address localhost` so other devices cannot reach it
- After changing `src/url_features.py`, retrain both URL models. Exception: `OPEN_SERVICES` is used only when checking. Never add to `FREE_HOSTS` by looking at phishing in the data (ADR-003)
- `.eml` reading is tested with small made-up messages only; the datasets have no original files
