# License data pipeline

Imports a weekly list of people who passed a licensing exam, skips anyone already
tracked, and checks a license registry to see who has joined a broker. Uncertain
matches go to a person instead of being guessed.

This is a clean, smaller rewrite of a pipeline I built during an internship. **All
names, places and records here are made up**, and it makes no network requests.

## Try it

You need Python 3.10+ and nothing else.

```bash
python3 -m license_pipeline.run
```

Run it twice: the second run adds nobody and rechecks only unresolved people.

## How it works

1. **Import:** clean the list, then keep the right exam type and cities.
2. **Dedupe:** compare name and ZIP with the tracker, so reruns are safe.
3. **Match:** require an exact first name and the same city.
4. **Review:** record a reason whenever there isn't exactly one confident match.
5. **Report:** save the tracker and build a summary email.

## Design choices

- **No guessing.** Registry searches match prefixes, so "Ana" also returns
  "Anabel". One person with the right name in the wrong city is rejected too.
- **Names stay out of logs.** Logs show row numbers and counts, and a test checks it.
- **Email is safe by default.** Messages go to a test address unless live sending
  is turned on.

## What's different from the original

The original ran weekly on GitHub Actions, downloaded a public list and wrote to
Google Sheets. This version uses a CSV file and saved pages, and prints the email
instead of sending it. Company details and outreach features are left out.

## Tests

```bash
pip install pytest
python3 -m pytest -q
```

Built with Claude Code.
