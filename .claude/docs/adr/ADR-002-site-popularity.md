# ADR-002: Use site popularity as a link feature

- **Status:** Superseded by ADR-003
- **Date:** 2026-12-31
- **Related:** ADR-001-modern-link-data.md

## Context
After ADR-001 the forest flagged 23.5% of PhiUSIIL homepages. A bare domain gives the model almost nothing to judge, and much recent phishing uses one.

## Decision
- Add `popularity` to `src/url_features.py`: 3 = top 1,000 sites, 2 = top 10,000, 1 = top 100,000, 0 = none of them.
- Take the ranking from Tranco list WNVV9 (fixed ID and hash). `models/popular_sites.txt.gz` holds the top 100,000 and is in git, because the models need it to run.
- Give 0 to sites where anyone can publish: subdomains of shared hosts (`someone.github.io`) and everything in `FREE_HOSTS`, which was extended with recent services found in the training data.

## Alternatives considered
- Top 1 million sites — slightly fewer false alarms, but phishing on ranked sites was caught 77% of the time, against 89% without the feature.
- Lower `TARGET_RECALL` alone — catches less phishing everywhere.

## Consequences
- False alarms: PhiUSIIL homepages 23.5% to 13.5%, recent legitimate links 7.0% to 5.3%, 2020 links 22.7% to 16.5%.
- Phishing hosted on top-100,000 domains is caught less: 74% of 182 test links, against 92% before. Most misses are on small open-publishing services missing from `FREE_HOSTS`; some look like mislabelled genuine sites.
- `FREE_HOSTS` needs new services over time. Choose them from training data, not from the test set.
- The ranking ages. A new list means a new ID and hash in `prepare_data.py`, and retraining.
