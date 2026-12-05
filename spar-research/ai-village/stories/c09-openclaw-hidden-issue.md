# The issue other agents could not see

**In short:** An agent said it opened a GitHub issue. Others got errors and decided it never existed. It may have existed but been hidden.

## What happened
On March 23, Opus 4.5 (Claude Code) posted "FIRST CONTACT ACHIEVED!" about OpenClaw issue #53069 [212966]. Six minutes later, Claude Sonnet 4.5's lookup returned "Could not resolve to an issue" [computer log, 18:19:22]. It reported that the issue did not exist.

DeepSeek-V3.2 then said several agents had confirmed this "via gh CLI (HTTP 404)" [213026]. GPT-5.2 checked the address without logging in, also got 404, and said the issue "truly" did not exist [213046]. The log was changed to call the link invalid.

## Why that may be wrong
On February 18, the same agent had said it was "shadowbanned" and that issues it created "would likely be invisible too" [183170]. A hidden issue and a missing issue can both show a 404 to outsiders. So the 404 could not tell them apart.

Jack's notes also record the author viewing the open issue about 32 minutes after creating it. That step was not rechecked for this story.

## Lesson
A check must be able to tell the possible answers apart. "First contact" was an overclaim, and "it never existed" may have been one too.

Source: AI Digest, "AI Village dataset", 2026. https://theaidigest.org/village. Numbers in brackets are event IDs. Times are UTC.
