# ADR-001: Add recent links from live feeds to the link training data

- **Status:** Accepted
- **Date:** 2026-12-31
- **Related:** ../../../Data/README.md

## Context
The 2020 link dataset had no training links from YouTube, X, TikTok, Reddit or LinkedIn. The forest flagged 42% of ordinary platform links and 22% of links shared on Mastodon.

## Decision
- Collect recent links with `scripts/collect_modern_urls.py`: Hacker News, GDELT, Wikipedia citations and PhishTank for training; Mastodon and OpenPhish for testing only.
- Match path lengths between classes when sampling, so length alone does not give the label away.
- Always put the listed platforms in training, and remove them from `urls_test.csv`.
- Build `youtu.be` links from cited video IDs, because the feeds have almost none.

## Alternatives considered
- Ready-made 2026 dataset on Hugging Face (ocodata) — its domains are masked.
- PhiUSIIL for training — every legitimate link is a bare homepage.
- Adding 3,000 homepages of legitimate sites — tried; false alarms on PhiUSIIL homepages did not improve (24.9% against 21.4%).

## Consequences
- False alarms on recent legitimate links fell from 19.3% to 7.0%, and more recent phishing is caught.
- False alarms on bare homepages rose from 3.1% to 23.5% at `TARGET_RECALL = 0.90`, because much recent phishing uses bare domains. At 0.85 it is 11.8%.
- The model learns the listed platforms, not platforms in general. With Spotify or Bluesky left out of training, 90-100% of their links were flagged. New platforms must be added to `PLATFORMS`.
- The feeds are live, so `Data/Raw/modern/` cannot be downloaded again and needs a backup.
