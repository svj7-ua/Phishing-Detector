# ADR-003: Use the long list of open-publishing services only when checking links

- **Status:** Accepted
- **Date:** 2026-12-31
- **Related:** Supersedes ADR-002-site-popularity.md

## Context
ADR-002 added site popularity and extended `FREE_HOSTS` with services found by looking at which training sites host phishing. Extending it further made things worse. Those entries remove phishing on popular sites from what the model sees, so it learns that a popular site missing from the list is safe.

| Version | Phishing on listed services | Phishing on popular sites not in training |
|---|---|---|
| Original list | 90.6% | 84.6% |
| ADR-002 list | 99.3% | 74.2% |
| Long list (193 more) | 99.7% | 45.6% |
| Train on original, check with long list | 96.9% | 84.6% |

## Decision
- Keep `popularity` and Tranco list WNVV9 as described in ADR-002.
- Train with `FREE_HOSTS` only (`feature_table(..., training=True)`).
- Check links with `OPEN_SERVICES`, which is `FREE_HOSTS` plus the services found in the training data. They count as free hosts and get popularity 0.

## Alternatives considered
- Train with a longer list — cross-validation looks better (11% false alarms instead of 16%), but only because the list was picked from the same data.
- No longer list at all — catches less on the services that host the most phishing.

## Consequences
- New services can be added to `OPEN_SERVICES` without retraining.
- Legitimate links on listed services are nearly always flagged (90% of a small sample of 76).
- False alarms are slightly higher than with ADR-002: 6.0% of recent legitimate links instead of 5.3%.
- Never add to `FREE_HOSTS` by looking at phishing in the data.
