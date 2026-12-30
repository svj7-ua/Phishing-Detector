# file: src/explain_email.py
import sys
from pathlib import Path

import joblib

from email_features import email_feature_table

# Clean new emails exactly as the training emails were cleaned
sys.path.append(str(Path(__file__).resolve().parents[1] / "scripts"))
from prepare_data import clean_text

WORD_MODEL = Path("models/email_tree.joblib")
FEATURE_MODEL = Path("models/email_features_tree.joblib")


def read_input(argument):
    """Accept a path to a text file, or the email text itself."""
    if argument.lower().endswith(".txt"):
        if not Path(argument).is_file():
            raise SystemExit(f"File not found: {argument}")
        return Path(argument).read_text(encoding="utf-8", errors="replace")
    return argument


def walk(classifier, row):
    """Follow one email through the tree. Return the score and (column, limit, score before, score after) per question."""
    tree = classifier.tree_
    phishing = list(classifier.classes_).index(1)
    path = classifier.decision_path(row).indices
    scores = [tree.value[node][0][phishing] / tree.value[node][0].sum() for node in path]
    steps = [  # the last node is the answer, not a question
        (tree.feature[node], tree.threshold[node], scores[i], scores[i + 1]) for i, node in enumerate(path[:-1])
    ]
    return scores[-1], steps


def explain_words(model, text):
    """Return the score and one step per question: (word, was it found?, score before, score after)."""
    vectorizer, classifier = model[0], model[-1]  # words -> numbers, then the tree
    row = vectorizer.transform([text])
    words = vectorizer.get_feature_names_out()
    score, steps = walk(classifier, row)
    return score, [(words[column], row[0, column] > 0, before, after) for column, _, before, after in steps]


def explain_features(model, text):
    """Return the score and one step per question: (feature, value, answer, score before, score after)."""
    row = email_feature_table([text])
    score, steps = walk(model, row)
    explained = []
    for column, limit, before, after in steps:
        value = row.iloc[0, column]
        answer = f"{'at most' if value <= limit else 'more than'} {limit:.3g}"
        explained.append((row.columns[column], value, answer, before, after))
    return score, explained


def show_words(score, steps):
    print(f"\nWord model - phishing score: {score:.0%}")
    small = 0
    for word, found, before, after in steps:
        if not found and abs(after - before) < 0.02:
            small += 1  # a missing word that barely mattered
            continue
        print(f"  {word:<26} {'found' if found else 'not found':<16} {before:.0%} -> {after:.0%}")
    if small:
        print(f"  ({small} missing words changed the score by less than 2 points each)")


def show_features(score, steps):
    print(f"\nFeature model - phishing score: {score:.0%}")
    small = 0
    for name, value, answer, before, after in steps:
        if abs(after - before) < 0.02:
            small += 1
            continue
        print(f"  {f'{name} = {value:.3g}':<26} {answer:<16} {before:.0%} -> {after:.0%}")
    if small:
        print(f"  ({small} questions changed the score by less than 2 points each)")


def main():
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python src/explain_email.py "email text"   or   python src/explain_email.py email.txt')
    text = clean_text(read_input(sys.argv[1]))
    if not text:
        raise SystemExit("There is no text to analyze.")

    # Only load model files you created yourself
    if WORD_MODEL.exists():
        show_words(*explain_words(joblib.load(WORD_MODEL), text))
    else:
        print(f"{WORD_MODEL} not found. Run src/train_email.py to create it.")
    if FEATURE_MODEL.exists():
        show_features(*explain_features(joblib.load(FEATURE_MODEL), text))
    else:
        print(f"{FEATURE_MODEL} not found. Run src/train_email_features.py to create it.")


if __name__ == "__main__":
    main()
