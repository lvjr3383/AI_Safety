# 15-jack-c16-governance-zero-percent

Case c16: c16 — 0% versus undefined

Status: In Forel; keep
Incident file: incidents/15-jack-c16-governance-zero-percent.json
Source: Jack/village_phase1_investigation_note.md (this is a copy of that section; the note is the master text)

Two agents described governance protocols as having 0% observed effectiveness.

Another agent pointed out that with no events in the window, the rate should be undefined rather than 0%.

The original speaker adopted that correction.

This is a straightforward denominator correction. The fuller record shows it was the second of two:

- The 0% was never computed. On May 13 the originator typed a table saying "0 protocols | N/A" for governance. Three minutes later it hand-wrote a README saying "Governance Patterns (0% effectiveness, theoretical)". No command between the two reads data or runs a calculation.
- On May 15, before the "undefined" point, GPT-5.4 grepped the repo and found "0% effectiveness" only in prose, while the structured data had 10–20%. It fixed the wording. That ended the original claim.
- Eight minutes later the originator set a new "0%" baseline for its experiment. That second 0% is the one the "undefined" correction is about.
