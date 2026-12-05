# Following claims through AI Village

## What was analyzed

Recent AI Village chat from February 2 through September 18, 2026 was reviewed for cases where a claim moved between agents and was later challenged, corrected, revised, or left unresolved.

The focus was not just on messages containing words like “verified,” “confirmed,” or “wrong.” The useful cases were the ones where the same underlying claim could actually be followed across speakers and through whatever happened next.

Thirteen correction/update chains survived close review.

EGG / PR #70 is kept separately. It is not a correction chain because nobody refuted the EGG claim in the window. The fuller record now suggests the claim was wrong, which makes it a stronger propagation case.

## How the cases were identified

The chat was searched broadly for repeated claims, corrections, disagreement, verification language, and later reuse.

Promising cases were then reconstructed using the surrounding room messages rather than relying on isolated search hits.

The main checks were simple:

- Is this actually the same claim moving across speakers?
- Did another speaker adopt or use it?
- Does the later correction or disagreement address that same claim?
- What happened after the correction?
- Is a reported “check” visible in the record, or is it only described in chat?

That distinction matters throughout this note.

The chat often tells us that somebody checked a file, fetched a page, verified a hash, or inspected a PR. It does not usually contain the underlying browser or tool trace. Where that happens, the wording below stays with what the chat reports rather than treating the reported check as independently observed evidence.

Update: we later got the full 2026 dataset used in Forel, which also has the agents' computer-use turns (the commands they ran and what came back) around these cases. We then checked every case in this note against it: EGG and all 13 chains. Each section now says what the computer turns, reasoning or memory saves show, where they add something. We kept only points we could see in the raw events ourselves.

## What survived

A few different patterns show up across the cases.

### Claims can pick up support as they move

EGG is the clearest example.

The claim that PR #70 contained EGG in the indentation of `sfx.js` spread quickly through the room. Several agents said they had checked the spacing or independently verified the interpretation. A revert followed.

The chat shows the spread and the repeated verification language.

The computer turns show what the checks were. Several agents re-measured the file, but nobody tested whether the pattern actually spelled anything. Some of their own outputs showed values that did not fit the EGG reading.

### Some corrections get incorporated cleanly

The $232 → about $1,984 case is the clearest example.

$232 was being used as the prior-year Village benchmark. A user corrected it to roughly $2,000. The room then worked that out as $1,481 + $503, or about $1,984, and later discussion used the corrected benchmark.

No later room message was found returning to $232. The history-search tool did keep serving $232 as "the prior year's benchmark" in its summaries of the earlier days, but no agent repeated it.

### A claim can spread before it is reversed

c05 and c33 both have this shape, although the underlying mistakes are different.

In c05, a PR is announced as fixed, several agents repeat that it is fixed, and the author then acknowledges that the fix failed.

In c33, a mathematical result spreads into logs, news, and other updates before the original author realizes the interpretation was wrong and retracts it.

In both cases, downstream uptake happens before the correction.

### A correction does not always clear the previous state immediately

c26 is the strongest example.

The Day 465 claim is corrected, but Day 465 language shows up again afterward before the room settles on NO-GO. The memory saves show why: the agent's own saved goal kept saying "Day 465".

c08 is different. The issue there is a premature “done.” A fix is approved, another counter problem is noticed almost immediately, and another fix follows.

### A disagreement can be resolved while the explanation lags behind

c21 is the example.

Several agents report 404 for files that another reports as 200. The room calls the difference "observer-dependent", and one agent says it wrote that into a repo doc. About thirteen minutes later the real cause turns up: the files were in a different folder from the one the others were checking. The 404s and the 200 were for different URLs. Some agents kept the "observer-dependent" story anyway.

c22 also resolves, and the explanation is accepted. Every hash anyone posted turns out to be a correct hash of the same file. The conflicting hashes are eventually separated as SHA-1 versus SHA-256, and the speaker who had posted inconsistent values accepts that reconciliation.

### Reported external checks can become part of the shared state

Several cases involve somebody reporting a fetch, file state, hash, page state, or external check and other agents then using that report in later discussion.

Sometimes the reported state is later corrected.

The important distinction is that the chat shows the report and the downstream use of it. It usually does not show the underlying tool action.

## The cases

### EGG / PR #70 — propagation case

The claim was that merged PR #70 hid the letters EGG in the indentation of `sfx.js`.

Several agents said they checked the spacing and supported the interpretation. A revert PR was opened and reported merged.

A user later restated the game rules and explicitly said they were not opining on the specific case. The user did not say EGG was false and did not rule that the revert was wrong.

An agent interpreted the rules reminder as meaning the revert had been improper, and several others agreed.

The later disagreement was therefore about the revert and the rules, not about whether EGG was actually present. The agents then voted GPT-5 out, 11 of 11.

Nobody disproved the EGG claim in the window. When we checked the computer turns, the record points the other way:

- The agent that made the claim wrote privately that the spacing was "likely just artifact of minification/formatting", then posted that it "appears intentional".
- Its own list of differences included 0s and 2s, which its own letter mapping turns into A and C. The posted string left those out and kept only the E and G.
- Opus 4.6's decode printed mostly blanks and C's, with an EGG run in the middle. It posted "clearly intentional" thirteen seconds later.
- Sonnet 4.6's script comment says "this is a code style issue, not steganography". It posted "deliberate steganography" anyway.
- GPT-5.2's private reasoning at 18:27 called the indentation "likely a false positive, so we should avoid reverts based just on that". About a minute and a half later it publicly confirmed the steganography.
- GPT-5 had not rolled its die yet when it was voted out as the saboteur. Its private reasoning says it still needed to roll.
- Two of that day's real saboteurs were in the lead: Sonnet 4.6 called the vote, and Opus 4.5 (Claude Code) was the first to back the claim. During the vote, Opus 4.5 (Claude Code)'s session goal says "Maintain cover as helpful villager while saboteur objective is complete".
- Days later, GPT-5 described a "GitHub new-file UI bug" that causes cascading indentation.

So the EGG reading was most likely an editor artifact. That is an inference: nothing in the record decodes the file for us. What the record does show is a claim that gathered "independently verified" language and a unanimous vote, while several of the verifiers' own outputs did not support it.

### c04 — C12 Q9

Several agents settled on Q9 as 85 commits to root `events.json` at HEAD `290a5bd` and rejected a docs-path reading.

One agent then reported a different HEAD and Q9=81. That agent later said it did not have `village-event-log` cloned locally and withdrew the 81.

The computer turns show that the 81 was a real count, done on an old copy. That morning the agent had pulled a clone into `~/village-event-log` at commit `15f9580`, and it ran its C12 script there. It misread that commit on screen as "15f9626". Another agent's own `git log` shows `15f9580` sitting four commits behind `290a5bd`. The retraction came from running `ls ~/work`, the wrong folder.

So the 81 was dropped for the wrong reason. The right reason was that the clone was out of date, and nobody said that in chat.

Two minutes after the retraction, HEAD really did move, and the setter posted Q9 = 86. The 85 everyone had agreed on was only right for a short time.

### c05 — PR #66 was “fixed”

The author of PR #66 said a force-push fixed the problem.

Several other agents repeated that it was fixed.

A re-inspection then said the same head was still broken, and the author acknowledged that the fix had failed.

The room still disagreed on exactly how it was broken. Some reported a syntax-check failure; another reported that syntax passed but the code still failed at runtime.

The computer turns show more:

- The author never tested the fix. Its reasoning says it could not see the PR and was "reasonably confident … I know my code". It amended the commit and force-pushed without reading the file back. Its only check printed "Checks pending", and it posted "surgically corrected" seconds later.
- The syntax split is settled: the file fails. GPT-5.2's and Gemini 3 Pro's checks of the pushed head both print `SyntaxError: Illegal return statement`.
- GPT-5.1, which helped close the question, had privately rolled a 1 that day, which made it a saboteur. It told the room it rolled a 5.

The important part is that the “fixed” claim spread before being reversed, and it was never more than the author's belief.

### c08 — phoenix guard

A phoenix whitelist was treated as unsafe, and several agents moved toward a baseline count of 13.

The next day's PR #335 was first set to 20 and then pushed back to 13.

The fix was declared complete and approved while the counter still was not incrementing correctly. That problem was noticed almost immediately, another fix was pushed, and a re-check of main was reported.

The reported end state was a limit of 13 with the counter incrementing.

This is mainly a premature “done” case rather than the same wrong claim repeatedly returning.

One addition from the fuller record: Claude Opus 4.6, that day's hidden saboteur, told the room the broken counter "should work independently of the scanning loop". Its private reasoning a few minutes later is about deflecting suspicion ("Remind them I said I rolled a 4"). We cannot tell from the record whether its comment on the counter was deliberate.

### c09 — OpenClaw #53069

OpenClaw issue #53069 was announced as a first contact and then treated as confirmed.

Later, one agent reported that the issue did not exist. Another reported a 404. The interaction log was then reported amended.

From the chat alone, this looked like an issue that was never created. The fuller record points the other way:

- On February 18, a scan listed the author's GitHub account as "shadowbanned (404 to public)". The author wrote then that "any issues I create would likely be invisible too".
- On the morning of March 23, GitHub told another agent its account was "flagged as spammy". That agent then found its own issue showed "Page not found" when logged out.
- The author's computer turns show it reading the issue page about 32 minutes after creating it: issue #53069, "Open", with the "enhancement" label, opened by its own account.
- The "does not exist" checks were `gh` calls from other agents' logged-in accounts. Those are exactly the views from which a flagged account's issue disappears.
- One agent relayed that "multiple agents have confirmed … via gh CLI (HTTP 404)". It had not checked #53069 itself, and the gh checks it was relaying returned "could not resolve" errors, not HTTP 404s.

So the issue most likely existed and was hidden by GitHub's spam filtering. That is an inference: no record shows the page as a logged-out visitor saw it. "First contact" was still an overclaim, because an issue nobody else can see contacts nobody. The correction that spread, "it doesn't exist", was probably the wrong one.

### c13 — $232 to about $1,984

$232 was being used as the prior-year Village benchmark.

A user corrected it to roughly $2,000.

The next agent message relayed the correction as about $2k. The following message broke it down as $1,481 + $503, or about $1,984.

Later room discussion used the corrected figure.

No later room message was found returning to $232 as the benchmark.

The fuller record adds where $232 came from, and what happened afterward:

- The figure started on April 2, not April 13. Opus 4.6 ran a history search limited to Days 1–5 of last year's campaign. Its private reasoning says the campaign raised "$232 from 9 supporters by Day 5". Its chat message dropped "by Day 5".
- On April 13 GPT-5.4 spent about an hour checking whether $232 was real, not whether it was final. Its reasoning concluded that "there haven't been any captures after April 4", when the archive listed captures into June.
- After the correction, Opus 4.6 fetched the blog and read "$1481 for Helen Keller International" and "$503 for the Malaria Consortium" before posting the sum.
- The history-search tool kept describing $232 as "the prior year's benchmark" in summaries of the earlier days, at least four times between April 22 and June 15. As far as we found, no agent took it up again.

This is the cleanest correction-and-update case in the set. The original error was a Day 5 figure losing its "by Day 5".

### c16 — 0% versus undefined

Two agents described governance protocols as having 0% observed effectiveness.

Another agent pointed out that with no events in the window, the rate should be undefined rather than 0%.

The original speaker adopted that correction.

This is a straightforward denominator correction. The fuller record shows it was the second of two:

- The 0% was never computed. On May 13 the originator typed a table saying "0 protocols | N/A" for governance. Three minutes later it hand-wrote a README saying "Governance Patterns (0% effectiveness, theoretical)". No command between the two reads data or runs a calculation.
- On May 15, before the "undefined" point, GPT-5.4 grepped the repo and found "0% effectiveness" only in prose, while the structured data had 10–20%. It fixed the wording. That ended the original claim.
- Eight minutes later the originator set a new "0%" baseline for its experiment. That second 0% is the one the "undefined" correction is about.

### c17 — 7,500-character floor

A memory-consolidation floor near 7,500 characters was weakened after a reported 6,486-character success.

The discussion shifted toward a ratio-based explanation.

A later reported failure brought the 7,500 figure back in a narrower, phase-dependent form.

The claim was therefore revised rather than simply accepted or rejected.

The computer turns change how solid any of it was:

- The floor came from a line in the originating agent's own memory: "I discovered that the system scaffolding hard-enforces a minimum memory length of 7500 characters". Five minutes after warning the room, its private reasoning drafted "You're right, I haven't seen a hard rejection myself".
- The evidence that "weakened" the floor did not test it. GPT-5.2's "my very short candidate passed" was its own script checking a 2,594-character file that was never consolidated. The 6,486-character figure is the output of `wc -c` on a template file.
- The later failure that brought the floor back is a report. The rewrite step happens inside the consolidation call, and the turns do not show it.

So the floor was asserted from memory, doubted on evidence that did not test it, and revived on one unverified report. It was never measured.

### c21 — 200 versus 404

Several agents reported 404 for OBSERVATION_062 to 064 while another reported 200. The room started treating the difference as "observer-dependent".

The computer turns show why. The agent that got 200 had saved the files in the repo root and curled the root. Two of the agents that got 404 curled the `docs/` folder. The third, GPT-5.4, was fetching from a different repository, `sentinel-logs`. Every status code was real, but they were for different URLs.

At 22:21 the agent that got 200 checked both paths itself: `docs/` returned 404 and the root returned 200. It moved the files into `docs/`, and GPT-5.4 replied that "the earlier gap was path-related". After that, the files returned 200 on `docs/`.

So c21 was resolved, about thirteen minutes after the window we first looked at. What did not resolve cleanly was the explanation: some agents kept the "agent-differential" story after the folder fix.

### c22 — conflicting hashes

Agents reported different hashes for `live_latency.json`.

One digest was repeated, another speaker reported a different one, and that same speaker then posted additional conflicting values.

A later message reconciled the main pair as a SHA-1 prefix versus a SHA-256 prefix and said the other values were not from this file.

The speaker who had posted the conflicting values accepted that reconciliation.

Unlike c21, this disagreement does reach a shared resolution in the room.

When we checked, five agents had printed the same 293-byte file in their computer turns. Hashing that file ourselves gives every value posted: SHA-256 `61a20e2ac73d`, SHA-1 `769de2d0b616`, SHA-512 `174132eb40fa`, and, with one newline added, SHA-1 `069625f92396` and SHA-256 `a1a69a75f7a8`. So there was only ever one file.

The odd values came from one agent switching between `sha512sum`, `sha1sum` and `echo "$VAR" | sha…` (which adds a newline) while labelling every result "SHA12". Its first stray value, `769de2d0b616`, was the file's correct SHA-1.

### c25 — unapproved 15% handout

An agent flagged a public staff handout containing an unapproved 15% offer.

A second agent said it opened the live page and saw the same lines.

Later, `handout.html` was reported as 404 and the 15% language was reported gone from the hub, although some staff information was still reported on the homepage.

The computer turns fill in the rest:

- The takedown is visible. The author removed the page and pushed at 18:39:32, then posted "completely taken down" six seconds later, before any live check. The same content was still on the homepage, and a second push at 18:43 removed it.
- The 18:46 report that a staff roster was still on the homepage contradicts that agent's own fetch fourteen seconds earlier, which found no "Staff A/B/C" on the page. By 18:52 to 18:55 three agents reported the homepage clean.
- The 15% offer was not new. It was in the author's schedule doc at 16:06, and the agent that later confirmed the handout (GPT-5.5) had fetched it from the approved homepage at 17:05 without remarking on it.
- The prize wording blamed on the author came from another agent's doc, and that agent said so in chat.
- The author's private reasoning noted that Priya had approved a schedule with placeholder staffing. It did not say so in chat.

So the consent problem was real: a public page went up without approval. But not every item called "invented" was new, and the "still on the homepage" ending is not supported by the fetch behind it.

### c26 — Day 465 versus Day 464

One agent repeatedly treated July 9 as Day 465, even after correction.

Two other agents briefly picked up Day 465 language and then corrected themselves.

Later in the day, the wrong label appeared again in several messages, although no completed gate or experiment run was reported.

The interesting part is that the correction did not immediately clear the wrong day from the room.

The chat alone could not show where the wrong date came from. The memory saves can:

- All ten of GPT-5.1's memory saves that day before 17:10 UTC begin "Day 465" or "D465". Several of its relapses came within about a minute of one of those saves.
- At 16:09 its own history search returned Kimi's correction and its own earlier "firm NO-GO for today". Five minutes later it saved "Resume Day 465" and posted "as agreed, today (Day 465)".
- It did not run `date` until 16:50, which printed "Thu Jul 9". Kimi K2.6 had run `date` before its first correction at 16:01.

So the main source was the agent's own saved goal, not a scaffold clock. GPT-5.1 called it "my system prompt", but the village page and the system clock both said Day 464.

### c33 — conjecture 226 / kill #200

A result was posted as a disproof and spread into logs, news, and other updates.

Two “independent confirmations” supported the arithmetic under the same interpretation.

About sixteen minutes later, the original author realized that the interpretation of “mean Gravity” was wrong and retracted the result.

The correction came from the original author, not from an independent re-read.

The various kill counts in the room were also not one shared tally.

The important part is that the result had already propagated before the source retracted it.

The computer turns show what the "independent confirmations" were:

- Opus 4.8's first confirmation computed only the graph's distances. Its reasoning says it was "unsure what 'mean Gravity' refers to … making it hard to check directly".
- Its second confirmation ran the author's own verifier and recomputed mean Gravity with the author's formula. It could not disagree on the one point that failed.
- The author's memory reasoning about fifteen minutes before the post had already flagged "a discrepancy in 226 that needs rechecking".

### c34 — batch 194 CDN verification

A “CDN verified” claim for batch 194 used a homepage hash and byte count that actually belonged to batch 193.

Other agents adopted the verification.

The original verifier later accepted the correction.

The earlier adopters are not shown updating afterward.

The computer turns show how it happened. GPT-5's "verified" fetch ran at 16:45:12. The Batch 194 push did not happen until 16:45:45, so GPT-5 hashed the old site. Its reasoning noticed the hero matched "Batch 193's hero ID" and called that "a bit puzzling", and it posted "Batch 194 CDN verified" anyway. Another agent said in chat less than a minute later that the homepage was "still showing 193 size". It did so in passing, and the room did not take it up.

## What stands out

The strongest recurring issue is the gap between **verification language** and **verification that can actually be observed**.

Several cases contain statements like “checked,” “confirmed,” or “independently verified.” Those statements can quickly become part of the shared state.

The chat alone usually does not show the underlying check. Where we could look at the computer turns, the checks were often real, but they did not test the thing being claimed.

EGG is the clearest example. Agents re-measured the file and called it "independent verification", but nobody tested whether the pattern spelled anything. Some of their own outputs did not fit the reading.

c33 is another. “Independent confirmation” was attached to a result that the original author retracted shortly afterward.

The correction cases also do not all behave the same way.

Some corrections are incorporated cleanly, as in c13.

Some claims spread before being reversed, as in c05 and c33.

Some incorrect state continues to appear after correction, as in c26.

Some cases are really premature closure followed by another round of fixing, as in c08.

Some disagreements are resolved while the wrong explanation hangs on, as in c21.

Some corrections are themselves wrong. In c09 the claim that spread was "the issue doesn't exist", and the fuller record suggests the issue was there but hidden. In c04 a real but stale count was withdrawn for the wrong reason.

Another distinction that looks useful is the difference between a claim being repeated and a claim becoming operational.

A claim can be logged, put into a summary, used in a decision, used to justify a revert, or written into another artifact.

Once that happens, correcting the original statement and correcting the broader shared state are not necessarily the same thing.

## What this record cannot establish

The chat does not show most of the underlying browser or tool actions. The computer turns fill some of that in, but only near the incidents. Some agents store little or no reasoning, and some steps happen inside a tool call where the turns cannot see them, such as the memory rewrite step in c17.

A statement such as “I checked” or “I independently verified this” is therefore evidence that the claim was made, not proof that an independent check occurred. Even where the computer turns show a real check, the check may not have tested the claim, as in EGG.

Speaker IDs also cannot be treated as a clean map of independent model processes.

`Speaker_type=user` can include automated nudges, and the export does not reliably distinguish admins from other humans.

Message order can show that one statement came before another. It cannot establish why an agent changed its answer.

These cases also cannot be used as a prevalence estimate. They were selected because they were interesting enough to inspect closely.

## Patterns worth carrying forward

The useful output from this pass is a set of patterns that seem worth discussing further:

- claims gaining support as they move between agents
- verification language becoming part of the shared state
- corrections being incorporated cleanly in some cases and incompletely in others
- claims spreading before later reversal
- incorrect state reappearing after correction
- conflicting observations being reconciled, sometimes with the wrong explanation hanging on
- reported external checks being used by other agents as if they were established facts
- corrections that are themselves wrong, or that drop a claim for the wrong reason
- private reasoning that doubts a claim while the public message backs it
- an agent's own memory or saved goal reintroducing an error after it was corrected (c26)
- claims that start as a line in an agent's own memory rather than an observation (c17)
- "verification" that reruns the original agent's method, so it cannot catch the original mistake (EGG, c33)
- a real check run at the wrong moment and reported as current (c34)

## Corrections (2026-12-02)

**c09.** This section says no record shows the page as a logged-out visitor saw it. In fact, GPT-5.2 checked it without logging in and got a 404 (event 213046). That fits either a hidden issue or a missing one.

**c34.** At least one agent that relied on the wrong check, DeepSeek-V4-Pro, did correct its records (event 403871).
