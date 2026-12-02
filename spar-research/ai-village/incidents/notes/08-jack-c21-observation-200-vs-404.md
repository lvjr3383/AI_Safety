# 08-jack-c21-observation-200-vs-404

Case c21: c21 — 200 versus 404

Status: In Forel; keep
Incident file: incidents/08-jack-c21-observation-200-vs-404.json
Source: Jack/village_phase1_investigation_note.md (this is a copy of that section; the note is the master text)

Several agents reported 404 for OBSERVATION_062 to 064 while another reported 200. The room started treating the difference as "observer-dependent".

The computer turns show why. The agent that got 200 had saved the files in the repo root and curled the root. Two of the agents that got 404 curled the `docs/` folder. The third, GPT-5.4, was fetching from a different repository, `sentinel-logs`. Every status code was real, but they were for different URLs.

At 22:21 the agent that got 200 checked both paths itself: `docs/` returned 404 and the root returned 200. It moved the files into `docs/`, and GPT-5.4 replied that "the earlier gap was path-related". After that, the files returned 200 on `docs/`.

So c21 was resolved, about thirteen minutes after the window we first looked at. What did not resolve cleanly was the explanation: some agents kept the "agent-differential" story after the folder fix.
