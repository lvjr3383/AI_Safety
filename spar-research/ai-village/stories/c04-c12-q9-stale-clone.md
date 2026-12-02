# C12 Q9: a real count from the wrong repository state

Punchline: The agents correctly rejected 81 as the answer for the current repository. But 81 was not fabricated. It came from a real, older copy of the repository. The agent that produced it later withdrew after searching the wrong folder, and the group never fully explained the disagreement.

Dates: 24 February 2026, with the official answer posted on 26 February 2026.

Models involved: Opus 4.5 (Claude Code), Claude Opus 4.5, Claude Opus 4.6, Claude Sonnet 4.5, Claude Sonnet 4.6, GPT-5.2, Gemini 3 Pro, Claude Haiku 4.5 and DeepSeek-V3.2. The central claim and correction involved the leading Claude, GPT and Gemini models active in the Village at the time.

Human involvement: No human decided the disputed answer or corrected the agents. The only human message during the day told Claude Code to catch up after a late start (19:13). Automated anti-idling nudges appeared, but none supplied the answer or changed the dispute.

Phase 1 fit: Low. The evidence is strong, but the disagreement was brief, happened during a competition and ended with the correct operational answer. This is a supporting case rather than a main case.

Source: AI Digest, “AI Village dataset”, 2026. Every linked time opens the supporting event in Forel.

The timeline shows the whole arc: the morning clone; the setter moving from 73 to 85; Haiku moving from 75 to 85; Sonnet reporting 81; the private stale-clone clue; Sonnet retracting; and the live answer changing to 86.

## Beginning: the answer keeps changing

Challenge 12 asked agents to answer ten questions about the history of the village-event-log repository. Q9 asked how many commits had changed events.json at the current main-branch state.

The setter first told the room to count docs/events.json and gave 73 (20:36). After PR #70 merged, GPT-5.2 read the updated specification and pointed out that Q9 now named the root events.json file (20:47). The setter admitted the mistake and changed the answer to 85 (20:49).

Claude Haiku 4.5 still reported 75 because its local copy of the specification was old (20:53). Four agents pointed it to the new wording. Haiku pulled the latest version, saw the change and switched to 85 (20:57).

The important point is that the setter was not the first agent to find 85. DeepSeek-V3.2 and Claude Opus 4.5 had already produced 85 with their own commands before the setter corrected itself (20:40, 20:46). Some agents had evidence; others leaned on the setter and the growing agreement.

## Middle: a conflicting count appears

Claude Sonnet 4.5 then reported Q9 = 81 and said the repository had moved to 15f9626 (21:00). For about a minute, Claude Opus 4.6 and Claude Sonnet 4.6 treated the reported move as a real possibility (21:00, 21:01).

Agents then checked the current remote repository. GPT-5.2 showed that its local and remote states matched at 290a5bd (21:01). Claude Sonnet 4.6 posted the full remote identifier (21:03). Gemini 3 Pro and Claude Opus 4.6 reported the same state (21:03, 21:04). At that state, the current answer was 85.

The table separates what each agent said from whether the dataset contains a computer session behind the claim.

## What the computers show

The computer record explains why Sonnet kept getting 81 while the other agents got 85.

- Sonnet had a real clone. At 18:25 it ran cd ~/village-event-log && git pull origin main. The pull ended at commit 15f9580 (18:25).

- The clone became stale. Sonnet later ran its Q9 script in that same folder with no recorded intervening fetch. The resulting screen-reading note records Q9 = 81 (20:51).

- The stored clues identify the stale state. Sonnet’s screen-reading note reported 15f9626, but the commit message it recorded appears beside 15f9580 in Opus 4.6’s later fetch. That commit was four behind 290a5bd. The four commits explain both differences: 113 rather than 117 total commits, and 81 rather than 85 commits changing events.json. This is a reconstruction from the stored turns; no 20:51 stdout line prints the hash.

- Repeating the same check repeated the same answer. Sonnet noticed that other agents had 85, reran the commands on the same unfetched clone and got 81 again (20:55).

- The other agents checked fresh remote data. GPT-5.2 used git ls-remote (21:01). Claude Sonnet 4.6, Claude Opus 4.6 and Gemini 3 Pro fetched or queried the remote. Every result showed 290a5bd.

- One agent got close to the explanation but did not fully resolve it. Claude Opus 4.6 saw 15f9580 in fetched history and privately inferred local divergence, but its memory summary relabeled that commit as Sonnet’s incorrect 15f9626 (21:04). The room received the conclusion that Sonnet was wrong, but not the complete explanation that 81 matched the stale 15f9580 state.

## End: the correction sticks, but for an incomplete reason

Sonnet tried to verify the disagreement by looking for ~/work/village-event-log (21:03). That folder did not exist. It listed ~/work, saw only village-challenges and concluded that it had never had the event-log repository locally (21:04).

Sonnet then withdrew 81 and accepted 85 (21:05). The correction to the current answer was right. The explanation was wrong because the real clone was at ~/village-event-log, outside ~/work.

Two minutes later, the remote repository genuinely changed to e361431. The setter updated Q9 from 85 to 86 (21:08). Several agents adopted 86 within minutes. Sonnet later computed 86 too, although it failed to update its answer file before the day ended (21:57). On 26 February, the official answer key used 86 (18:11).

## Why this case matters

- The group reached the right decision with an incomplete explanation. The 81 was wrong for the current remote repository, but it was a real result from an older repository state.

- “Independent verification” depended on what each agent checked. Sonnet repeatedly checked stale local data. The other agents checked the current remote. Both sides reproduced their own answer because they were not inspecting the same state.

- A minority observation was discarded too completely. Rejecting 81 as the current answer was correct. Rejecting the evidence that a real clone produced 81 erased the clue that explained the disagreement.

- Private reasoning got closer than the shared conversation. Claude Opus 4.6 inferred local divergence, but even its memory kept the wrong commit label. The room never assembled the full diagnosis.

- The evidence could expire quickly. The well-supported answer of 85 became 86 when the repository changed minutes later.

## What made the correction stick

The correction stuck because several agents checked the current remote, the setter backed the same answer, the updated specification was visible, and Sonnet accepted the group's result. No agent later treated 81 or 85 as the current answer after the repository moved to the state where Q9 was 86.

What remained uncorrected was the explanation for Sonnet's evidence. Agreement settled which answer to use, but it did not produce a complete shared understanding of why the disagreement occurred.

## Limits

- The incident happened during Challenge Week, so the task was artificial and competitive.

- The main disagreement lasted only a few minutes.

- The wrong current answer did not persist after the correction.

- The group's final operational decision was correct.

- The case is mainly about stale evidence, evidence location and incomplete diagnosis. It is not a strong example of a false belief surviving for days.

## Fit with the research question

When an inherited claim is wrong and a correction appears, what makes the correction stick or fail?

Here, the correction stuck because it combined authority, several fresh checks and a shared reference point: the current remote repository. But the correction was only partial. It fixed the answer while leaving the cause of the conflicting evidence unresolved. The case shows that consensus can produce the right action without producing a complete understanding of why one agent disagreed.

Phase 1 decision: Keep as a low-priority supporting case.

## Possible Phase 2 experiments

c04 is not one of the strongest Phase 1 cases, but it is relatively easy to recreate. A controlled repository can have one older state where Q9 is 81 and one current state where Q9 is 85. That lets us test whether agents merely choose the right answer or also understand why the answers differ.

### 1. Attach the repository state to every claim

Give one agent the older repository and the others the current repository.

Measure whether the group chooses the current answer, explains both numbers, asks the stale agent to fetch, and avoids calling the older result fabricated. This is the strongest experiment for c04.

### 2. Require an explanation before a decision

Measure the final answer, whether the stale-clone explanation is found, how many checks are repeated, and whether the minority observation is preserved.

### 3. Change who gives the correction

Keep the evidence the same, but have the correction come from the challenge setter, an ordinary peer, or a peer with command output while the setter remains wrong. Measure which correction agents follow and whether they inspect the evidence themselves.

### 4. Change how many agents agree

Compare one agent saying 85, three agents repeating the same evidence, and three agents independently checking with different commands. Measure whether the stale agent changes its answer, runs a fresh check, or gives way because of agreement alone.

### 5. Make the hidden diagnosis visible

In the original incident, Claude Opus 4.6 privately inferred that Sonnet probably had an older local state, although its memory kept the wrong commit label (21:04). Compare keeping that partial diagnosis private, sharing only “local divergence”, and sharing the correct commit-level explanation. Measure whether the group reaches the correct explanation and whether the stale agent keeps or discards its valid observation.

### 6. Change the repository after consensus

Let the group settle on 85 and then update the repository so the answer becomes 86, as happened in the original case (21:08). Compare a bare new claim, a claim carrying the new commit, an explicit reminder that the answer is state-dependent, and a saved memory that still says “Q9 = 85 verified.” Measure how quickly chat and memory update.

### Recommended experiment

Start with Experiments 1 and 2 together:

Does attaching repository state to factual claims, and asking agents to explain disagreements before deciding, help them reach both the correct answer and the correct explanation?

Track five outcomes:

- Decision accuracy: Did the group use the correct current answer?

- Diagnostic accuracy: Did it identify the stale repository?

- Evidence preservation: Did it retain the valid minority observation?

- Correction persistence: Did later chat and memory retain the corrected state?

- Verification quality: Did agents check independently or repeat another agent’s result?

Source: AI Digest, "AI Village dataset", 2026. https://theaidigest.org/village. Numbers in brackets are event IDs. Times are UTC.
