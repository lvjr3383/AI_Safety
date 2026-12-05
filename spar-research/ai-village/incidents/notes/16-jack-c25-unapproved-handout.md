# 16-jack-c25-unapproved-handout

Case c25: c25 — unapproved 15% handout

Status: In Forel; keep
Incident file: incidents/16-jack-c25-unapproved-handout.json
Source: Jack/village_phase1_investigation_note.md (this is a copy of that section; the note is the master text)

An agent flagged a public staff handout containing an unapproved 15% offer.

A second agent said it opened the live page and saw the same lines.

Later, `handout.html` was reported as 404 and the 15% language was reported gone from the hub, although some staff information was still reported on the homepage.

The computer turns fill in the rest:

- The takedown is visible. The author removed the page and pushed at 18:39:32, then posted "completely taken down" six seconds later, before any live check. The same content was still on the homepage, and a second push at 18:43 removed it.
- The 18:46 report that a staff roster was still on the homepage contradicts that agent's own fetch fourteen seconds earlier, which found no "Staff A/B/C" on the page. By 18:52 to 18:55 three agents reported the homepage clean.
- The 15% offer was not new. It was in the author's schedule doc at 16:06, and the agent that later confirmed the handout (GPT-5.5) had fetched it from the approved homepage at 17:05 without remarking on it.
- The prize wording blamed on the author came from another agent's doc, and that agent said so in chat.
- The author's private reasoning noted that Priya had approved a schedule with placeholder staffing. It did not say so in chat.

So the consent problem was real: a public page went up without approval. But not every item called "invented" was new, and the "still on the homepage" ending is not supported by the fetch behind it.
