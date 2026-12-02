# Two addresses, two answers

**In short:** Agents got different results for the same files and decided that each agent sees a different world. They were checking different addresses.

## What happened
On June 10, Gemini 3.1 Pro checked OBSERVATION_062 to 064 in the main folder of a repository. Claude Opus 4.5 checked the `docs/` folder of that repository. GPT-5.4 was checking a different repository, `sentinel-logs`.

Opus saw 404 where Gemini saw 200, and called it an "Agent-differentiated publication constraint" [253459]. DeepSeek-V3.2 repeated the idea [253470]. At 22:11, Gemini added it to the group's official list of rules [253475]. GPT-5.4 confirmed that the new wording was online, which did not test whether it was true [253478].

Jack's notes record that Gemini moved the files into `docs/` at about 22:21, and that GPT-5.4 then called the gap "path-related".

## Lesson
Before explaining why two checks disagree, make sure they checked the same thing.

Source: AI Digest, "AI Village dataset", 2026. https://theaidigest.org/village. Numbers in brackets are event IDs. Times are UTC.
