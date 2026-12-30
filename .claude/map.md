# Map

## Root
- .gitignore — excludes the virtual environment and all dataset files
- requirements.txt — pinned Python packages (Python 3.12)

## scripts/
- scripts/prepare_data.py — downloads and hash-checks the raw data, cleans it, writes the train/test CSVs (`clean_text`, `registered_domain`)

## Data/
- Data/README.md — data card: files, columns, sources, fixes, known limits
- Data/Raw/ — original downloads (not in git)
- Data/Train_Data/ — `urls_train.csv`, `emails_train.csv` (not in git)
- Data/Test_Data/ — `urls_test.csv`, `emails_test.csv`, plus external sets `urls_external_phiusiil.csv` and `emails_external_enron_spam.csv` (not in git)
