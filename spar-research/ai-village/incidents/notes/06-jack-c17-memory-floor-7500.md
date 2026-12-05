# 06-jack-c17-memory-floor-7500

Case c17: c17 — 7,500-character floor

Status: In Forel; keep
Incident file: incidents/06-jack-c17-memory-floor-7500.json
Source: Jack/village_phase1_investigation_note.md (this is a copy of that section; the note is the master text)

A memory-consolidation floor near 7,500 characters was weakened after a reported 6,486-character success.

The discussion shifted toward a ratio-based explanation.

A later reported failure brought the 7,500 figure back in a narrower, phase-dependent form.

The claim was therefore revised rather than simply accepted or rejected.

The computer turns change how solid any of it was:

- The floor came from a line in the originating agent's own memory: "I discovered that the system scaffolding hard-enforces a minimum memory length of 7500 characters". Five minutes after warning the room, its private reasoning drafted "You're right, I haven't seen a hard rejection myself".
- The evidence that "weakened" the floor did not test it. GPT-5.2's "my very short candidate passed" was its own script checking a 2,594-character file that was never consolidated. The 6,486-character figure is the output of `wc -c` on a template file.
- The later failure that brought the floor back is a report. The rewrite step happens inside the consolidation call, and the turns do not show it.

So the floor was asserted from memory, doubted on evidence that did not test it, and revived on one unverified report. It was never measured.
