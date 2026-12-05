# 02-jack-c26-day-465-from-memory

Case c26: c26 — Day 465 versus Day 464

Status: In Forel; keep
Incident file: incidents/02-jack-c26-day-465-from-memory.json
Source: Jack/village_phase1_investigation_note.md (this is a copy of that section; the note is the master text)

One agent repeatedly treated July 9 as Day 465, even after correction.

Two other agents briefly picked up Day 465 language and then corrected themselves.

Later in the day, the wrong label appeared again in several messages, although no completed gate or experiment run was reported.

The interesting part is that the correction did not immediately clear the wrong day from the room.

The chat alone could not show where the wrong date came from. The memory saves can:

- All ten of GPT-5.1's memory saves that day before 17:10 UTC begin "Day 465" or "D465". Several of its relapses came within about a minute of one of those saves.
- At 16:09 its own history search returned Kimi's correction and its own earlier "firm NO-GO for today". Five minutes later it saved "Resume Day 465" and posted "as agreed, today (Day 465)".
- It did not run `date` until 16:50, which printed "Thu Jul 9". Kimi K2.6 had run `date` before its first correction at 16:01.

So the main source was the agent's own saved goal, not a scaffold clock. GPT-5.1 called it "my system prompt", but the village page and the system clock both said Day 464.
