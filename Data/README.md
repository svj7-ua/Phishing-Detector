# Data card

Built by `scripts/prepare_data.py` (fixed seed 42, source files checked against known hashes).
The CSVs are not committed to git: they contain live phishing links and real people's emails.

**Safety:** never open a URL from these files in a browser. Treat them as text only.

**Label everywhere: `1` = phishing, `0` = legitimate.** The one exception is the Enron file, where `1` = spam.

## Files

| File | Rows (0 / 1) | Use |
|---|---|---|
| `Train_Data/urls_train.csv` | 4,572 / 4,571 | Train and tune the URL model |
| `Test_Data/urls_test.csv` | 1,143 / 1,143 | Final URL score, once |
| `Test_Data/urls_external_phiusiil.csv` | 10,000 / 10,000 | Does the URL model work on another collection? |
| `Train_Data/emails_train.csv` | 2,521 / 3,800 | Train and tune the email model |
| `Test_Data/emails_test.csv` | 630 / 951 | Final email score, once |
| `Test_Data/emails_external_enron_spam.csv` | 2,000 / 2,000 (spam) | False alarms on unseen mail; how ordinary spam is treated |

`Raw/` holds the original downloads.

## Columns

- **URL files:** `url`, `label`. The train and test files also carry the 87 features computed by the dataset authors. The external file has none.
- **Email files:** `subject`, `body`, `label`, `source` (`nazario`, `nigerian_fraud`, `legitimate_mix`, `enron`). `source` is for error analysis only; never use it as a feature.

## Sources (all CC BY 4.0: credit the authors)

| Data | Origin |
|---|---|
| URL train/test | Hannousse & Yahiouche, *Web page phishing detection*, [doi:10.17632/c2gw7fy2j4.3](https://data.mendeley.com/datasets/c2gw7fy2j4/3), taken from the [Hugging Face copy](https://huggingface.co/datasets/pirocheto/phishing-url) |
| URL external | Prasad & Chandra, *PhiUSIIL*, [UCI 967](https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset) |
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
| Repeated emails and shared templates | Exact duplicates removed; near-duplicates kept on one side of the split |
| PhiUSIIL uses `1` = legitimate | Label flipped |

## Known limits

- Phishing emails are from about 1998-2007 (advance-fee fraud) and 2015-2022 (Nazario). Legitimate emails are from about 1992-2008, many from mailing lists. A model can still partly learn era and mailing-list style.
- URLs were collected in May 2020, so newer tactics are missing.
- Classes are roughly balanced. Real mail is not: phishing is rare, so real-world precision will be much lower.
- Every legitimate PhiUSIIL URL is a bare `https://www.` homepage. Use that file for testing only, never for training.
