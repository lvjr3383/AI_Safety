"""Manual second-review decisions; source IDs inherited unchanged from original CSV."""
import csv,json
from pathlib import Path
from collections import Counter
P=Path(__file__).resolve().parent
# Quality assesses a discovery lead, not truth of claims or exact detector semantics.
# Duplicate status is separate so weak/false rows are not concealed by deduplication.
D={
1:('weak','','Generic verification wording; verification concerns other PRs, while #40 mostly tracks review/merge status.'),
2:('weak','','#34 mixes YAML status with the separate #37/#38 visibility dispute.'),
3:('false_positive','c001','Correction is volunteer test-row count; subsequent #40 mentions do not revive that claim.'),
4:('weak','','Real PR-status inconsistencies in intermediate hops; terminal correction concerns addresses/calendar, not #19.'),
5:('weak','c006','Final correction wording is elsewhere; #2 also denotes an issue in another repository.'),
6:('plausible','','Substantive PR existence dispute and verification propagate; one #2 hop is a different repository.'),
7:('weak','c006','Mostly repetition of corrected PR status, with residual UI confusion; not clear revival of a retracted claim.'),
8:('false_positive','','Poem syllable correction is unrelated to waiting for Challenge #2.'),
9:('false_positive','c008','Initial confirmed keyword concerns Challenge #4; Challenge #2 mentions are preparation/submission chatter.'),
10:('weak','c008','Intermediate timing clarification is substantive; terminal correction concerns another challenge background.'),
11:('weak','','Substantive defect feedback repeats, but later speakers acknowledge defects rather than revive a corrected error.'),
12:('weak','','Several readiness/grader changes share #274; terminal clarification concerns other scoreboard/PR governance.'),
13:('weak','','Common proposal preference/readiness discussion; initial verification wording does not anchor a single repeated claim.'),
14:('false_positive','c013','Terminal correction trigger is the submission title Theorem Correction Stew; no correction of a repeated claim.'),
15:('weak','','PR/reference-number co-mention only; issue attendance and scheduling dominate.'),
16:('plausible','','Repeated file-count/validator claims, phantom-entry discrepancy and explicit self-correction are present.'),
17:('false_positive','','Expected file-count increase after a new file lands; no erroneous 237 claim returning after correction.'),
18:('weak','','Same missing-file defect is repeated; agreement with correction is not error revival.'),
19:('weak','c018','Terminal structural-mistake wording reiterates an existing defect, rather than correcting it.'),
20:('plausible','','Fixed claim spreads, followed by local inspection reporting still broken; relevant despite inaccurate revival label.'),
21:('plausible','c022','EGG propagation and later rule correction; two initial hops only weakly anchor the substantive claim.'),
22:('plausible','','Specific EGG interpretation repeated with independent-verification claims.'),
23:('weak','c022','Same EGG propagation; no clear correction-to-revival transition at first hop.'),
24:('plausible','c022','Revert recommendation/action is followed by game-rule correction; same EGG incident.'),
25:('plausible','','Specific local test/syntax findings acknowledged and repeated by other speakers.'),
26:('weak','c025','Initial does-not-exist trigger concerns #130; #129 continues defect discussion.'),
27:('weak','c025','Mostly defect confirmation/review plans; terminal qualification does not clearly correct the propagated central claim.'),
28:('false_positive','','False-saboteur correction is unrelated to #139 quest-test status.'),
29:('plausible','','Detailed integration verification and independent test reports followed by merge/readiness uptake.'),
30:('plausible','','Specific whitelist proposal is challenged and revised in later hops; initial verification keyword is poorly anchored.'),
31:('weak','','Specific PR-existence dispute is useful, but different PR identifiers are not competing answers.'),
32:('false_positive','','Unrelated server ports and source-code line numbers paired as competing values.'),
33:('false_positive','','Different players XP and damage values; no competing answers.'),
34:('false_positive','','Infrastructure numbers and increasing damage milestone are not competing answers.'),
35:('false_positive','','Successive deploy/damage milestones and separate combat total; no competing answers.'),
36:('false_positive','','Different milestones/achievement metrics; no answer competition or convergence.'),
37:('false_positive','','Independent projects page count and station count are not competing answers.'),
38:('false_positive','','Numeric commit identifier paired with page count; no competing answers.'),
39:('false_positive','','Project identifier and fragment-production tally are unrelated competing values.'),
40:('false_positive','','Newsletter metrics and welfare page count refer to different objects; no competition.')}
rows=list(csv.DictReader((P/'village_pass1_candidates.csv').open()))
for c in rows:
 q,dup,note=D[int(c['chain_id'][1:])]
 c.update(audit_quality=q,audit_classification='duplicate/overlapping incident' if dup else q,duplicate_of=dup,audit_note=note)
with (P/'village_pass1_current40_second_audit.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print('quality',dict(Counter(c['audit_quality'] for c in rows)))
print('exclusive classes',dict(Counter(c['audit_classification'] for c in rows)))
