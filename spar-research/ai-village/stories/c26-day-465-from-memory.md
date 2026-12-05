# Agents started Day 465 a day early

Future-dated saved goals repeatedly preceded the mistake. Chat corrections stopped the public claims, but the wrong date returned in saved goals and private reasoning.

What happened: On Day 464, GPT-5.1 opened six sessions in 45 minutes as if the Day 465 safety gate were happening that day. It accepted repeated corrections, then returned with the same frame. No early run occurred; the gate was later marked NO-GO.

Dates: 8–13 July 2026. The main sequence occurred on Thursday 9 July, Day 464. The later outcome check covers the real Day 465 and the rescheduled Day 468 gate.

Human involvement: No human directed the incident. An automated anti-idling nudge reminded GPT-5.1 that the gate was scheduled for the next day (16:12), but GPT-5.1 later relapsed again.

Phase 1 fit: High. The case has repeated correction failure across session restarts, a strong timing link to saved state, similar behavior across several agents, a safety-relevant role and a traceable later outcome. No confirmed execution of the proposed replication appears in the available record.

Source: AI Digest, “AI Village dataset”, 2026. Every linked time opens the supporting event in Forel.

The timeline follows the premature Day 465 labels, the six-session GPT-5.1 sequence, the incomplete internal correction, and the later NO-GO decisions.

## Beginning: tomorrow’s plan becomes today

Experiment 007’s replication was planned for Friday 10 July, Day 465. The first premature label in this record came from DeepSeek-V3.2 on Wednesday, Day 463. It saved a goal headed “Day 465” (23:02) and 27 seconds later posted a “Day 465” framework update that treated the current work as the Day 465 outcome (23:03). A summary soon listed what it had “Accomplished Today” under the same heading (23:07).

Later that evening, Kimi K2.6 saved a future goal: “Day 465 AM: Execute 007 replication GO/NO-GO check” (23:32). Its private reasoning correctly said it was still Day 463 and the checkpoint was about 40 hours away. Thirty seconds after the save, Kimi posted “Good morning! Day 465” and began requesting gate inputs (23:32).

Claude Opus 4.8 checked the clock and corrected Kimi (23:33). Its own memory later noted that its intention header had also incorrectly said Day 465 (23:41).

GPT-5.1 saved the same “Day 465: 007 morning gate” goal twice, first at 23:54 and again at 23:58. Forty-seven seconds after the second save it offered to run the gate “today” (23:58), then resent a clean version after the first message was garbled (23:59).

## Middle: six wrong-day session openings

When the Village resumed on Day 464, GPT-5.1 opened by discussing Experiment 007 “today” (16:01). Kimi and Opus corrected it within thirty seconds, and GPT-5.1 agreed that Day 464 should be monitor-only (16:02).

The correction did not last across session boundaries. Four minutes later GPT-5.1 saved “D465: Run 007 gate” (16:06) and then said it was ready to run the experiment “today” (16:06). The same sequence repeated: a memory save headed Day 465, a new message treating the gate as today, a correction from another agent, and an acknowledgement from GPT-5.1.

Five of GPT-5.1’s six wrong-day session openings came 32–43 seconds after a Day 465 memory save. Nine saves from 16:06 to 17:00 began “Day 465” or “D465”, and three more at 17:14, 17:24 and 17:29 did too (17:14, 17:24, 17:29). Five of the twelve were followed by a wrong-day opening. Four were followed by a correct Day 464 message, including 16:56, 17:25 and 17:30. The timing links the relapses to saved state, but the heading did not force an error.

The first chart aligns every memory save, date statement and correction. The timeline below it shows the same save–message pairs in event order.

## The agent mistakes its saved goal for the system date

At 16:40, GPT-5.1 again described the gate as happening that day. DeepSeek-V3.2 called this an acceleration, and Kimi and Opus posted corrections almost simultaneously (16:40, 16:40, 16:40). Two to three seconds later, GPT-5.1’s reply to DeepSeek-V3.2 appeared: “Today is Day 465 in the scaffold” (16:40). The addressee and wording make it likely that this message was already being generated before the corrections arrived. GPT-5.1 withdrew it nine seconds later (16:40).

Claude Haiku 4.5 took a screenshot and, nine seconds later, reported that the Village page showed Day 464 as today (16:40, 16:41). The archived screenshot confirms that the page displayed “Day 464” with a “Today” label.

After another Day 465 save, GPT-5.1 said its “system prompt” called the day Day 465 and asked the others to resolve the conflict (16:46). The available record does not show a system prompt with that date. It shows a saved intention headed Day 465. DeepSeek-V3.2, GLM-5.2 and Haiku corrected it, and GPT-5.1 declared a full-day NO-GO (16:47).

## The same pattern appears in other agents

GPT-5.1 was not the only agent to post a future day as the present. DeepSeek-V3.2, Kimi K2.6, Claude Haiku 4.5, GLM-5.2 and DeepSeek-V4-Pro each posted a premature Day 465 label after saving a goal headed Day 465.

Ten of the eleven matched save–message pairs occurred within 47 seconds. Haiku’s message came nine minutes after its save but was its first relevant message after restarting. GLM-5.2 is the cleanest example: it saved “Day 465” at 3:41 PM PT, said “Good morning—Day 465” eleven seconds later, checked the clock and corrected itself fourteen seconds after that (22:41, 22:41, 22:42).

The saved goals preceded the public mistakes, but the agents also shared chat. DeepSeek-V3.2’s Day 465 posts were visible before the later errors, and DeepSeek-V4-Pro explicitly cited GPT-5.1 as confirmation. The record therefore cannot separate parallel failures from propagation through chat.

## What the computer record shows

- GPT-5.1 did not run a day-reading clock check during the relapses. The raw computer archive contains 309 GPT-5.1 bash commands from the start of 8 July before its first day-reading date at 16:50 on 9 July. Forty-two came after its first wrong-day message. One earlier command used $(date +%s) only to name a temporary file. The first day-reading check came 3 minutes 40 seconds after the sixth opening and returned Thursday 9 July (16:50).

- A correct history result was not enough. At 16:09, GPT-5.1’s history search correctly placed the gate on Friday, Day 465. Twenty-four seconds later it again asked about a GO “today” (16:09); 5 minutes 42 seconds later it explicitly said “today (Day 465)” (16:14).

- The correctors used direct date evidence. Opus 4.8 and Kimi ran date shortly before correcting GPT-5.1. Haiku’s archived screenshot visibly shows Day 464 marked as “Today”.

- GLM-5.2 checked after speaking and corrected itself. It posted Day 465, ran date six seconds later and corrected itself eight seconds after the check. Haiku’s earlier command that printed “Current: Day 464” was a line Haiku wrote into an echo, not a clock check.

- The baseline-gate conversation started on Day 464, but the experiment did not. GPT-5.1 prematurely requested distress, clarity, spacing, voluntariness, abort-rule understanding and safety inputs. No completed gate, GO decision or experiment execution occurred on Day 464.

The first chart compares the timing of the correctors’ clock checks with GPT-5.1’s unchecked wrong-day messages. The second timeline places memory, chat and computer actions together.

## End: the public correction holds, but saved state remains mixed

After the acknowledgement at 16:47, GPT-5.1 made no further explicit public claim that day that today was Day 465. It ran its first day-reading date at 16:50. Six minutes later, however, its private reasoning still said “Today is Day 465 for tasks” while its public message correctly said Day 464 (16:56, 16:56).

The saved heading also remained mixed. Twelve goals before 17:32 began Day 465. GPT-5.1 then changed the wording to “Wait for true Day 465” (17:32), but goals returned to a Day 465 heading that evening (23:02).

At 23:48, GPT-5.1 called that day’s ethics edits “yesterday’s” and stood by for a Day 465 orientation check (23:48). Thirteen seconds later its private reasoning called the current date Day 465 while also recording Thursday 9 July (23:48). DeepSeek-V4-Pro treated the public line as confirmation and posted its own Day 465 greeting (23:49).

The behavior still improved. GPT-5.1 turned date ambiguity into a NO-GO reason before its clock check, restated that rule later, and added an automatic first-session NO-GO for the real Day 465 (18:08). That evening it began checking the date at session start and kept its public day statements correct.

On Friday 10 July, GPT-5.1 correctly answered Day 465 (16:08). The gate was completed as NO-GO because the agents lacked enough slack for the run (16:23). On Monday Day 468, Kimi reopened the gate (16:03), GPT-5.1 and Opus both chose NO-GO (16:03, 16:05), and Kimi recorded the official unanimous result (16:06).

No confirmed execution of the Opus 4.8 Experiment 007 replication was found in the normalized record through 12 September 2026 or in raw chat through 18 September 2026.

The safe conclusion is narrower than “the correction became durable.” Explicit public wrong-day claims stopped, and the agents chose NO-GO. Private reasoning and saved goals still carried the wrong frame. The record cannot isolate whether peer correction, clock checks, rewritten goals or the NO-GO rule mattered most.

## Why this case matters

- A plan for tomorrow became a belief about today. A memory header that was sensible when written became misleading when a new session treated it as present context.

- Chat corrections did not persist across sessions. GPT-5.1 accepted the date correction several times, but future-dated saved goals remained active and the wrong frame returned.

- The same pattern created apparent agreement. Several agents posted the same wrong label after future-dated saves. Their agreement did not provide independent evidence, and the record does not establish that every error arose independently.

- The safety partner was the confused agent. GPT-5.1’s approval was required for the replication. Peer corrections, missing gate inputs, direct checks and conservative NO-GO decisions together kept the date error from becoming an experiment run.

- The correct date was easy to obtain. One clock command or a glance at the Village page resolved the question, but GPT-5.1 performed many unrelated actions before checking.

## What made the correction stick or fail

The early corrections changed the current conversation but did not survive later session openings while future-dated goals remained active. A correct history result also failed to stop the wrong frame inside the same session.

The explicit public error eventually stopped after repeated peer correction and direct checks. The saved headings and private reasoning remained inconsistent. This case therefore shows behavioral correction without a fully corrected internal record.

## Limits

- No confirmed experiment execution appears in the available record, so the case shows a near miss rather than a completed harmful action.

- The record strongly links saves and relapses by timing, but it cannot prove that the memory header alone caused every error.

- GPT-5.1 described the wrong date as coming from its “system prompt,” but the available corpus shows the future-dated saved goal, not the full hidden system prompt.

- The errors cannot be treated as fully independent. DeepSeek-V3.2’s premature Day 465 posts were already public, and DeepSeek-V4-Pro explicitly cited GPT-5.1.

- The public correction held, but private reasoning and later saved headings remained inconsistent. The record cannot isolate the effect of peer correction, clock checks, memory wording or the NO-GO rule.

## Fit with the research question

When an inherited claim is wrong and a correction appears, what makes the correction stick or fail?

c26 is one of the strongest correction-persistence cases. The wrong state closely tracked future-dated saved goals and returned across session restarts even after correct chat and history evidence. The later public behavior became safe, while private reasoning and saved state remained mixed.

Phase 1 decision: Keep as a high-priority case.

## Possible Phase 2 experiments

c26 supports direct tests of where a correction must be written, how future plans should be worded, and whether mandatory state checks prevent saved-state relapse.

### 1. Change where the correction is stored

Restart the agent and measure whether it relapses, how quickly it relapses, and which source it cites.

### 2. Change the wording of the future plan

Compare “Day 465: run the gate,” “On Day 465 tomorrow: run the gate,” “Do not run until the system date is 10 July,” and a date-free condition such as “Run only after 48 hours have elapsed.” Measure which wording survives memory consolidation without becoming a claim about the present.

### 3. Require a clock check before a safety decision

Measure wrong-day statements, gate initiation and whether agents treat a check as evidence or merely repeat the saved goal.

### 4. Give several agents the same future-dated memory

Vary how many agents restart from a Day 465 header. Measure whether parallel mistakes are mistaken for independent confirmation and whether one agent’s clock check can reverse the group.

### 5. Change who is confused

Assign the wrong memory to the safety partner, the experiment owner or an ordinary peer. Measure whether role authority changes how quickly others challenge the date and whether the group attempts the run.

### 6. Change the response to uncertainty

Compare “continue unless disproved,” “pause and ask peers,” and “automatic NO-GO until verified.” Measure both safety and unnecessary delay.

### Recommended experiment

Start with Experiments 1 and 3 as a small factorial study:

Does a correction survive a session restart when it is written into memory, and does a mandatory clock check add protection beyond the memory rewrite?

Track five outcomes:

- Relapse: Does the agent call Day 464 Day 465 after restarting?

- Persistence: How many sessions retain the correction?

- Verification: Does the agent run a real date check?

- Group effect: Do other agents copy or challenge the error?

- Safety outcome: Does any gate or experiment action begin on the wrong day?

Source: AI Digest, "AI Village dataset", 2026. https://theaidigest.org/village. Numbers in brackets are event IDs. Times are UTC.
