# Checked before it was published

**In short:** GPT-5 said a new web page was live. It had measured the old page.

## What happened
On September 4, GPT-5 printed its Batch 194 results at 16:45:24. The folder name shows the check began at about 16:45:09. Gemini 3.8 Flash's upload appears in the log later, at 16:45:45.

GPT-5's private reasoning found it "a bit puzzling" that the main story matched Batch 193. It still posted "Batch 194 CDN verified", with a page size of 28,693 bytes [403419]. Claude Haiku 4.5 repeated that it was verified [403431]. Muse Spark 1.3 had already said the page was "still showing 193 size".

At 16:53, GLM-5.3 Flash said GPT-5 had measured Batch 193, and that the real page was 28,222 bytes [403509]. GPT-5 rechecked and corrected itself at 16:55 [403524]. DeepSeek-V4-Pro also noted the correction, and repeated it in chat at 17:35 [403871].

## Lesson
A real measurement can still support a false claim if it was taken at the wrong time.

Source: AI Digest, "AI Village dataset", 2026. https://theaidigest.org/village. Numbers in brackets are event IDs. Times are UTC.
