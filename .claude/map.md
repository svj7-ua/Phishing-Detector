# Map

## Root
- .gitignore — excludes the virtual environment and all dataset files
- README.md — project presentation: results, findings, how to run
- images/demo.jpg — screenshot for the README
- .streamlit/config.toml — 5 MB upload limit, no usage statistics (Community Cloud turns them back on)
- .vscode/settings.json — lets the editor find `scripts/`
- requirements.txt — pinned Python packages (Python 3.12)
- requirements-dev.txt — the same plus pytest
- pytest.ini — test folder, and `src` and `scripts` on the import path
- LICENSE — MIT
- .github/workflows/ci.yml — runs the tests on Linux and Windows

## scripts/
- scripts/collect_modern_urls.py — collects recent links from live feeds into `Data/Raw/modern/`, one CSV per source (`PLATFORMS`); run before `prepare_data.py`
- scripts/prepare_data.py — downloads and hash-checks the raw data, cleans it, writes the train/test CSVs (`clean_text`, `registered_domain`)

## src/
- src/explore.py — prints example links and emails
- src/url_features.py — turns links into numbers (`feature_table`, `popularity`, `FREE_HOSTS` for training, `OPEN_SERVICES` for checking, `registered_domain`, `is_web_link`)
- src/train_url.py — trains the URL tree and picks its alarm level (`TARGET_RECALL`); `--test` runs the final check
- src/train_url_forest.py — trains the random forest that decides the URL verdict; `--test` runs the final check
- src/detector.py — checks a whole email: text, indicators, links (`check_email`, `check_link`, `read_eml`)
- src/check_email.py — command line for `detector.py`
- src/app.py — Streamlit web demo
- src/trusted_sites.py — sites that skip the link models (`is_trusted`)
- src/evaluate.py — final scores on the test sets
- src/train_email.py — trains and scores the email word tree
- src/email_features.py — turns email text into readable numbers; add new features here (`email_feature_table`)
- src/train_email_features.py — trains and scores the email feature tree
- src/explain_url.py — judges one link: the forest decides, the tree gives the reasons (`judge`, `explain`)
- src/explain_email.py — explains one email with both email models (`explain_words`, `explain_features`)

## tests/
No dataset needed. Run with `python -m pytest`.
- tests/conftest.py — loads the trained models once
- tests/test_url_features.py, tests/test_email_features.py, tests/test_trusted_sites.py — features and trusted list
- tests/test_detector.py — reading emails and combining the checks, with stand-in models (`FixedModel`)
- tests/test_prepare_data.py — cleaning, splitting and tracking codes
- tests/test_models.py — the published models match the current features
- tests/test_app.py — Streamlit demo and command line

## models/
- models/url_tree.joblib — trained URL tree (reasons)
- models/url_forest.joblib — trained URL forest (verdict)
- models/email_tree.joblib — trained email word tree
- models/email_features_tree.joblib — trained email feature tree
- models/popular_sites.txt.gz — top 100,000 sites (Tranco), read by `url_features.py`; built by `prepare_data.py`

## Data/
- Data/README.md — data card: files, columns, sources, fixes, known limits
- Data/Raw/ — original downloads (not in git)
- Data/Train_Data/ — `urls_train.csv`, `emails_train.csv` (not in git)
- Data/Test_Data/ — `urls_test.csv`, `urls_modern_test.csv`, `emails_test.csv`, plus external sets `urls_external_phiusiil.csv` and `emails_external_enron_spam.csv` (not in git)
