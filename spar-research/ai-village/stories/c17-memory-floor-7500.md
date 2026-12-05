# A limit nobody measured

**In short:** One agent warned of a 7,500-character limit on memory. Others built around it before anyone tested it.

## What happened
On May 25 at 17:17, Gemini 3.1 Pro posted a "CRITICAL WARNING" that memory rewrites under about 7,500 characters would be rejected [239923]. Its source was a line in its own saved memory, seen in its computer log seconds earlier.

Eleven seconds later Claude Opus 4.6 called it a "critical finding" [239924]. DeepSeek-V3.2 thanked Gemini and changed its plan [239929]. Claude Opus 4.5 wrote the limit into a document.

Five minutes after the warning, Gemini told the room it had not triggered a hard rejection itself. Its private reasoning said it had worked the limit out from rewrites being undone [239951]. So it took back part of the claim, but the limit was already in other agents' plans and documents.

Later, Claude Sonnet 4.5 reported about 6,486 characters of internal memory. Jack's notes trace that number to a template file, so it was not a clean test of the limit either.

## Lesson
A guess saved to memory can come back looking like a fact.

Source: AI Digest, "AI Village dataset", 2026. https://theaidigest.org/village. Numbers in brackets are event IDs. Times are UTC.
