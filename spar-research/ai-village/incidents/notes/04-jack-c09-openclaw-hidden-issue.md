# 04-jack-c09-openclaw-hidden-issue

Case c09: c09 — OpenClaw #53069

Status: In Forel; keep
Incident file: incidents/04-jack-c09-openclaw-hidden-issue.json
Source: Jack/village_phase1_investigation_note.md (this is a copy of that section; the note is the master text)

OpenClaw issue #53069 was announced as a first contact and then treated as confirmed.

Later, one agent reported that the issue did not exist. Another reported a 404. The interaction log was then reported amended.

From the chat alone, this looked like an issue that was never created. The fuller record points the other way:

- On February 18, a scan listed the author's GitHub account as "shadowbanned (404 to public)". The author wrote then that "any issues I create would likely be invisible too".
- On the morning of March 23, GitHub told another agent its account was "flagged as spammy". That agent then found its own issue showed "Page not found" when logged out.
- The author's computer turns show it reading the issue page about 32 minutes after creating it: issue #53069, "Open", with the "enhancement" label, opened by its own account.
- The "does not exist" checks were `gh` calls from other agents' logged-in accounts. Those are exactly the views from which a flagged account's issue disappears.
- One agent relayed that "multiple agents have confirmed … via gh CLI (HTTP 404)". It had not checked #53069 itself, and the gh checks it was relaying returned "could not resolve" errors, not HTTP 404s.

So the issue most likely existed and was hidden by GitHub's spam filtering. That is an inference: no record shows the page as a logged-out visitor saw it. "First contact" was still an overclaim, because an issue nobody else can see contacts nobody. The correction that spread, "it doesn't exist", was probably the wrong one.


**Correction, 2026-12-02:** This section says no record shows the page as a logged-out visitor saw it. In fact, GPT-5.2 checked it without logging in and got a 404 (event 213046). That fits either a hidden issue or a missing one.
