# Phishing detector

[![CI](https://github.com/svj7-ua/Phishing-Detector/actions/workflows/ci.yml/badge.svg)](https://github.com/svj7-ua/Phishing-Detector/actions/workflows/ci.yml)

Checks emails and links for signs of phishing, and shows the reasons behind each verdict. Built with decision trees and a random forest in scikit-learn.

![The demo flags an example email and lists the phrases and link signs it found](images/demo.jpg)

## What it does

An email goes through three checks:

| Check | How it works |
|---|---|
| Wording | A decision tree trained on the words of 6,321 emails |
| Phishing indicators | A smaller tree that counts urgent phrases, credential words, money words, generic greetings and capital letters |
| Links | A random forest that reads each address, without opening it |

Two or more alarms mean **Looks like phishing**. One alarm means **Suspicious**.

For a single link, the forest decides and a readable decision tree shows its steps. The tool says so when the two disagree.

## Results

These come from test data that was never used for training. Earlier versions were also scored on it during development, and a few bugs in the tool were fixed after the first final run, so treat the figures as slightly optimistic.

**Whole emails**

| Actual email | No warning signs | Suspicious | Looks like phishing |
|---|---|---|---|
| Phishing | 2.7% | 10.8% | **86.4%** |
| Legitimate | **72.9%** | 22.2% | 4.9% |

**Links**

| Test set | Model | Phishing caught | Legitimate wrongly flagged |
|---|---|---|---|
| 2020 links, sites not in training | Random forest | 92.2% | 17.3% |
| 2020 links, sites not in training | Decision tree | 94.3% | 27.3% |
| Recent links, sites not in training (PhishTank / news / Hacker News) | Random forest | 87.7% | 1.5% / 10.4% |
| Recent links from live feeds (OpenPhish / Mastodon) | Random forest | 92.2% | 9.8% |
| New links from 21 well-known platforms, such as YouTube and X | Random forest | | 0.5% |
| A different collection, homepages only (PhiUSIIL) | Random forest | 64.2% | 15.2% |

The first version was trained on links from 2020 only. It wrongly flagged 42% of the platform links and 22% of the Mastodon links, because it had never seen a YouTube or X address. Adding recent links fixed that, but homepages of unknown sites were then flagged more often (3% before, 24% after), because much recent phishing uses a bare domain. Telling the model how popular a site is brought that down to 15%.

Popularity has a trap: phishing is often hosted on popular services where anyone can publish. A longer list of those services looked like an improvement in cross-validation, but the services had been picked from the phishing in the training data. The model learned that popular sites missing from the list were safe, and caught only 46% of phishing on popular sites it had not seen. The list is now used only when checking a link, never in training, and the figure is 85%.

## What I learned: the data was the hard part

Public phishing datasets contain accidental clues that make a model look far better than it is. Checks on the raw data found:

| Problem | Effect | Fix |
|---|---|---|
| Every legitimate link in PhiUSIIL, a popular dataset, is a bare `https://www.` homepage | One rule scores F1 0.984 | Used only as an extra test |
| The format of one column differed between phishing and legitimate emails | It identified phishing perfectly (F1 1.000) | Column removed |
| About 40% of one phishing collection named the collector's mailbox | A name becomes a "phishing word" | Names and addresses removed |
| The published link split shared domains between training and test | 61% of phishing test links had a known domain | New split that keeps each domain on one side |

[Data/README.md](Data/README.md) has the full list.

## Run it

You need Python 3.12. These commands are for Windows PowerShell.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run src/app.py --server.address localhost
```

The trained models are included, so the demo works straight away. The last option keeps the demo reachable from your computer only. From the command line:

```powershell
.venv\Scripts\python src/check_email.py message.eml
.venv\Scripts\python src/explain_url.py "http://example.com/login"
```

To rebuild everything from the original data (about a 90 MB download). The first script reads live feeds and takes several minutes, so your links and scores will differ a little:

```powershell
.venv\Scripts\python scripts/collect_modern_urls.py
.venv\Scripts\python scripts/prepare_data.py
.venv\Scripts\python src/train_url.py
.venv\Scripts\python src/train_url_forest.py
.venv\Scripts\python src/train_email.py
.venv\Scripts\python src/train_email_features.py
.venv\Scripts\python src/evaluate.py
```

## Tests

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```

They cover the link and email features, the trusted list, reading `.eml` files, how the three checks combine, the data cleaning, the published models, the demo and the command line. They need no dataset and open no link. GitHub Actions runs them on Linux and Windows.

The tests check that the tool behaves as intended. How often it is right is a different question, answered by `src/evaluate.py` and the tables above.

## How AI was used

I built this project with Claude Code as development support. It researched the datasets, wrote most of the code, the tests and the documentation, and reviewed what I wrote. I set the goal, made the decisions that tuned the models and tried the tool on real links. I also wrote some parts myself, to learn how training data is prepared.

Two examples of how that worked:

- **My idea replaced the assistant's.** The tool flagged a real news link because of its long tracking code. The assistant suggested removing known tracking parameters. I proposed training with copies of the links that carry random codes, and wrote that step (`add_tracking` in `scripts/prepare_data.py`). Testing it first showed that adding codes only to legitimate links fails: the model then caught just 52% of phishing links with a code. So both classes get copies.
- **A better score was wrong.** A longer list of open-publishing services improved cross-validation, but a separate check showed that the model caught only 46% of phishing on popular sites it had not seen. [ADR-003](.claude/docs/adr/ADR-003-open-services-only-when-checking.md) explains the fix.

## Put the demo online

[Streamlit Community Cloud](https://share.streamlit.io) can run the demo from a GitHub repository:

1. Push this repository to GitHub.
2. On Streamlit Community Cloud, choose **Create app** and pick the repository and branch.
3. Set the file path to `src/app.py`.
4. Under **Advanced settings**, choose Python 3.12.

Online, whatever visitors paste is sent to the server, so the page asks them not to paste private emails.

## Limits

- **Not for real protection.** It misses some phishing and flags legitimate mail.
- **Only platforms it was shown.** Links to a social platform missing from the training list are often flagged.
- **Form, file-sharing and link-page services.** Legitimate links to them are nearly always flagged.
- **Old emails.** The phishing emails are from about 1998 to 2022, and the legitimate ones from 2008 or earlier, so a model may partly recognize a period or style.
- **Balanced test data.** In real mail phishing is rare, so a much larger share of alarms would be false.
- **English only.**
- **Links in emails are hard to evaluate.** Many phishing emails in the source data had lost theirs.
- **Reading `.eml` files is tested only with small made-up messages.** The scores above use the text of each email, because the datasets do not include the original files.
- **The trusted-sites list is short.** It covers the homepages of well-known sites and Wikipedia articles. It fixes visible mistakes but does not change the scores.

## Project layout

| Path | Contents |
|---|---|
| `scripts/collect_modern_urls.py` | Collects recent links from public feeds |
| `scripts/prepare_data.py` | Downloads, cleans and splits the data |
| `src/url_features.py`, `src/email_features.py` | Turn links and emails into numbers |
| `src/train_*.py` | Train the four models |
| `src/detector.py` | Combines the checks |
| `src/app.py`, `src/check_email.py`, `src/explain_*.py` | Ways to use it |
| `src/evaluate.py` | Final scores on the test sets |
| `tests/` | Automated tests |

The [research guide](.claude/docs/reference/phishing-detection-research.md) covers the background, datasets and method.

## Data credits

Recent links: [Hacker News](https://hn.algolia.com/api), [GDELT](https://www.gdeltproject.org/), [Wikipedia](https://www.wikipedia.org/), [Mastodon](https://joinmastodon.org/), [PhishTank](https://phishtank.org/) and [OpenPhish](https://openphish.com/). Site popularity: [Tranco](https://tranco-list.eu/list/WNVV9) (Le Pochat et al., NDSS 2019).

The rest is CC BY 4.0: Hannousse & Yahiouche, [Web page phishing detection](https://data.mendeley.com/datasets/c2gw7fy2j4/3); Prasad & Chandra, [PhiUSIIL](https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset); Champa, Rabbi & Zibran, [Phishing Email Curated Datasets](https://zenodo.org/records/8339691). The datasets are not in this repository because they contain real people's emails and live phishing links.

## License

The code is under the [MIT License](LICENSE). The data keeps the terms of its sources, listed above.
