# Phishing detection with decision trees: research and starter guide

_Last updated: 2026-12-30_

**Project:** analyze emails and links to identify potential indicators of phishing.

## 1. Summary

- **Build two small models, not one.** One tree reads the text of an email; another reads a link. The tool runs both and explains its answer. No good public dataset covers both together, and the email data available has lost many of its links.
- **The data is ready** in `Data/Train_Data` and `Data/Test_Data`. [Data/README.md](../../../Data/README.md) describes every file.
- **A decision tree suits a first project.** It is quick to train and you can read its rules. It is rarely the most accurate model, so compare it with a random forest and be open about the gap.
- **Be suspicious of 99% accuracy.** Popular phishing datasets contain accidental clues that make them far too easy. Finding and removing those clues is the most valuable thing your portfolio can show.

Scores to beat, from the starter code in this guide:

| Model | Test set | Precision | Recall | F1 |
|---|---|---|---|---|
| URL tree | Our test set (unseen domains) | 0.745 | 0.855 | 0.796 |
| URL tree | PhiUSIIL (different collection) | 0.925 | 0.507 | 0.655 |
| Email tree | Our test set | 0.948 | 0.946 | 0.947 |

## 2. Background

Phishing tricks someone into giving away credentials or money by impersonating a party they trust. The Anti-Phishing Working Group counted roughly 3.8 million attacks in 2025 (cited in [1]).

There are three common ways to detect it:

| Approach | How it works | Weakness |
|---|---|---|
| Blocklists | Look the link up in a list of known bad ones | Misses anything not yet reported |
| Hand-written rules | "Flag it if the link contains an IP address" | Someone has to write and maintain the rules |
| Machine learning | Learn the rules from labelled examples | Only as good as the examples |

A decision tree sits between the last two: it learns rules, and you can still read them.

### Indicators worth analyzing

| Where | Indicator | Why it matters |
|---|---|---|
| Link | IP address instead of a name | Legitimate sites rarely do this |
| Link | Many subdomains (`paypal.com.login.example.net`) | Hides the real domain, `example.net` |
| Link | Digits or hyphens in the domain | Typical of throwaway or lookalike domains |
| Link | Words such as `login`, `verify`, `secure` | Imitates an account page |
| Link | `@` or `xn--` in the address | Can disguise the destination |
| Email | Urgency or threats ("account suspended") | Pushes people to act without thinking |
| Email | Requests for credentials or payment | The attacker's goal |
| Email | Generic greeting ("Dear customer") | Mass mailing |
| Email | Link text that differs from the real destination | Classic deception. Needs the original HTML, which this data lacks |
| Email | Failed SPF, DKIM or DMARC checks | The sender may be forged. Needs full headers, which this data lacks |

The last two make good rule-based checks to add beside the models.

## 3. How a decision tree works

A tree asks yes/no questions until it reaches an answer:

```
Suspicious word in the link?
├── yes → phishing
└── no  → Any digits in the domain?
          ├── yes → …
          └── no  → …
```

During training it tries many questions and keeps the one that best separates the two classes, then repeats inside each branch. "Best" is measured with **Gini impurity**: 0 means a group holds a single class, 0.5 means an even mix of two.

**Its main weakness is overfitting.** Left alone, a tree keeps splitting until it memorizes the training data. Measured on our URL data:

| Tree | Leaves | F1 on training data | F1 on test data |
|---|---|---|---|
| No limits | 1,531 | 0.972 | 0.778 |
| Tuned | 88 | 0.860 | 0.796 |

The smaller tree looks worse in training and does better on links it has never seen. These settings control it:

| Setting | Effect |
|---|---|
| `max_depth` | Limits how many questions in a row |
| `min_samples_leaf` | Each answer must rest on at least this many examples |
| `ccp_alpha` | Prunes branches that add little; higher prunes more ([scikit-learn example](https://scikit-learn.org/stable/auto_examples/tree/plot_cost_complexity_pruning.html)) |

## 4. Where to find data

### Used in this project

| Dataset | Size | Role | Access |
|---|---|---|---|
| [Web page phishing detection](https://data.mendeley.com/datasets/c2gw7fy2j4/3) (Hannousse & Yahiouche) [2] | 11,430 links, half phishing, 87 features | URL train and test | Open, CC BY 4.0 |
| [PhiUSIIL](https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset) [3] | 235,795 links | External URL test only | Open, CC BY 4.0 |
| [Phishing Email Curated Datasets](https://zenodo.org/records/8339691) [4] | 11 CSV files | Email train, test and external test | Open, CC BY 4.0 |

Mendeley blocks scripted downloads, so the URL data comes from a [Hugging Face copy](https://huggingface.co/datasets/pirocheto/phishing-url) under the same licence. It has the same row count, features and class balance, but I could not compare it byte for byte with the original.

### Other options

| Source | Good for | Watch out for |
|---|---|---|
| [Kaggle Malicious URLs](https://www.kaggle.com/datasets/sid321axn/malicious-urls-dataset) | Size: 651,191 links | Needs an account. Most links have no `http://`, a formatting clue [1] |
| [PhishTank](https://data.phishtank.com/developer_info.php) | Fresh phishing links | New registrations reported closed since 2020 |
| [OpenPhish](https://openphish.com/) | Fresh phishing links | Check the current terms first |
| [MeAJOR corpus](https://arxiv.org/abs/2507.17978) | A larger multi-source email set | Not inspected for this guide |

### Three traps

**1. PhiUSIIL looks excellent and teaches the wrong lesson.** Every legitimate link in it is a bare homepage starting with `https://www.`. The single rule "phishing if it does not start with `https://www.`" scores F1 0.984 on our PhiUSIIL sample without learning anything about phishing. A 2026 audit found that a model scoring 0.999 on PhiUSIIL fell to 0.147 on another dataset [1]. That is why it is only a test set here.

**2. "Spam" is not "phishing".** In the Enron, SpamAssassin, CEAS, Ling and TREC files, label 1 means spam. Many tutorials merge them and call the result a phishing detector. Our email training data takes phishing only from the Nazario and Nigerian Fraud collections. The second is advance-fee fraud, a related scam that rarely depends on a link.

**3. Clues can come from how data was collected.** In one email file, the format of the `urls` column identified every phishing email perfectly. [Data/README.md](../../../Data/README.md#what-the-script-changes-and-why) lists each clue found and its fix.

## 5. How to start

### Step 0: Set up (already done on this machine)

```powershell
py -3.12 -m venv .venv
```
```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```
```powershell
.venv\Scripts\python scripts\prepare_data.py
```

### Step 1: Look at the data

Do this before any modelling. Open a notebook or Python prompt and read 20 phishing and 20 legitimate examples.

```python
import pandas as pd

urls = pd.read_csv("Data/Train_Data/urls_train.csv")
print(urls["label"].value_counts())
print(urls.groupby("label")["length_url"].describe())
```

Ask yourself: could I tell these apart, and how? Your answers become features.

### Step 2: Turn links into numbers

A tree needs numbers, not text. Create `src/url_features.py`:

```python
# file: src/url_features.py
import re
from urllib.parse import urlsplit

import pandas as pd
import tldextract

EXTRACT = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)
SUSPICIOUS = re.compile(r"login|signin|verify|account|secure|update|bank|confirm|password|webscr", re.I)


def registered_domain(url):
    parts = EXTRACT(url)
    return (parts.top_domain_under_public_suffix or parts.domain or url).lower()


def url_features(url):
    parts = urlsplit(url if "://" in url else "http://" + url)
    host = (parts.hostname or "").removeprefix("www.")
    names = EXTRACT(host)
    path = parts.path.strip("/")
    rest = parts.path + ("?" + parts.query if parts.query else "")
    return {
        "host_length": len(host),
        "host_dots": host.count("."),
        "host_hyphens": host.count("-"),
        "host_digits": sum(c.isdigit() for c in host),
        "subdomains": len([p for p in names.subdomain.split(".") if p]),
        "domain_length": len(names.domain),
        "is_ip": int(bool(re.fullmatch(r"[\d.]+", host))),
        "has_punycode": int("xn--" in host),
        "path_length": len(rest),
        "path_depth": path.count("/") + 1 if path else 0,
        "path_digits": sum(c.isdigit() for c in rest),
        "query_params": parts.query.count("="),
        "has_at": int("@" in url),
        "suspicious_words": len(SUSPICIOUS.findall(url)),
    }


def feature_table(urls):
    return pd.DataFrame([url_features(u) for u in urls])
```

`https` and `www` are left out on purpose: they reflect how each dataset was collected more than whether a link is dangerous.

The CSV also contains 87 ready-made features. With the same settings they score higher (F1 0.916), but the tree leans mostly on `google_index` and `page_rank`. Those need live lookups your tool cannot make offline, so treat that score as a reference point rather than your target.

### Step 3: Train the URL tree

Create `src/train_url.py`:

```python
# file: src/train_url.py
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.tree import DecisionTreeClassifier, export_text

from url_features import feature_table, registered_domain

train = pd.read_csv("Data/Train_Data/urls_train.csv")
X, y = feature_table(train["url"]), train["label"]
domains = train["url"].map(registered_domain)

search = GridSearchCV(
    DecisionTreeClassifier(random_state=42),
    {"max_depth": [4, 6, 8, 12, None], "min_samples_leaf": [5, 20, 50], "ccp_alpha": [0, 0.0005, 0.001]},
    scoring="f1",
    cv=StratifiedGroupKFold(5, shuffle=True, random_state=42),  # keeps each domain in one fold
)
search.fit(X, y, groups=domains)
model = search.best_estimator_
print("Best settings:", search.best_params_, "| cross-validation F1:", round(search.best_score_, 3))
print(export_text(model, feature_names=list(X.columns), max_depth=2))

for name in ("urls_test", "urls_external_phiusiil"):
    test = pd.read_csv(f"Data/Test_Data/{name}.csv")
    predicted = model.predict(feature_table(test["url"]))
    print(name)
    print(confusion_matrix(test["label"], predicted))
    print(classification_report(test["label"], predicted, digits=3))

Path("models").mkdir(exist_ok=True)
joblib.dump(model, "models/url_tree.joblib")
```

```powershell
.venv\Scripts\python src\train_url.py
```

**Cross-validation** splits the training data into five parts and tests each in turn, so you can choose settings without touching the test set.

**The rule that matters most:** while you are changing features or settings, look only at the cross-validation score. Comment out the test loop and run it once at the end. If you tune against the test set, its score stops meaning anything.

#### Improving recall

The code above is the starting point. The version in `src/` goes further, in two steps:

1. **Better features.** Reading the phishing links the tree missed showed brand names in the wrong place, free hosting and hacked WordPress folders. Each became a feature.
2. **A chosen alarm level.** A tree raises an alarm at a score of 50% by default. `train_url.py` now picks the level that reaches `TARGET_RECALL` in cross-validation.

| Cross-validation, catching 90% of phishing | Legitimate wrongly flagged |
|---|---|
| Starting features | 37% |
| Features from missed phishing | 27% |
| Plus features from false alarms | 20% |

Lowering the alarm level alone raises recall but adds false alarms. Better features are what make the trade cheaper. The third row came from the opposite question: which legitimate links are flagged? Mostly ordinary pages with readable addresses. `slug_words` and `content_words` recognize those, and `mixed_code_length` spots random-looking codes. `content_words` is the least certain, because its word list was chosen after reading errors in the same data.

"Starts with `www`" also lowered false alarms, but was left out: it reflects how the links were collected, and attackers can add it for free.

The test set was last run before the false-alarm features were added. In that version, recall rose from 85.5% to 90.2% while false alarms stayed about the same (29.2% to 29.7%). On PhiUSIIL, recall rose from 50.7% to 54.1%. The test sets now run only with `--test`.

#### A random forest beside the tree

A random forest averages many trees, here 300, each trained on a different sample. Averages over four cross-validation splits:

| Phishing caught | Tree: legitimate wrongly flagged | Forest: legitimate wrongly flagged |
|---|---|---|
| 85% | 15% | 9% |
| 90% | 21% | 14.5% |
| 95% | 36% | 23% |

The forest is more accurate, but nobody can read 300 trees. So the forest decides and the tree gives the reasons. In cross-validation they disagree on 8.4% of links, and the forest is right in 67% of those. `explain_url.py` says when they disagree, because the tree's reasons then do not explain the verdict.

```powershell
.venv\Scripts\python src\train_url_forest.py
```

After changing `url_features.py`, retrain both models. The forest has not been run on the test sets yet.

### Step 4: Train the email tree

TF-IDF gives each word a score: high when it is frequent in this email and rare elsewhere. Create `src/train_email.py`:

```python
# file: src/train_email.py
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import make_pipeline
from sklearn.tree import DecisionTreeClassifier


def text(frame):
    return frame["subject"].fillna("") + " " + frame["body"]


train = pd.read_csv("Data/Train_Data/emails_train.csv")
pipeline = make_pipeline(
    TfidfVectorizer(stop_words="english", min_df=5, max_features=5000, token_pattern=r"(?u)\b[a-zA-Z]{3,}\b"),
    DecisionTreeClassifier(min_samples_leaf=5, random_state=42),
)
search = GridSearchCV(pipeline, {"decisiontreeclassifier__max_depth": [5, 10, 20, 30]}, scoring="f1", cv=5, n_jobs=2)
search.fit(text(train), train["label"])
model = search.best_estimator_
print("Best settings:", search.best_params_, "| cross-validation F1:", round(search.best_score_, 3))

words = model[0].get_feature_names_out()
print(pd.Series(model[-1].feature_importances_, words).nlargest(20).round(3))

test = pd.read_csv("Data/Test_Data/emails_test.csv")
predicted = model.predict(text(test))
print(confusion_matrix(test["label"], predicted))
print(classification_report(test["label"], predicted, digits=3))

Path("models").mkdir(exist_ok=True)
joblib.dump(model, "models/email_tree.joblib")
```

```powershell
.venv\Scripts\python src\train_email.py
```

Always read the list of important words. `account`, `money`, `dear` and `click` make sense. `wrote`, `posting` and `enron` do not: they reveal mailing lists and one company's mail. Try removing such words and see what the score does.

#### A second email model with your own features

`src/email_features.py` counts things a person can understand: urgent phrases, credential words, money words, generic greetings and the share of capital letters. Add your own ideas there, then run:

```powershell
.venv\Scripts\python src\train_email_features.py
```

It is a separate, smaller tree. On the test set:

| Email model | F1 | Phishing caught | Legitimate wrongly flagged |
|---|---|---|---|
| Words | 0.947 | 94.6% | 7.8% |
| Your features | 0.878 | 88.0% | 18.7% |
| Alarm only when both agree | not measured | 85.5% | 3.3% |

The feature model is weaker alone but makes different mistakes, so the two are useful together. Its starting cross-validation F1 is 0.877.

### Step 5: Read the results

| Metric | Question it answers |
|---|---|
| Precision | When it raises an alarm, how often is it right? |
| Recall | Of all the phishing, how much did it catch? |
| F1 | A single balance of the two |
| False positive rate | How many legitimate items were flagged? |

Do not lead with accuracy. If 1% of mail is phishing, a model that never raises an alarm is 99% accurate and useless.

The same effect hits precision. Our email tree catches 94.6% of phishing and wrongly flags 7.8% of legitimate mail. That sounds good, but if 1% of incoming mail were phishing, only about **11% of its alarms would be real**. Put that calculation in your write-up; few beginner projects do.

### Step 6: Explain each verdict

This is where a tree beats a stronger model. Create `src/explain_url.py`:

```python
# file: src/explain_url.py
"""Judge one link. The forest decides, because it is more accurate; the tree gives the reasons, because it is readable."""
import sys
from pathlib import Path

import joblib

from url_features import feature_table

TREE = Path("models/url_tree.joblib")
FOREST = Path("models/url_forest.joblib")


def judge(model, row):
    """Return the phishing score, the alarm level chosen in training, and whether the score reaches it."""
    score = model.predict_proba(row)[0, list(model.classes_).index(1)]
    level = getattr(model, "alarm_level", 0.5)
    return score, level, score >= level


def explain(model, row):
    """Return one step per question the tree asked: (feature, value, answer, score before, score after)."""
    tree = model.tree_
    phishing = list(model.classes_).index(1)

    path = model.decision_path(row).indices
    scores = [tree.value[node][0][phishing] / tree.value[node][0].sum() for node in path]
    steps = []
    for i, node in enumerate(path[:-1]):  # the last node is the answer, not a question
        name = row.columns[tree.feature[node]]
        value, limit = row.iloc[0][name], tree.threshold[node]
        answer = f"{'at most' if value <= limit else 'more than'} {limit:g}"
        steps.append((name, value, answer, scores[i], scores[i + 1]))
    return steps


def load(path, columns):
    """Load a model and check that it was trained with the current features."""
    model = joblib.load(path)  # only load model files you created yourself
    if list(model.feature_names_in_) != list(columns):
        raise SystemExit(f"{path} was trained with different features. Run its training script again.")
    return model


def verdict(alarm):
    return "looks like phishing" if alarm else "no alarm"


def main():
    if len(sys.argv) != 2 or not sys.argv[1].strip():
        raise SystemExit('Usage: python src/explain_url.py "link"')
    if not TREE.exists():
        raise SystemExit(f"{TREE} not found. Run src/train_url.py first.")
    try:
        row = feature_table([sys.argv[1].strip()])  # the link is only read as text, never opened
    except ValueError:
        raise SystemExit("That is not a valid link.")

    tree = load(TREE, row.columns)
    tree_score, tree_level, tree_alarm = judge(tree, row)
    if FOREST.exists():
        score, level, alarm = judge(load(FOREST, row.columns), row)
        print(f"Verdict: {verdict(alarm)} (forest score {score:.0%}, alarm level {level:.0%})")
        print(f"Tree:    {verdict(tree_alarm)} (score {tree_score:.0%}, alarm level {tree_level:.0%})")
        if alarm != tree_alarm:
            print("The models disagree, so the reasons below do not explain the verdict. Check this link yourself.")
    else:
        print(f"Verdict: {verdict(tree_alarm)} (tree score {tree_score:.0%}, alarm level {tree_level:.0%})")

    print("\nHow the tree's score changed with each question:")
    small = 0
    for name, value, answer, before, after in explain(tree, row):
        if abs(after - before) < 0.02:
            small += 1
            continue
        print(f"  {name + ' = ' + format(value, 'g'):<24} {answer:<16} {before:.0%} -> {after:.0%}")
    if small:
        print(f"  ({small} questions changed the score by less than 2 points each)")


if __name__ == "__main__":
    main()
```

```powershell
.venv\Scripts\python src\explain_url.py "http://secure-login.example.com/verify/account"
```

The score is the share of phishing among similar training examples. It is not a real-world probability.

For emails, use `src/explain_email.py`. The email model has two parts, one that turns words into numbers (`model[0]`) and the tree (`model[-1]`), so the script reads both. It shows each word the tree checked and how it moved the score, then does the same for the feature model:

```powershell
.venv\Scripts\python src\explain_email.py "Dear customer, confirm your payment details"
```

### Step 7: Combine both models

For one email: extract the links, score the text with the email tree and each link with the URL tree, then show the highest score with its reasons. Taking the highest is a sensible start because one bad link is enough. It also adds up the false alarms of both models, so measure the combined result.

Clean new emails exactly as the training data was cleaned: reuse `clean_text` from `scripts/prepare_data.py`.

## 6. What the baselines show

These runs check that the data is usable. They are a starting point, not finished results.

| Finding | Evidence |
|---|---|
| The URL tree is honest but modest | F1 0.796 on unseen domains; it wrongly flags 29% of legitimate links |
| A random forest helps a little | F1 0.828 on the same test |
| Performance drops on another collection | Recall falls from 0.855 to 0.507 on PhiUSIIL |
| Splitting by domain gives a lower score | 0.796, against 0.828 on the published random split. Training sizes differ, so not all of the gap is leakage |
| For email text, a tree is not the best choice | Logistic regression reaches F1 0.982, against 0.947 |
| Email false alarms rise on unseen mail | 11.5% of legitimate Enron emails flagged, against 7.8% |

Treat the email scores with caution. The phishing and legitimate emails come from different years and sources, so part of that 0.95 is the model recognizing era and style. This data cannot fix that; more recent legitimate email would.

## 7. Making it portfolio-ready

In order of value for effort:

1. **Compare models.** A baseline that always gives the same answer, your tree, a random forest and logistic regression, in one table.
2. **Analyze the mistakes.** Read 20 false alarms and 20 misses, group them by cause, and fix one cause.
3. **Show the leakage story.** Train once on the raw data and once on the cleaned data, and explain the difference.
4. **Build a small demo.** Paste an email or link, get a verdict with reasons. [Streamlit](https://streamlit.io/) keeps the code short. Never fetch the submitted link.
5. **Write a few tests** for `url_features`, including odd input such as an empty string or an IP address.
6. **Write the README** with the problem, a screenshot, the results table, the limits and how to run it.

A claim you can defend in an interview: _"Catches X% of phishing links from domains it has never seen, at a Y% false alarm rate, and explains every verdict."_

### Suggested plan

| Milestone | Finished when |
|---|---|
| 1. Explore | A notebook has three charts and a list of feature ideas |
| 2. URL tree | Step 3 runs and you can explain its top three questions |
| 3. Email tree | Step 4 runs and you have questioned its top 20 words |
| 4. Improve | Cross-validation beats the current version (URL forest: 14% false alarms at 90% recall; email: F1 0.950) |
| 5. Combine | One command analyzes a whole email |
| 6. Publish | Demo, README and results table are done |

## 8. Safety, privacy and limits

- **Never open links from the datasets.** Some may still be live.
- **Do not publish the emails.** They contain real people's details. `.gitignore` already excludes the data; keep it that way.
- **Do not use it as real protection.** It is a learning project trained on older data.
- **Attackers adapt.** Someone who knows your rules can avoid them, and newer AI-written phishing is not represented here.

## 9. References

I read [1] directly, though not every section. For [2] to [4] I used the dataset pages and the files themselves, not the full papers.

1. Butt et al. (2026). [Does Phishing Detection Transfer? A Cross-Dataset Audit of Lexical URL Classifiers, Dataset Artifacts and Calibrated Abstention](https://thesai.org/Downloads/Volume17No11/Paper_97-Does_Phishing_Detection_Transfer_A_Cross_Dataset_Audit.pdf). IJACSA 17(11). **Read this one first.**
2. Hannousse & Yahiouche (2021). [Towards benchmark datasets for machine learning based website phishing detection: An experimental study](https://arxiv.org/abs/2010.12847). Engineering Applications of Artificial Intelligence.
3. Prasad & Chandra (2024). PhiUSIIL. Computers & Security. [doi:10.1016/j.cose.2023.103545](https://doi.org/10.1016/j.cose.2023.103545)
4. Champa, Rabbi & Zibran (2024). Curated datasets and feature analysis for phishing email detection with machine learning. IEEE ICMI. [Data](https://zenodo.org/records/8339691)
5. scikit-learn. [Decision trees user guide](https://scikit-learn.org/stable/modules/tree.html)
