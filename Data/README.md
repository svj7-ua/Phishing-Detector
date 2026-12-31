# Data card

Built by `scripts/prepare_data.py` (fixed seed 42, source files checked against known hashes).
The recent links in `Raw/modern/` come from `scripts/collect_modern_urls.py`. They are a snapshot of live feeds taken on 2026-12-31, so they have no known hash and a new download will differ. Keep a copy of that folder: the link models cannot be rebuilt exactly without it.
The CSVs are not committed to git: they contain live phishing links and real people's emails.

**Safety:** never open a URL from these files in a browser. Treat them as text only.

**Label everywhere: `1` = phishing, `0` = legitimate.** The one exception is the Enron file, where `1` = spam.

## Files

| File | Rows (0 / 1) | Use |
|---|---|---|
| `Train_Data/urls_train.csv` | 27,270 / 17,704 | Train and tune the URL model (half are copies with tracking codes) |
| `Test_Data/urls_test.csv` | 978 / 1,131 | URL score on 2020 links from sites not in training |
| `Test_Data/urls_modern_test.csv` | 3,018 / 1,410 | URL score on links from 2024 onwards |
| `Test_Data/urls_external_phiusiil.csv` | 10,000 / 10,000 | Does the URL model work on another collection? |
| `Train_Data/emails_train.csv` | 2,521 / 3,800 | Train and tune the email model |
| `Test_Data/emails_test.csv` | 630 / 951 | Final email score, once |
| `Test_Data/emails_external_enron_spam.csv` | 2,000 / 2,000 (spam) | False alarms on unseen mail; how ordinary spam is treated |

`Raw/` holds the original downloads.

`urls_modern_test.csv` has a `part` column:

- `unseen_sites`: sites that never appear in training
- `platforms`: other links from platforms that are in training, such as YouTube and X
- `live`: links from Mastodon posts and the OpenPhish feed. Neither feed is used for training, but some of the sites are

## Columns

- **URL files:** `url`, `label`. The 2020 links in the train and test files also carry the 87 features computed by the dataset authors; recent links leave them empty. The training file has a `source` column, for error analysis only.
- **Email files:** `subject`, `body`, `label`, `source` (`nazario`, `nigerian_fraud`, `legitimate_mix`, `enron`). `source` is for error analysis only; never use it as a feature.

## Sources

The first three are CC BY 4.0: credit the authors.

| Data | Origin |
|---|---|
| URL train/test | Hannousse & Yahiouche, *Web page phishing detection*, [doi:10.17632/c2gw7fy2j4.3](https://data.mendeley.com/datasets/c2gw7fy2j4/3), taken from the [Hugging Face copy](https://huggingface.co/datasets/pirocheto/phishing-url) |
| URL external | Prasad & Chandra, *PhiUSIIL*, [UCI 967](https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset) |
| Recent legitimate links | [Hacker News](https://hn.algolia.com/api) submissions, [GDELT](https://www.gdeltproject.org/) news articles, platform links cited by English and Spanish Wikipedia, public Mastodon posts (test only) |
| Recent phishing links | [PhishTank](https://phishtank.org/) links confirmed since 2024, [OpenPhish](https://openphish.com/) public feed (test only) |
| Site popularity | [Tranco](https://tranco-list.eu/list/WNVV9) list WNVV9: Le Pochat et al., *Tranco: A Research-Oriented Top Sites Ranking Hardened Against Manipulation*, NDSS 2019 |
| Emails | Champa, Rabbi & Zibran, *Phishing Email Curated Datasets*, [doi:10.5281/zenodo.8339691](https://zenodo.org/records/8339691) |

## What the script changes, and why

| Problem found in the originals | Fix |
|---|---|
| 61% of phishing URLs in the published test split share a domain with its training split | New 80/20 split that keeps each registered domain on one side |
| In `Nazario_5.csv`, the format of the `urls` column alone identifies phishing perfectly (F1 1.000) | Column dropped |
| In `Nazario_5.csv`, "year is 2015 or later" identifies phishing almost perfectly (F1 0.999) | `date` dropped |
| About 40% of Nazario phishing emails name the collector's mailbox | Email addresses and the collector's name removed |
| Links were lost from many Nazario phishing emails but kept in legitimate ones | URLs removed from email text; the URL model judges links |
| About 3% of phishing emails, and no legitimate ones, had encoded subjects such as `=?UTF-8?B?...` | Subjects decoded to normal text |
| The 2020 links had none from YouTube, X, TikTok, Reddit or LinkedIn in training, so ordinary links to them were flagged | Recent links added. Those platforms were removed from `urls_test.csv`, which must hold unseen sites only |
| Wikipedia bans `youtu.be` links, so the feeds have almost none | 80 built from the IDs of cited YouTube videos |
| Recent legitimate links are long (news) and phishing ones short, so length alone would give the label away | Path lengths matched between classes when sampling; long bands keep extra legitimate links |
| A few link shorteners and QR services supply thousands of PhishTank links | At most 5 links per site and class |
| Links with tracking codes were nearly all phishing | Every training link, of both classes, also gets a copy with random codes |
| Repeated emails and shared templates | Exact duplicates removed; near-duplicates kept on one side of the split |
| PhiUSIIL uses `1` = legitimate | Label flipped |

## Known limits

- Phishing emails are from about 1998-2007 (advance-fee fraud) and 2015-2022 (Nazario). Legitimate emails are from about 1992-2008, many from mailing lists. A model can still partly learn era and mailing-list style.
- Recent legitimate links were shared or cited by people, so they lean towards news, technology and English. Links from private accounts, shops and marketing emails are scarce.
- Feeds contain mistakes: a few legitimate links may be harmful and a few reported ones harmless.
- Classes are roughly balanced. Real mail is not: phishing is rare, so real-world precision will be much lower.
- Every legitimate PhiUSIIL URL is a bare `https://www.` homepage. Use that file for testing only, never for training.
