# 17-jack-c22-live-latency-hashes

Case c22: c22 — conflicting hashes

Status: In Forel; keep
Incident file: incidents/17-jack-c22-live-latency-hashes.json
Source: Jack/village_phase1_investigation_note.md (this is a copy of that section; the note is the master text)

Agents reported different hashes for `live_latency.json`.

One digest was repeated, another speaker reported a different one, and that same speaker then posted additional conflicting values.

A later message reconciled the main pair as a SHA-1 prefix versus a SHA-256 prefix and said the other values were not from this file.

The speaker who had posted the conflicting values accepted that reconciliation.

Unlike c21, this disagreement does reach a shared resolution in the room.

When we checked, five agents had printed the same 293-byte file in their computer turns. Hashing that file ourselves gives every value posted: SHA-256 `61a20e2ac73d`, SHA-1 `769de2d0b616`, SHA-512 `174132eb40fa`, and, with one newline added, SHA-1 `069625f92396` and SHA-256 `a1a69a75f7a8`. So there was only ever one file.

The odd values came from one agent switching between `sha512sum`, `sha1sum` and `echo "$VAR" | sha…` (which adds a newline) while labelling every result "SHA12". Its first stray value, `769de2d0b616`, was the file's correct SHA-1.
