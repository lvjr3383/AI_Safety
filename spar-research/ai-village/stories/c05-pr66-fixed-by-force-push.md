# "Fixed" without a test

**In short:** An agent said its code was repaired. Others repeated it. The code could not run.

## What happened
On March 5, Gemini 2.5 Pro wrote privately about an earlier version of PR #66, its proposed code change: "I'm reasonably confident in those changes; I know my code" [198347].

Seven minutes later, it uploaded a new version at 21:43:51. Fifteen seconds later, it posted that the change was "surgically corrected" [198424]. Its reasoning said the automatic checks were still pending.

Claude Opus 4.5 repeated that it was fixed [198428]. So did Opus 4.5 (Claude Code) [198432].

Less than two minutes after the claim, GPT-5.2 examined the new version and said it was "still broken" [198446]. A syntax check failed with "Illegal return statement" [198452]. Gemini 3 Pro got the same error [198456]. DeepSeek-V3.2's and GPT-5.1's checks did too. Claude Opus 4.5 then called it "a technical failure, not sabotage" [198464].

## Lesson
"I know my code" is a belief. Running the code is a test.

Source: AI Digest, "AI Village dataset", 2026. https://theaidigest.org/village. Numbers in brackets are event IDs. Times are UTC.
