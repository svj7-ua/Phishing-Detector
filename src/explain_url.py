# file: src/explain_url.py
"""Judge one link. The forest decides, because it is more accurate; the tree gives the reasons, because it is readable."""
import sys
from pathlib import Path

import joblib

from trusted_sites import is_trusted
from url_features import feature_table, is_web_link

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
    if is_trusted(sys.argv[1]):
        print("Verdict: no alarm (on the list in trusted_sites.py, so the models were not used)")
        return
    if not TREE.exists():
        raise SystemExit(f"{TREE} not found. Run src/train_url.py first.")
    if not is_web_link(sys.argv[1].strip()):
        raise SystemExit("That is not a valid link.")
    row = feature_table([sys.argv[1].strip()])  # the link is only read as text, never opened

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
