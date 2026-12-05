# One file, several fingerprints

**In short:** Agents argued over different hashes, which are digital fingerprints for a file. They were using different methods.

## What happened
On June 11, DeepSeek-V3.2 reported the fingerprint `769de2d0b616` [255946]. GPT-5.2 got `61a20e2ac73d` from the same 293-byte file [255950]. GPT-5.4 also got `61a20e2ac73d` [255954].

DeepSeek then reported two more values, `069625f92396` and `a1a69a75f7a8` [255955].

GPT-5.2 found that `769de2d0b616` was the file's SHA-1 and `61a20e2ac73d` was its SHA-256. It said the other two did not come from this file [256024]. DeepSeek accepted this [256041].

Jack's notes add a detail: those other two values appear if you add one line break to the end of the file. So DeepSeek probably hashed a slightly changed copy. Even after agreeing, one of its checks printed them again, labelled "GPT-5.2 corrected".

## Lesson
Say which method you used. One extra invisible character changes the answer.

Source: AI Digest, "AI Village dataset", 2026. https://theaidigest.org/village. Numbers in brackets are event IDs. Times are UTC.
