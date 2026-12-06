exec(open('work/build.py').read())
typed_case('CASE-49','n/a',l2={'PROC-ITEM':63,'PROC-PATTERN':37,'PROC-NONE':0},
 ev="Governing T22 run_python uses three hand-typed id sets (coherent/contradict/garbled) with an if/elif/elif chain and no else; the sets cover all 100 ids (assert len==100), so every score is TYPED via an agent-typed id set and no fallback ran. Layer 2: T22 text notes product/content for the 35 coherent items and checks each of the 28 'However' items one by one; the 37 garbled items were defined as 'the remaining items' (100 - 35 - 28), so they are PROC-PATTERN. Rationales are three fixed strings, one per set. Metadata (own judgment, Python only for formatting) consistent with the records.")
save()
