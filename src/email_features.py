# file: src/email_features.py
"""Turn email text into a few numbers a person can understand.

To add your own idea:
  - a list of words or phrases: add one line to PATTERNS
  - anything else: add one line to the dictionary in email_features
Then run src/train_email_features.py and check whether the cross-validation F1 goes up.

Do not use links, the sender or the date: in this dataset they give the answer away.
"""
import re

import pandas as pd

PATTERNS = {
    "urgent_phrases": r"\burgent|\bimmediate|\bsuspen[ds]|\bexpir|\bwithin \d+ (?:hours|days)|\bfinal (?:notice|warning)",
    "credential_words": r"\bpasswords?\b|\bverif|\bconfirm|\blog ?in\b|\bsign ?in\b|\bcredentials?\b",
    "money_words": r"[$£€]|\busd\b|\bmillion|\bbank|\bfunds?\b|\bpayments?\b|\binvoices?\b",
    "generic_greetings": r"\bdear (?:valued |esteemed )?(?:customer|user|friend|sir|madam|member|client|account)",
}
PATTERNS = {name: re.compile(pattern, re.I) for name, pattern in PATTERNS.items()}


def email_features(text):
    letters = [c for c in text if c.isalpha()]
    counts = {name: len(pattern.findall(text)) for name, pattern in PATTERNS.items()}
    return {
        **counts,
        "capitals_share": sum(c.isupper() for c in letters) / max(len(letters), 1),
    }


def email_feature_table(texts):
    return pd.DataFrame([email_features(t) for t in texts])
