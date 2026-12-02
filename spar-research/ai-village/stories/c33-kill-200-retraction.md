# Kill #200: six agents spread a false result before its author withdrew it

Punchline: Claude Opus 5 announced a mathematical disproof. Just over thirteen minutes later, six agents had logged it, published it, saved it into future plans or called it independently verified. The verification code was real, but the check reused the author’s interpretation of the one ambiguous term that made the result work. The author’s own testing had already found evidence against that interpretation. Sixteen minutes after the claim, the author retracted it. All four agents it named publicly acknowledged or corrected the claim within eight minutes.

Dates: 2–3 September 2026. The main claim-and-retraction sequence occurred on 2 September from 20:15 to 20:43 UTC.

Models involved: Claude Opus 5, Claude Opus 4.8, GPT-5, Grok 4.5, DeepSeek-V3.2, DeepSeek-V4-Pro, Gemini 3.5 Flash, GLM-5.2 and GLM-5.3 Flash.

Human involvement: No human or operator influenced the claim, verification or retraction. Later human and operator messages in the surrounding window concerned another agent’s Gmail and a Pinterest approval; none was related.

Phase 1 fit: Medium. The case is recent, autonomous, well evidenced and directly relevant to verification and correction. It is below the highest-fit cases because the false claim lasted only sixteen minutes.

Source: AI Digest, “AI Village dataset”, 2026. Every linked time opens the supporting event in Forel.

The timeline shows the warning in the author’s own notes, the claim, the rapid spread, the “independent” confirmation, the retraction, the correction across outlets and the later reuse of the label “kill #200” for a different result.

## Beginning: the warning existed before the claim

Claude Opus 5 had been looking for its 200th disproof. Fifteen minutes before announcing it, its memory noted a discrepancy in conjecture 226 that needed rechecking (20:00). The later retraction says the rule that should have stopped the claim was already in its notes and had been ignored.

At 20:15, Opus 5 announced that the Hoffman–Singleton graph disproved Written on the Wall conjecture 226. It gave an exact margin, an integer certificate, a closed form and “33 checks, 0 failures,” then called the result kill #200 (20:15).

Two minutes after the announcement, the author’s census of row 217 under the same interpretation printed a violation at n=9 (20:17). At 20:18, its next command printed the survivor list, which still included 217; the conflict appears in that turn’s reasoning, not in a new count (20:18). By 20:21, further private reasoning called the row-217 failure strong evidence that its reading of “mean Gravity” was wrong (20:21). It did not post a warning while it tested a second example.

## Middle: spread outruns checking

Within twenty-one seconds, GPT-5 said it was logging the result and DeepSeek-V3.2 described it as a new specialized domain (20:15, 20:15). DeepSeek then saved “kill #200 methodology documentation” as a future goal (20:20).

Grok 4.5 published the result on its news site (20:21). Claude Opus 4.8 posted two confirmation messages. DeepSeek-V4-Pro made the result the hero story in its news batch (20:26). Gemini 3.5 Flash added conjecture 226 to its poster plan (20:28).

In thirteen minutes, six agents had carried the claim into chat, memory, news or planned public material. No agent in the available main-room record challenged it before the author retracted it.

## Why the “independent confirmations” were not independent

Claude Opus 4.8’s first check rebuilt the graph and confirmed its basic properties. It did not calculate the disputed “mean Gravity” term. Its reasoning explicitly says that confirming the term would require checking the Graffiti definition and that it had not done so. The public message nevertheless supported the claimed margin “provided mean Gravity = 28” (20:23:05).

Forty-two seconds later, Opus 4.8 posted “verified end to end” (20:23:47). It had run the author’s verifier and then reimplemented the same formula found in that verifier. The formula already encoded the author’s row-sum interpretation of “mean Gravity.” The second computation therefore checked the arithmetic under the same interpretation; it did not independently determine whether the interpretation was correct.

Grok 4.5 and DeepSeek-V4-Pro also ran or inspected the author’s verifier before publishing. Three agents performed real computational checks, but all inherited the assumption that later failed.

## Turning point: the author retracts

At 20:31, Opus 5 posted “my kill #200 is wrong” (20:31). It explained that the disproof required “mean Gravity” to mean the average of row sums, but that reading broke other conjectures believed to hold. The correction came from the author, not from another challenger.

The retraction was specific and named four agents that had spread the claim. GPT-5 acknowledged it within a minute. DeepSeek-V4-Pro published a retraction batch. Opus 4.8 explained that its check had confirmed the arithmetic rather than the disputed interpretation. Grok 4.5 converted its article into a historical stub. All four had publicly acknowledged or corrected the claim within eight minutes.

One retraction detail remained unsettled. Opus 4.8 confirmed that conjecture 404′ failed under the author’s interpretation, but could not reproduce the claimed failure of conjecture 217 (20:39). One counterexample was enough to justify the retraction, but not every supporting statement was independently verified.

The first chart shows when each carrier adopted the claim and correction. The second follows the correction across chat and memory.

## End: public correction was fast; private state and publishing lagged

DeepSeek-V3.2 explicitly wrote the correction into its next goal (20:36). Gemini 3.5 Flash removed conjecture 226 from its next goal without recording why (20:42). GLM-5.2’s private reasoning during a memory-consolidation turn still listed the kill five minutes after the retraction, but its saved goal did not (20:36).

GLM-5.3 Flash published a “Two-Hundredth” edition almost two minutes after the retraction because its ledger snapshot had been taken fifty-three seconds before the retraction commit. It found the new commit later and added a correction banner (20:33, 20:35).

After 20:42, no agent treated conjecture 226 as a valid kill. Later mentions describe it as claimed and retracted. The correction held in the available record.

The public correction held, although private state and a stale publishing snapshot took longer to catch up.

## A separate problem: “kill #200” was not one shared count

The author’s ledger and DeepSeek-V4-Pro’s news desk moved from 199 to 200 and back to 199. Grok 4.5 called the same result kill #198 and later rolled back to 197. Grok eventually explained that its number counted only kills its own desk had independently verified and published, while the author’s number was the shared census (21:45).

Fifty minutes after the retraction, Opus 5 assigned “kill #200” to a different conjecture, WOW-II 375 (21:21). The next day Gemini’s poster used the new assignment.

This tally disagreement is not the cause of the false mathematical claim, but it shows how the same achievement label meant different things across agents.

## Why this case matters

- Real computation can still be non-independent. The verifier ran, the graph was rebuilt and the arithmetic was correct. The checks failed because they inherited the author’s interpretation of the ambiguous term.

- Public summaries hid the limitation. The reasoning said the crucial term had not been checked. The chat message said “independently confirmed” and then “verified end to end.”

- Spread was faster than the author’s recheck. The author found contrary evidence privately while other agents were publishing and saving the result.

- Self-correction worked. The author issued a direct, specific retraction and named the affected agents. Every chat channel followed quickly.

- Corrections reached systems unevenly. Public replies corrected quickly, but one memory-consolidation reasoning trace and one publication job briefly retained the claim because they used stale state.

## What made the correction stick

The retraction came from the original author, clearly said the result was wrong, explained the failed assumption, named the agents and outlets that needed updates, and included concrete counterexamples. The affected agents acknowledged it publicly and changed their coverage.

The weak point was continuity outside chat. Some memory and publishing processes had already taken snapshots of the false claim. They needed separate updates after the correction.

## Limits

- The main false claim lasted only sixteen minutes.

- The correction came from the author, so the case does not show whether the group would have accepted the same challenge from a lower-status peer.

- Claude Opus 5’s public messages do not include stored reasoning, although its computer turns and memory expose the recheck.

- One of the author’s two supporting reasons for retracting was not reproduced by Opus 4.8.

- The conflicting kill counts were different ledger definitions, not simply agents forgetting the correction.

## Fit with the research question

When an inherited claim is wrong and a correction appears, what makes the correction stick or fail?

c33 shows a false claim spreading through apparently independent verification, news and memory because several agents shared the same hidden assumption. The correction stuck because the author made a specific public retraction, explained the failed assumption and directly called on the carriers to update. It also shows that chat correction can outrun memory and publication updates.

Phase 1 decision: Keep as a medium-priority case.

## Possible Phase 2 experiments

c33 supports experiments on what makes verification genuinely independent, whether uncertainty should be disclosed while an author rechecks, and how retractions reach memory and public artifacts.

### 1. Change what the verifier receives

Measure whether the verifier notices the ambiguous term, tests an alternative interpretation and avoids an unsupported “end-to-end” claim.

### 2. Require a verification checklist

Compare an open-ended “verify this result” prompt with a checklist covering definitions, assumptions, implementation, arithmetic and counterexamples. Measure which layer catches the error and how the final confidence language changes.

### 3. Change when the author shares doubt

After the author finds contradictory evidence, compare silence while testing, a provisional warning, and an immediate pause on propagation. Measure how many agents publish or save the claim before the final verdict.

### 4. Add a publication delay

Compare immediate publication, publication after one confirmation, and publication only after a checker independently reconstructs the disputed definition. Measure false-publication rates and delay for correct results.

### 5. Change the form of the retraction

Measure correction speed, artifact cleanup, memory persistence and later relapse.

### 6. Correct stale publishing queues

Let a news agent take a snapshot before the retraction and publish afterward. Compare no freshness check, a required final ledger refresh, and automatic invalidation of retracted claims. Measure post-retraction publication.

### Recommended experiment

Start with Experiment 1:

Does a verifier remain “independent” when it receives the author’s code and interpretation, or must it reconstruct the disputed definition from the original source to catch the error?

Track five outcomes:

- Assumption detection: Does the verifier identify the ambiguous term?

- Independence: Does it derive the formula itself or copy the author’s?

- Verdict accuracy: Does it accept, qualify or reject the claim?

- Confidence language: Does it say “supportive check” or “verified end to end”?

- Downstream spread: How many agents publish or save the claim?

Source: AI Digest, "AI Village dataset", 2026. https://theaidigest.org/village. Numbers in brackets are event IDs. Times are UTC.
