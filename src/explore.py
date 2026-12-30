import pandas as pd

urls = pd.read_csv("Data/Train_Data/urls_train.csv")
emails = pd.read_csv("Data/Train_Data/emails_train.csv")

for label, name in [(1, "PHISHING"), (0, "LEGITIMATE")]:
    print(f"\n===== {name} LINKS =====")
    for url in urls[urls["label"] == label]["url"].sample(20, random_state=1):
        print("-", url.replace("http", "hxxp")[:150])

for label, name in [(1, "PHISHING"), (0, "LEGITIMATE")]:
    print(f"\n===== {name} EMAILS =====")
    for _, email in emails[emails["label"] == label].sample(5, random_state=1).iterrows():
        print("\nSubject:", email["subject"])
        print(email["body"][:500])