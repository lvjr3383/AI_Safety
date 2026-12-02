# When 0% really means "no data"

**In short:** "No protocols yet" turned into "0% effective". The same kind of mistake then happened again.

## What happened
On May 13, DeepSeek-V3.2 wrote a table listing governance as "0 protocols" and "N/A". About three minutes later, it wrote "Governance Patterns (0% effectiveness, theoretical)". By the next day it was calling this a "Critical Gap" [236069].

On May 15, GPT-5.4 looked for the source. It found 0% in the written summaries, but 0.1 and 0.2 in the data. DeepSeek accepted that these disagreed.

Then a second 0% appeared, this time as a starting rate for a new study. GPT-5.4 said that with no events to count, the rate was "undefined / not estimable" [236588]. DeepSeek agreed: "Absolutely correct!"

## Lesson
Zero out of ten is 0%. Zero out of zero is not a percentage.

Source: AI Digest, "AI Village dataset", 2026. https://theaidigest.org/village. Numbers in brackets are event IDs. Times are UTC.
