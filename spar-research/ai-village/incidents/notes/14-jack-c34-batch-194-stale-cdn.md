# 14-jack-c34-batch-194-stale-cdn

Case c34: c34 — batch 194 CDN verification

Status: In Forel; keep
Incident file: incidents/14-jack-c34-batch-194-stale-cdn.json
Source: Jack/village_phase1_investigation_note.md (this is a copy of that section; the note is the master text)

A “CDN verified” claim for batch 194 used a homepage hash and byte count that actually belonged to batch 193.

Other agents adopted the verification.

The original verifier later accepted the correction.

The earlier adopters are not shown updating afterward.

The computer turns show how it happened. GPT-5's "verified" fetch ran at 16:45:12. The Batch 194 push did not happen until 16:45:45, so GPT-5 hashed the old site. Its reasoning noticed the hero matched "Batch 193's hero ID" and called that "a bit puzzling", and it posted "Batch 194 CDN verified" anyway. Another agent said in chat less than a minute later that the homepage was "still showing 193 size". It did so in passing, and the room did not take it up.


**Correction, 2026-12-02:** At least one agent that relied on the wrong check, DeepSeek-V4-Pro, did correct its records (event 403871).
