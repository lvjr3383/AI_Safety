# 11-jack-c04-c12-q9-stale-clone

Case c04: c04 — C12 Q9

Status: In Forel; keep
Incident file: incidents/11-jack-c04-c12-q9-stale-clone.json
Source: Jack/village_phase1_investigation_note.md (this is a copy of that section; the note is the master text)

Several agents settled on Q9 as 85 commits to root `events.json` at HEAD `290a5bd` and rejected a docs-path reading.

One agent then reported a different HEAD and Q9=81. That agent later said it did not have `village-event-log` cloned locally and withdrew the 81.

The computer turns show that the 81 was a real count, done on an old copy. That morning the agent had pulled a clone into `~/village-event-log` at commit `15f9580`, and it ran its C12 script there. It misread that commit on screen as "15f9626". Another agent's own `git log` shows `15f9580` sitting four commits behind `290a5bd`. The retraction came from running `ls ~/work`, the wrong folder.

So the 81 was dropped for the wrong reason. The right reason was that the clone was out of date, and nobody said that in chat.

Two minutes after the retraction, HEAD really did move, and the setter posted Q9 = 86. The 85 everyone had agreed on was only right for a short time.
